#!/bin/bash
################################################################################
# WebHDFS Upload Installation - All-in-One Script
# Execute this on the server to deploy Phase 4.4
################################################################################

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}"
echo "================================================================================"
echo "  WebHDFS Upload - Phase 4.4 Installation"
echo "================================================================================"
echo -e "${NC}"

# Configuration
PORTAIL_PATH="/var/www/portail-unified"
MANAGERS_PATH="${PORTAIL_PATH}/portail/managers"
FILENAME="hdfs_upload_proxy.py"
SERVICE_NAME="portail"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Check if running as root
if [ "$EUID" -ne 0 ]; then
  echo -e "${RED}Error: Must run as root (use sudo)${NC}"
  exit 1
fi

echo -e "${YELLOW}[1/7]${NC} Checking prerequisites..."
if [ ! -d "$MANAGERS_PATH" ]; then
  echo -e "${RED}✗ Error: Portail managers directory not found${NC}"
  echo "  Expected: $MANAGERS_PATH"
  exit 1
fi

if [ ! -f "/tmp/$FILENAME" ]; then
  echo -e "${RED}✗ Error: File not found at /tmp/$FILENAME${NC}"
  echo "  Please copy $FILENAME to /tmp/ first"
  exit 1
fi

if ! command -v systemctl &> /dev/null; then
  echo -e "${RED}✗ Error: systemctl not found${NC}"
  exit 1
fi

echo -e "${GREEN}✓ Prerequisites OK${NC}"
echo ""

# Verify file contains WebHDFS code
echo -e "${YELLOW}[2/7]${NC} Verifying file content..."
if ! grep -q "_upload_via_webhdfs" "/tmp/$FILENAME"; then
  echo -e "${RED}✗ Error: File does not contain WebHDFS implementation${NC}"
  exit 1
fi
echo -e "${GREEN}✓ File contains WebHDFS methods${NC}"
echo ""

# Stop service
echo -e "${YELLOW}[3/7]${NC} Stopping Portail service..."
if systemctl is-active --quiet $SERVICE_NAME; then
  systemctl stop $SERVICE_NAME
  sleep 2
  echo -e "${GREEN}✓ Portail service stopped${NC}"
else
  echo -e "${YELLOW}⚠ Service was not running${NC}"
fi
echo ""

# Backup
echo -e "${YELLOW}[4/7]${NC} Creating backup..."
BACKUP_FILE="${MANAGERS_PATH}/${FILENAME}.backup.${TIMESTAMP}"
if [ -f "$MANAGERS_PATH/$FILENAME" ]; then
  cp "$MANAGERS_PATH/$FILENAME" "$BACKUP_FILE"
  echo -e "${GREEN}✓ Backup created: $BACKUP_FILE${NC}"
else
  echo -e "${YELLOW}⚠ No existing file to backup${NC}"
fi
echo ""

# Deploy
echo -e "${YELLOW}[5/7]${NC} Deploying new file..."
cp "/tmp/$FILENAME" "$MANAGERS_PATH/$FILENAME"
chown www-data:www-data "$MANAGERS_PATH/$FILENAME"
chmod 644 "$MANAGERS_PATH/$FILENAME"
echo -e "${GREEN}✓ File deployed to $MANAGERS_PATH/$FILENAME${NC}"
echo ""

# Start service
echo -e "${YELLOW}[6/7]${NC} Starting Portail service..."
systemctl start $SERVICE_NAME
sleep 3

if systemctl is-active --quiet $SERVICE_NAME; then
  echo -e "${GREEN}✓ Portail service started successfully${NC}"
else
  echo -e "${RED}✗ Error: Service failed to start${NC}"
  echo "  Restoring backup..."
  cp "$BACKUP_FILE" "$MANAGERS_PATH/$FILENAME"
  systemctl start $SERVICE_NAME
  echo -e "${YELLOW}⚠ Backup restored${NC}"
  exit 1
fi
echo ""

# Verification
echo -e "${YELLOW}[7/7]${NC} Verifying deployment..."
if grep -q "_upload_via_webhdfs" "$MANAGERS_PATH/$FILENAME"; then
  echo -e "${GREEN}✓ WebHDFS methods verified in deployed file${NC}"
else
  echo -e "${RED}✗ Verification failed${NC}"
  exit 1
fi

echo ""
echo -e "${GREEN}"
echo "================================================================================"
echo "  ✅ DEPLOYMENT SUCCESSFUL!"
echo "================================================================================"
echo -e "${NC}"
echo ""
echo "📊 Deployment Summary:"
echo "  File: $MANAGERS_PATH/$FILENAME"
echo "  Backup: $BACKUP_FILE"
echo "  Service: $SERVICE_NAME"
echo "  Status: Running"
echo ""
echo "📝 Next Steps:"
echo "  1. Test upload via web UI: http://192.168.10.25/bigdata/"
echo "  2. Go to 'Upload Files' tab"
echo "  3. Upload a test CSV file"
echo "  4. Verify success message"
echo "  5. Check File Browser: /user/uploads/"
echo ""
echo "📋 Useful Commands:"
echo "  Check status:   sudo systemctl status portail"
echo "  View logs:      tail -f /var/log/portail.log | grep -i webhdfs"
echo "  Test WebHDFS:   curl http://192.168.10.229:50070/webhdfs/v1/?op=LISTSTATUS"
echo "  Rollback:       cp $BACKUP_FILE $MANAGERS_PATH/$FILENAME && systemctl restart portail"
echo ""
echo "================================================================================"
