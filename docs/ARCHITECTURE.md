# 🏗️ Architecture Système - POC BITS v2.0

**Vue d'ensemble technique complète**

---

## 📊 Diagramme Global

```
                         ┌──────────────────────────┐
                         │   Utilisateur / Admin    │
                         │   (Navigateur Web)       │
                         └────────────┬─────────────┘
                                      │
                                      ↓
                    ┌─────────────────────────────────┐
                    │  PORTAIL WEB UNIFIÉ             │
                    │  192.168.10.25:80/443           │
                    │  ─────────────────────────────  │
                    │  • Flask Application            │
                    │  • Gunicorn WSGI Server         │
                    │  • Nginx Reverse Proxy          │
                    │  • SQLite Database (vms.db)     │
                    └────────┬──────────┬──────────┬──┘
                             │          │          │
              ┌──────────────┘          │          └──────────────┐
              │                         │                         │
              ↓                         ↓                         ↓
    ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
    │   OPENSTACK      │    │     DOCKER       │    │  KUBERNETES      │
    │   192.168.10.20  │    │   (Standalone)   │    │   Cluster        │
    │  ──────────────  │    │ ──────────────── │    │ ──────────────── │
    │ • Keystone       │    │ • Docker Engine  │    │ • API Server     │
    │ • Nova (VMs)     │    │ • Registry       │    │ • etcd           │
    │ • Glance (Images)│    │ • Networks       │    │ • kubelet        │
    │ • Neutron        │    │                  │    │ • Controller Mgr  │
    └──────────────────┘    └──────────────────┘    └──────────────────┘
           │                        │                        │
           ↓                        ↓                        ↓
    ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
    │  VMs Provisionées│    │ Conteneurs Docker│    │  Bases de Données│
    │ (Ubuntu 22.04)   │    │  (Images variées)│    │ • MariaDB        │
    │                  │    │                  │    │ • PostgreSQL     │
    │ • Web Servers    │    │ • Nginx          │    │ • Persistent Vol │
    │ • App Servers    │    │ • Database       │    │ • Services K8s   │
    │ • Storage        │    │ • Monitoring     │    │                  │
    └──────────────────┘    └──────────────────┘    └──────────────────┘
```

---

## 🔧 Composants Logiciels

### 1️⃣ PORTAIL WEB (Flask Application)

**Emplacement**: `poc-bits/portail/`

```
portail/
├── app.py                      # Point d'entrée Flask
├── config.py                   # Configuration (env variables, credentials)
│
├── managers/                   # Logique métier
│   ├── database_manager.py     # Gestion OpenStack DB
│   ├── docker_manager.py       # Gestion Docker
│   ├── kubernetes_database_provisioner.py  # Kubernetes DB provisioning
│   ├── hdfs_manager.py         # HDFS (Big Data)
│   ├── spark_job_manager.py    # Spark Jobs (Big Data)
│   ├── hdfs_upload_proxy.py    # WebHDFS Upload
│   └── result_download_manager.py # Téléchargement résultats
│
├── apis/                       # Endpoints API
│   └── spark_jobs_api.py       # API Spark Jobs
│
├── blueprints/                 # Modularisation Flask
│   └── bigdata_bp.py           # Blueprint Big Data
│
├── templates/                  # Pages HTML
│   ├── index.html              # Portail principal
│   ├── bigdata_dashboard.html  # Dashboard Big Data
│   └── database-tab.html       # Onglet Bases de Données
│
└── static/                     # Ressources statiques
    ├── css/
    │   ├── bigdata.css
    │   └── database-manager.css
    └── js/
        ├── api-client.js       # Client API
        ├── bigdata-dashboard.js
        └── database-manager.js
```

**Stack Technique:**
- **Framework**: Flask 2.x
- **Server**: Gunicorn + Nginx
- **Base de Données**: SQLite (vms.db)
- **Clients**: OpenStack SDK, Kubernetes Python Client, Docker SDK

---

### 2️⃣ OPENSTACK (Infrastructure VMs)

**Serveur**: 192.168.10.20:5000

**Services:**
- **Keystone** - Authentification (port 5000)
- **Nova** - Gestion des VMs
- **Glance** - Gestion des images
- **Neutron** - Gestion des réseaux

**Processus de Création de VM:**
```
1. Utilisateur remplit formulaire dans le portail
   ↓
2. Flask app appelle OpenStack API (nova.servers.create)
   ↓
3. Nova crée la VM (allocation resources)
   ↓
4. Glance injecte l'image (Ubuntu 22.04)
   ↓
5. Neutron configure les réseaux
   ↓
6. VM démarre et obtient une IP
   ↓
7. Portail affiche l'IP et le statut
```

**Données Stockées:**
- Liste des VMs dans `vms.db` (SQLite)
- Méta-données OpenStack

---

### 3️⃣ DOCKER (Conteneurs)

**Emplacement**: Standalone (peut être sur n'importe quel hôte)

**Services Gérés:**
- Docker Engine (daemon)
- Docker Registry
- Réseaux Docker personnalisés

**Processus de Création de Conteneur:**
```
1. Utilisateur sélectionne image et paramètres
   ↓
2. Flask app appelle Docker SDK
   ↓
3. Docker Engine pull l'image
   ↓
4. Docker crée et démarre le conteneur
   ↓
5. Ports et volumes configurés
   ↓
6. Portail affiche le statut et les logs
```

---

### 4️⃣ KUBERNETES (Bases de Données)

**Cluster**: 192.168.10.50+ (Master + Workers)

**Composants:**
- **API Server** - Interface de contrôle
- **etcd** - Base de données clé-valeur
- **Controller Manager** - Gestion des déploiements
- **kubelet** - Agent sur chaque nœud

**Processus de Déploiement BD:**
```
1. Utilisateur crée BD (MariaDB ou PostgreSQL)
   ↓
2. KubernetesDatabaseProvisioner génère manifests:
   ├─ Secret (stocke passwords)
   ├─ PersistentVolumeClaim (allocation stockage)
   ├─ Deployment (pod avec DB)
   └─ Service (accès réseau)
   ↓
3. API Server applique les manifests
   ↓
4. Controller Manager crée les pods
   ↓
5. kubelet démarre les conteneurs
   ↓
6. Service expose la BD via DNS
   ↓
7. Portail affiche connexion details
```

**Ressources Créées:**
- **MariaDB**: Deployment + Service (port 3306)
- **PostgreSQL**: Deployment + Service (port 5432)
- **PersistentVolume**: Stockage persistant (10Gi par défaut)

---

## 🔄 Flux de Communication

### 1. VM OpenStack

```
Navigateur → HTTP GET/POST → Nginx → Gunicorn (Flask)
                                          ↓
                                  database_manager.py
                                          ↓
                              OpenStack SDK (REST API)
                                          ↓
                              192.168.10.20:5000 (Keystone/Nova)
                                          ↓
                              Créer/Modifier/Supprimer VM
```

### 2. Conteneur Docker

```
Navigateur → HTTP GET/POST → Nginx → Gunicorn (Flask)
                                          ↓
                                  docker_manager.py
                                          ↓
                              Docker SDK
                                          ↓
                              Docker Engine (socket Unix ou TCP)
                                          ↓
                              Créer/Modifier/Supprimer conteneur
```

### 3. Base de Données Kubernetes

```
Navigateur → HTTP GET/POST → Nginx → Gunicorn (Flask)
                                          ↓
                      kubernetes_database_provisioner.py
                                          ↓
                      Kubernetes Python Client
                                          ↓
                      Kubernetes API (port 6443)
                                          ↓
                      Créer Secret → PVC → Deployment → Service
                                          ↓
                      MariaDB/PostgreSQL Pod démarre
```

---

## 📁 Structure de Fichiers en Production

```
/var/www/portail-unified/
├── portail/                       # Code Flask
│   ├── app.py
│   ├── config.py
│   ├── managers/
│   ├── templates/
│   └── static/
│
├── data/
│   └── vms.db                     # Base de données SQLite
│
├── .kube/
│   └── config                     # Kubeconfig pour accès K8s
│
├── logs/
│   └── portail.log               # Logs application
│
└── gunicorn.conf.py               # Configuration Gunicorn
```

---

## 🔐 Sécurité - Architecture Actuelle

⚠️ **ACTUELLEMENT**: Configuration de développement/test

**Points à sécuriser en production:**

1. **Authentification**
   - [ ] Implémenter JWT ou OAuth2
   - [ ] Valider chaque requête API
   - [ ] Gérer les sessions

2. **Chiffrement**
   - [ ] HTTPS avec certificat valide
   - [ ] Chiffrer les credentials en base
   - [ ] TLS pour la comm inter-services

3. **Autorisation**
   - [ ] Contrôle d'accès basé sur rôles (RBAC)
   - [ ] Limiter les permissions par utilisateur

4. **Audit**
   - [ ] Logs d'audit de toutes les opérations
   - [ ] Alertes sur actions critiques

5. **Secrets**
   - [ ] Utiliser Vault ou Kubernetes Secrets
   - [ ] Ne pas hardcoder les passwords
   - [ ] Rotations de clés régulières

---

## 🔌 Points d'Intégration

### Interfaces Externes

| Service | Protocol | Auth | Endpoint |
|---------|----------|------|----------|
| OpenStack Keystone | REST HTTP | Token | http://192.168.10.20:5000/v3 |
| Docker Engine | Unix Socket | - | /var/run/docker.sock |
| Kubernetes API | REST HTTPS | Bearer Token | https://192.168.10.50:6443 |

### Bases de Données Déployées

```
MariaDB sur K8s:      mariadb-0.default.svc.cluster.local:3306
PostgreSQL sur K8s:   postgresql-0.default.svc.cluster.local:5432
SQLite Portail:       /var/www/portail-unified/data/vms.db
```

---

## 🚀 Processus de Déploiement

```
Phase 1: Infrastructure OpenStack
  └─ Installe et configure OpenStack (Nova, Glance, Neutron, Keystone)
  └─ Prépare réseaux et images

Phase 2: Portail Flask
  └─ Déploie l'application Flask sur 192.168.10.25
  └─ Configure Gunicorn + Nginx
  └─ Crée SQLite database

Phase 3b: Kubernetes Database Provisioning
  └─ Configure accès Kubernetes (kubeconfig)
  └─ Installe KubernetesDatabaseProvisioner
  └─ Teste déploiement MariaDB et PostgreSQL
```

---

## 📊 Performances & Scaling

### Temps de Déploiement

| Ressource | Temps |
|-----------|-------|
| VM OpenStack | 2-3 minutes |
| Conteneur Docker | 10-30 secondes |
| BD Kubernetes | 10-30 secondes |

### Limitations Actuelles

- Single Flask instance (pas de haute disponibilité)
- SQLite (pas adapté pour multi-users)
- Pas de cache (Redis)
- Pas de queue (Celery) pour jobs longs

### Recommandations Scaling

1. **Haute Disponibilité**
   - Mehrere Flask instances
   - Load balancer (HAProxy, Nginx)

2. **Persistance**
   - Migrer de SQLite à PostgreSQL
   - Backups réguliers

3. **Performance**
   - Ajouter Redis pour le cache
   - Ajouter Celery pour les tasks async

4. **Monitoring**
   - Prometheus + Grafana
   - ELK Stack pour les logs

---

## 📝 Variables d'Environnement Critiques

```bash
# OpenStack
OS_AUTH_URL=http://192.168.10.20:5000/v3
OS_USERNAME=admin
OS_PASSWORD=***
OS_PROJECT_NAME=admin
OS_USER_DOMAIN_NAME=Default
OS_PROJECT_DOMAIN_NAME=Default

# Kubernetes
KUBECONFIG=/var/www/portail-unified/.kube/config
K8S_NAMESPACE=default

# Flask
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=***
```

---

**Dernière mise à jour**: 21 Novembre 2025
**Version**: 2.0 (Phase 3b)
