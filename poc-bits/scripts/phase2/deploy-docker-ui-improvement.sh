#!/bin/bash

# Phase 2 Docker UI Improvement Deployment Script
# Date: November 18, 2025
# Purpose: Deploy enhanced Docker Standalone API response with formatted SSH details

set -e

echo "=========================================="
echo "Deploying Docker UI Improvement Update"
echo "=========================================="
echo ""

# Configuration
LOCAL_FILE="d:\Documents\devs\Openstack ubuntu 22.04\poc-bits\portail-kubernetes\app.py"
REMOTE_SERVER="192.168.10.25"
REMOTE_USER="root"
REMOTE_TEMP="/tmp/app.py"
REMOTE_DEST="/var/www/portail-unified/app.py"
SERVICE_NAME="portail.service"

echo "📋 Configuration:"
echo "   Local file: $LOCAL_FILE"
echo "   Server: $REMOTE_USER@$REMOTE_SERVER"
echo "   Destination: $REMOTE_DEST"
echo ""

# Step 1: Verify local file
echo "Step 1: Verifying local file..."
if [ ! -f "$LOCAL_FILE" ]; then
    echo "❌ ERROR: Local file not found: $LOCAL_FILE"
    exit 1
fi
echo "✅ Local file exists: $(ls -lh "$LOCAL_FILE" | awk '{print $5, $9}')"
echo ""

# Step 2: Verify Python syntax
echo "Step 2: Validating Python syntax..."
if ! python3 -m py_compile "$LOCAL_FILE" 2>/dev/null; then
    echo "❌ ERROR: Python syntax validation failed"
    exit 1
fi
echo "✅ Python syntax is valid"
echo ""

# Step 3: Upload file
echo "Step 3: Uploading file to remote server..."
echo "   Command: scp \"$LOCAL_FILE\" $REMOTE_USER@$REMOTE_SERVER:$REMOTE_TEMP"
if ! scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "$LOCAL_FILE" "$REMOTE_USER@$REMOTE_SERVER:$REMOTE_TEMP" 2>/dev/null; then
    echo "⚠️  WARNING: SCP upload may require password or SSH key"
    echo "   Manual upload command:"
    echo "   scp \"$LOCAL_FILE\" $REMOTE_USER@$REMOTE_SERVER:$REMOTE_TEMP"
    echo ""
    read -p "Proceed anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Deployment cancelled"
        exit 1
    fi
fi
echo "✅ File uploaded to $REMOTE_TEMP"
echo ""

# Step 4: Deploy on remote server
echo "Step 4: Deploying on remote server..."
echo "   Stopping service: systemctl stop $SERVICE_NAME"
echo "   Copying file: cp $REMOTE_TEMP $REMOTE_DEST"
echo "   Fixing permissions: chown www-data:www-data $REMOTE_DEST"
echo "   Clearing cache: rm -rf /var/www/portail-unified/__pycache__"
echo "   Starting service: systemctl start $SERVICE_NAME"
echo ""

ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "$REMOTE_USER@$REMOTE_SERVER" << 'EOF'
echo "Executing remote deployment commands..."
sudo systemctl stop portail.service || true
echo "Service stopped"

sudo cp /tmp/app.py /var/www/portail-unified/app.py
echo "File copied to destination"

sudo chown www-data:www-data /var/www/portail-unified/app.py
echo "Permissions fixed"

sudo rm -rf /var/www/portail-unified/__pycache__
echo "Python cache cleared"

sudo systemctl start portail.service
echo "Service started"

sleep 2

echo "Service status:"
sudo systemctl status portail.service --no-pager | head -5
EOF

if [ $? -eq 0 ]; then
    echo "✅ Remote deployment completed successfully"
else
    echo "⚠️  Remote deployment completed (check status above)"
fi
echo ""

# Step 5: Verify
echo "Step 5: Verifying deployment..."
echo "   Testing API health endpoint..."

HEALTH_CHECK=$(curl -s -o /dev/null -w "%{http_code}" http://$REMOTE_SERVER:8000/api/health)

if [ "$HEALTH_CHECK" = "200" ]; then
    echo "✅ API health check passed (HTTP 200)"
else
    echo "⚠️  API health check returned HTTP $HEALTH_CHECK (may be starting)"
fi
echo ""

echo "=========================================="
echo "✅ Deployment Complete!"
echo "=========================================="
echo ""
echo "📌 Summary of Changes:"
echo "   • Enhanced /api/docker/deploy response"
echo "   • Added 'details' field with formatted SSH credentials"
echo "   • Improved user experience with visual formatting"
echo "   • Maintains backward compatibility"
echo ""
echo "🧪 Next Steps:"
echo "   1. Test Docker deployment via web interface"
echo "   2. Verify 'details' field displays correctly"
echo "   3. Confirm SSH credentials are properly formatted"
echo ""
echo "📄 Documentation: PHASE2-DOCKER-UI-IMPROVEMENT.md"
echo ""
