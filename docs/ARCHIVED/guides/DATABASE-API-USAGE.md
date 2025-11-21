# Database API Usage Guide - Phase 3

**API Server:** `http://192.168.10.25:8000` or `http://192.168.10.25`
**Status:** Ready for testing

---

## API Endpoints

### 1. Deploy Database

**Endpoint:** `POST /api/database/deploy`

**Description:** Create and deploy a new database (MariaDB or PostgreSQL) on a dedicated VM

**Request Parameters:**

```json
{
  "username": "max",
  "database_type": "mariadb",
  "database_name": "myapp",
  "admin_password": "optional_custom_password",
  "app_user": "optional_app_user",
  "app_password": "optional_app_password",
  "port": 3306,
  "flavor": "medium"
}
```

**Required Parameters:**
- `username` - User making the request
- `database_type` - Either `"mariadb"` or `"postgresql"`
- `database_name` - Name of the database to create

**Optional Parameters:**
- `admin_password` - Custom admin/root password (auto-generated if omitted)
- `app_user` - Application user name (default: `appuser`)
- `app_password` - Custom app user password (auto-generated if omitted)
- `port` - Custom database port (default: 3306 for MariaDB, 5432 for PostgreSQL)
- `flavor` - OpenStack flavor (default: `medium`)

**Response (201 Created):**

```json
{
  "success": true,
  "vm_id": "abc123def456",
  "vm_name": "db-mariadb-1234567890",
  "database_type": "mariadb",
  "database_name": "myapp",
  "admin_user": "root",
  "admin_password": "generated_secure_password",
  "app_user": "appuser",
  "app_password": "app_secure_password",
  "port": 3306,
  "status": "creating",
  "message": "Database VM db-mariadb-1234567890 is being created. Please wait 2-3 minutes for full initialization.",
  "connection_help": "Database is being deployed...\n\nOnce ready, connect with:\n\nFOR MARIADB:\n- Host: <VM_IP_ADDRESS>\n..."
}
```

**Example cURL:**

```bash
# MariaDB
curl -X POST http://192.168.10.25:8000/api/database/deploy \
  -H "Content-Type: application/json" \
  -d '{
    "username": "max",
    "database_type": "mariadb",
    "database_name": "myapp"
  }'

# PostgreSQL with custom credentials
curl -X POST http://192.168.10.25:8000/api/database/deploy \
  -H "Content-Type: application/json" \
  -d '{
    "username": "max",
    "database_type": "postgresql",
    "database_name": "myapp",
    "admin_password": "CustomAdminPass123",
    "app_user": "appuser",
    "app_password": "CustomAppPass456",
    "port": 5432
  }'
```

**Example Python:**

```python
import requests
import json

url = "http://192.168.10.25:8000/api/database/deploy"

payload = {
    "username": "max",
    "database_type": "mariadb",
    "database_name": "myapp"
}

headers = {
    "Content-Type": "application/json"
}

response = requests.post(url, json=payload, headers=headers)
result = response.json()

print(json.dumps(result, indent=2))

if result.get('success'):
    print(f"\nDatabase deployed with VM ID: {result['vm_id']}")
    print(f"Connection help:\n{result['connection_help']}")
```

---

### 2. List Databases

**Endpoint:** `GET /api/database/list`

**Description:** List all deployed databases

**Request Parameters:** None

**Response (200 OK):**

```json
{
  "databases": [
    {
      "id": 1,
      "username": "max",
      "vm_id": "abc123def456",
      "vm_name": "db-mariadb-1234567890",
      "database_type": "mariadb",
      "database_name": "myapp",
      "admin_user": "root",
      "admin_password": "****",
      "app_user": "appuser",
      "app_password": "****",
      "port": 3306,
      "vm_ip": "192.168.30.45",
      "status": "active",
      "created_at": "2025-11-19 10:30:45",
      "updated_at": "2025-11-19 10:32:50"
    }
  ],
  "count": 1
}
```

**Example cURL:**

```bash
curl -X GET http://192.168.10.25:8000/api/database/list
```

**Example Python:**

```python
import requests

url = "http://192.168.10.25:8000/api/database/list"
response = requests.get(url)
result = response.json()

for db in result['databases']:
    print(f"Database: {db['database_name']}")
    print(f"  Type: {db['database_type']}")
    print(f"  VM: {db['vm_name']}")
    print(f"  IP: {db['vm_ip']}")
    print(f"  Port: {db['port']}")
    print(f"  Status: {db['status']}")
    print()
```

---

### 3. Get Database Details

**Endpoint:** `GET /api/database/<db_id>`

**Description:** Get detailed information about a specific database

**Request Parameters:**
- `db_id` - Database ID from list endpoint (integer)

**Response (200 OK):**

```json
{
  "id": 1,
  "username": "max",
  "vm_id": "abc123def456",
  "vm_name": "db-mariadb-1234567890",
  "database_type": "mariadb",
  "database_name": "myapp",
  "admin_user": "root",
  "admin_password": "****",
  "app_user": "appuser",
  "app_password": "****",
  "port": 3306,
  "vm_ip": "192.168.30.45",
  "status": "active",
  "created_at": "2025-11-19 10:30:45",
  "updated_at": "2025-11-19 10:32:50"
}
```

**Example cURL:**

```bash
curl -X GET http://192.168.10.25:8000/api/database/1
```

---

### 4. Delete Database

**Endpoint:** `DELETE /api/database/<db_id>`

**Description:** Delete a database VM and all its contents

**Request Parameters:**
- `db_id` - Database ID (integer)

**Response (200 OK):**

```json
{
  "success": true,
  "message": "Database db-mariadb-1234567890 deleted successfully",
  "vm_id": "abc123def456"
}
```

**Example cURL:**

```bash
curl -X DELETE http://192.168.10.25:8000/api/database/1
```

**Example Python:**

```python
import requests

url = "http://192.168.10.25:8000/api/database/1"
response = requests.delete(url)
result = response.json()

if result.get('success'):
    print(f"Database deleted: {result['message']}")
else:
    print(f"Error: {result.get('error')}")
```

---

## Testing Workflow

### Step 1: Deploy MariaDB

```bash
curl -X POST http://192.168.10.25:8000/api/database/deploy \
  -H "Content-Type: application/json" \
  -d '{
    "username": "max",
    "database_type": "mariadb",
    "database_name": "testdb"
  }' | jq .
```

**Note:** Save the response - you'll need the credentials

### Step 2: List Databases

```bash
curl -X GET http://192.168.10.25:8000/api/database/list | jq .
```

### Step 3: Wait for VM to be Ready

VM deployment takes 2-3 minutes. Check status:

```bash
openstack server list
```

Or via API:

```bash
curl -X GET http://192.168.10.25:8000/api/database/1 | jq '.vm_ip, .status'
```

### Step 4: Get VM IP

From the API response or:

```bash
openstack server show <vm_id> -f json | jq '.addresses'
```

### Step 5: Connect with SQL Client

Once VM is `active`:

**MariaDB:**
```bash
mysql -h <VM_IP> -P 3306 -u appuser -p
# Enter password from API response
```

**PostgreSQL:**
```bash
PGPASSWORD="<password>" psql -h <VM_IP> -P 5432 -U appuser -d testdb
```

### Step 6: Create Test Data

In MySQL/MariaDB:
```sql
CREATE TABLE users (id INT PRIMARY KEY, name VARCHAR(100));
INSERT INTO users VALUES (1, 'Test User');
SELECT * FROM users;
```

In PostgreSQL:
```sql
CREATE TABLE users (id SERIAL PRIMARY KEY, name VARCHAR(100));
INSERT INTO users (name) VALUES ('Test User');
SELECT * FROM users;
```

### Step 7: Delete Database

```bash
curl -X DELETE http://192.168.10.25:8000/api/database/1 | jq .
```

---

## Error Handling

### Common Errors

**Missing Required Parameter:**
```json
{"error": "username, database_type, and database_name are required"}
```
Solution: Include all required parameters

**Invalid Database Type:**
```json
{"error": "database_type must be \"mariadb\" or \"postgresql\""}
```
Solution: Use `"mariadb"` or `"postgresql"`

**Database Not Found:**
```json
{"error": "Database not found"}
```
Solution: Check database ID from list endpoint

**Provisioner Unavailable:**
```json
{"error": "Database provisioner not available"}
```
Solution: Check if `database_provisioner.py` is in correct location

---

## Best Practices

1. **Save Credentials**
   - Store returned credentials securely
   - Never hardcode passwords in code

2. **Wait for VM Startup**
   - Allow 2-3 minutes after deployment
   - Check status before connecting

3. **Use Application User**
   - Use `app_user` credentials for applications
   - Reserve `admin_user` for administration

4. **Connection Pooling**
   - Use connection pooling for production
   - Recommended: 5-20 connections per app instance

5. **Backups**
   - Implement regular database backups
   - Test restore procedures

6. **Security**
   - Don't expose credentials in logs
   - Use private networks for production
   - Enable SSL/TLS connections

---

## Integration Examples

### Python Flask App

```python
from flask import Flask
import mysql.connector
import requests
import os

app = Flask(__name__)

# Deploy database via API
def setup_database():
    response = requests.post(
        'http://192.168.10.25:8000/api/database/deploy',
        json={
            'username': 'app_user',
            'database_type': 'mariadb',
            'database_name': 'flask_app'
        }
    )
    db_info = response.json()
    # Save db_info to config
    return db_info

# Use database
def get_db_connection(db_info):
    connection = mysql.connector.connect(
        host=db_info['vm_ip'],
        user=db_info['app_user'],
        password=db_info['app_password'],
        database=db_info['database_name'],
        port=db_info['port']
    )
    return connection

@app.route('/api/users')
def get_users():
    db_info = {...}  # Retrieved earlier
    conn = get_db_connection(db_info)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users')
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return {'users': users}
```

---

## Monitoring

Monitor database deployments:

```bash
# List databases
curl http://192.168.10.25:8000/api/database/list | jq '.databases[] | {id, database_type, status, vm_ip}'

# Get specific database details
curl http://192.168.10.25:8000/api/database/1 | jq '{database_name, status, vm_ip}'
```

---

**API Status:** ✅ Ready for testing
**Last Updated:** November 19, 2025

