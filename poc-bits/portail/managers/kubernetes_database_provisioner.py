#!/usr/bin/env python3
"""
Kubernetes Database Provisioning Module
Handles deployment of MariaDB and PostgreSQL databases on Kubernetes clusters
"""

import subprocess
import json
import secrets
import string
import os
from datetime import datetime
import yaml
import shlex


class KubernetesDatabaseProvisioner:
    """Provisions databases on Kubernetes clusters"""

    def __init__(self, kubeconfig=None, namespace='databases'):
        """
        Initialize provisioner with Kubernetes configuration

        Args:
            kubeconfig: Path to kubeconfig file (uses default if None)
            namespace: Kubernetes namespace for deployments (default 'databases')
        """
        # Try to find kubeconfig in order of preference
        default_kubeconfig = '/var/www/portail-unified/.kube/config'

        if kubeconfig:
            self.kubeconfig = kubeconfig
        elif os.path.exists(default_kubeconfig):
            self.kubeconfig = default_kubeconfig
        elif os.getenv('KUBECONFIG') and os.path.exists(os.getenv('KUBECONFIG')):
            self.kubeconfig = os.getenv('KUBECONFIG')
        else:
            # Default to /var/www/portail-unified if nothing else works
            self.kubeconfig = default_kubeconfig

        print(f"Using KUBECONFIG: {self.kubeconfig}")

        self.namespace = namespace
        self.kubectl_cmd = 'kubectl'
        self._ensure_namespace()

    def _ensure_namespace(self):
        """Ensure the database namespace exists"""
        try:
            cmd = f"{self.kubectl_cmd} create namespace {self.namespace} --dry-run=client -o yaml | {self.kubectl_cmd} apply -f -"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                print(f"Warning: Failed to ensure namespace: {result.stderr}")
        except Exception as e:
            print(f"Warning: Error ensuring namespace: {e}")

    @staticmethod
    def generate_password(length=20):
        """
        Generate a secure random password

        Args:
            length: Password length (default 20)

        Returns:
            Random password string
        """
        alphabet = string.ascii_letters + string.digits + "!@#$%&"
        password = ''.join(secrets.choice(alphabet) for i in range(length))
        return password

    def _run_kubectl_command(self, cmd):
        """
        Execute kubectl command without shell (safer)

        Args:
            cmd: Command to run as string (will be split into list)

        Returns:
            Tuple of (stdout, stderr, returncode)
        """
        try:
            # Set environment with KUBECONFIG
            env = os.environ.copy()
            env['KUBECONFIG'] = self.kubeconfig

            # Split command string into list (use shlex to handle quoted args)
            if isinstance(cmd, str):
                cmd_list = shlex.split(cmd)
            else:
                cmd_list = cmd

            # Use /usr/bin/kubectl explicitly
            if cmd_list and cmd_list[0] == 'kubectl':
                cmd_list[0] = '/usr/bin/kubectl'

            result = subprocess.run(
                cmd_list,
                capture_output=True,
                text=True,
                timeout=60,
                env=env
            )
            return result.stdout, result.stderr, result.returncode
        except Exception as e:
            return '', str(e), 1

    def _create_mariadb_secret(self, secret_name, admin_password, app_user, app_password):
        """
        Create Kubernetes secret for MariaDB credentials

        Args:
            secret_name: Name of the secret
            admin_password: Root password
            app_user: Application user
            app_password: Application password

        Returns:
            Result dictionary
        """
        secret = {
            'apiVersion': 'v1',
            'kind': 'Secret',
            'metadata': {
                'name': secret_name,
                'namespace': self.namespace
            },
            'type': 'Opaque',
            'stringData': {
                'root-password': admin_password,
                'app-user': app_user,
                'app-password': app_password
            }
        }

        # Write secret to temporary file
        temp_file = f"/tmp/k8s-secret-{secret_name}.yaml"
        try:
            with open(temp_file, 'w') as f:
                yaml.dump(secret, f)
        except Exception as e:
            return {'error': f'Failed to write secret: {str(e)}'}

        # Apply secret
        cmd = f"{self.kubectl_cmd} apply -f {temp_file}"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'error': f'Failed to create secret: {stderr}'}

        return {'success': True, 'secret_name': secret_name}

    def _create_mariadb_pvc(self, pvc_name, storage_size='5Gi'):
        """
        Create PersistentVolumeClaim for MariaDB

        Args:
            pvc_name: Name of the PVC
            storage_size: Storage size (default 5Gi)

        Returns:
            Result dictionary
        """
        pvc = {
            'apiVersion': 'v1',
            'kind': 'PersistentVolumeClaim',
            'metadata': {
                'name': pvc_name,
                'namespace': self.namespace
            },
            'spec': {
                'accessModes': ['ReadWriteOnce'],
                'resources': {
                    'requests': {
                        'storage': storage_size
                    }
                },
                'storageClassName': 'standard'
            }
        }

        # Write PVC to temporary file
        temp_file = f"/tmp/k8s-pvc-{pvc_name}.yaml"
        try:
            with open(temp_file, 'w') as f:
                yaml.dump(pvc, f)
        except Exception as e:
            return {'error': f'Failed to write PVC: {str(e)}'}

        # Apply PVC
        cmd = f"{self.kubectl_cmd} apply -f {temp_file}"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'error': f'Failed to create PVC: {stderr}'}

        return {'success': True, 'pvc_name': pvc_name}

    def _create_mariadb_deployment(self, deployment_name, db_name, db_port,
                                   admin_password, app_user, app_password):
        """
        Create Kubernetes deployment for MariaDB

        Args:
            deployment_name: Name of the deployment
            db_name: Database name
            db_port: Database port
            admin_password: Root password
            app_user: Application user
            app_password: Application password

        Returns:
            Result dictionary
        """
        secret_name = f"{deployment_name}-secret"
        pvc_name = f"{deployment_name}-pvc"

        # Create secret first
        secret_result = self._create_mariadb_secret(secret_name, admin_password, app_user, app_password)
        if 'error' in secret_result:
            return secret_result

        # Create PVC (disabled - using emptyDir for now)
        # pvc_result = self._create_mariadb_pvc(pvc_name)
        # if 'error' in pvc_result:
        #     return pvc_result

        # Create deployment
        deployment = {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {
                'name': deployment_name,
                'namespace': self.namespace,
                'labels': {
                    'app': 'mariadb',
                    'database': db_name
                }
            },
            'spec': {
                'replicas': 1,
                'selector': {
                    'matchLabels': {
                        'app': 'mariadb',
                        'deployment': deployment_name
                    }
                },
                'template': {
                    'metadata': {
                        'labels': {
                            'app': 'mariadb',
                            'deployment': deployment_name
                        }
                    },
                    'spec': {
                        'containers': [
                            {
                                'name': 'mariadb',
                                'image': 'mariadb:latest',
                                'ports': [
                                    {
                                        'containerPort': int(db_port),
                                        'protocol': 'TCP'
                                    }
                                ],
                                'env': [
                                    {
                                        'name': 'MYSQL_ROOT_PASSWORD',
                                        'valueFrom': {
                                            'secretKeyRef': {
                                                'name': secret_name,
                                                'key': 'root-password'
                                            }
                                        }
                                    },
                                    {
                                        'name': 'MYSQL_DATABASE',
                                        'value': db_name
                                    },
                                    {
                                        'name': 'MYSQL_USER',
                                        'valueFrom': {
                                            'secretKeyRef': {
                                                'name': secret_name,
                                                'key': 'app-user'
                                            }
                                        }
                                    },
                                    {
                                        'name': 'MYSQL_PASSWORD',
                                        'valueFrom': {
                                            'secretKeyRef': {
                                                'name': secret_name,
                                                'key': 'app-password'
                                            }
                                        }
                                    }
                                ],
                                'volumeMounts': [
                                    {
                                        'name': 'mariadb-storage',
                                        'mountPath': '/var/lib/mysql'
                                    }
                                ],
                                'livenessProbe': {
                                    'tcpSocket': {
                                        'port': int(db_port)
                                    },
                                    'initialDelaySeconds': 30,
                                    'periodSeconds': 10
                                },
                                'readinessProbe': {
                                    'tcpSocket': {
                                        'port': int(db_port)
                                    },
                                    'initialDelaySeconds': 10,
                                    'periodSeconds': 5
                                },
                                'resources': {
                                    'requests': {
                                        'cpu': '250m',
                                        'memory': '256Mi'
                                    },
                                    'limits': {
                                        'cpu': '500m',
                                        'memory': '512Mi'
                                    }
                                }
                            }
                        ],
                        'volumes': [
                            {
                                'name': 'mariadb-storage',
                                'emptyDir': {
                                    'sizeLimit': '5Gi'
                                }
                            }
                        ]
                    }
                }
            }
        }

        # Write deployment to temporary file
        temp_file = f"/tmp/k8s-deployment-{deployment_name}.yaml"
        try:
            with open(temp_file, 'w') as f:
                yaml.dump(deployment, f)
        except Exception as e:
            return {'error': f'Failed to write deployment: {str(e)}'}

        # Apply deployment
        cmd = f"{self.kubectl_cmd} apply -f {temp_file}"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'error': f'Failed to create deployment: {stderr}'}

        return {'success': True, 'deployment_name': deployment_name}

    def _create_postgresql_secret(self, secret_name, admin_password, app_user, app_password):
        """
        Create Kubernetes secret for PostgreSQL credentials

        Args:
            secret_name: Name of the secret
            admin_password: Postgres password
            app_user: Application user
            app_password: Application password

        Returns:
            Result dictionary
        """
        secret = {
            'apiVersion': 'v1',
            'kind': 'Secret',
            'metadata': {
                'name': secret_name,
                'namespace': self.namespace
            },
            'type': 'Opaque',
            'stringData': {
                'postgres-password': admin_password,
                'app-user': app_user,
                'app-password': app_password
            }
        }

        # Write secret to temporary file
        temp_file = f"/tmp/k8s-secret-{secret_name}.yaml"
        try:
            with open(temp_file, 'w') as f:
                yaml.dump(secret, f)
        except Exception as e:
            return {'error': f'Failed to write secret: {str(e)}'}

        # Apply secret
        cmd = f"{self.kubectl_cmd} apply -f {temp_file}"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'error': f'Failed to create secret: {stderr}'}

        return {'success': True, 'secret_name': secret_name}

    def _create_postgresql_deployment(self, deployment_name, db_name, db_port,
                                      admin_password, app_user, app_password):
        """
        Create Kubernetes deployment for PostgreSQL

        Args:
            deployment_name: Name of the deployment
            db_name: Database name
            db_port: Database port
            admin_password: Postgres password
            app_user: Application user
            app_password: Application password

        Returns:
            Result dictionary
        """
        secret_name = f"{deployment_name}-secret"
        pvc_name = f"{deployment_name}-pvc"
        configmap_name = f"{deployment_name}-init"

        # Create secret first
        secret_result = self._create_postgresql_secret(secret_name, admin_password, app_user, app_password)
        if 'error' in secret_result:
            return secret_result

        # Create ConfigMap with init script
        init_script = f"""
CREATE USER {app_user} WITH PASSWORD '{app_password}';
GRANT ALL PRIVILEGES ON DATABASE {db_name} TO {app_user};
"""
        configmap = {
            'apiVersion': 'v1',
            'kind': 'ConfigMap',
            'metadata': {
                'name': configmap_name,
                'namespace': self.namespace
            },
            'data': {
                'init.sql': init_script
            }
        }

        # Write ConfigMap to temp file and apply
        temp_file = f"/tmp/k8s-configmap-{configmap_name}.yaml"
        try:
            with open(temp_file, 'w') as f:
                yaml.dump(configmap, f)
        except Exception as e:
            return {'error': f'Failed to write configmap: {str(e)}'}

        cmd = f"{self.kubectl_cmd} apply -f {temp_file}"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'error': f'Failed to create configmap: {stderr}'}

        # Create deployment
        deployment = {
            'apiVersion': 'apps/v1',
            'kind': 'Deployment',
            'metadata': {
                'name': deployment_name,
                'namespace': self.namespace,
                'labels': {
                    'app': 'postgresql',
                    'database': db_name
                }
            },
            'spec': {
                'replicas': 1,
                'selector': {
                    'matchLabels': {
                        'app': 'postgresql',
                        'deployment': deployment_name
                    }
                },
                'template': {
                    'metadata': {
                        'labels': {
                            'app': 'postgresql',
                            'deployment': deployment_name
                        }
                    },
                    'spec': {
                        'containers': [
                            {
                                'name': 'postgresql',
                                'image': 'postgres:latest',
                                'ports': [
                                    {
                                        'containerPort': int(db_port),
                                        'protocol': 'TCP'
                                    }
                                ],
                                'env': [
                                    {
                                        'name': 'POSTGRES_PASSWORD',
                                        'valueFrom': {
                                            'secretKeyRef': {
                                                'name': secret_name,
                                                'key': 'postgres-password'
                                            }
                                        }
                                    },
                                    {
                                        'name': 'POSTGRES_DB',
                                        'value': db_name
                                    },
                                    {
                                        'name': 'POSTGRES_USER',
                                        'valueFrom': {
                                            'secretKeyRef': {
                                                'name': secret_name,
                                                'key': 'app-user'
                                            }
                                        }
                                    },
                                    {
                                        'name': 'POSTGRES_INITDB_ARGS',
                                        'value': f"-U postgres"
                                    }
                                ],
                                'volumeMounts': [
                                    {
                                        'name': 'postgresql-storage',
                                        'mountPath': '/var/lib/postgresql'
                                    },
                                    {
                                        'name': 'init-scripts',
                                        'mountPath': '/docker-entrypoint-initdb.d'
                                    }
                                ],
                                'livenessProbe': {
                                    'exec': {
                                        'command': [
                                            '/bin/sh',
                                            '-c',
                                            'pg_isready -U postgres'
                                        ]
                                    },
                                    'initialDelaySeconds': 30,
                                    'periodSeconds': 10
                                },
                                'readinessProbe': {
                                    'exec': {
                                        'command': [
                                            '/bin/sh',
                                            '-c',
                                            'pg_isready -U postgres'
                                        ]
                                    },
                                    'initialDelaySeconds': 10,
                                    'periodSeconds': 5
                                },
                                'resources': {
                                    'requests': {
                                        'cpu': '250m',
                                        'memory': '256Mi'
                                    },
                                    'limits': {
                                        'cpu': '500m',
                                        'memory': '512Mi'
                                    }
                                }
                            }
                        ],
                        'volumes': [
                            {
                                'name': 'postgresql-storage',
                                'emptyDir': {
                                    'sizeLimit': '5Gi'
                                }
                            },
                            {
                                'name': 'init-scripts',
                                'configMap': {
                                    'name': configmap_name
                                }
                            }
                        ]
                    }
                }
            }
        }

        # Write deployment to temporary file
        temp_file = f"/tmp/k8s-deployment-{deployment_name}.yaml"
        try:
            with open(temp_file, 'w') as f:
                yaml.dump(deployment, f)
        except Exception as e:
            return {'error': f'Failed to write deployment: {str(e)}'}

        # Apply deployment
        cmd = f"{self.kubectl_cmd} apply -f {temp_file}"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'error': f'Failed to create deployment: {stderr}'}

        return {'success': True, 'deployment_name': deployment_name}

    def _create_service(self, service_name, deployment_name, db_port, db_type='mariadb'):
        """
        Create Kubernetes service for database

        Args:
            service_name: Name of the service
            deployment_name: Name of the deployment
            db_port: Database port
            db_type: Type of database (mariadb or postgresql)

        Returns:
            Result dictionary
        """
        service = {
            'apiVersion': 'v1',
            'kind': 'Service',
            'metadata': {
                'name': service_name,
                'namespace': self.namespace,
                'labels': {
                    'app': db_type,
                    'deployment': deployment_name
                }
            },
            'spec': {
                'type': 'LoadBalancer',
                'selector': {
                    'deployment': deployment_name
                },
                'ports': [
                    {
                        'protocol': 'TCP',
                        'port': int(db_port),
                        'targetPort': int(db_port)
                    }
                ]
            }
        }

        # Write service to temporary file
        temp_file = f"/tmp/k8s-service-{service_name}.yaml"
        try:
            with open(temp_file, 'w') as f:
                yaml.dump(service, f)
        except Exception as e:
            return {'error': f'Failed to write service: {str(e)}'}

        # Apply service
        cmd = f"{self.kubectl_cmd} apply -f {temp_file}"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'error': f'Failed to create service: {stderr}'}

        return {'success': True, 'service_name': service_name}

    def create_database(self, db_type, db_name, admin_password=None,
                       app_user=None, app_password=None, port=None):
        """
        Create and deploy a database on Kubernetes

        Args:
            db_type: 'mariadb' or 'postgresql'
            db_name: Database name to create
            admin_password: Admin/root password (generated if None)
            app_user: Application user name
            app_password: Application user password (generated if None)
            port: Database port (default 3306 for MariaDB, 5432 for PostgreSQL)

        Returns:
            Dictionary with deployment info or error
        """

        # Validate inputs
        if db_type not in ['mariadb', 'postgresql']:
            return {'error': 'Invalid database type. Must be "mariadb" or "postgresql"'}

        # Generate missing passwords
        if not admin_password:
            admin_password = self.generate_password()
        if not app_password:
            app_password = self.generate_password()
        if not port:
            port = '3306' if db_type == 'mariadb' else '5432'
        if not app_user:
            app_user = 'appuser'

        # Generate deployment name
        timestamp = datetime.now().strftime('%s')
        deployment_name = f"db-{db_type}-{timestamp}"
        service_name = f"{deployment_name}-service"

        if db_type == 'mariadb':
            # Create MariaDB deployment
            deploy_result = self._create_mariadb_deployment(
                deployment_name, db_name, port,
                admin_password, app_user, app_password
            )
            if 'error' in deploy_result:
                return deploy_result
        elif db_type == 'postgresql':
            # Create PostgreSQL deployment
            deploy_result = self._create_postgresql_deployment(
                deployment_name, db_name, port,
                admin_password, app_user, app_password
            )
            if 'error' in deploy_result:
                return deploy_result

        # Create service
        service_result = self._create_service(service_name, deployment_name, port, db_type)
        if 'error' in service_result:
            return service_result

        # Get service details (IP/port)
        service_info = self._get_service_info(service_name)

        # Return deployment info
        result = {
            'success': True,
            'deployment_name': deployment_name,
            'service_name': service_name,
            'database_type': db_type,
            'database_name': db_name,
            'admin_user': 'root' if db_type == 'mariadb' else 'postgres',
            'admin_password': admin_password,
            'app_user': app_user,
            'app_password': app_password,
            'port': port,
            'status': 'deploying',
            'service_ip': service_info.get('ip', 'pending'),
            'service_port': service_info.get('port', port),
            'message': f'Database {deployment_name} is being deployed. Service IP will be available in 10-30 seconds.',
            'connection_info': {
                'type': db_type,
                'port': port,
                'database': db_name,
                'admin_user': 'root' if db_type == 'mariadb' else 'postgres',
                'app_user': app_user,
                'namespace': self.namespace
            }
        }

        return result

    def _get_service_info(self, service_name):
        """
        Get service IP and port information

        Args:
            service_name: Name of the service

        Returns:
            Dictionary with IP and port, or empty dict if not ready
        """
        cmd = f"{self.kubectl_cmd} get service {service_name} -n {self.namespace} -o json"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {}

        try:
            service_data = json.loads(stdout)
            status = service_data.get('status', {})
            load_balancer = status.get('loadBalancer', {})
            ingress = load_balancer.get('ingress', [])

            if ingress:
                ip = ingress[0].get('ip') or ingress[0].get('hostname')
                port = service_data.get('spec', {}).get('ports', [{}])[0].get('port')
                return {'ip': ip, 'port': port}
            return {}
        except json.JSONDecodeError:
            return {}

    def list_databases(self):
        """
        List all database deployments

        Returns:
            List of database deployments
        """
        cmd = f"{self.kubectl_cmd} get deployments -n {self.namespace} -l 'app in (mariadb,postgresql)' -o json"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return []

        try:
            deployments_data = json.loads(stdout)
            deployments = deployments_data.get('items', [])

            result = []
            for dep in deployments:
                dep_name = dep['metadata']['name']
                service_name = f"{dep_name}-service"

                # Get service info
                service_info = self._get_service_info(service_name)

                # Get deployment status
                status = dep.get('status', {})
                ready_replicas = status.get('readyReplicas', 0)
                desired_replicas = status.get('desiredNumberOfScheduled', 1)
                is_ready = ready_replicas > 0

                labels = dep['metadata'].get('labels', {})
                db_type = labels.get('app')
                db_name = labels.get('database')

                result.append({
                    'deployment_name': dep_name,
                    'service_name': service_name,
                    'database_type': db_type,
                    'database_name': db_name,
                    'status': 'ready' if is_ready else 'deploying',
                    'replicas': ready_replicas,
                    'service_ip': service_info.get('ip', 'pending'),
                    'service_port': service_info.get('port', 'pending')
                })

            return result
        except json.JSONDecodeError:
            return []

    def delete_database(self, deployment_name):
        """
        Delete a database deployment

        Args:
            deployment_name: Name of the deployment

        Returns:
            Result dictionary
        """
        # Delete deployment
        cmd = f"{self.kubectl_cmd} delete deployment {deployment_name} -n {self.namespace}"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'success': False, 'error': stderr}

        # Delete service
        service_name = f"{deployment_name}-service"
        cmd = f"{self.kubectl_cmd} delete service {service_name} -n {self.namespace}"
        self._run_kubectl_command(cmd)  # Don't fail if service doesn't exist

        # Delete secret
        secret_name = f"{deployment_name}-secret"
        cmd = f"{self.kubectl_cmd} delete secret {secret_name} -n {self.namespace}"
        self._run_kubectl_command(cmd)  # Don't fail if secret doesn't exist

        # Delete PVC
        pvc_name = f"{deployment_name}-pvc"
        cmd = f"{self.kubectl_cmd} delete pvc {pvc_name} -n {self.namespace}"
        self._run_kubectl_command(cmd)  # Don't fail if PVC doesn't exist

        return {'success': True, 'message': f'Database deployment {deployment_name} deleted'}

    def get_database_details(self, deployment_name):
        """
        Get details of a database deployment

        Args:
            deployment_name: Name of the deployment

        Returns:
            Deployment details dictionary
        """
        cmd = f"{self.kubectl_cmd} get deployment {deployment_name} -n {self.namespace} -o json"
        stdout, stderr, rc = self._run_kubectl_command(cmd)

        if rc != 0:
            return {'error': 'Deployment not found'}

        try:
            deployment_data = json.loads(stdout)
            service_name = f"{deployment_name}-service"
            service_info = self._get_service_info(service_name)

            labels = deployment_data['metadata'].get('labels', {})
            status = deployment_data.get('status', {})

            return {
                'deployment_name': deployment_name,
                'service_name': service_name,
                'database_type': labels.get('app'),
                'database_name': labels.get('database'),
                'status': 'ready' if status.get('readyReplicas', 0) > 0 else 'deploying',
                'replicas_ready': status.get('readyReplicas', 0),
                'replicas_desired': status.get('desiredNumberOfScheduled', 1),
                'service_ip': service_info.get('ip', 'pending'),
                'service_port': service_info.get('port', 'pending'),
                'created_at': deployment_data['metadata'].get('creationTimestamp')
            }
        except (json.JSONDecodeError, KeyError):
            return {'error': 'Failed to parse deployment details'}


if __name__ == '__main__':
    # Example usage
    provisioner = KubernetesDatabaseProvisioner()

    # Create MariaDB
    result = provisioner.create_database(
        db_type='mariadb',
        db_name='myapp',
        port='3306'
    )

    print(json.dumps(result, indent=2))
