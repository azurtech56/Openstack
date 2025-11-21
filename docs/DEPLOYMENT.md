# 🚀 Guide de Déploiement - POC BITS v2.0

**Tous les scénarios de déploiement**

---

## 📋 Table des Matières

1. [Prérequis](#prérequis)
2. [Déploiement Complet (Phase 1-3b)](#déploiement-complet)
3. [Déploiement par Phase](#déploiement-par-phase)
4. [Synchronisation des Changements](#synchronisation-des-changements)
5. [Post-Déploiement](#post-déploiement)

---

## ✅ Prérequis

### Infrastructure Requise

```
┌─────────────────────────────────────────────────┐
│ Serveur Portail                                 │
├─────────────────────────────────────────────────┤
│ • IP: 192.168.10.25                            │
│ • OS: Debian 13                                │
│ • CPU: 4+ cores                                │
│ • RAM: 8GB+                                    │
│ • Stockage: 50GB+                              │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│ Controller OpenStack                            │
├─────────────────────────────────────────────────┤
│ • IP: 192.168.10.20                            │
│ • Services: Keystone, Nova, Glance, Neutron   │
│ • Status: Opérationnel                         │
└─────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────┐
│ Kubernetes Cluster                              │
├─────────────────────────────────────────────────┤
│ • IPs: 192.168.10.50+                         │
│ • Version: 1.20+                               │
│ • kubeconfig: accessible                       │
└─────────────────────────────────────────────────┘
```

### Accès Requis

```bash
# SSH access à tous les serveurs
ssh max@192.168.10.25      # Portail
ssh ubuntu@192.168.10.20   # OpenStack Controller

# Kubernetes access
kubectl config view         # Vérifier kubeconfig
kubectl get nodes          # Vérifier cluster
```

### Outils Locaux Nécessaires

```bash
# Pour développement local
python3 --version          # Python 3.8+
pip3 install -r requirements.txt

# Pour déploiement
openssh-client             # SSH client
git                        # Version control
curl                       # HTTP client
```

---

## 🚀 Déploiement Complet

### Option A: Script Automatisé (Recommandé)

```bash
cd d:\Documents\devs\Openstack\poc-bits

# Vérifier les prérequis
bash scripts/utils/test-cloud-init-ssh.sh

# Déployer Phase 1 (Infrastructure)
bash scripts/phase1/DEPLOY-PHASE1.sh

# Attendre ~15 minutes
sleep 900

# Déployer Phase 2 (Portail)
bash scripts/phase2/DEPLOY-PHASE2.sh

# Attendre ~5 minutes
sleep 300

# Déployer Phase 3b (Kubernetes Database)
bash scripts/phase3/DEPLOY-PHASE3B-KUBERNETES-DATABASE.sh

# Vérifier le statut
curl http://192.168.10.25/
```

### Option B: Déploiement Manuel Pas à Pas

Voir section [Déploiement par Phase](#déploiement-par-phase) ci-dessous.

---

## 🔧 Déploiement par Phase

### Phase 1: Infrastructure OpenStack

**Objectif**: Préparer les nœuds et configurer OpenStack

**Durée**: 15-20 minutes

```bash
cd poc-bits
bash scripts/phase1/DEPLOY-PHASE1.sh
```

**Qu'est-ce qui se passe:**
1. Met à jour tous les paquets (apt update/upgrade)
2. Installe les dépendances OpenStack
3. Configure le contrôleur OpenStack
4. Configure les nœuds de calcul
5. Configure les réseaux (Neutron)
6. Valide le setup

**Vérifier:**
```bash
# SSH sur le contrôleur
ssh ubuntu@192.168.10.20

# Vérifier les services OpenStack
systemctl status openstack-nova-api
systemctl status openstack-glance-api
systemctl status openstack-neutron-server
systemctl status openstack-keystone

# Lister les images disponibles
glance image-list

# Lister les réseaux
openstack network list
```

---

### Phase 2: Portail Flask

**Objectif**: Déployer l'application web Flask

**Durée**: 5-10 minutes

```bash
bash scripts/phase2/DEPLOY-PHASE2.sh
```

**Qu'est-ce qui se passe:**
1. Configure 192.168.10.25 (Portail) sur Debian 13
2. Installe Python, Flask, dépendances
3. Clone le code du portail
4. Configure Gunicorn + Nginx
5. Crée SQLite database (vms.db)
6. Démarre les services
7. Valide l'accès web

**Vérifier:**
```bash
# SSH sur le portail
ssh max@192.168.10.25

# Vérifier le service
sudo systemctl status portail.service

# Voir les logs
sudo journalctl -u portail.service -f

# Tester les endpoints
curl http://localhost/api/vm/list
```

**Accéder au Portail:**
```
URL: http://192.168.10.25
Tous les endpoints sont accessibles sans authentification
```

---

### Phase 3b: Kubernetes Database

**Objectif**: Provisioner des bases de données sur Kubernetes

**Durée**: 5 minutes

```bash
bash scripts/phase3/DEPLOY-PHASE3B-KUBERNETES-DATABASE.sh
```

**Qu'est-ce qui se passe:**
1. Crée le namespace Kubernetes
2. Configure les RBAC (permissions)
3. Installe les manifests MariaDB et PostgreSQL
4. Configure les volumes persistants
5. Crée les services de base de données
6. Valide l'accès

**Vérifier:**
```bash
# Lister les déploiements
kubectl get deployments -n default

# Voir les pods
kubectl get pods -n default

# Voir les services
kubectl get services -n default

# Tester la connexion MariaDB
kubectl run -it --image=mariadb:latest --rm --restart=Never -- \
  mysql -h mariadb-0.default.svc.cluster.local -u root -p

# Tester via l'API Portail
curl http://192.168.10.25/api/database/list-kubernetes
```

---

## 🔄 Synchronisation des Changements

Après avoir modifié le code localement, synchroniser avec le serveur:

### Via Script Automatisé

```bash
# Depuis le répertoire poc-bits
bash scripts/SYNC-TO-SERVER.sh
```

**Qu'il fait:**
1. Compile les fichiers Python
2. Valide la syntaxe
3. Copie les changements vers le serveur
4. Redémarre le service Portail
5. Vérifie l'accès

### Manuellement

```bash
# 1. Copier les fichiers
scp -r portail/managers/* max@192.168.10.25:/tmp/

# 2. Installer les changements
ssh max@192.168.10.25 << 'EOF'
cd /var/www/portail-unified
cp /tmp/*.py portail/managers/
find . -name "__pycache__" -type d -exec rm -rf {} +
EOF

# 3. Redémarrer
ssh max@192.168.10.25 "sudo systemctl restart portail.service"

# 4. Vérifier
curl http://192.168.10.25/api/vm/list
```

---

## ✅ Post-Déploiement

### 1. Vérifications Initiales

```bash
# ✅ Portail accessible
curl -I http://192.168.10.25/
# Status: 200 OK

# ✅ API OpenStack fonctionne
curl http://192.168.10.25/api/vm/list | jq .
# Status: success

# ✅ Kubernetes accessible
curl http://192.168.10.25/api/database/list-kubernetes | jq .
# Status: success
```

### 2. Créer un Test

#### Tester VM OpenStack

```bash
curl -X POST http://192.168.10.25/api/vm/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test-vm",
    "image": "Ubuntu 22.04",
    "flavor": "m1.small",
    "network": "private",
    "key_name": "mykey"
  }' | jq .
```

#### Tester Conteneur Docker

```bash
curl -X POST http://192.168.10.25/api/docker/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test-nginx",
    "image": "nginx:latest",
    "ports": "80:8080"
  }' | jq .
```

#### Tester Base de Données Kubernetes

```bash
curl -X POST http://192.168.10.25/api/database/deploy-kubernetes \
  -H "Content-Type: application/json" \
  -d '{
    "name": "test-mariadb",
    "database_type": "mariadb",
    "root_password": "secret123",
    "storage_size": "5Gi"
  }' | jq .
```

### 3. Vérifier les Services

```bash
# Portail Web
ssh max@192.168.10.25 "sudo systemctl status portail.service"

# OpenStack
ssh ubuntu@192.168.10.20 "sudo systemctl status openstack-nova-api"

# Kubernetes
kubectl get nodes
kubectl get pods --all-namespaces
```

### 4. Configurer les Backups

```bash
# Sauvegarder la DB SQLite
ssh max@192.168.10.25 << 'EOF'
cd /var/www/portail-unified
tar czf backups/vms-db-$(date +%Y%m%d).tar.gz data/vms.db
EOF

# Sauvegarder les configurations Kubernetes
kubectl get all --all-namespaces -o yaml > k8s-backup.yaml
```

### 5. Configurer le Monitoring

```bash
# Voir les logs en temps réel
ssh max@192.168.10.25 "sudo journalctl -u portail.service -f"

# Configurer la rotation des logs
ssh max@192.168.10.25 "sudo nano /etc/logrotate.d/portail"
```

---

## 🐛 Troubleshooting

### Portail n'est pas accessible

```bash
# 1. Vérifier le service
ssh max@192.168.10.25 "sudo systemctl status portail.service"

# 2. Voir les erreurs
ssh max@192.168.10.25 "sudo journalctl -u portail.service -n 50"

# 3. Vérifier Nginx
ssh max@192.168.10.25 "sudo systemctl status nginx"
ssh max@192.168.10.25 "sudo nginx -t"

# 4. Vérifier la connectivité
ping 192.168.10.25
curl http://192.168.10.25/
```

### API OpenStack ne répond pas

```bash
# Vérifier le service
ssh ubuntu@192.168.10.20 "sudo systemctl status openstack-nova-api"

# Voir les erreurs
ssh ubuntu@192.168.10.20 "sudo journalctl -u openstack-nova-api -n 50"

# Tester la connexion
curl -H "X-Auth-Token: $TOKEN" http://192.168.10.20:8774/v2.1/servers
```

### Kubernetes n'est pas accessible

```bash
# Vérifier le kubeconfig
cat ~/.kube/config

# Tester la connexion
kubectl cluster-info
kubectl get nodes

# Voir les ressources
kubectl get all --all-namespaces
```

---

## 📊 Checklist Post-Déploiement

- [ ] Portail accessible (http://192.168.10.25/)
- [ ] API OpenStack répond
- [ ] API Kubernetes répond
- [ ] Créer une VM de test
- [ ] Créer un conteneur Docker de test
- [ ] Créer une DB Kubernetes de test
- [ ] Backups configurés
- [ ] Monitoring en place
- [ ] Documentations mises à jour
- [ ] Logs valides

---

## 🔐 Sécurité Post-Déploiement

⚠️ **IMPORTANT**: C'est actuellement une configuration de DEV/TEST

**À faire avant production:**

```bash
# 1. Changer tous les mots de passe
# OpenStack admin password
# Kubernetes service account token
# Database root passwords

# 2. Activer HTTPS
ssh max@192.168.10.25 << 'EOF'
sudo certbot certonly --standalone -d 192.168.10.25
sudo nano /etc/nginx/sites-available/portail
# Ajouter les certificats SSL
EOF

# 3. Mettre en place l'authentification
# Implémenter JWT ou OAuth2

# 4. Ajouter un firewall
sudo ufw enable
sudo ufw allow 80
sudo ufw allow 443

# 5. Activer les logs d'audit
# Configurer Elasticsearch + Kibana
```

---

## 🚀 Rollback

Si quelque chose se passe mal:

```bash
# Arrêter le service
ssh max@192.168.10.25 "sudo systemctl stop portail.service"

# Restaurer la sauvegarde
ssh max@192.168.10.25 << 'EOF'
cd /var/www/portail-unified
cp -r portail.backup/* portail/
find . -name "__pycache__" -type d -exec rm -rf {} +
EOF

# Redémarrer
ssh max@192.168.10.25 "sudo systemctl start portail.service"

# Vérifier
curl http://192.168.10.25/
```

---

## 📝 Prochaines Étapes Recommandées

1. **Haute Disponibilité**
   - Déployer plusieurs instances Flask
   - Mettre en place un load balancer

2. **Persistance**
   - Migrer SQLite vers PostgreSQL
   - Implémenter des backups automatiques

3. **Performance**
   - Ajouter Redis pour le cache
   - Ajouter Celery pour les jobs async

4. **Monitoring & Logging**
   - Prometheus + Grafana pour les métriques
   - ELK Stack pour les logs centralisés
   - AlertManager pour les alertes

5. **Sécurité**
   - Implémenter l'authentification
   - HTTPS avec certificats valides
   - RBAC pour les utilisateurs
   - Audit logging

---

**Dernière mise à jour**: 21 Novembre 2025
**Version**: 2.0 (Phase 3b)
