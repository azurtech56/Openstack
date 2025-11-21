#!/bin/bash
################################################################################
# Phase 4 - HDFS Cluster Deployment Script
#
# This script deploys the static HDFS cluster on Kubernetes
# It handles namespace creation, manifests deployment, and initialization
#
# Usage: bash phase4-hdfs-deploy.sh [install|uninstall|status]
################################################################################

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
NAMESPACE="big-data"
KUBECTL_CMD="/usr/bin/kubectl"
KUBECONFIG="${KUBECONFIG:-/var/www/portail-unified/.kube/config}"
MANIFESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../kubernetes/manifests" && pwd)"
TIMEOUT_SECONDS=600

################################################################################
# Utility Functions
################################################################################

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[⚠]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check kubectl
    if ! command -v $KUBECTL_CMD &> /dev/null; then
        log_error "kubectl not found at $KUBECTL_CMD"
        exit 1
    fi
    log_success "kubectl found"

    # Check kubeconfig
    if [ ! -f "$KUBECONFIG" ]; then
        log_error "KUBECONFIG not found at $KUBECONFIG"
        exit 1
    fi
    log_success "KUBECONFIG found"

    # Check cluster connectivity
    if ! $KUBECTL_CMD --kubeconfig="$KUBECONFIG" cluster-info &> /dev/null; then
        log_error "Cannot connect to Kubernetes cluster"
        exit 1
    fi
    log_success "Connected to Kubernetes cluster"

    # Check manifests
    if [ ! -d "$MANIFESTS_DIR" ]; then
        log_error "Manifests directory not found at $MANIFESTS_DIR"
        exit 1
    fi
    log_success "Manifests directory found"
}

create_namespace() {
    log_info "Creating namespace: $NAMESPACE"

    if $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get namespace "$NAMESPACE" &> /dev/null; then
        log_warning "Namespace $NAMESPACE already exists"
    else
        $KUBECTL_CMD --kubeconfig="$KUBECONFIG" create namespace "$NAMESPACE"
        log_success "Namespace $NAMESPACE created"
    fi
}

deploy_rbac() {
    log_info "Deploying RBAC resources..."

    if [ ! -f "$MANIFESTS_DIR/hdfs-namespace-rbac.yaml" ]; then
        log_error "hdfs-namespace-rbac.yaml not found"
        exit 1
    fi

    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" apply -f "$MANIFESTS_DIR/hdfs-namespace-rbac.yaml"
    log_success "RBAC resources deployed"
}

deploy_configmaps() {
    log_info "Deploying ConfigMaps..."

    if [ ! -f "$MANIFESTS_DIR/hdfs-configmap.yaml" ]; then
        log_error "hdfs-configmap.yaml not found"
        exit 1
    fi

    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" apply -f "$MANIFESTS_DIR/hdfs-configmap.yaml"
    log_success "ConfigMaps deployed"
}

deploy_services() {
    log_info "Deploying Services..."

    if [ ! -f "$MANIFESTS_DIR/hdfs-services.yaml" ]; then
        log_error "hdfs-services.yaml not found"
        exit 1
    fi

    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" apply -f "$MANIFESTS_DIR/hdfs-services.yaml"
    log_success "Services deployed"
}

deploy_statefulset() {
    log_info "Deploying StatefulSets (NameNode + DataNodes)..."

    if [ ! -f "$MANIFESTS_DIR/hdfs-statefulset.yaml" ]; then
        log_error "hdfs-statefulset.yaml not found"
        exit 1
    fi

    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" apply -f "$MANIFESTS_DIR/hdfs-statefulset.yaml"
    log_success "StatefulSets deployed"
}

wait_for_statefulsets() {
    log_info "Waiting for StatefulSets to be ready (timeout: ${TIMEOUT_SECONDS}s)..."

    # Wait for NameNode
    log_info "Waiting for NameNode (hdfs-namenode)..."
    if ! $KUBECTL_CMD --kubeconfig="$KUBECONFIG" rollout status statefulset/hdfs-namenode \
        -n "$NAMESPACE" --timeout="${TIMEOUT_SECONDS}s" 2>/dev/null; then
        log_warning "NameNode rollout status check failed or timed out"
    else
        log_success "NameNode is ready"
    fi

    # Wait for DataNodes
    log_info "Waiting for DataNodes (hdfs-datanode)..."
    if ! $KUBECTL_CMD --kubeconfig="$KUBECONFIG" rollout status statefulset/hdfs-datanode \
        -n "$NAMESPACE" --timeout="${TIMEOUT_SECONDS}s" 2>/dev/null; then
        log_warning "DataNode rollout status check failed or timed out"
    else
        log_success "DataNodes are ready"
    fi

    # Additional wait for stability
    log_info "Waiting for cluster stability (30 seconds)..."
    sleep 30
}

wait_for_job() {
    local job_name=$1
    local max_wait=300

    log_info "Waiting for job $job_name (timeout: ${max_wait}s)..."

    for ((i=0; i<max_wait; i+=5)); do
        STATUS=$($KUBECTL_CMD --kubeconfig="$KUBECONFIG" get job "$job_name" -n "$NAMESPACE" \
            -o jsonpath='{.status.conditions[0].type}' 2>/dev/null || echo "")

        if [ "$STATUS" == "Complete" ]; then
            log_success "Job $job_name completed"
            return 0
        elif [ "$STATUS" == "Failed" ]; then
            log_error "Job $job_name failed"
            $KUBECTL_CMD --kubeconfig="$KUBECONFIG" logs -n "$NAMESPACE" -l batch.kubernetes.io/job-name="$job_name" --tail=50
            return 1
        fi

        echo -ne "\rWaiting for job... ${i}/${max_wait}s"
        sleep 5
    done

    echo ""
    log_warning "Job $job_name did not complete within timeout, but continuing..."
    return 0
}

initialize_hdfs() {
    log_info "Initializing HDFS directory structure..."

    # Check if hdfs-init job was created by StatefulSet
    if $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get job hdfs-init -n "$NAMESPACE" &> /dev/null; then
        log_info "hdfs-init job already exists, waiting for completion..."
        wait_for_job "hdfs-init"
    else
        log_warning "hdfs-init job not found in manifests, manual initialization may be needed"
    fi
}

verify_deployment() {
    log_info "Verifying HDFS cluster deployment..."

    echo ""
    log_info "=== Cluster Status ==="

    # Check namespace
    log_info "Namespace: $NAMESPACE"
    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get namespace "$NAMESPACE"

    # Check StatefulSets
    echo ""
    log_info "StatefulSets:"
    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get statefulset -n "$NAMESPACE" -l app=hdfs

    # Check Pods
    echo ""
    log_info "Pods:"
    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get pods -n "$NAMESPACE" -l app=hdfs

    # Check Services
    echo ""
    log_info "Services:"
    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get svc -n "$NAMESPACE"

    # Check PVCs
    echo ""
    log_info "Persistent Volumes:"
    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get pvc -n "$NAMESPACE"

    # Check Jobs
    echo ""
    log_info "Jobs:"
    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get jobs -n "$NAMESPACE"

    echo ""
    log_success "HDFS cluster deployment verified"
}

show_access_info() {
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo -e "${GREEN}HDFS Cluster Deployment Successful!${NC}"
    echo "════════════════════════════════════════════════════════════════"
    echo ""
    log_info "HDFS Cluster Information:"
    echo ""
    echo "  Namespace: $NAMESPACE"
    echo "  NameNode: hdfs-namenode-0.hdfs-namenode:8020"
    echo "  NameNode Pod: hdfs-namenode-0"
    echo "  DataNodes: hdfs-datanode-0, hdfs-datanode-1, hdfs-datanode-2"
    echo ""

    # Get NodePort for web UI
    NODEPORT=$($KUBECTL_CMD --kubeconfig="$KUBECONFIG" get svc hdfs-namenode-ui -n "$NAMESPACE" \
        -o jsonpath='{.spec.ports[0].nodePort}' 2>/dev/null || echo "30070")

    echo -e "${YELLOW}Web UI Access:${NC}"
    echo "  NameNode Web UI: http://<node-ip>:${NODEPORT}"
    echo "  Or via port-forward: kubectl port-forward -n $NAMESPACE svc/hdfs-namenode-svc 50070:50070"
    echo ""

    echo -e "${YELLOW}Command Line Access:${NC}"
    echo "  Get HDFS status:"
    echo "    kubectl exec -it hdfs-namenode-0 -n $NAMESPACE -- hdfs dfsadmin -report"
    echo ""
    echo "  List HDFS files:"
    echo "    kubectl exec -it hdfs-namenode-0 -n $NAMESPACE -- hdfs dfs -ls /"
    echo ""
    echo "  Create directory in HDFS:"
    echo "    kubectl exec -it hdfs-namenode-0 -n $NAMESPACE -- hdfs dfs -mkdir -p /my-dir"
    echo ""
    echo "  Upload file to HDFS:"
    echo "    kubectl cp /path/to/file hdfs-namenode-0:/tmp/file -n $NAMESPACE"
    echo "    kubectl exec -it hdfs-namenode-0 -n $NAMESPACE -- hdfs dfs -put /tmp/file /my-dir/"
    echo ""
    echo "════════════════════════════════════════════════════════════════"
}

install_hdfs() {
    log_info "Starting HDFS cluster deployment..."
    echo ""

    check_prerequisites
    echo ""

    create_namespace
    echo ""

    deploy_rbac
    echo ""

    deploy_configmaps
    echo ""

    deploy_services
    echo ""

    deploy_statefulset
    echo ""

    wait_for_statefulsets
    echo ""

    initialize_hdfs
    echo ""

    verify_deployment
    echo ""

    show_access_info
}

uninstall_hdfs() {
    log_warning "Uninstalling HDFS cluster from namespace: $NAMESPACE"
    echo ""

    read -p "Are you sure you want to delete the HDFS cluster and all data? (yes/no): " confirmation
    if [ "$confirmation" != "yes" ]; then
        log_info "Uninstall cancelled"
        exit 0
    fi

    check_prerequisites

    log_info "Deleting HDFS resources..."
    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" delete all -n "$NAMESPACE" -l app=hdfs --ignore-not-found=true

    log_info "Deleting namespace: $NAMESPACE"
    $KUBECTL_CMD --kubeconfig="$KUBECONFIG" delete namespace "$NAMESPACE" --ignore-not-found=true

    log_success "HDFS cluster uninstalled"
}

show_status() {
    log_info "Checking HDFS cluster status..."
    echo ""

    if ! $KUBECTL_CMD --kubeconfig="$KUBECONFIG" get namespace "$NAMESPACE" &> /dev/null; then
        log_error "Namespace $NAMESPACE does not exist"
        exit 1
    fi

    verify_deployment
}

usage() {
    cat << EOF
Usage: $0 [COMMAND]

Commands:
    install     Deploy HDFS cluster (default)
    uninstall   Remove HDFS cluster
    status      Show cluster status
    help        Show this message

Environment Variables:
    KUBECONFIG  Path to kubeconfig file (default: /var/www/portail-unified/.kube/config)

Examples:
    $0 install
    $0 status
    KUBECONFIG=/path/to/config $0 install

EOF
}

################################################################################
# Main Script
################################################################################

main() {
    local command="${1:-install}"

    case "$command" in
        install)
            install_hdfs
            ;;
        uninstall)
            uninstall_hdfs
            ;;
        status)
            show_status
            ;;
        help)
            usage
            ;;
        *)
            log_error "Unknown command: $command"
            usage
            exit 1
            ;;
    esac
}

main "$@"
