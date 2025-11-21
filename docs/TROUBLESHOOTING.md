# 🐛 Guide de Dépannage - POC BITS v2.0

**Solutions pour les problèmes courants**

---

## 📋 Table des Matières

1. [Problèmes Portail](#problèmes-portail)
2. [Problèmes OpenStack](#problèmes-openstack)
3. [Problèmes Kubernetes](#problèmes-kubernetes)
4. [Problèmes Docker](#problèmes-docker)
5. [Problèmes de Connectivité](#problèmes-de-connectivité)
6. [Logs et Debugging](#logs-et-debugging)

---

## 🌐 Problèmes Portail

### Le portail ne démarre pas

**Symptôme:**
```
HTTP 502 Bad Gateway / Connection refused
```

**Solutions:**

```bash
# 1. Vérifier le service
ssh max@192.168.10.25
sudo systemctl status portail.service

# 2. Voir les erreurs complètes
sudo journalctl -u portail.service -n 100

# 3. Vérifier les logs Gunicorn
tail -100 /var/log/portail/gunicorn.log

# 4. Vérifier la syntaxe Python
python3 -m py_compile /var/www/portail-unified/portail/app.py

# 5. Redémarrer les services
sudo systemctl restart portail.service
sudo systemctl restart nginx
```

---

### Le portail charge lentement

**Symptômes:**
- Chargement > 5 secondes
- Timeouts occasionnels

**Solutions:**

```bash
# 1. Vérifier les ressources système
ssh max@192.168.10.25
free -h                           # RAM disponible
df -h                             # Espace disque
top -n 1 | head -20              # Processus CPU

# 2. Nettoyer le cache Python
find /var/www/portail-unified -name "__pycache__" -type d -exec rm -rf {} +

# 3. Redémarrer l'app
sudo systemctl restart portail.service

# 4. Vérifier Nginx
sudo nginx -t
sudo systemctl restart nginx

# 5. Vérifier la BD SQLite
cd /var/www/portail-unified
sqlite3 data/vms.db "PRAGMA integrity_check;"
```

---

### L'API retourne des erreurs 500

**Symptôme:**
```json
{
  "error": "Internal Server Error",
  "code": 500
}
```

**Solutions:**

```bash
# 1. Voir les logs détaillés
ssh max@192.168.10.25
sudo journalctl -u portail.service -f

# 2. Vérifier les imports
cd /var/www/portail-unified
python3 << 'EOF'
try:
    from portail import app
    print("✅ App imports OK")
except Exception as e:
    print(f"❌ Import Error: {e}")
EOF

# 3. Vérifier les fichiers de configuration
cat /var/www/portail-unified/portail/config.py

# 4. Vérifier les permissions
ls -la /var/www/portail-unified/
ls -la /var/www/portail-unified/data/

# 5. Redémarrer avec logs
sudo systemctl restart portail.service
sudo journalctl -u portail.service -f | head -50
```

---

### Les changements de code ne prennent pas effet

**Symptôme:**
- Modifications locales non reflétées sur le serveur
- Ancienne version du code toujours active

**Solutions:**

```bash
# Option 1: Utiliser le script SYNC
cd ~/poc-bits
bash scripts/SYNC-TO-SERVER.sh

# Option 2: Manuel
# 1. Arrêter le service
ssh max@192.168.10.25 "sudo systemctl stop portail.service"

# 2. Copier les fichiers
scp -r portail/managers/* max@192.168.10.25:/tmp/
scp -r portail/templates/* max@192.168.10.25:/tmp/
scp portail/*.py max@192.168.10.25:/tmp/

# 3. Installer et nettoyer
ssh max@192.168.10.25 << 'EOF'
cd /var/www/portail-unified
cp /tmp/*.py portail/
cp -r /tmp/templates/* portail/templates/
find . -name "__pycache__" -type d -exec rm -rf {} +
find . -name "*.pyc" -delete
EOF

# 4. Redémarrer
ssh max@192.168.10.25 "sudo systemctl start portail.service"

# 5. Vérifier
curl http://192.168.10.25/api/vm/list
```

---

### L'API ne reconnaît pas les nouveaux endpoints

**Symptôme:**
```
404 Not Found - Endpoint does not exist
```

**Solutions:**

```bash
# 1. Vérifier que l'endpoint est défini
grep -r "route\|@app\|@blueprint" portail/

# 2. Vérifier que Flask reconnaît l'endpoint
curl -s http://192.168.10.25/ -I

# 3. Redémarrer l'application
ssh max@192.168.10.25 "sudo systemctl restart portail.service"

# 4. Vérifier les logs d'initialisation
ssh max@192.168.10.25 "sudo journalctl -u portail.service | grep -i 'route\|endpoint'"
```

---

## ☁️ Problèmes OpenStack

### OpenStack API ne répond pas

**Symptôme:**
```
Connection refused: 192.168.10.20:5000
```

**Solutions:**

```bash
# 1. Vérifier l'accès réseau
ping 192.168.10.20
ssh ubuntu@192.168.10.20

# 2. Vérifier les services OpenStack
ssh ubuntu@192.168.10.20 << 'EOF'
sudo systemctl status openstack-nova-api
sudo systemctl status openstack-keystone
sudo systemctl status openstack-glance-api
sudo systemctl status openstack-neutron-server
EOF

# 3. Vérifier les logs OpenStack
ssh ubuntu@192.168.10.20 << 'EOF'
sudo journalctl -u openstack-nova-api -n 50
sudo journalctl -u openstack-keystone -n 50
EOF

# 4. Redémarrer les services
ssh ubuntu@192.168.10.20 << 'EOF'
sudo systemctl restart openstack-nova-api
sudo systemctl restart openstack-keystone
sudo systemctl restart openstack-glance-api
EOF

# 5. Vérifier la connectivity
curl http://192.168.10.20:5000/v3
```

---

### Impossible de créer une VM

**Symptôme:**
```json
{
  "error": "Failed to create VM",
  "details": "quota exceeded / invalid flavor / image not found"
}
```

**Solutions:**

```bash
# 1. Vérifier les quotas OpenStack
ssh ubuntu@192.168.10.20 << 'EOF'
openstack quota show
openstack flavor list
openstack image list
EOF

# 2. Vérifier les réseaux disponibles
openstack network list
openstack subnet list

# 3. Vérifier les clés SSH
openstack keypair list

# 4. Créer une image/flavor/réseau manquants
openstack image create --file ubuntu-22.04.qcow2 --disk-format qcow2 \
  --container-format bare --public Ubuntu-22.04

# 5. Augmenter les quotas si nécessaire
openstack quota set --instances 50 admin

# 6. Tester une création manuelle
openstack server create --image "Ubuntu 22.04" --flavor m1.small \
  --network private --key-name mykey test-vm
```

---

### VM créée mais pas accessible

**Symptôme:**
- Portail dit "VM créée"
- Impossible de SSH/PING
- Pas d'IP assignée

**Solutions:**

```bash
# 1. Vérifier le statut dans OpenStack
ssh ubuntu@192.168.10.20
openstack server show <vm-id>

# 2. Vérifier l'IP assignée
openstack server list
openstack floating ip list

# 3. Vérifier les logs de la VM
openstack console log show <vm-id> | tail -100

# 4. Vérifier les règles de sécurité
openstack security group list
openstack security group rule list

# 5. Ajouter des règles si nécessaire
openstack security group rule create --protocol tcp --dst-port 22 \
  --remote-ip 0.0.0.0/0 default
```

---

## 🐳 Problèmes Kubernetes

### Kubernetes n'est pas accessible

**Symptôme:**
```
Failed to get API: Connection refused / Authentication error
```

**Solutions:**

```bash
# 1. Vérifier le kubeconfig
kubectl config view
echo $KUBECONFIG

# 2. Tester la connexion
kubectl cluster-info
kubectl get nodes
kubectl get pods

# 3. Vérifier les logs kubelet
ssh k8s-node << 'EOF'
sudo journalctl -u kubelet -n 50
EOF

# 4. Vérifier les certificats
kubectl get csr
kubectl certificate approve <csr-name>

# 5. Copier le kubeconfig sur le portail
ssh max@192.168.10.25 << 'EOF'
mkdir -p ~/.kube
# Copier config depuis master K8s
scp ubuntu@192.168.10.50:/etc/kubernetes/admin.conf ~/.kube/config
EOF
```

---

### Base de données Kubernetes ne démarre pas

**Symptôme:**
```
Pod stuck in "Pending" or "CrashLoopBackOff"
```

**Solutions:**

```bash
# 1. Vérifier le statut du pod
kubectl get pods
kubectl describe pod mariadb-0

# 2. Voir les logs
kubectl logs mariadb-0
kubectl logs mariadb-0 --previous

# 3. Vérifier les ressources
kubectl describe nodes
free -h

# 4. Vérifier les PVC (Persistent Volume Claims)
kubectl get pvc
kubectl describe pvc mariadb-pvc

# 5. Supprimer et recréer
kubectl delete deployment mariadb
kubectl apply -f kubernetes/manifests/mariadb-deployment.yaml

# 6. Checker les erreurs de manifest
kubectl apply -f kubernetes/manifests/mariadb-deployment.yaml --dry-run=client
```

---

### Ne peut pas se connecter à la base de données

**Symptôme:**
```
Connection refused: mariadb-0.default.svc.cluster.local:3306
```

**Solutions:**

```bash
# 1. Vérifier que le pod tourne
kubectl get pods
kubectl get svc

# 2. Tester la connectivité du pod
kubectl exec -it mariadb-0 -- mysql -u root -p

# 3. Vérifier le service
kubectl describe service mariadb
kubectl get endpoints mariadb

# 4. Tester depuis un autre pod
kubectl run -it --image=mariadb:latest --rm --restart=Never -- \
  mysql -h mariadb-0.default.svc.cluster.local -u root -p

# 5. Vérifier les logs du pod
kubectl logs mariadb-0 | grep -i error

# 6. Vérifier la configuration
kubectl get configmap
kubectl describe configmap mariadb-config
```

---

## 🐳 Problèmes Docker

### Docker daemon ne répond pas

**Symptôme:**
```
Cannot connect to Docker daemon
```

**Solutions:**

```bash
# 1. Vérifier le daemon
docker ps
docker info

# 2. Vérifier le service
sudo systemctl status docker

# 3. Redémarrer Docker
sudo systemctl restart docker

# 4. Vérifier les logs
sudo journalctl -u docker -n 50

# 5. Vérifier les permissions
groups $USER
# Si docker n'est pas dans le groupe, ajouter:
sudo usermod -aG docker $USER
newgrp docker
```

---

### Conteneur ne démarre pas

**Symptôme:**
```
Container exits immediately / Error response from daemon
```

**Solutions:**

```bash
# 1. Voir les logs du conteneur
docker ps -a
docker logs <container-id>

# 2. Voir les détails
docker inspect <container-id>

# 3. Tester l'image manuellement
docker run -it <image> /bin/bash

# 4. Vérifier que l'image existe
docker images
docker pull <image>

# 5. Supprimer et recréer
docker rm <container-id>
docker rmi <image>
docker run -d --name myapp <image>
```

---

## 🌉 Problèmes de Connectivité

### Portail ne peut pas joindre OpenStack

**Symptôme:**
```
Failed to connect: OpenStack API unreachable
```

**Solutions:**

```bash
# 1. Depuis le portail, tester la connectivité
ssh max@192.168.10.25
ping 192.168.10.20
curl http://192.168.10.20:5000/

# 2. Vérifier la configuration réseau
route -n
ip addr show

# 3. Vérifier les pare-feu
sudo iptables -L -n

# 4. Vérifier les DNS
cat /etc/resolv.conf
nslookup 192.168.10.20

# 5. Tester une connexion OpenStack
source /etc/openstack/openrc
openstack server list
```

---

### Portail ne peut pas joindre Kubernetes

**Symptôme:**
```
Failed to connect: Kubernetes API unreachable
```

**Solutions:**

```bash
# 1. Tester la connectivité
ssh max@192.168.10.25
ping 192.168.10.50
curl -k https://192.168.10.50:6443

# 2. Vérifier le kubeconfig
cat ~/.kube/config

# 3. Vérifier les certificats
openssl x509 -in ~/.kube/client.crt -text -noout

# 4. Tester kubectl
kubectl cluster-info
kubectl auth can-i get pods

# 5. Copier le kubeconfig correct
scp ubuntu@192.168.10.50:/etc/kubernetes/admin.conf ~/.kube/config
chmod 600 ~/.kube/config
```

---

## 📊 Logs et Debugging

### Voir les logs du Portail

```bash
# Logs en temps réel
ssh max@192.168.10.25 "sudo journalctl -u portail.service -f"

# Logs des 100 dernières lignes
ssh max@192.168.10.25 "sudo journalctl -u portail.service -n 100"

# Logs avec timestamps
ssh max@192.168.10.25 "sudo journalctl -u portail.service --all"

# Logs d'une période spécifique
ssh max@192.168.10.25 "sudo journalctl -u portail.service --since '2025-11-21 10:00:00'"
```

---

### Activer le Mode Debug

```bash
# Dans la configuration Flask
ssh max@192.168.10.25
cat > /var/www/portail-unified/portail/config.py << 'EOF'
DEBUG = True          # ⚠️ Uniquement pour dev
LOGGING_LEVEL = 'DEBUG'
EOF

# Redémarrer
sudo systemctl restart portail.service

# Voir les logs détaillés
sudo journalctl -u portail.service -f
```

---

### Collecter les Infos pour Support

```bash
#!/bin/bash
# Créer un rapport diagnostic

echo "=== POC BITS Diagnostic Report ===" > diagnostic.txt
echo "Date: $(date)" >> diagnostic.txt

echo -e "\n=== Portail Status ===" >> diagnostic.txt
ssh max@192.168.10.25 "sudo systemctl status portail.service" >> diagnostic.txt

echo -e "\n=== Portail Logs (Last 50) ===" >> diagnostic.txt
ssh max@192.168.10.25 "sudo journalctl -u portail.service -n 50" >> diagnostic.txt

echo -e "\n=== OpenStack Status ===" >> diagnostic.txt
ssh ubuntu@192.168.10.20 "sudo systemctl status openstack-nova-api" >> diagnostic.txt

echo -e "\n=== Kubernetes Status ===" >> diagnostic.txt
kubectl get nodes >> diagnostic.txt

echo -e "\n=== Python Imports ===" >> diagnostic.txt
python3 -c "from portail import app; print('OK')" >> diagnostic.txt

# Partager le rapport
echo "Diagnostic saved to: diagnostic.txt"
```

---

## 🆘 Quand Demander de l'Aide

Fournir les infos suivantes:

1. **Logs détaillés** (Portail, OpenStack, K8s)
2. **Commandes exécutées** (curl, kubectl, etc.)
3. **Configuration** (IPs, versions, OS)
4. **Étapes pour reproduire** le problème
5. **Rapport diagnostic** (voir ci-dessus)

---

**Dernière mise à jour**: 21 Novembre 2025
**Version**: 2.0
