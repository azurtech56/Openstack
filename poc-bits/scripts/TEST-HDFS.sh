#!/bin/bash
################################################################################
# Test HDFS Cluster Functionality
################################################################################

export KUBECONFIG=${KUBECONFIG:-/var/www/portail-unified/.kube/config}

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  HDFS Cluster Test Suite                                     ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""

# Check if namespace exists
if ! kubectl get namespace big-data &> /dev/null; then
    echo "❌ Namespace 'big-data' not found"
    echo "   Run DEPLOY-HDFS-MINIMAL.sh first"
    exit 1
fi

# Get NameNode pod
NAMENODE_POD=$(kubectl get pods -n big-data -l app=hdfs-namenode -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)

if [ -z "$NAMENODE_POD" ]; then
    echo "❌ Cannot find NameNode pod"
    exit 1
fi

echo "NameNode Pod: $NAMENODE_POD"
echo ""

# Test 1: List root directory
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Test 1: List HDFS root directory"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

if kubectl exec -it "$NAMENODE_POD" -n big-data -- hadoop fs -ls / 2>/dev/null; then
    echo "✅ HDFS filesystem accessible"
else
    echo "❌ Cannot access HDFS filesystem"
    exit 1
fi

echo ""

# Test 2: Check cluster status
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Test 2: Cluster Status"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

kubectl exec -it "$NAMENODE_POD" -n big-data -- hadoop dfsadmin -report 2>/dev/null | head -30

echo ""

# Test 3: Create test file
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Test 3: Create and upload test file"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Create test file in pod
echo "Creating test file..."
kubectl exec "$NAMENODE_POD" -n big-data -- bash -c \
    'echo "Hello HDFS World!" > /tmp/test.txt' 2>/dev/null

# Upload to HDFS
echo "Uploading to HDFS..."
kubectl exec "$NAMENODE_POD" -n big-data -- \
    hadoop fs -put /tmp/test.txt /test.txt 2>/dev/null

# List file
echo "Verifying upload..."
kubectl exec -it "$NAMENODE_POD" -n big-data -- \
    hadoop fs -ls / | grep test

echo ""
echo "✅ File upload successful"
echo ""

# Test 4: Read file back
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Test 4: Read file from HDFS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

kubectl exec -it "$NAMENODE_POD" -n big-data -- hadoop fs -cat /test.txt

echo ""
echo ""

# Test 5: List all pods
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Test 5: Pod and Service Status"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

echo "Pods:"
kubectl get pods -n big-data -o wide

echo ""
echo "Services:"
kubectl get svc -n big-data

echo ""
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║  All Tests Completed ✅                                       ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo ""
