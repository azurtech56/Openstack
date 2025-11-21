#!/bin/bash
################################################################################
# HDFS Cluster Quick Deploy - CORRECTED FOR IMAGE PULL
# Run this on the Kubernetes master/admin node
################################################################################

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[✓]${NC} $1"; }
log_error() { echo -e "${RED}[✗]${NC} $1"; }

export KUBECONFIG=${KUBECONFIG:-/var/www/portail-unified/.kube/config}

MANIFESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../kubernetes/manifests" && pwd)"

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║  HDFS Cluster - Quick Deploy (Fixed Images)               ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Step 1: Delete old deployment
log_info "Step 1/5: Deleting previous deployment (if exists)..."
kubectl delete namespace big-data --ignore-not-found=true 2>/dev/null || true
sleep 3
log_success "Old deployment removed"
echo ""

# Step 2: Create namespace and RBAC
log_info "Step 2/5: Creating namespace and RBAC..."
kubectl apply -f "$MANIFESTS_DIR/hdfs-namespace-rbac.yaml"
sleep 2
log_success "Namespace and RBAC created"
echo ""

# Step 3: Create ConfigMaps
log_info "Step 3/5: Creating ConfigMaps (config + job templates)..."
kubectl apply -f "$MANIFESTS_DIR/hdfs-configmap.yaml"
sleep 2
log_success "ConfigMaps created"
echo ""

# Step 4: Create Services
log_info "Step 4/5: Creating Services..."
kubectl apply -f "$MANIFESTS_DIR/hdfs-services.yaml"
sleep 2
log_success "Services created"
echo ""

# Step 5: Deploy StatefulSets
log_info "Step 5/5: Deploying HDFS cluster (NameNode + DataNodes)..."
kubectl apply -f "$MANIFESTS_DIR/hdfs-statefulset.yaml"
log_success "StatefulSets deployed"
echo ""

# Wait for pods to start
echo "╔════════════════════════════════════════════════════════════╗"
echo "║  Waiting for cluster to start (max 5 minutes)              ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

TIMEOUT=300
ELAPSED=0
READY_PODS=0

while [ $ELAPSED -lt $TIMEOUT ]; do
    READY_PODS=$(kubectl get pods -n big-data -o jsonpath='{.items[?(@.status.phase=="Running")].metadata.name}' 2>/dev/null | wc -w)
    TOTAL_PODS=$(kubectl get pods -n big-data 2>/dev/null | tail -n +2 | wc -l)

    echo -ne "\r[$(printf '%3d' $ELAPSED)s] Running: ${GREEN}$READY_PODS${NC}/$TOTAL_PODS pods"

    if [ $READY_PODS -ge 4 ] 2>/dev/null; then
        echo ""
        echo ""
        log_success "All 4 HDFS pods are running!"
        break
    fi

    sleep 5
    ELAPSED=$((ELAPSED + 5))
done

echo ""
echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║  HDFS Cluster Status                                        ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

log_info "Pods:"
kubectl get pods -n big-data -o wide
echo ""

log_info "Services:"
kubectl get svc -n big-data
echo ""

log_info "PersistentVolumeClaims:"
kubectl get pvc -n big-data
echo ""

# Check if NameNode is ready
if kubectl get pods -n big-data hdfs-namenode-0 -o jsonpath='{.status.phase}' 2>/dev/null | grep -q "Running"; then
    log_success "NameNode is ready!"

    # Try to get HDFS status
    log_info "Checking HDFS status..."
    sleep 5

    kubectl exec -it hdfs-namenode-0 -n big-data -- \
        /opt/hadoop/bin/hdfs dfsadmin -report 2>/dev/null | head -20 || log_error "Cannot get HDFS status yet"
else
    log_error "NameNode not ready yet, please wait a few more minutes"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║  Access Information                                         ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo -e "${YELLOW}Web UI (NameNode):${NC}"
echo "  NodePort:     http://<node-ip>:30070"
echo "  Port-forward: kubectl port-forward -n big-data svc/hdfs-namenode-svc 50070:50070"
echo "                Then: http://localhost:50070"
echo ""
echo -e "${YELLOW}Command Line:${NC}"
echo "  kubectl exec -it hdfs-namenode-0 -n big-data -- /bin/bash"
echo ""
echo -e "${YELLOW}List HDFS files:${NC}"
echo "  kubectl exec -it hdfs-namenode-0 -n big-data -- hdfs dfs -ls /"
echo ""
echo -e "${YELLOW}Check cluster status:${NC}"
echo "  kubectl exec -it hdfs-namenode-0 -n big-data -- hdfs dfsadmin -report"
echo ""

log_success "HDFS Cluster deployment complete!"
echo ""
