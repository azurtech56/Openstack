# Database SQL Clients - Connection Guide

## Overview

Once a database is deployed via the Phase 3 API, you can connect using standard SQL clients.

---

## MariaDB / MySQL Connection

### Command Line

```bash
# Basic connection
mysql -h <DATABASE_IP> -P 3306 -u appuser -p
# Enter password when prompted

# One-liner with password (less secure)
mysql -h <DATABASE_IP> -P 3306 -u appuser -p<PASSWORD> <DATABASE_NAME>

# Example
mysql -h 192.168.30.45 -P 3306 -u appuser -pmypassword myapp
```

### MySQL Workbench (GUI)

1. **Create new connection:**
   - Click "+" next to "MySQL Connections"

2. **Enter connection details:**
   - Connection Name: `MyApp DB`
   - Hostname: `<DATABASE_IP>`
   - Port: `3306` (or custom if configured)
   - Username: `appuser`
   - Password: Click "Store in Vault" and enter password

3. **Click "Test Connection"**
   - Should show "Successfully made the MySQL connection"

4. **Click "OK"**

5. **Double-click the connection to open**

### DBeaver (Free GUI)

1. **File → New Database Connection**

2. **Select "MySQL"**

3. **Fill in connection details:**
   - Server Host: `<DATABASE_IP>`
   - Port: `3306`
   - Database: `myapp`
   - Username: `appuser`
   - Password: (check "Save password locally")

4. **Test Connection**

5. **Finish**

### Python

```python
import mysql.connector

connection = mysql.connector.connect(
    host="192.168.30.45",
    port=3306,
    user="appuser",
    password="your_password",
    database="myapp"
)

cursor = connection.cursor()
cursor.execute("SELECT * FROM your_table")
results = cursor.fetchall()

for row in results:
    print(row)

cursor.close()
connection.close()
```

### PHP

```php
<?php
$servername = "192.168.30.45";
$username = "appuser";
$password = "your_password";
$dbname = "myapp";

// Create connection
$conn = new mysqli($servername, $username, $password, $dbname);

// Check connection
if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}

$sql = "SELECT * FROM your_table";
$result = $conn->query($sql);

if ($result->num_rows > 0) {
    while($row = $result->fetch_assoc()) {
        echo "id: " . $row["id"]. " - Name: " . $row["name"]. "<br>";
    }
} else {
    echo "0 results";
}

$conn->close();
?>
```

---

## PostgreSQL Connection

### Command Line

```bash
# Basic connection
psql -h <DATABASE_IP> -p 5432 -U appuser -d myapp
# Enter password when prompted

# One-liner with password
PGPASSWORD="your_password" psql -h <DATABASE_IP> -p 5432 -U appuser -d myapp

# Example
PGPASSWORD="mypassword" psql -h 192.168.30.50 -p 5432 -U appuser -d myapp
```

### pgAdmin (GUI - Web-based)

1. **Install pgAdmin locally** or use web version

2. **Right-click "Servers" → Create → Server**

3. **General tab:**
   - Name: `MyApp PostgreSQL`

4. **Connection tab:**
   - Hostname/address: `<DATABASE_IP>`
   - Port: `5432`
   - Maintenance database: `postgres`
   - Username: `appuser`
   - Password: `your_password`
   - Save password: ✓

5. **SSL tab:** (if needed)
   - SSL mode: `Prefer`

6. **Click "Save"**

### DBeaver (Free GUI)

1. **File → New Database Connection**

2. **Select "PostgreSQL"**

3. **Fill in details:**
   - Server Host: `<DATABASE_IP>`
   - Port: `5432`
   - Database: `myapp`
   - Username: `appuser`
   - Password: (check "Save password locally")

4. **Test Connection**

5. **Finish**

### Python

```python
import psycopg2

try:
    connection = psycopg2.connect(
        host="192.168.30.50",
        port=5432,
        database="myapp",
        user="appuser",
        password="your_password"
    )

    cursor = connection.cursor()
    cursor.execute("SELECT * FROM your_table")
    results = cursor.fetchall()

    for row in results:
        print(row)

    cursor.close()
    connection.close()

except (Exception, psycopg2.Error) as error:
    print("Error:", error)
```

### JavaScript/Node.js

```javascript
// Using pg library
const { Client } = require('pg');

const client = new Client({
  user: 'appuser',
  password: 'your_password',
  host: '192.168.30.50',
  port: 5432,
  database: 'myapp',
});

client.connect()
  .then(() => {
    console.log('Connected to PostgreSQL');

    client.query('SELECT * FROM your_table')
      .then(res => {
        console.log(res.rows);
        client.end();
      });
  })
  .catch(err => console.error('Connection error', err));
```

---

## Connection String Format

### MariaDB/MySQL

```
mysql://appuser:password@192.168.30.45:3306/myapp
```

### PostgreSQL

```
postgresql://appuser:password@192.168.30.50:5432/myapp
```

---

## Common Issues & Solutions

### "Connection refused"

**Problem:** Cannot connect to database IP

**Solutions:**
1. Verify VM is running: `openstack server list`
2. Check IP address is correct
3. Wait 2-3 minutes for database service to start
4. Check firewall: `sudo ufw status`

### "Access denied for user 'appuser'"

**Problem:** Wrong password

**Solutions:**
1. Check password in deployment response
2. Verify credentials from API response
3. Make sure you're using the right username (not root/postgres)

### "Too many connections"

**Problem:** Database connection limit reached

**Solutions:**
1. Close unused connections
2. Reduce connection pool size
3. Restart database: `sudo systemctl restart mariadb` or `postgresql`

### "Database doesn't exist"

**Problem:** Specified database not found

**Solutions:**
1. Check database name in deployment response
2. Create database: `CREATE DATABASE myapp;`
3. Verify with: `SHOW DATABASES;` (MySQL) or `\l` (PostgreSQL)

---

## Testing Database Connection

### MariaDB

```bash
# Test with root
mysql -h 192.168.30.45 -u root -p

# Test with application user
mysql -h 192.168.30.45 -u appuser -p myapp

# Create a test table
mysql -h 192.168.30.45 -u appuser -p myapp << EOF
CREATE TABLE test (
  id INT PRIMARY KEY AUTO_INCREMENT,
  message VARCHAR(100)
);
INSERT INTO test (message) VALUES ('Hello from MariaDB');
SELECT * FROM test;
EOF
```

### PostgreSQL

```bash
# Test with postgres user
PGPASSWORD="admin_password" psql -h 192.168.30.50 -U postgres

# Test with application user
PGPASSWORD="user_password" psql -h 192.168.30.50 -U appuser -d myapp

# Create a test table
PGPASSWORD="user_password" psql -h 192.168.30.50 -U appuser -d myapp << EOF
CREATE TABLE test (
  id SERIAL PRIMARY KEY,
  message VARCHAR(100)
);
INSERT INTO test (message) VALUES ('Hello from PostgreSQL');
SELECT * FROM test;
EOF
```

---

## Client Installation

### Ubuntu/Debian

**MySQL Client:**
```bash
sudo apt-get install mysql-client
```

**PostgreSQL Client:**
```bash
sudo apt-get install postgresql-client
```

**DBeaver:**
```bash
# Download from: https://dbeaver.io/download/
```

### Windows

1. **MySQL Workbench:** https://www.mysql.com/products/workbench/
2. **PostgreSQL pgAdmin:** https://www.pgadmin.org/download/
3. **DBeaver:** https://dbeaver.io/download/

### macOS

```bash
# Using Homebrew

# MySQL Client
brew install mysql-client

# PostgreSQL Client
brew install postgresql

# DBeaver
brew install dbeaver-community
```

---

## Best Practices

1. **Use Strong Passwords**
   - Generated automatically by API
   - Minimum 20 characters recommended

2. **Secure Connections**
   - Enable SSL/TLS when possible
   - Use private networks for production

3. **User Permissions**
   - Use application user (appuser) for apps
   - Use root/postgres only for admin tasks
   - Don't share admin credentials

4. **Backups**
   - Regular database backups
   - Test restore procedures
   - Store backups separately

5. **Monitoring**
   - Monitor connection count
   - Watch for slow queries
   - Check disk space regularly

---

## API Integration

When database is created via API, you'll receive:

```json
{
  "vm_id": "abc123",
  "vm_name": "db-mariadb-1234567890",
  "database_type": "mariadb",
  "database_name": "myapp",
  "admin_user": "root",
  "admin_password": "generated_password",
  "app_user": "appuser",
  "app_password": "app_password",
  "port": 3306,
  "connection_info": {
    "type": "mariadb",
    "port": 3306,
    "database": "myapp",
    "admin_user": "root",
    "app_user": "appuser"
  }
}
```

Use these credentials to connect:
- **Host:** Get from `openstack server show <vm_id>` (networks section)
- **Port:** Returned in API response
- **Username:** `appuser` (for applications)
- **Password:** Returned in API response
- **Database:** Returned in API response

---

## Useful Commands

### MariaDB

```sql
-- List databases
SHOW DATABASES;

-- Use database
USE myapp;

-- List tables
SHOW TABLES;

-- View user privileges
SHOW GRANTS FOR 'appuser'@'%';

-- Create backup
mysqldump -h HOST -u appuser -p myapp > backup.sql

-- Restore backup
mysql -h HOST -u appuser -p myapp < backup.sql
```

### PostgreSQL

```sql
-- List databases
\l

-- Connect to database
\c myapp

-- List tables
\dt

-- View user privileges
SELECT * FROM information_schema.role_table_grants WHERE table_name='table_name';

-- Create backup
pg_dump -h HOST -U appuser myapp > backup.sql

-- Restore backup
psql -h HOST -U appuser -d myapp < backup.sql
```

---

**Last Updated:** November 19, 2025
**Status:** Database clients documentation complete

