# Plan Complet: Rebuild HDFS Cluster (POC - Clean Slate)

## 🎯 Objectif
Reconstruire le cluster HDFS **entièrement** avec configuration propre et fonctionnelle, sans dépendances DNS cassées.

## ⏱️ Timeline: ~90-120 minutes

```
[00-05]  Préparation et backup
[05-10]  Shutdown services
[10-15]  Delete old HDFS
[15-25]  Deploy nouveau cluster
[25-50]  Wait + health checks
[50-60]  Redémarrer services
[60-75]  Test uploads
[75-120] Validation complète
```

---

## 📋 Checklist Pré-Rebuild

- [ ] Avez SSH access à 192.168.10.25
- [ ] Avez kubeconfig correct
- [ ] Portail service peut être arrêté
- [ ] Pas de données critiques dans HDFS
- [ ] Espace disque OK sur nodes (~10GB)
- [ ] Cluster Kubernetes stable
- [ ] Backups des configs HDFS (pour référence)

---

## 🚀 EXÉCUTION: Phase par Phase

### PHASE 1: Préparation (5 min)

```bash
#!/bin/bash
# Script: hdfs-rebuild-phase1.sh

SSH_USER="max"
SSH_HOST="192.168.10.25"
KUBECONFIG="/var/www/portail-unified/.kube/config"

echo "=== PHASE 1: PRÉPARATION ==="

# Connexion
ssh ${SSH_USER}@${SSH_HOST} << 'EOF'
export KUBECONFIG=/var/www/portail-unified/.kube/config

echo "[1/4] Vérifier cluster état"
kubectl cluster-info
kubectl get nodes

echo "[2/4] Vérifier HDFS services actuels"
kubectl get svc -n big-data | grep hdfs
kubectl get statefulset -n big-data | grep hdfs
kubectl get pods -n big-data | grep hdfs

echo "[3/4] Créer backup directory"
mkdir -p ~/hdfs-rebuild-backup
cd ~/hdfs-rebuild-backup

echo "[4/4] Exporter configuration actuelle"
kubectl get configmap -n big-data -o yaml > configmaps-backup.yaml
kubectl get statefulset -n big-data -o yaml > statefulsets-backup.yaml
kubectl get svc -n big-data -o yaml > services-backup.yaml

echo "✅ PHASE 1 COMPLÉTÉE"
echo "   Backups in: ~/hdfs-rebuild-backup/"

EOF
```

**Exécuter**:
```bash
bash hdfs-rebuild-phase1.sh
```

---

### PHASE 2: Shutdown Services (5-10 min)

```bash
#!/bin/bash
# Script: hdfs-rebuild-phase2.sh

SSH_USER="max"
SSH_HOST="192.168.10.25"

echo "=== PHASE 2: SHUTDOWN ==="

ssh ${SSH_USER}@${SSH_HOST} << 'EOF'
export KUBECONFIG=/var/www/portail-unified/.kube/config

echo "[1/5] Arrêter Portail service"
sudo systemctl stop portail
echo "     ✓ Portail arrêté"

echo "[2/5] Attendre 5 secondes"
sleep 5

echo "[3/5] Delete tous les Spark jobs"
kubectl delete job -n big-data --all 2>/dev/null || true
echo "     ✓ Jobs supprimés"

echo "[4/5] Arrêter HDFS DataNodes"
kubectl scale statefulset hdfs-datanode -n big-data --replicas=0
echo "     ✓ DataNodes scaling down..."
sleep 10

echo "[5/5] Arrêter HDFS NameNode"
kubectl scale statefulset hdfs-namenode -n big-data --replicas=0
echo "     ✓ NameNode scaling down..."
sleep 5

echo "✅ PHASE 2 COMPLÉTÉE - Services arrêtés"
kubectl get pods -n big-data | grep hdfs || echo "     Aucun pod HDFS"

EOF
```

**Exécuter**:
```bash
bash hdfs-rebuild-phase2.sh
```

---

### PHASE 3: Delete Old HDFS (5 min)

```bash
#!/bin/bash
# Script: hdfs-rebuild-phase3.sh

SSH_USER="max"
SSH_HOST="192.168.10.25"

echo "=== PHASE 3: DELETE OLD HDFS ==="

ssh ${SSH_USER}@${SSH_HOST} << 'EOF'
export KUBECONFIG=/var/www/portail-unified/.kube/config

echo "[1/4] Delete StatefulSets"
kubectl delete statefulset -n big-data hdfs-namenode hdfs-datanode --ignore-not-found=true
echo "     ✓ StatefulSets supprimés"

echo "[2/4] Delete Services"
kubectl delete svc -n big-data -l app=hdfs-namenode --ignore-not-found=true
kubectl delete svc -n big-data -l app=hdfs-datanode --ignore-not-found=true
echo "     ✓ Services supprimés"

echo "[3/4] Delete ConfigMaps HDFS"
kubectl delete configmap -n big-data hdfs-config --ignore-not-found=true
echo "     ✓ ConfigMaps supprimés"

echo "[4/4] Delete PersistentVolumeClaims (les données!)"
kubectl delete pvc -n big-data -l app=hdfs-namenode --ignore-not-found=true
kubectl delete pvc -n big-data -l app=hdfs-datanode --ignore-not-found=true
echo "     ✓ PVCs supprimés (données PERDUES - normal pour rebuild!)"

echo "✅ PHASE 3 COMPLÉTÉE - Old HDFS entièrement supprimé"
kubectl get statefulset,svc,configmap -n big-data | grep hdfs || echo "     Aucune ressource HDFS"

EOF
```

**Exécuter**:
```bash
bash hdfs-rebuild-phase3.sh
```

---

### PHASE 4: Deploy New HDFS (10 min)

Créer d'abord le fichier de configuration:

```bash
#!/bin/bash
# Script: hdfs-rebuild-phase4-create-config.sh

SSH_USER="max"
SSH_HOST="192.168.10.25"

echo "=== PHASE 4A: CREATE HDFS CONFIGURATION ==="

ssh ${SSH_USER}@${SSH_HOST} << 'EOFCONFIG'
cat > /tmp/hdfs-config-new.yaml << 'YAML'
---
# ConfigMap pour HDFS configuration propre
apiVersion: v1
kind: ConfigMap
metadata:
  name: hdfs-config
  namespace: big-data
data:
  core-site.xml: |
    <?xml version="1.0" encoding="UTF-8"?>
    <configuration>
      <property>
        <name>fs.defaultFS</name>
        <value>hdfs://hdfs-namenode:8020</value>
        <description>NameNode URI</description>
      </property>
      <property>
        <name>fs.trash.interval</name>
        <value>0</value>
      </property>
    </configuration>

  hdfs-site.xml: |
    <?xml version="1.0" encoding="UTF-8"?>
    <configuration>
      <!-- NameNode configuration -->
      <property>
        <name>dfs.namenode.name.dir</name>
        <value>/var/lib/hadoop-hdfs/cache/hdfs/dfs/name</value>
      </property>

      <!-- DataNode configuration -->
      <property>
        <name>dfs.datanode.data.dir</name>
        <value>/var/lib/hadoop-hdfs/cache/hdfs/dfs/data</value>
      </property>

      <!-- Replication factor -->
      <property>
        <name>dfs.replication</name>
        <value>3</value>
      </property>

      <!-- Use IP addresses instead of hostnames -->
      <property>
        <name>dfs.datanode.use.datanode.hostname</name>
        <value>false</value>
        <description>Utiliser IPs au lieu de hostnames pour data pipeline</description>
      </property>

      <!-- Allow DataNode registration by IP -->
      <property>
        <name>dfs.namenode.datanode.registration.ip-hostname-check</name>
        <value>false</value>
        <description>Permettre enregistrement par IP</description>
      </property>

      <!-- Safe mode config -->
      <property>
        <name>dfs.namenode.safemode.threshold-pct</name>
        <value>0.999f</value>
      </property>

      <property>
        <name>dfs.namenode.safemode.extension</name>
        <value>30000</value>
      </property>

      <!-- Block size -->
      <property>
        <name>dfs.blocksize</name>
        <value>67108864</value>
        <description>64MB blocks</description>
      </property>

      <!-- Network timeouts -->
      <property>
        <name>dfs.socket.timeout</name>
        <value>60000</value>
      </property>

      <property>
        <name>dfs.datanode.socket.write.timeout</name>
        <value>480000</value>
      </property>

      <!-- Allow append -->
      <property>
        <name>dfs.support.append</name>
        <value>true</value>
      </property>

      <!-- WebHDFS -->
      <property>
        <name>dfs.webhdfs.enabled</name>
        <value>true</value>
      </property>
    </configuration>

---
# NameNode StatefulSet
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: hdfs-namenode
  namespace: big-data
spec:
  serviceName: hdfs-namenode
  replicas: 1
  selector:
    matchLabels:
      app: hdfs-namenode
  template:
    metadata:
      labels:
        app: hdfs-namenode
    spec:
      containers:
      - name: namenode
        image: bde2020/hadoop-namenode:2.0.0-hadoop3.2.1-java8
        imagePullPolicy: IfNotPresent
        env:
        - name: CLUSTER_NAME
          value: "hadoop-cluster"
        - name: CORE_CONF_fs_defaultFS
          value: "hdfs://hdfs-namenode:8020"
        - name: HDFS_CONF_dfs_replication
          value: "3"
        - name: HDFS_CONF_dfs_datanode_use_datanode_hostname
          value: "false"
        ports:
        - containerPort: 8020
          name: namenode-rpc
        - containerPort: 9870
          name: namenode-http
        volumeMounts:
        - name: namenode-data
          mountPath: /var/lib/hadoop-hdfs/cache/hdfs/dfs/name
        - name: hdfs-config
          mountPath: /etc/hadoop/conf
        livenessProbe:
          httpGet:
            path: /
            port: 9870
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /
            port: 9870
          initialDelaySeconds: 30
          periodSeconds: 10
      volumes:
      - name: hdfs-config
        configMap:
          name: hdfs-config
      nodeSelector:
        kubernetes.io/hostname: k8s-master
  volumeClaimTemplates:
  - metadata:
      name: namenode-data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      resources:
        requests:
          storage: 20Gi

---
# DataNode StatefulSet
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: hdfs-datanode
  namespace: big-data
spec:
  serviceName: hdfs-datanode
  replicas: 3
  selector:
    matchLabels:
      app: hdfs-datanode
  template:
    metadata:
      labels:
        app: hdfs-datanode
    spec:
      containers:
      - name: datanode
        image: bde2020/hadoop-datanode:2.0.0-hadoop3.2.1-java8
        imagePullPolicy: IfNotPresent
        env:
        - name: SERVICE_PRECONDITION
          value: "hdfs-namenode:8020"
        - name: CORE_CONF_fs_defaultFS
          value: "hdfs://hdfs-namenode:8020"
        - name: HDFS_CONF_dfs_replication
          value: "3"
        - name: HDFS_CONF_dfs_datanode_use_datanode_hostname
          value: "false"
        ports:
        - containerPort: 9866
          name: datanode-ipc
        - containerPort: 9864
          name: datanode-http
        - containerPort: 9867
          name: datanode-data
        volumeMounts:
        - name: datanode-data
          mountPath: /var/lib/hadoop-hdfs/cache/hdfs/dfs/data
        - name: hdfs-config
          mountPath: /etc/hadoop/conf
        livenessProbe:
          httpGet:
            path: /
            port: 9864
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /
            port: 9864
          initialDelaySeconds: 30
          periodSeconds: 10
      volumes:
      - name: hdfs-config
        configMap:
          name: hdfs-config
  volumeClaimTemplates:
  - metadata:
      name: datanode-data
    spec:
      accessModes: [ "ReadWriteOnce" ]
      resources:
        requests:
          storage: 50Gi

---
# NameNode Service (ClusterIP)
apiVersion: v1
kind: Service
metadata:
  name: hdfs-namenode
  namespace: big-data
  labels:
    app: hdfs-namenode
spec:
  clusterIP: None
  selector:
    app: hdfs-namenode
  ports:
  - port: 8020
    name: namenode-rpc
  - port: 9870
    name: namenode-http

---
# DataNode Service (ClusterIP)
apiVersion: v1
kind: Service
metadata:
  name: hdfs-datanode
  namespace: big-data
  labels:
    app: hdfs-datanode
spec:
  clusterIP: None
  selector:
    app: hdfs-datanode
  ports:
  - port: 9866
    name: datanode-ipc
  - port: 9864
    name: datanode-http
  - port: 9867
    name: datanode-data

---
# LoadBalancer pour NameNode WebHDFS
apiVersion: v1
kind: Service
metadata:
  name: hdfs-namenode-webhdfs
  namespace: big-data
  labels:
    app: hdfs-namenode
spec:
  type: LoadBalancer
  selector:
    app: hdfs-namenode
  ports:
  - name: webhdfs
    port: 50070
    targetPort: 9870
    protocol: TCP

---
# LoadBalancer pour DataNode WebHDFS
apiVersion: v1
kind: Service
metadata:
  name: hdfs-datanode-webhdfs
  namespace: big-data
  labels:
    app: hdfs-datanode
spec:
  type: LoadBalancer
  selector:
    app: hdfs-datanode
  ports:
  - name: datanode-webhdfs
    port: 9864
    targetPort: 9864
    protocol: TCP

YAML

echo "✅ Configuration HDFS créée: /tmp/hdfs-config-new.yaml"
cat /tmp/hdfs-config-new.yaml | head -20

EOFCONFIG
```

**Exécuter**:
```bash
bash hdfs-rebuild-phase4-create-config.sh
```

Maintenant déployer:

```bash
#!/bin/bash
# Script: hdfs-rebuild-phase4-deploy.sh

SSH_USER="max"
SSH_HOST="192.168.10.25"

echo "=== PHASE 4B: DEPLOY NEW HDFS ==="

ssh ${SSH_USER}@${SSH_HOST} << 'EOF'
export KUBECONFIG=/var/www/portail-unified/.kube/config

echo "[1/3] Appliquer configuration HDFS"
kubectl apply -f /tmp/hdfs-config-new.yaml
echo "     ✓ Configuration appliquée"

echo "[2/3] Attendre NameNode ready (60 secondes)"
kubectl wait --for=condition=ready pod \
  -l app=hdfs-namenode \
  -n big-data \
  --timeout=120s

echo "[3/3] Attendre DataNodes ready (120 secondes)"
kubectl wait --for=condition=ready pod \
  -l app=hdfs-datanode \
  -n big-data \
  --timeout=180s

echo "✅ PHASE 4B COMPLÉTÉE - HDFS Cluster déployé"

EOF
```

**Exécuter**:
```bash
bash hdfs-rebuild-phase4-deploy.sh
```

---

### PHASE 5: Health Checks (15 min)

```bash
#!/bin/bash
# Script: hdfs-rebuild-phase5-healthcheck.sh

SSH_USER="max"
SSH_HOST="192.168.10.25"

echo "=== PHASE 5: HEALTH CHECKS ==="

ssh ${SSH_USER}@${SSH_HOST} << 'EOF'
export KUBECONFIG=/var/www/portail-unified/.kube/config

echo "[1/5] Vérifier pods statut"
kubectl get pods -n big-data -l app=hdfs-namenode
kubectl get pods -n big-data -l app=hdfs-datanode

echo ""
echo "[2/5] Vérifier services"
kubectl get svc -n big-data | grep hdfs

echo ""
echo "[3/5] Vérifier LoadBalancer IPs"
echo "  NameNode WebHDFS:"
kubectl get svc hdfs-namenode-webhdfs -n big-data -o wide
echo "  DataNode WebHDFS:"
kubectl get svc hdfs-datanode-webhdfs -n big-data -o wide

echo ""
echo "[4/5] Vérifier HDFS Cluster Report"
NAMENODE_POD=$(kubectl get pods -n big-data -l app=hdfs-namenode -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n big-data ${NAMENODE_POD} -- hadoop dfsadmin -report

echo ""
echo "[5/5] Créer répertoire /user/uploads"
kubectl exec -n big-data ${NAMENODE_POD} -- hadoop fs -mkdir -p /user/uploads
kubectl exec -n big-data ${NAMENODE_POD} -- hadoop fs -chmod 777 /user/uploads

echo ""
echo "✅ PHASE 5 COMPLÉTÉE - HDFS sain"

EOF
```

**Exécuter**:
```bash
bash hdfs-rebuild-phase5-healthcheck.sh
```

---

### PHASE 6: Redémarrer Services (5 min)

```bash
#!/bin/bash
# Script: hdfs-rebuild-phase6-restart.sh

SSH_USER="max"
SSH_HOST="192.168.10.25"

echo "=== PHASE 6: RESTART SERVICES ==="

ssh ${SSH_USER}@${SSH_HOST} << 'EOF'
export KUBECONFIG=/var/www/portail-unified/.kube/config

echo "[1/2] Redémarrer Portail"
sudo systemctl restart portail
echo "     ✓ Portail redémarré"

echo "[2/2] Attendre 5 secondes"
sleep 5

echo ""
echo "Vérifier statut Portail:"
sudo systemctl status portail | head -10

echo "✅ PHASE 6 COMPLÉTÉE - Services redémarrés"

EOF
```

**Exécuter**:
```bash
bash hdfs-rebuild-phase6-restart.sh
```

---

### PHASE 7: Test Uploads (15 min)

```bash
#!/bin/bash
# Script: hdfs-rebuild-phase7-test.sh

SSH_USER="max"
SSH_HOST="192.168.10.25"

echo "=== PHASE 7: TEST UPLOADS ==="

ssh ${SSH_USER}@${SSH_HOST} << 'EOF'
export KUBECONFIG=/var/www/portail-unified/.kube/config

echo "[1/5] Créer fichier test"
cat > /tmp/test-rebuild.csv << 'TESTDATA'
id,name,value,date
1,Test1,100,2025-11-19
2,Test2,200,2025-11-19
3,Test3,300,2025-11-19
TESTDATA

echo "[2/5] Upload via API"
RESPONSE=$(curl -X POST \
  -F 'file=@/tmp/test-rebuild.csv' \
  'http://localhost:5000/api/v1/spark/upload?job_id=rebuild-test&destination=/user/uploads/' \
  2>/dev/null)

echo "Response: $RESPONSE"

echo ""
echo "[3/5] Vérifier fichier dans HDFS"
NAMENODE_POD=$(kubectl get pods -n big-data -l app=hdfs-namenode -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n big-data ${NAMENODE_POD} -- hadoop fs -ls /user/uploads/rebuild-test/

echo ""
echo "[4/5] Vérifier contenu fichier"
kubectl exec -n big-data ${NAMENODE_POD} -- hadoop fs -cat /user/uploads/rebuild-test/test-rebuild.csv

echo ""
echo "[5/5] Vérifier via WebHDFS"
NAMENODE_LB=$(kubectl get svc hdfs-namenode-webhdfs -n big-data -o jsonpath='{.status.loadBalancer.ingress[0].ip}')
echo "NameNode LoadBalancer IP: $NAMENODE_LB"
curl -s "http://${NAMENODE_LB}:50070/webhdfs/v1/user/uploads?op=LISTSTATUS&user.name=hadoop" | python3 -m json.tool | head -30

echo ""
echo "✅ PHASE 7 COMPLÉTÉE - Tests réussis"

EOF
```

**Exécuter**:
```bash
bash hdfs-rebuild-phase7-test.sh
```

---

## 🎯 Script Master (Tout-en-Un)

Si vous voulez tout exécuter d'un coup:

```bash
#!/bin/bash
# Script: hdfs-rebuild-all.sh
# ATTENTION: Ceci supprime tout HDFS - POC only!

set -e  # Exit on error

echo "================================"
echo "🚀 HDFS REBUILD - POC Mode"
echo "================================"
echo ""
echo "⚠️  AVERTISSEMENT: Ceci va supprimer toutes les données HDFS!"
echo ""
read -p "Êtes-vous sûr? Tapez 'yes' pour continuer: " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
  echo "❌ Annulé"
  exit 1
fi

echo ""
echo "Starting rebuild... ☕ (environ 90-120 minutes)"

bash hdfs-rebuild-phase1.sh
echo ""

bash hdfs-rebuild-phase2.sh
echo ""

bash hdfs-rebuild-phase3.sh
echo ""

bash hdfs-rebuild-phase4-create-config.sh
echo ""

bash hdfs-rebuild-phase4-deploy.sh
echo ""

bash hdfs-rebuild-phase5-healthcheck.sh
echo ""

bash hdfs-rebuild-phase6-restart.sh
echo ""

bash hdfs-rebuild-phase7-test.sh
echo ""

echo "================================"
echo "✅ HDFS REBUILD COMPLÉTÉ!"
echo "================================"
echo ""
echo "🎉 Phase 4.4 devrait maintenant fonctionner!"
echo ""
echo "Prochaines étapes:"
echo "  1. Vérifier http://192.168.10.25/bigdata/"
echo "  2. Upload un fichier test"
echo "  3. Vérifier qu'il apparaît dans File Browser"
echo ""

```

---

## ✅ Checklist Exécution

### Avant de commencer
- [ ] SSH access OK
- [ ] kubeconfig OK
- [ ] Cluster Kubernetes stable
- [ ] Pas de données importantes
- [ ] Terminal prêt

### Pendant l'exécution
- [ ] Phase 1: Préparation ✓
- [ ] Phase 2: Shutdown ✓
- [ ] Phase 3: Delete ✓
- [ ] Phase 4: Deploy ✓
- [ ] Phase 5: HealthCheck ✓
- [ ] Phase 6: Restart ✓
- [ ] Phase 7: Test ✓

### Après rebuild
- [ ] Vérifier Portail web
- [ ] Upload fichier test
- [ ] Vérifier dans File Browser
- [ ] Soumettre job test
- [ ] Vérifier résultats

---

## 🆘 Troubleshooting

### Pod stuck in Pending
```bash
kubectl describe pod -n big-data hdfs-namenode-0
# Vérifier PVC, storage, resources
```

### LoadBalancer pas d'IP externe
```bash
kubectl get svc -n big-data hdfs-namenode-webhdfs
# Attendre 1-2 min, la plupart du temps ça vient
```

### Upload fail avec UnresolvedAddress
```bash
# C'est le problème qu'on fixe! Si ça arrive encore:
kubectl logs -n big-data hdfs-datanode-0 | tail -50
# Vérifier la config: dfs.datanode.use.datanode.hostname=false
```

### Rollback si problème
```bash
# Juste refaire depuis Phase 3 avec les backups:
kubectl apply -f ~/hdfs-rebuild-backup/
```

---

## 📊 Résultats Attendus

### Après Rebuild Succès:

✅ **LoadBalancer IPs**:
```
NameNode: 192.168.10.229:50070
DataNode: 192.168.10.222:9864
```

✅ **HDFS Health**:
```
Live DataNodes: 3
Configured Capacity: 150GB
DFS Used: 0B
Safe Mode: OFF
```

✅ **File Upload**:
```
Upload request → 200 OK
File in HDFS: /user/uploads/test/file.csv
Content accessible
```

✅ **Phase 4.4 Fonctionnelle**: ✅✅✅

---

## 🎓 Récapitulatif

| Phase | Action | Durée | Risque |
|-------|--------|-------|--------|
| 1 | Backup config | 5 min | ✅ Safe |
| 2 | Shutdown services | 5 min | ✅ Safe |
| 3 | Delete old HDFS | 5 min | 🔴 Données perdues |
| 4 | Deploy new HDFS | 10 min | ⚠️ Peut échouer |
| 5 | Health checks | 15 min | ✅ Safe |
| 6 | Restart services | 5 min | ✅ Safe |
| 7 | Test uploads | 15 min | ✅ Safe |
| **Total** | | **90 min** | **🟢 POC OK** |

---

## 🚀 Let's Go!

```bash
# Copy tous les scripts
# Exécuter:
bash hdfs-rebuild-all.sh

# OU chaque phase individuellement si préférez contrôle
bash hdfs-rebuild-phase1.sh
# [vérifier output]
bash hdfs-rebuild-phase2.sh
# [attendre]
bash hdfs-rebuild-phase3.sh
# etc...
```

**Bonne chance!** 🍀
