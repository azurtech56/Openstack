# Phase 4.1 - HDFS Cluster Deployment Guide

**Status:** Ready for Deployment
**Date:** November 19, 2025
**Component:** Static HDFS Infrastructure

---

## 📋 Overview

This guide covers the deployment of the static HDFS cluster on Kubernetes. The HDFS cluster serves as the persistent storage layer for Phase 4 (Big Data) implementation.

### What Will Be Deployed

- **NameNode (1 replica):** Master node managing the HDFS filesystem
  - Storage: 50 GB PersistentVolume
  - Memory: 2-4 GB
  - CPU: 500m - 2 cores

- **DataNodes (3 replicas):** Worker nodes storing actual data
  - Storage: 100 GB per DataNode (300 GB total)
  - Memory: 1-2 GB per DataNode
  - CPU: 250m - 1 core per DataNode

- **Services:** Internal and external access endpoints
- **RBAC:** Service accounts and permissions for HDFS and Spark
- **ConfigMaps:** HDFS configuration and Spark job templates
- **Initialization Job:** Automatic directory structure creation

---

## 🔍 Prerequisites

### System Requirements

```bash
# Minimum cluster configuration
- Kubernetes 1.20+
- 3 worker nodes (40 GB each)
- 3+ CPU cores available (1 core total recommended)
- 8+ GB RAM available (768 Mi for HDFS pods)
- Storage class "standard" or equivalent
# Optimized for: 40 GB per node deployments

# Verify cluster readiness
kubectl get nodes
kubectl get storageclass
```

### Required Tools

```bash
# Check kubectl
which kubectl
kubectl version --client

# Check kubeconfig
echo $KUBECONFIG
# or
export KUBECONFIG=/var/www/portail-unified/.kube/config
kubectl cluster-info
```

### Network Requirements

```
NameNode Internal:      port 8020   (RPC communication)
NameNode WebUI:         port 50070  (HTTP, exposed on NodePort 30070)
DataNode:               port 50010  (RPC)
DataNode WebUI:         port 50075  (HTTP)
WebHDFS:                port 50075  (DataNode HTTP, NodePort 30075)
```

---

## 📦 Kubernetes Manifests

### Files Created

```
poc-bits/kubernetes/manifests/
├── hdfs-namespace-rbac.yaml        # Namespace, RBAC, ServiceAccounts
├── hdfs-configmap.yaml             # HDFS configuration + Spark templates
├── hdfs-statefulset.yaml           # NameNode + DataNode StatefulSets + Init Job
└── hdfs-services.yaml              # Services for access
```

### Manifest Structure

Each manifest is production-ready and includes:

1. **Namespace & RBAC**
   - Dedicated `big-data` namespace
   - ServiceAccounts: `hdfs`, `spark`, `hdfs-admin`
   - ClusterRoles with minimal required permissions
   - ClusterRoleBindings

2. **ConfigMaps**
   - `hdfs-config`: HDFS XML configuration files
   - `hdfs-init-scripts`: Initialization scripts
   - `spark-job-scripts`: Spark job templates

3. **StatefulSets**
   - `hdfs-namenode`: Single NameNode with persistent storage
   - `hdfs-datanode`: 3 DataNodes with anti-affinity rules
   - Both use emptyDir for temp storage and PVC for persistent data

4. **Services**
   - Headless services for pod DNS names
   - ClusterIP services for internal communication
   - NodePort services for external access (web UI, WebHDFS)

5. **Initialization Job**
   - `hdfs-init`: Creates directory structure after cluster is ready

---

## 🚀 Deployment Steps

### Option A: Using Deployment Script (Recommended)

```bash
# Make script executable
chmod +x poc-bits/scripts/phase4-hdfs-deploy.sh

# Deploy HDFS cluster
./poc-bits/scripts/phase4-hdfs-deploy.sh install

# Check status
./poc-bits/scripts/phase4-hdfs-deploy.sh status

# Uninstall (if needed)
./poc-bits/scripts/phase4-hdfs-deploy.sh uninstall
```

### Option B: Manual Kubectl Commands

```bash
# Set variables
export KUBECONFIG=/var/www/portail-unified/.kube/config
export NAMESPACE=big-data
export MANIFESTS_DIR=poc-bits/kubernetes/manifests

# 1. Create namespace and RBAC
kubectl apply -f $MANIFESTS_DIR/hdfs-namespace-rbac.yaml

# 2. Create ConfigMaps
kubectl apply -f $MANIFESTS_DIR/hdfs-configmap.yaml

# 3. Create Services
kubectl apply -f $MANIFESTS_DIR/hdfs-services.yaml

# 4. Deploy StatefulSets (includes Init Job)
kubectl apply -f $MANIFESTS_DIR/hdfs-statefulset.yaml

# 5. Wait for rollout
kubectl rollout status statefulset/hdfs-namenode -n $NAMESPACE --timeout=10m
kubectl rollout status statefulset/hdfs-datanode -n $NAMESPACE --timeout=10m

# 6. Verify initialization job
kubectl get job hdfs-init -n $NAMESPACE
kubectl logs -n $NAMESPACE -l batch.kubernetes.io/job-name=hdfs-init
```

---

## ⏱️ Deployment Timeline

| Step | Duration | Description |
|------|----------|-------------|
| Prerequisites check | < 1 min | Verify cluster connectivity |
| Namespace & RBAC creation | < 1 min | Create namespace and permissions |
| ConfigMap creation | < 1 min | Load configuration files |
| Service creation | < 1 min | Expose endpoints |
| StatefulSet deployment | 1-2 min | Deploy NameNode + DataNodes |
| Pod startup | 3-5 min | Containers initialize |
| NameNode formatting | 1-2 min | HDFS metadata preparation |
| DataNode registration | 1-2 min | DataNodes join cluster |
| Directory initialization | 1-2 min | Create HDFS directory structure |
| **Total** | **~12-15 min** | Full deployment |

---

## ✅ Verification Steps

### 1. Check Namespace and Resources

```bash
# Verify namespace exists
kubectl get namespace big-data

# Check all HDFS pods
kubectl get pods -n big-data -l app=hdfs
# Expected output:
# hdfs-namenode-0           1/1     Running
# hdfs-datanode-0           1/1     Running
# hdfs-datanode-1           1/1     Running
# hdfs-datanode-2           1/1     Running

# Check StatefulSets
kubectl get statefulset -n big-data
```

### 2. Check Services

```bash
# List all services
kubectl get svc -n big-data

# Check service endpoints
kubectl get endpoints -n big-data
```

### 3. Check Storage

```bash
# View PersistentVolumeClaims
kubectl get pvc -n big-data

# View PersistentVolumes
kubectl get pv | grep big-data
```

### 4. Check HDFS Status

```bash
# Access NameNode and check cluster status
kubectl exec -it hdfs-namenode-0 -n big-data -- \
  /opt/hadoop/bin/hdfs dfsadmin -report

# Expected output:
# Live datanodes (3):
# hdfs-datanode-0, hdfs-datanode-1, hdfs-datanode-2
```

### 5. Check Initialization Job

```bash
# View job status
kubectl get job hdfs-init -n big-data

# View job logs
kubectl logs -n big-data -l batch.kubernetes.io/job-name=hdfs-init

# Expected output:
# ✓ Created /user/uploads
# ✓ Created /user/results
# ✓ Created /jobs
# ✓ Created /tmp
# ✓ Created /spark-jobs
```

### 6. List HDFS Files

```bash
kubectl exec -it hdfs-namenode-0 -n big-data -- \
  /opt/hadoop/bin/hdfs dfs -ls /

# Expected output:
# /user
# /jobs
# /tmp
# /spark-jobs
```

---

## 🌐 Accessing HDFS

### Web UI

#### Method 1: NodePort (Direct Access)

```bash
# Get node IP
kubectl get nodes -o wide

# Access web UI
# URL: http://<node-ip>:30070
# Example: http://192.168.10.50:30070
```

#### Method 2: Port Forward

```bash
# Forward NameNode web UI
kubectl port-forward -n big-data svc/hdfs-namenode-svc 50070:50070

# Access web UI
# URL: http://localhost:50070
```

### Command Line

#### From within cluster

```bash
# Execute commands inside NameNode pod
kubectl exec -it hdfs-namenode-0 -n big-data -- /bin/bash

# Inside the pod:
hdfs dfs -ls /
hdfs dfs -mkdir -p /my-directory
hdfs dfs -put /tmp/myfile.txt /my-directory/
```

#### From outside cluster

```bash
# Using kubectl exec
kubectl exec -it hdfs-namenode-0 -n big-data -- \
  hdfs dfs -ls /user/uploads

# Copy file into HDFS
kubectl cp /local/path/file.txt hdfs-namenode-0:/tmp/ -n big-data
kubectl exec -it hdfs-namenode-0 -n big-data -- \
  hdfs dfs -put /tmp/file.txt /user/uploads/
```

### WebHDFS API

```bash
# Get NameNode IP/Hostname
NAMENODE=$(kubectl get svc hdfs-namenode-ui -n big-data -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
# Or NodePort:
NODEPORT=$(kubectl get svc hdfs-namenode-ui -n big-data -o jsonpath='{.spec.ports[0].nodePort}')

# List files via WebHDFS
curl "http://<namenode>:${NODEPORT}/webhdfs/v1/?op=LISTSTATUS"

# Get file status
curl "http://<namenode>:${NODEPORT}/webhdfs/v1/user/uploads?op=LISTSTATUS"
```

---

## 📊 Monitoring

### Pod Status

```bash
# Watch pods
kubectl get pods -n big-data -l app=hdfs -w

# View pod details
kubectl describe pod hdfs-namenode-0 -n big-data
kubectl describe pod hdfs-datanode-0 -n big-data
```

### Pod Logs

```bash
# NameNode logs
kubectl logs -n big-data hdfs-namenode-0 --tail=100 -f

# DataNode logs
kubectl logs -n big-data hdfs-datanode-0 --tail=100 -f

# Initialization job logs
kubectl logs -n big-data -l batch.kubernetes.io/job-name=hdfs-init --tail=100
```

### Resource Usage

```bash
# View resource requests and limits
kubectl describe statefulset hdfs-namenode -n big-data
kubectl describe statefulset hdfs-datanode -n big-data

# Monitor actual resource usage (requires metrics-server)
kubectl top pod -n big-data -l app=hdfs
kubectl top nodes
```

---

## 🔧 Troubleshooting

### Issue 1: Pods Stuck in Pending

**Symptoms:**
```
kubectl get pods -n big-data
# STATUS: Pending
```

**Causes:**
- PVC not provisioning (storage class issue)
- No available nodes
- Resource constraints

**Solution:**
```bash
# Check events
kubectl describe pvc -n big-data

# Check node resources
kubectl top nodes

# If storage class issue:
kubectl get storageclass
# Ensure "standard" storage class exists

# If node issue:
kubectl get nodes
kubectl describe node <node-name>
```

### Issue 2: NameNode Won't Start

**Symptoms:**
```
CrashLoopBackOff or logs show format errors
```

**Causes:**
- NameNode already formatted from previous run
- Corrupted metadata
- JAVA_HOME not set

**Solution:**
```bash
# Delete and recreate StatefulSet
kubectl delete statefulset hdfs-namenode -n big-data

# Delete PVC to force reformat
kubectl delete pvc namenode-storage-hdfs-namenode-0 -n big-data

# Reapply StatefulSet
kubectl apply -f hdfs-statefulset.yaml
```

### Issue 3: DataNodes Not Registering

**Symptoms:**
```
dfs -report shows "Live datanodes (0):"
```

**Causes:**
- NameNode not ready
- Network connectivity issues
- Configuration mismatch

**Solution:**
```bash
# Check DataNode logs
kubectl logs -n big-data hdfs-datanode-0 | grep -i error

# Check NameNode status
kubectl exec -it hdfs-namenode-0 -n big-data -- \
  /opt/hadoop/bin/hdfs dfsadmin -report

# Verify network
kubectl exec -it hdfs-datanode-0 -n big-data -- \
  nc -zv hdfs-namenode-0.hdfs-namenode 8020
```

### Issue 4: Directory Initialization Failed

**Symptoms:**
```
hdfs-init job shows Failed status
```

**Causes:**
- NameNode not fully ready
- HDFS safe mode not exited
- Permission issues

**Solution:**
```bash
# Check job logs
kubectl logs -n big-data -l batch.kubernetes.io/job-name=hdfs-init

# Manually initialize directories
kubectl exec -it hdfs-namenode-0 -n big-data -- /bin/bash

# Inside pod:
/opt/hadoop/bin/hdfs dfsadmin -safemode leave
/opt/hadoop/bin/hdfs dfs -mkdir -p /user/uploads
/opt/hadoop/bin/hdfs dfs -mkdir -p /user/results
/opt/hadoop/bin/hdfs dfs -mkdir -p /jobs
/opt/hadoop/bin/hdfs dfs -mkdir -p /tmp
```

### Issue 5: Can't Access WebUI

**Symptoms:**
```
Connection refused on port 30070
```

**Causes:**
- NodePort service not exposing properly
- Firewall blocking port
- NameNode not ready

**Solution:**
```bash
# Check service
kubectl get svc hdfs-namenode-ui -n big-data

# Check port
kubectl get svc hdfs-namenode-ui -n big-data -o jsonpath='{.spec.ports[0].nodePort}'

# Test from node
kubectl debug node/<node-name> -it --image=ubuntu

# Inside debug pod:
apt-get update && apt-get install -y curl
curl http://localhost:30070

# Or use port-forward
kubectl port-forward -n big-data svc/hdfs-namenode-svc 50070:50070
curl http://localhost:50070
```

---

## 🔐 Security Considerations

### Default Configuration

⚠️ **Current setup is for development/testing**

For production, implement:

1. **HDFS Authentication**
   ```yaml
   # In hdfs-site.xml
   dfs.namenode.keytab.file: /etc/security/keytabs/namenode.keytab
   dfs.namenode.kerberos.principal: namenode/_HOST@REALM
   ```

2. **Encryption**
   ```bash
   # Enable HDFS encryption
   dfs.encrypt.data.transfer=true
   dfs.https.enable=true
   ```

3. **Access Control**
   - Enable HDFS permissions (currently disabled)
   - Restrict WebHDFS to internal access only
   - Use NetworkPolicy for pod-to-pod access control

4. **Resource Isolation**
   ```yaml
   # Add NetworkPolicy for namespace
   apiVersion: networking.k8s.io/v1
   kind: NetworkPolicy
   metadata:
     name: big-data-netpolicy
     namespace: big-data
   spec:
     podSelector: {}
     policyTypes:
     - Ingress
     ingress:
     - from:
       - namespaceSelector:
           matchLabels:
             name: big-data
   ```

---

## 📈 Scaling Considerations

### Adding More DataNodes

```bash
# Edit StatefulSet
kubectl edit statefulset hdfs-datanode -n big-data

# Change replicas: 3 to replicas: 5

# Kubernetes will create new pods automatically
# They will automatically join the HDFS cluster
```

### Increasing Storage

```bash
# Resize PVC
kubectl patch pvc datanode-storage-hdfs-datanode-0 -n big-data \
  -p '{"spec":{"resources":{"requests":{"storage":"200Gi"}}}}'

# Note: Not all storage classes support online resizing
# May require: delete PVC → resize → recreate
```

### Resource Limits

To handle larger workloads, update requests/limits:

```bash
kubectl edit statefulset hdfs-namenode -n big-data
kubectl edit statefulset hdfs-datanode -n big-data

# Increase:
# resources.requests.memory
# resources.requests.cpu
# resources.limits.memory
# resources.limits.cpu
```

---

## 🧹 Cleanup

### Temporary Cleanup (Keep Data)

```bash
# Scale down to 0 (pause HDFS)
kubectl scale statefulset hdfs-datanode -n big-data --replicas=0
kubectl scale statefulset hdfs-namenode -n big-data --replicas=0

# Scale back up
kubectl scale statefulset hdfs-datanode -n big-data --replicas=3
kubectl scale statefulset hdfs-namenode -n big-data --replicas=1
```

### Full Removal (Delete Data)

```bash
# Use deployment script
./poc-bits/scripts/phase4-hdfs-deploy.sh uninstall

# Or manually
kubectl delete namespace big-data

# This will delete:
# - All HDFS pods
# - All PVCs and data
# - All services
# - All configmaps
```

---

## 📞 Support & Diagnostics

### Complete Cluster Diagnostic

```bash
#!/bin/bash
# Save as: diagnose-hdfs.sh

echo "=== HDFS Cluster Diagnostics ==="
echo ""
echo "Namespace:"
kubectl get namespace big-data
echo ""

echo "StatefulSets:"
kubectl get statefulset -n big-data

echo ""
echo "Pods:"
kubectl get pods -n big-data -o wide

echo ""
echo "Services:"
kubectl get svc -n big-data

echo ""
echo "PersistentVolumeClaims:"
kubectl get pvc -n big-data

echo ""
echo "HDFS Report:"
kubectl exec -it hdfs-namenode-0 -n big-data -- \
  /opt/hadoop/bin/hdfs dfsadmin -report

echo ""
echo "HDFS File Listing:"
kubectl exec -it hdfs-namenode-0 -n big-data -- \
  /opt/hadoop/bin/hdfs dfs -ls /

echo ""
echo "Recent Events:"
kubectl get events -n big-data --sort-by='.lastTimestamp'
```

### Contact & Issues

For issues:
1. Check logs: `kubectl logs -n big-data <pod-name>`
2. Describe resources: `kubectl describe pod -n big-data <pod-name>`
3. Check events: `kubectl get events -n big-data`

---

## ✨ Next Steps

After successful HDFS deployment:

1. **Phase 4.2:** Implement Spark Job submission API
2. **Phase 4.3:** Deploy cleanup service
3. **Phase 4.4:** Create web UI for file upload and job management

---

**Deployment Date:** November 19, 2025
**Status:** Ready for Deployment ✅
**Estimated Duration:** 12-15 minutes
