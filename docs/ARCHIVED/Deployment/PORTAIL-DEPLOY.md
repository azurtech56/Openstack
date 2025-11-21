# Déploiement du Portail Cloud Unifié

## 📋 Vue d'ensemble

Ce guide explique comment déployer le portail intégré OpenStack + Kubernetes sur votre infrastructure POC BITS.

**Architecture:**
```
┌─────────────────────────────────────┐
│   Portail Web (192.168.10.25)      │
│   Flask + Gunicorn + Nginx         │
└──────────┬──────────────────────────┘
           │
    ┌──────┴──────────────┐
    │                     │
    ▼                     ▼
OpenStack Yoga        Kubernetes 1.33
Controller            Master
192.168.10.20         192.168.10.30
```

---

## 🚀 Installation sur le portail existant

### Prérequis vérifiés

✅ Portail OpenStack fonctionnel sur 192.168.10.25
✅ Kubernetes déployé sur 192.168.10.30 (master) + workers
✅ Python 3.8+ disponible
✅ Accès SSH aux contrôleurs

### Étape 1: Préparer l'environnement

```bash
# Se connecter à la VM portail
ssh max@192.168.10.25

# Installer les dépendances système
sudo apt update
sudo apt install -y \
    python3-pip \
    python3-venv \
    git \
    curl

# Créer le répertoire du portail
sudo mkdir -p /var/www/portail-unified
sudo chown max:max /var/www/portail-unified
cd /var/www/portail-unified
```

### Étape 2: Cloner et configurer le projet

```bash
# Cloner le projet POC BITS
git clone <votre-repo> .
cd portail-kubernetes

# Créer un environnement virtuel
python3 -m venv venv
source venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt
```

### Étape 3: Configurer les variables d'environnement

```bash
# Copier le fichier d'exemple
cp .env.example .env

# Éditer la configuration
nano .env
```

**Adapter les valeurs:**
```env
# OpenStack
OS_AUTH_URL=http://controller:5000/v3
OS_USERNAME=admin
OS_PASSWORD=Xazerty1  # Votre mot de passe
OS_PROJECT_NAME=admin

# Kubernetes
KUBECONFIG=/home/max/.kube/config

# Database
DATABASE_PATH=/var/www/portail-unified/data/resources.db

# Flask
FLASK_ENV=production
SECRET_KEY=<générer une clé forte>
```

### Étape 4: Initialiser la base de données

```bash
# Créer le répertoire de données
mkdir -p data

# Initialiser la BD
python3 -c "from app import init_db; init_db()"

# Vérifier
ls -la data/
```

### Étape 5: Tester l'application

```bash
# Lancer le serveur de développement
python3 app.py

# Dans un autre terminal, tester
curl http://localhost:5000

# Arrêter avec Ctrl+C
```

---

## 🔧 Configuration Nginx (Reverse Proxy)

### Créer la configuration Nginx

```bash
sudo tee /etc/nginx/sites-available/portail-unified > /dev/null <<'EOF'
upstream portail {
    server 127.0.0.1:5000;
}

server {
    listen 80;
    server_name 192.168.10.25 portail.local;
    client_max_body_size 10M;

    location / {
        proxy_pass http://portail;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Cache les assets statiques
    location /static/ {
        alias /var/www/portail-unified/static/;
        expires 30d;
    }
}
EOF

# Activer le site
sudo ln -sf /etc/nginx/sites-available/portail-unified /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## 🎯 Configuration Systemd

### Créer le service systemd

```bash
sudo tee /etc/systemd/system/portail-unified.service > /dev/null <<'EOF'
[Unit]
Description=Portail Cloud Unifié - OpenStack + Kubernetes
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/var/www/portail-unified

# Environment
Environment="PATH=/var/www/portail-unified/venv/bin"
Environment="OS_AUTH_URL=http://controller:5000/v3"
Environment="OS_USERNAME=admin"
Environment="OS_PASSWORD=Xazerty1"
Environment="OS_PROJECT_NAME=admin"
Environment="KUBECONFIG=/home/max/.kube/config"
Environment="FLASK_ENV=production"

# Start command
ExecStart=/var/www/portail-unified/venv/bin/gunicorn \
    --workers 4 \
    --worker-class gevent \
    --bind 127.0.0.1:5000 \
    --timeout 120 \
    --access-logfile /var/log/portail/access.log \
    --error-logfile /var/log/portail/error.log \
    app:app

# Restart policy
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Créer le répertoire de logs
sudo mkdir -p /var/log/portail
sudo chown www-data:www-data /var/log/portail

# Activer et démarrer le service
sudo systemctl daemon-reload
sudo systemctl enable portail-unified
sudo systemctl start portail-unified

# Vérifier le statut
sudo systemctl status portail-unified
```

---

## ✅ Vérification de l'installation

### 1. Vérifier le service

```bash
sudo systemctl status portail-unified
sudo journalctl -u portail-unified -f  # Voir les logs en temps réel
```

### 2. Tester les connections

```bash
# Test OpenStack
curl -X GET http://192.168.10.25/api/vm/list

# Test Kubernetes
curl -X GET http://192.168.10.25/api/container/list

# Test dashboard
curl -X GET http://192.168.10.25/api/dashboard

# Test santé
curl -X GET http://192.168.10.25/api/health
```

### 3. Accéder au portail web

```
http://192.168.10.25
```

Vous devriez voir:
- Dashboard avec VMs et pods
- Onglets pour créer des VMs/conteneurs
- Tableau des ressources disponibles

---

## 🧪 Tests fonctionnels

### Test 1: Créer une VM

```bash
curl -X POST http://192.168.10.25/api/vm/create \
  -H "Content-Type: application/json" \
  -d '{
    "username": "debian",
    "vm_name": "test-unified-vm",
    "vm_password": "Test123!",
    "template": "medium"
  }'

# Vérifier via le portail
http://192.168.10.25 -> VMs tab
```

### Test 2: Déployer un conteneur

```bash
curl -X POST http://192.168.10.25/api/container/create \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "app_name": "test-unified-app",
    "image": "nginx:latest",
    "namespace": "poc",
    "replicas": 2
  }'

# Vérifier via le portail
http://192.168.10.25 -> Containers tab
```

### Test 3: Voir les ressources

```bash
# Via le portail
http://192.168.10.25 -> Resources tab

# Ou via API
curl http://192.168.10.25/api/dashboard
```

---

## 🔍 Troubleshooting

### Erreur: "Impossible de se connecter à OpenStack"

```bash
# Vérifier la configuration
cat /etc/systemd/system/portail-unified.service | grep OS_

# Tester manuellement
source /etc/systemd/system/portail-unified.service
openstack token issue

# Vérifier l'URL
curl -k https://controller:5000/v3
```

### Erreur: "Kubernetes unreachable"

```bash
# Vérifier kubeconfig
kubectl cluster-info

# Copier le fichier pour www-data
sudo cp /home/max/.kube/config /var/www/portail-unified/.kube/config
sudo chown www-data:www-data /var/www/portail-unified/.kube/config
sudo chmod 600 /var/www/portail-unified/.kube/config

# Mettre à jour .env
KUBECONFIG=/var/www/portail-unified/.kube/config
```

### Service ne démarre pas

```bash
# Voir les erreurs
sudo journalctl -u portail-unified -xe

# Tester manuellement
cd /var/www/portail-unified
source venv/bin/activate
python3 app.py
```

### Logs de Nginx

```bash
sudo tail -f /var/log/nginx/error.log
sudo tail -f /var/log/nginx/access.log
```

---

## 📊 Monitoring en production

### Vérifier le statut

```bash
# Service
sudo systemctl status portail-unified

# Logs
sudo tail -f /var/log/portail/error.log

# Ressources
sudo systemctl show portail-unified -p MemoryCurrent

# Connexions
sudo netstat -antp | grep 5000
```

### Health check

```bash
# Via API
curl http://192.168.10.25/api/health

# Résultat attendu
{
  "status": "ok",
  "openstack": "ok",
  "kubernetes": "ok",
  "timestamp": "2025-11-18T..."
}
```

---

## 🔐 Sécurité en production

### 1. HTTPS

```bash
# Générer un certificat (auto-signé pour POC)
sudo openssl req -x509 -newkey rsa:4096 -nodes \
    -out /etc/ssl/certs/portail.crt \
    -keyout /etc/ssl/private/portail.key \
    -days 365

# Configurer Nginx
sudo sed -i 's/listen 80/listen 443 ssl http2/' /etc/nginx/sites-available/portail-unified
# Ajouter ssl_certificate et ssl_certificate_key
```

### 2. Firewall

```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw deny 5000  # Bloquer Gunicorn directement
```

### 3. Permissions

```bash
# Restreindre les droits
sudo chown -R www-data:www-data /var/www/portail-unified
sudo chmod 750 /var/www/portail-unified
```

---

## 📈 Scalabilité

### Workers Gunicorn

Augmenter dans systemd:
```bash
ExecStart=/var/www/portail-unified/venv/bin/gunicorn \
    --workers 8  # Augmenter si charge élevée
    ...
```

### Load balancing avec HAProxy (optionnel)

```bash
# Déployer plusieurs instances du portail
# Configurer HAProxy pour load balance
# Utiliser une base de données partagée
```

---

## 🎉 Succès!

Une fois tous les tests réussis, votre **Portail Cloud Unifié** est prêt!

**Résumé de ce qui fonctionne:**
- ✅ Dashboard avec statistiques
- ✅ Créer des VMs OpenStack en ~30 sec
- ✅ Déployer des conteneurs K8s en ~10 sec
- ✅ Interface web moderne
- ✅ API REST complète
- ✅ Base de données pour tracking

---

**Prochaines étapes optionnelles:**
1. Ajouter Monitoring (Prometheus + Grafana)
2. Ajouter Logging (ELK Stack)
3. Configurer Backup automatique
4. Intégrer CI/CD (GitLab/Jenkins)

---

**Dernière mise à jour:** 18 novembre 2025
**Statut:** Production Ready
