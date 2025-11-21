#!/bin/bash
################################################################################
# WebHDFS Upload Deployment Script
# Deploy Phase 4.4 - WebHDFS file upload implementation
################################################################################

set -e

echo "================================================================================"
echo "  WebHDFS Upload Deployment - Phase 4.4"
echo "================================================================================"
echo ""

# Configuration
PORTAIL_PATH="/var/www/portail-unified"
MANAGERS_PATH="${PORTAIL_PATH}/portail/managers"
BACKUP_PATH="${MANAGERS_PATH}/hdfs_upload_proxy.py.backup"
SERVICE_NAME="portail"

echo "[1/6] Checking prerequisites..."
if [ ! -d "$MANAGERS_PATH" ]; then
    echo "✗ Error: Portail managers directory not found at $MANAGERS_PATH"
    exit 1
fi

if ! command -v systemctl &> /dev/null; then
    echo "✗ Error: systemctl not found"
    exit 1
fi

echo "✓ Prerequisites OK"
echo ""

# Step 1: Stop service
echo "[2/6] Stopping Portail service..."
if sudo systemctl is-active --quiet $SERVICE_NAME; then
    sudo systemctl stop $SERVICE_NAME
    echo "✓ Portail service stopped"
else
    echo "⚠ Portail service was not running"
fi
echo ""

# Step 2: Backup current file
echo "[3/6] Backing up current file..."
if [ -f "$MANAGERS_PATH/hdfs_upload_proxy.py" ]; then
    if [ -f "$BACKUP_PATH" ]; then
        echo "⚠ Backup already exists at $BACKUP_PATH"
        # Create additional backup with timestamp
        TIMESTAMP=$(date +%Y%m%d_%H%M%S)
        sudo cp "$MANAGERS_PATH/hdfs_upload_proxy.py" "${BACKUP_PATH}.${TIMESTAMP}"
        echo "✓ Additional backup created: ${BACKUP_PATH}.${TIMESTAMP}"
    else
        sudo cp "$MANAGERS_PATH/hdfs_upload_proxy.py" "$BACKUP_PATH"
        echo "✓ Backup created at $BACKUP_PATH"
    fi
else
    echo "⚠ No existing file to backup"
fi
echo ""

# Step 3: Copy new file (you'll need to place it first)
echo "[4/6] Preparing new file..."
if [ -f "/tmp/hdfs_upload_proxy.py" ]; then
    echo "✓ File found at /tmp/hdfs_upload_proxy.py"
    sudo cp /tmp/hdfs_upload_proxy.py "$MANAGERS_PATH/hdfs_upload_proxy.py"
    echo "✓ New file deployed"
elif [ -f "$PWD/hdfs_upload_proxy.py" ]; then
    echo "✓ File found in current directory"
    sudo cp "$PWD/hdfs_upload_proxy.py" "$MANAGERS_PATH/hdfs_upload_proxy.py"
    echo "✓ New file deployed"
else
    echo "✗ Error: hdfs_upload_proxy.py not found in /tmp or current directory"
    echo "  Please copy the file to /tmp/hdfs_upload_proxy.py first"
    exit 1
fi
echo ""

# Step 4: Verify file
echo "[5/6] Verifying deployment..."
if [ ! -f "$MANAGERS_PATH/hdfs_upload_proxy.py" ]; then
    echo "✗ Error: File was not deployed successfully"
    exit 1
fi

# Check file contains WebHDFS code
if grep -q "_upload_via_webhdfs" "$MANAGERS_PATH/hdfs_upload_proxy.py"; then
    echo "✓ File contains WebHDFS methods"
else
    echo "✗ Error: File does not contain WebHDFS implementation"
    exit 1
fi

# Set permissions
sudo chown www-data:www-data "$MANAGERS_PATH/hdfs_upload_proxy.py"
sudo chmod 644 "$MANAGERS_PATH/hdfs_upload_proxy.py"
echo "✓ File permissions set correctly"
echo ""

# Step 5: Start service
echo "[6/6] Starting Portail service..."
sudo systemctl start $SERVICE_NAME

# Wait for service to start
sleep 2

if sudo systemctl is-active --quiet $SERVICE_NAME; then
    echo "✓ Portail service started successfully"
else
    echo "✗ Error: Portail service failed to start"
    echo "  Check logs: sudo journalctl -u portail -n 50"
    exit 1
fi
echo ""

# Verification
echo "================================================================================"
echo "  Deployment Verification"
echo "================================================================================"
echo ""

# Check logs for initialization
echo "Checking initialization logs..."
if sudo journalctl -u portail -n 100 | grep -q "HDFSUploadProxy initialized"; then
    echo "✓ HDFSUploadProxy initialized with WebHDFS support"
else
    echo "⚠ Initialization log not found yet (service just started)"
fi

# Check WebHDFS URL in config
echo ""
echo "WebHDFS Configuration:"
echo "  URL: http://192.168.10.229:50070"
echo "  User: hadoop"
echo ""

# Test WebHDFS connectivity
echo "Testing WebHDFS connectivity..."
WEBHDFS_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" "http://192.168.10.229:50070/webhdfs/v1/?op=LISTSTATUS&user.name=hadoop")
if [ "$WEBHDFS_RESPONSE" = "200" ]; then
    echo "✓ WebHDFS service is reachable"
elif [ "$WEBHDFS_RESPONSE" = "400" ]; then
    echo "✓ WebHDFS service is reachable (HTTP 400 - expected for LISTSTATUS without auth)"
else
    echo "⚠ WebHDFS returned HTTP $WEBHDFS_RESPONSE"
fi
echo ""

echo "================================================================================"
echo "  ✅ Deployment Complete!"
echo "================================================================================"
echo ""
echo "Next steps:"
echo "1. Test file upload via web UI: http://192.168.10.25/bigdata/"
echo "2. Go to 'Upload Files' tab"
echo "3. Upload a test CSV file"
echo "4. Check for success message"
echo "5. Verify file in 'File Browser' at /user/uploads/"
echo ""
echo "Check logs:"
echo "  tail -f /var/log/portail.log | grep -i webhdfs"
echo ""
echo "Rollback if needed:"
echo "  sudo cp $BACKUP_PATH $MANAGERS_PATH/hdfs_upload_proxy.py"
echo "  sudo systemctl restart portail"
echo ""
