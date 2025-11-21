#!/bin/bash

###############################################################################
# Phase 3b: Deploy Kubernetes Database Provisioning
#
# Description: Deploy the Kubernetes Database Provisioning system for
#              automated MariaDB and PostgreSQL deployment on K8s
#
# Author: POC BITS
# Date: 2025-11-19
###############################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ============================================
# Configuration
# ============================================
PORTAIL_HOST="192.168.10.25"
PORTAIL_USER="max"
PORTAIL_BASE_DIR="/var/www/portail-unified"
PORTAIL_MANAGERS_DIR="$PORTAIL_BASE_DIR/portail/managers"
KUBECONFIG_PATH="/var/www/portail-unified/.kube/config"
KUBERNETES_NAMESPACE="databases"

LOCAL_REPO_BASE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
LOCAL_MANAGERS_DIR="$LOCAL_REPO_BASE/portail/managers"
LOCAL_KUBERNETES_DIR="$LOCAL_REPO_BASE/kubernetes"

# ============================================
# Functions
# ============================================

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# ============================================
# Phase 3b: Kubernetes Database Provisioning
# ============================================

echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║        Phase 3b: Kubernetes Database Provisioning             ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Step 1: Verify local files exist
log_info "Verifying local files..."

if [ ! -f "$LOCAL_MANAGERS_DIR/kubernetes_database_provisioner.py" ]; then
    log_error "kubernetes_database_provisioner.py not found at $LOCAL_MANAGERS_DIR"
    exit 1
fi

if [ ! -d "$LOCAL_KUBERNETES_DIR/manifests" ]; then
    log_error "Kubernetes manifests directory not found"
    exit 1
fi

log_success "Local files verified"

# Step 2: Create Kubernetes namespace
log_info "Creating Kubernetes namespace '$KUBERNETES_NAMESPACE'..."
ssh "$PORTAIL_USER@$PORTAIL_HOST" "KUBECONFIG=$KUBECONFIG_PATH /usr/bin/kubectl create namespace $KUBERNETES_NAMESPACE --dry-run=client -o yaml | KUBECONFIG=$KUBECONFIG_PATH /usr/bin/kubectl apply -f -" 2>/dev/null || true
log_success "Namespace ready"

# Step 3: Copy managers to server
log_info "Deploying managers to $PORTAIL_HOST..."
scp "$LOCAL_MANAGERS_DIR/kubernetes_database_provisioner.py" "$PORTAIL_USER@$PORTAIL_HOST:/tmp/" || {
    log_error "Failed to copy kubernetes_database_provisioner.py"
    exit 1
}

ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo mv /tmp/kubernetes_database_provisioner.py $PORTAIL_MANAGERS_DIR/ && sudo chown www-data:www-data $PORTAIL_MANAGERS_DIR/kubernetes_database_provisioner.py" || {
    log_error "Failed to move provisioner to $PORTAIL_MANAGERS_DIR"
    exit 1
}

log_success "Managers deployed"

# Step 4: Copy Flask app update
log_info "Updating Flask app..."
scp "$LOCAL_REPO_BASE/portail/app.py" "$PORTAIL_USER@$PORTAIL_HOST:/tmp/app.py" || {
    log_error "Failed to copy app.py"
    exit 1
}

ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo mv /tmp/app.py $PORTAIL_BASE_DIR/portail/ && sudo chown www-data:www-data $PORTAIL_BASE_DIR/portail/app.py" || {
    log_error "Failed to update app.py"
    exit 1
}

log_success "Flask app updated"

# Step 5: Clear Python cache
log_info "Clearing Python cache..."
ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo rm -rf $PORTAIL_BASE_DIR/portail/__pycache__ && sudo rm -rf $PORTAIL_MANAGERS_DIR/__pycache__" 2>/dev/null || true
log_success "Cache cleared"

# Step 6: Restart Flask service
log_info "Restarting Flask service..."
ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo systemctl restart portail.service" || {
    log_error "Failed to restart service"
    exit 1
}

sleep 3

# Step 7: Verify service is running
log_info "Verifying service status..."
ssh "$PORTAIL_USER@$PORTAIL_HOST" "sudo systemctl status portail.service --no-pager | grep -q 'active (running)'" || {
    log_error "Service is not running"
    exit 1
}

log_success "Service is running"

# Step 8: Test API endpoint
log_info "Testing Kubernetes Database API..."
RESPONSE=$(ssh "$PORTAIL_USER@$PORTAIL_HOST" "curl -s -X GET http://localhost/api/database/list-kubernetes" 2>/dev/null || echo "")

if [[ $RESPONSE == *"databases"* ]]; then
    log_success "API endpoint is responding"
else
    log_warning "Could not verify API response (may be normal on first run)"
fi

# ============================================
# Completion
# ============================================

echo ""
echo -e "${GREEN}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║        Phase 3b Deployment Complete!                          ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${BLUE}Summary:${NC}"
echo -e "  ${GREEN}✓${NC} Kubernetes Database Provisioner deployed"
echo -e "  ${GREEN}✓${NC} Namespace '$KUBERNETES_NAMESPACE' created"
echo -e "  ${GREEN}✓${NC} Flask app updated"
echo -e "  ${GREEN}✓${NC} Service restarted"
echo ""
echo -e "${BLUE}Next Steps:${NC}"
echo "  1. Access the portail at: http://$PORTAIL_HOST/"
echo "  2. Go to 'Bases de Données' tab"
echo "  3. Try creating a new MariaDB instance"
echo ""
