#!/bin/bash

###############################################################################
# Sync Local Changes to Server
#
# Synchronise les fichiers locaux vers le serveur de production
# Utilisé pour les mises à jour après modifications locales
###############################################################################

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
PORTAIL_HOST="${1:-192.168.10.25}"
PORTAIL_USER="${2:-max}"
PORTAIL_BASE_DIR="/var/www/portail-unified"
LOCAL_BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║       Synchronizing to $PORTAIL_HOST                          ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Step 1: Sync entire portail directory (excluding .pyc and __pycache__)
log_info "Syncing portail directory..."
rsync -avz --exclude='__pycache__' --exclude='*.pyc' \
  "$LOCAL_BASE_DIR/portail/" \
  "$PORTAIL_USER@$PORTAIL_HOST:/tmp/portail-sync/" || {
    log_error "Failed to sync portail"
    exit 1
}

# Step 2: Move files with sudo
log_info "Moving files to $PORTAIL_BASE_DIR..."
ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo rm -rf /tmp/portail-backup && sudo mv $PORTAIL_BASE_DIR/portail /tmp/portail-backup && sudo mv /tmp/portail-sync $PORTAIL_BASE_DIR/portail && sudo chown -R www-data:www-data $PORTAIL_BASE_DIR/portail" || {
    log_error "Failed to move files"
    # Restore backup
    ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo rm -rf $PORTAIL_BASE_DIR/portail && sudo mv /tmp/portail-backup $PORTAIL_BASE_DIR/portail" || true
    exit 1
}

log_success "Portail directory synced"

# Step 3: Clear Python cache
log_info "Clearing Python cache..."
ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo find $PORTAIL_BASE_DIR -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null" || true
log_success "Cache cleared"

# Step 4: Restart service
log_info "Restarting Flask service..."
ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo systemctl restart portail.service" || {
    log_error "Failed to restart service"
    exit 1
}

sleep 2

# Step 5: Verify
log_info "Verifying service..."
ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo systemctl status portail.service --no-pager | grep -q 'active (running)'" || {
    log_error "Service is not running"
    exit 1
}

log_success "Service is running"

echo ""
echo -e "${GREEN}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║           Synchronization Complete!                           ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo "You can now access the portail at: http://$PORTAIL_HOST/"
echo ""
