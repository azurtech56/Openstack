#!/usr/bin/env python3
"""
Database Manager Module - Phase 3
Manages PostgreSQL, MySQL, and MariaDB provisioning on OpenStack
"""

import subprocess
import json
import logging
import hashlib
import secrets
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import time

class DatabaseManager:
    """
    Manages database provisioning, configuration, and lifecycle on OpenStack
    """

    def __init__(self, openstack_cmd: str = '/usr/bin/openstack'):
        self.openstack_cmd = openstack_cmd
        self.logger = logging.getLogger(__name__)
        self.timeout = 300  # 5 minutes for operations

    # ==========================================
    # Public Methods - Database Provisioning
    # ==========================================

    def provision_database(
        self,
        db_name: str,
        db_type: str,
        db_version: str,
        vm_flavor: str,
        admin_user: str,
        admin_password: str,
        port: int = None,
        max_connections: int = 100,
        backup_enabled: bool = True,
        backup_retention_days: int = 7,
        **kwargs
    ) -> Tuple[bool, str, Dict]:
        """
        Provision a new database instance on OpenStack

        Args:
            db_name: Database instance name (e.g., 'prod-db')
            db_type: 'postgresql', 'mysql', or 'mariadb'
            db_version: Version number (e.g., '15', '8.0')
            vm_flavor: 'db-small', 'db-medium', 'db-large'
            admin_user: Admin username
            admin_password: Admin password (must be strong)
            port: Database port (auto-assigned if None)
            max_connections: Maximum concurrent connections
            backup_enabled: Enable automated backups
            backup_retention_days: Backup retention period

        Returns:
            Tuple[success (bool), message (str), response (dict)]
        """
        try:
            # Validate inputs
            if not self._validate_database_config(db_type, db_version, admin_password):
                return False, "Invalid database configuration", {}

            # Set default port if not provided
            if port is None:
                port = self._get_default_port(db_type)

            # Generate cloud-init script
            cloud_init = self._generate_cloud_init(
                db_type, db_version, admin_user, admin_password, port, max_connections
            )

            # Create VM name
            vm_name = f"db-{db_name}"

            # Convert flavor to OpenStack flavor
            openstack_flavor = self._map_db_flavor_to_openstack(vm_flavor)

            # Create VM with cloud-init
            success, message, vm_data = self._create_vm(
                vm_name, openstack_flavor, cloud_init
            )

            if not success:
                return False, f"VM creation failed: {message}", {}

            return True, "Database VM creation initiated", {
                'vm_id': vm_data.get('id'),
                'vm_name': vm_name,
                'vm_flavor': vm_flavor,
                'db_type': db_type,
                'db_version': db_version,
                'port': port,
                'status': 'creating',
                'created_at': datetime.now().isoformat()
            }

        except Exception as e:
            self.logger.error(f"Database provisioning error: {str(e)}")
            return False, f"Error: {str(e)}", {}

    def get_database_status(self, vm_id: str) -> Dict:
        """
        Get database VM status and connection information

        Args:
            vm_id: OpenStack VM UUID

        Returns:
            Dict with status information
        """
        try:
            # Get VM info
            vm_info = self._get_vm_info(vm_id)

            if not vm_info:
                return {'status': 'not_found'}

            return {
                'vm_id': vm_id,
                'vm_status': vm_info.get('status'),
                'vm_ip': vm_info.get('addresses', {}).get('provider', [{}])[0].get('addr'),
                'ready': vm_info.get('status') == 'ACTIVE'
            }

        except Exception as e:
            self.logger.error(f"Status check error: {str(e)}")
            return {'status': 'error', 'message': str(e)}

    def test_connection(self, db_type: str, host: str, port: int,
                       username: str, password: str) -> Tuple[bool, str]:
        """
        Test connection to database

        Args:
            db_type: 'postgresql' or 'mysql'
            host: Database host IP
            port: Database port
            username: Database user
            password: Database password

        Returns:
            Tuple[success, message]
        """
        try:
            if db_type.lower() == 'postgresql':
                import psycopg2
                conn = psycopg2.connect(
                    host=host, port=port, user=username, password=password,
                    database='postgres', connect_timeout=5
                )
                conn.close()
                return True, "Connection successful"

            elif db_type.lower() in ['mysql', 'mariadb']:
                import mysql.connector
                conn = mysql.connector.connect(
                    host=host, port=port, user=username, password=password,
                    connection_timeout=5
                )
                conn.close()
                return True, "Connection successful"

            else:
                return False, f"Unsupported database type: {db_type}"

        except Exception as e:
            self.logger.warning(f"Connection test failed: {str(e)}")
            return False, str(e)

    def create_database_user(self, db_type: str, host: str, port: int,
                            admin_user: str, admin_password: str,
                            new_username: str, new_password: str,
                            role: str = 'user') -> Tuple[bool, str]:
        """
        Create a new database user

        Args:
            db_type: 'postgresql' or 'mysql'
            host: Database host
            port: Database port
            admin_user: Admin username for authentication
            admin_password: Admin password
            new_username: New user to create
            new_password: New user password
            role: 'superuser', 'user', 'readonly'

        Returns:
            Tuple[success, message]
        """
        try:
            # CRITICAL SECURITY: Validate username format to prevent SQL injection
            import re
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', new_username):
                return False, f"Invalid username format: {new_username}"

            if db_type.lower() == 'postgresql':
                import psycopg2
                conn = psycopg2.connect(
                    host=host, port=port, user=admin_user, password=admin_password,
                    database='postgres'
                )
                cur = conn.cursor()

                if role == 'superuser':
                    # SAFE: username validated, password parameterized
                    cur.execute(f"CREATE USER {new_username} WITH SUPERUSER PASSWORD %s",
                               (new_password,))
                elif role == 'readonly':
                    # SAFE: username validated, password parameterized
                    cur.execute(f"CREATE USER {new_username} WITH PASSWORD %s",
                               (new_password,))
                    # SAFE: username already validated before use
                    cur.execute(f"GRANT CONNECT ON DATABASE postgres TO {new_username}")
                else:  # user
                    # SAFE: username validated, password parameterized
                    cur.execute(f"CREATE USER {new_username} WITH PASSWORD %s",
                               (new_password,))

                conn.commit()
                cur.close()
                conn.close()
                return True, f"User {new_username} created successfully"

            elif db_type.lower() in ['mysql', 'mariadb']:
                import mysql.connector
                conn = mysql.connector.connect(
                    host=host, port=port, user=admin_user, password=admin_password
                )
                cur = conn.cursor()

                # SAFE: username validated, password parameterized
                cur.execute(f"CREATE USER '{new_username}'@'%' IDENTIFIED BY %s",
                           (new_password,))

                if role == 'superuser':
                    # SAFE: username already validated before use
                    cur.execute(f"GRANT ALL PRIVILEGES ON *.* TO '{new_username}'@'%'")
                elif role == 'readonly':
                    # SAFE: username already validated before use
                    cur.execute(f"GRANT SELECT ON *.* TO '{new_username}'@'%'")
                else:  # user
                    # SAFE: username already validated before use
                    cur.execute(f"GRANT ALL PRIVILEGES ON *.* TO '{new_username}'@'%'")

                cur.execute("FLUSH PRIVILEGES")
                conn.commit()
                cur.close()
                conn.close()
                return True, f"User {new_username} created successfully"

        except Exception as e:
            self.logger.error(f"User creation error: {str(e)}")
            return False, str(e)

    def create_backup(self, db_type: str, host: str, port: int,
                     username: str, password: str, database: str = None) -> Tuple[bool, str, str]:
        """
        Create database backup

        Args:
            db_type: 'postgresql' or 'mysql'
            host: Database host
            port: Database port
            username: Database user
            password: Database password
            database: Specific database to backup (None = all)

        Returns:
            Tuple[success, message, backup_file_path]
        """
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_dir = f'/var/lib/portail/backups'

            if db_type.lower() == 'postgresql':
                if database:
                    backup_file = f"{backup_dir}/pg_{database}_{timestamp}.sql"
                    cmd = (f"PGPASSWORD='{password}' pg_dump -h {host} -p {port} "
                          f"-U {username} {database} > {backup_file}")
                else:
                    backup_file = f"{backup_dir}/pg_full_{timestamp}.sql"
                    cmd = (f"PGPASSWORD='{password}' pg_dumpall -h {host} -p {port} "
                          f"-U {username} > {backup_file}")

            elif db_type.lower() in ['mysql', 'mariadb']:
                if database:
                    backup_file = f"{backup_dir}/mysql_{database}_{timestamp}.sql"
                    cmd = (f"mysqldump -h {host} -P {port} -u {username} -p'{password}' "
                          f"{database} > {backup_file}")
                else:
                    backup_file = f"{backup_dir}/mysql_full_{timestamp}.sql"
                    cmd = (f"mysqldump -h {host} -P {port} -u {username} -p'{password}' "
                          f"--all-databases > {backup_file}")
            else:
                return False, f"Unsupported database type: {db_type}", ""

            # Execute backup
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, f"Backup failed: {result.stderr}", ""

            return True, "Backup created successfully", backup_file

        except Exception as e:
            self.logger.error(f"Backup error: {str(e)}")
            return False, str(e), ""

    # ==========================================
    # Private Helper Methods
    # ==========================================

    def _validate_database_config(self, db_type: str, db_version: str,
                                  admin_password: str) -> bool:
        """Validate database configuration parameters"""
        valid_types = ['postgresql', 'mysql', 'mariadb']
        if db_type.lower() not in valid_types:
            self.logger.error(f"Invalid database type: {db_type}")
            return False

        if len(admin_password) < 12:
            self.logger.error("Password must be at least 12 characters")
            return False

        return True

    def _get_default_port(self, db_type: str) -> int:
        """Get default port for database type"""
        ports = {
            'postgresql': 5432,
            'mysql': 3306,
            'mariadb': 3306
        }
        return ports.get(db_type.lower(), 5432)

    def _generate_cloud_init(self, db_type: str, db_version: str,
                           admin_user: str, admin_password: str,
                           port: int, max_connections: int) -> str:
        """Generate cloud-init script for database installation"""

        if db_type.lower() == 'postgresql':
            return self._generate_postgresql_script(db_version, admin_password, port, max_connections)
        elif db_type.lower() in ['mysql', 'mariadb']:
            return self._generate_mysql_script(db_version, admin_password, port)
        else:
            raise ValueError(f"Unsupported database type: {db_type}")

    def _generate_postgresql_script(self, version: str, admin_password: str,
                                    port: int, max_connections: int) -> str:
        """Generate PostgreSQL cloud-init script"""

        return f"""#!/bin/bash
set -e

echo "=== PostgreSQL {version} Installation ==="
echo "Date: $(date)"

# System update
echo "[1/8] System update..."
apt-get update
apt-get upgrade -y

# Install dependencies
echo "[2/8] Installing dependencies..."
apt-get install -y wget gnupg lsb-release curl

# Add PostgreSQL repository
echo "[3/8] Adding PostgreSQL repository..."
sh -c 'echo "deb http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list'
wget --quiet -O - https://www.postgresql.org/media/keys/ACCC4CF8.asc | apt-key add -

# Install PostgreSQL
echo "[4/8] Installing PostgreSQL {version}..."
apt-get update
apt-get install -y postgresql-{version} postgresql-contrib-{version}

# Start PostgreSQL
echo "[5/8] Starting PostgreSQL..."
systemctl start postgresql
systemctl enable postgresql

# Configure PostgreSQL
echo "[6/8] Configuring PostgreSQL..."
sudo -u postgres psql -c "ALTER USER postgres WITH PASSWORD '{admin_password}';"

# Enable remote connections
echo "[7/8] Enabling remote access..."
echo "host    all             all             0.0.0.0/0               md5" >> /etc/postgresql/{version}/main/pg_hba.conf
sed -i "s/#listen_addresses = 'localhost'/listen_addresses = '*'/" /etc/postgresql/{version}/main/postgresql.conf

# Configure performance settings
sed -i "s/^#max_connections = 100/max_connections = {max_connections}/" /etc/postgresql/{version}/main/postgresql.conf
sed -i "s/^shared_buffers = 128MB/shared_buffers = 256MB/" /etc/postgresql/{version}/main/postgresql.conf

# Setup backup directory
mkdir -p /var/lib/postgresql/backups
chown postgres:postgres /var/lib/postgresql/backups
chmod 700 /var/lib/postgresql/backups

# Finalize
echo "[8/8] Finalizing setup..."
systemctl restart postgresql

echo ""
echo "=== PostgreSQL {version} Ready ==="
sudo -u postgres psql --version
echo "Listen Address: 0.0.0.0:{port}"
echo "Date: $(date)"
"""

    def _generate_mysql_script(self, version: str, admin_password: str,
                               port: int) -> str:
        """Generate MySQL/MariaDB cloud-init script"""

        major_version = version.split('.')[0]

        return f"""#!/bin/bash
set -e

echo "=== MySQL {version} Installation ==="
echo "Date: $(date)"

# System update
echo "[1/7] System update..."
apt-get update
apt-get upgrade -y

# Install MySQL
echo "[2/7] Installing MySQL {version}..."
apt-get install -y mysql-server-{major_version}.{version.split('.')[1] if '.' in version else '0'} mysql-client

# Start MySQL
echo "[3/7] Starting MySQL..."
systemctl start mysql
systemctl enable mysql

# Configure MySQL
echo "[4/7] Configuring MySQL..."
mysql -u root -e "ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY '{admin_password}';"
mysql -u root -p'{admin_password}' -e "FLUSH PRIVILEGES;"

# Enable remote access
echo "[5/7] Enabling remote access..."
sed -i 's/bind-address.*/bind-address = 0.0.0.0/' /etc/mysql/mysql.conf.d/mysqld.cnf
sed -i "s/^#port = 3306/port = {port}/" /etc/mysql/mysql.conf.d/mysqld.cnf

# Setup backup directory
echo "[6/6] Setting up backups..."
mkdir -p /var/lib/mysql/backups
chown mysql:mysql /var/lib/mysql/backups
chmod 700 /var/lib/mysql/backups

# Finalize
echo "[7/7] Finalizing setup..."
systemctl restart mysql

echo ""
echo "=== MySQL {version} Ready ==="
mysql --version
echo "Listen Address: 0.0.0.0:{port}"
echo "Date: $(date)"
"""

    def _map_db_flavor_to_openstack(self, db_flavor: str) -> str:
        """Map database flavor to OpenStack flavor"""
        flavor_map = {
            'db-small': 'small',
            'db-medium': 'medium',
            'db-large': 'large'
        }
        return flavor_map.get(db_flavor, 'medium')

    def _create_vm(self, vm_name: str, flavor: str, cloud_init: str) -> Tuple[bool, str, Dict]:
        """Create OpenStack VM with cloud-init"""
        try:
            # Create a temporary file for cloud-init
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as f:
                f.write(cloud_init)
                cloud_init_file = f.name

            # Create VM with cloud-init
            cmd = (f"{self.openstack_cmd} server create "
                  f"--flavor {flavor} "
                  f"--image Debian-13 "
                  f"--nic net-id=provider "
                  f"--user-data {cloud_init_file} "
                  f"{vm_name} "
                  f"-f json")

            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr, {}

            vm_data = json.loads(result.stdout)

            # Clean up temp file
            import os
            os.unlink(cloud_init_file)

            return True, "VM created successfully", vm_data

        except Exception as e:
            self.logger.error(f"VM creation error: {str(e)}")
            return False, str(e), {}

    def _get_vm_info(self, vm_id: str) -> Optional[Dict]:
        """Get VM information from OpenStack"""
        try:
            cmd = f"{self.openstack_cmd} server show {vm_id} -f json"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)

            if result.returncode != 0:
                return None

            return json.loads(result.stdout)

        except Exception as e:
            self.logger.error(f"Error getting VM info: {str(e)}")
            return None

    def delete_database_vm(self, vm_id: str) -> Tuple[bool, str]:
        """Delete database VM from OpenStack"""
        try:
            cmd = f"{self.openstack_cmd} server delete {vm_id}"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)

            if result.returncode != 0:
                return False, result.stderr

            return True, "VM deletion initiated"

        except Exception as e:
            self.logger.error(f"VM deletion error: {str(e)}")
            return False, str(e)
