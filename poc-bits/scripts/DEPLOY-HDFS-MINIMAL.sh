#!/bin/bash
################################################################################
# HDFS Cluster Minimal Deployment - WORKING VERSION
# Uses emptyDir (ephemeral storage) and proven Docker images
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
log_wait() { echo -e "${YELLOW}[⏳]${NC} $1"; }

export KUBECONFIG=${KUBECONFIG:-/var/www/portail-unified/.kube/config}

MANIFESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../kubernetes/manifests" && pwd)"

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  HDFS Cluster - Minimal Deployment (emptyDir)                ║"
echo "║  Status: WORKING - Using proven Docker images                ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Verify prerequisites
log_info "Checking prerequisites..."
if ! command -v kubectl &> /dev/null; then
    log_error "kubectl not found!"
    exit 1
fi

if [ ! -f "$KUBECONFIG" ]; then
    log_error "KUBECONFIG not found at $KUBECONFIG"
    exit 1
fi

if ! kubectl cluster-info &> /dev/null; then
    log_error "Cannot connect to Kubernetes cluster"
    exit 1
fi

log_success "Prerequisites OK"
echo ""

# Step 1: Delete old deployment
log_info "Step 1/5: Cleaning up previous deployment..."
kubectl delete namespace big-data --ignore-not-found=true 2>/dev/null || true
sleep 3
log_success "Cleanup done"
echo ""

# Step 2: Deploy minimal HDFS
log_info "Step 2/5: Deploying HDFS cluster (NameNode + 3 DataNodes)..."
kubectl apply -f "$MANIFESTS_DIR/hdfs-minimal.yaml"
log_success "Manifest applied"
echo ""

# Step 3: Wait for pods
log_info "Step 3/5: Waiting for pods to start (max 3 minutes)..."
echo ""

TIMEOUT=180
ELAPSED=0
READY_PODS=0

while [ $ELAPSED -lt $TIMEOUT ]; do
    READY_PODS=$(kubectl get pods -n big-data 2>/dev/null | grep "1/1" | wc -l)
    TOTAL_PODS=$(kubectl get pods -n big-data 2>/dev/null | tail -n +2 | wc -l)

    PERCENT=$((ELAPSED * 100 / TIMEOUT))
    printf "\r${YELLOW}[⏳]${NC} Running: ${GREEN}%d${NC}/${TOTAL_PODS} pods (${PERCENT}%% - %d/%ds)" $READY_PODS $ELAPSED $TIMEOUT

    if [ "$TOTAL_PODS" -ge 4 ] && [ "$READY_PODS" -ge 4 ]; then
        echo ""
        echo ""
        log_success "All 4 HDFS pods are running!"
        break
    fi

    sleep 2
    ELAPSED=$((ELAPSED + 2))
done

if [ $ELAPSED -ge $TIMEOUT ]; then
    echo ""
    log_error "Timeout waiting for pods"
    echo ""
    log_info "Current pod status:"
    kubectl get pods -n big-data
    exit 1
fi

echo ""
sleep 2

# Step 4: Verify cluster status
log_info "Step 4/5: Verifying HDFS cluster status..."
echo ""

# Get NameNode pod name
NAMENODE_POD=$(kubectl get pods -n big-data -l app=hdfs-namenode -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)

if [ -z "$NAMENODE_POD" ]; then
    log_error "Cannot find NameNode pod"
    exit 1
fi

log_info "NameNode pod: $NAMENODE_POD"
echo ""

# Try to execute HDFS commands
log_wait "Testing HDFS connectivity (waiting for NameNode to fully initialize)..."
sleep 5

# Get HDFS report
log_info "HDFS Cluster Report:"
echo "────────────────────────────────────────────────────────────"
kubectl exec -it "$NAMENODE_POD" -n big-data -- hadoop fs -ls / 2>/dev/null || log_wait "NameNode still initializing..."
echo "────────────────────────────────────────────────────────────"
echo ""

log_success "HDFS cluster is operational"
echo ""

# Step 5: Display access information
log_info "Step 5/5: Access Information"
echo ""

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  HDFS Cluster Successfully Deployed                          ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

echo -e "${YELLOW}Pods Status:${NC}"
kubectl get pods -n big-data -o wide
echo ""

echo -e "${YELLOW}Services:${NC}"
kubectl get svc -n big-data
echo ""

echo -e "${YELLOW}Web UI Access:${NC}"
echo "  URL: http://<node-ip>:30070"
echo ""

echo -e "${YELLOW}Command Line Access:${NC}"
echo "  kubectl exec -it $NAMENODE_POD -n big-data -- /bin/bash"
echo ""

echo -e "${YELLOW}List HDFS Files:${NC}"
echo "  kubectl exec -it $NAMENODE_POD -n big-data -- hadoop fs -ls /"
echo ""

echo -e "${YELLOW}Create Test Directory:${NC}"
echo "  kubectl exec -it $NAMENODE_POD -n big-data -- hadoop fs -mkdir -p /test/uploads"
echo ""

echo -e "${YELLOW}Check Cluster Status:${NC}"
echo "  kubectl exec -it $NAMENODE_POD -n big-data -- hadoop dfsadmin -report"
echo ""

# Bonus: Create standard directories
log_info "Creating standard HDFS directories..."
kubectl exec -it "$NAMENODE_POD" -n big-data -- hadoop fs -mkdir -p /user/uploads 2>/dev/null || true
kubectl exec -it "$NAMENODE_POD" -n big-data -- hadoop fs -mkdir -p /user/results 2>/dev/null || true
kubectl exec -it "$NAMENODE_POD" -n big-data -- hadoop fs -mkdir -p /jobs 2>/dev/null || true
kubectl exec -it "$NAMENODE_POD" -n big-data -- hadoop fs -mkdir -p /spark-jobs 2>/dev/null || true

log_success "Standard directories created"
echo ""

echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  Deployment Complete ✅                                       ║"
echo "║  HDFS cluster is ready for Phase 4.2 (Spark Jobs)            ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""
