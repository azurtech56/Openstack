#!/bin/bash
################################################################################
# Complete HDFS Deployment and Test Runner
# Assumes SSH access to Kubernetes master
################################################################################

set -e

# Configuration
KUBE_MASTER="max@192.168.10.25"
POC_BITS_PATH="/var/www/portail-unified/poc-bits"

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  HDFS Cluster - Remote Deployment & Test                     ║"
echo "║  Target: $KUBE_MASTER                                        ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Step 1: Check SSH access
echo "[1/4] Checking SSH access to Kubernetes master..."
if ssh -o ConnectTimeout=5 "$KUBE_MASTER" "echo OK" &> /dev/null; then
    echo "✅ SSH connection OK"
else
    echo "❌ Cannot SSH to $KUBE_MASTER"
    echo "   Make sure:"
    echo "   1. You have SSH access configured"
    echo "   2. The host is reachable"
    exit 1
fi

echo ""

# Step 2: Deploy HDFS
echo "[2/4] Running HDFS deployment on remote server..."
echo ""

ssh "$KUBE_MASTER" << 'DEPLOY_SCRIPT'
#!/bin/bash
set -e

export KUBECONFIG=/var/www/portail-unified/.kube/config
POC_BITS_PATH="/var/www/portail-unified/poc-bits"

cd "$POC_BITS_PATH"

# Make scripts executable
chmod +x scripts/DEPLOY-HDFS-MINIMAL.sh

# Run deployment
./scripts/DEPLOY-HDFS-MINIMAL.sh

DEPLOY_SCRIPT

echo ""
echo "✅ Deployment complete"
echo ""

# Step 3: Wait a bit for stability
echo "[3/4] Waiting for cluster to stabilize (30 seconds)..."
sleep 30
echo "✅ Stabilization complete"
echo ""

# Step 4: Run tests
echo "[4/4] Running HDFS tests on remote server..."
echo ""

ssh "$KUBE_MASTER" << 'TEST_SCRIPT'
#!/bin/bash
set -e

export KUBECONFIG=/var/www/portail-unified/.kube/config
POC_BITS_PATH="/var/www/portail-unified/poc-bits"

cd "$POC_BITS_PATH"

# Make test script executable
chmod +x scripts/TEST-HDFS.sh

# Run tests
./scripts/TEST-HDFS.sh

TEST_SCRIPT

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  HDFS Cluster Deployment and Tests Complete ✅               ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Step 5: Show summary
echo "[Summary] Getting final cluster status..."
echo ""

ssh "$KUBE_MASTER" << 'SUMMARY_SCRIPT'
export KUBECONFIG=/var/www/portail-unified/.kube/config

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Final HDFS Cluster Status"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

echo "Pods:"
kubectl get pods -n big-data -o wide

echo ""
echo "Services:"
kubectl get svc -n big-data

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Web UI: http://<node-ip>:30070"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

SUMMARY_SCRIPT

echo "✅ All operations completed successfully!"
echo ""
