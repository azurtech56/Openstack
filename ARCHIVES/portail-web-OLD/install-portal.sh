#!/bin/bash
#
# Script d'installation du portail web OpenStack
# À exécuter sur la VM Debian 13 du portail
#
# Prérequis:
# - VM Debian 13 avec 2 vCPUs, 2 GB RAM, 20 GB disque
# - Accès réseau vers le contrôleur OpenStack (192.168.10.20)
#

set -e

echo "=========================================="
echo "Installation du Portail Web OpenStack"
echo "=========================================="
echo ""

# Vérifier si on est root
if [ "$EUID" -ne 0 ]; then
    echo "ERREUR: Ce script doit être exécuté en tant que root"
    exit 1
fi

# Configuration
CONTROLLER_IP="${CONTROLLER_IP:-192.168.10.20}"
ADMIN_USER="${ADMIN_USER:-admin}"
ADMIN_PASS="${ADMIN_PASS:-Xazerty1}"
PROJECT_NAME="${PROJECT_NAME:-admin}"
DOMAIN_NAME="${DOMAIN_NAME:-Default}"

INSTALL_DIR="/var/www/portail"
DATA_DIR="$INSTALL_DIR/data"
LOG_DIR="/var/log/portail"

echo "[1/8] Mise à jour du système"
echo "=========================================="
apt update
apt upgrade -y

echo ""
echo "[2/8] Installation des dépendances"
echo "=========================================="
apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    nginx \
    sqlite3 \
    curl \
    git

echo ""
echo "[3/8] Installation d'OpenStack CLI"
echo "=========================================="
# Debian 13 utilise PEP 668 - installer via apt au lieu de pip
apt install -y python3-openstackclient

echo ""
echo "[4/8] Création des répertoires"
echo "=========================================="
mkdir -p $INSTALL_DIR
mkdir -p $DATA_DIR
mkdir -p $LOG_DIR

echo ""
echo "[5/8] Copie des fichiers du portail"
echo "=========================================="
# Créer la structure
mkdir -p $INSTALL_DIR/backend
mkdir -p $INSTALL_DIR/templates

# Copier les fichiers (à adapter selon votre méthode de déploiement)
if [ -f "./backend/app.py" ]; then
    cp ./backend/app.py $INSTALL_DIR/backend/
    cp ./templates/index.html $INSTALL_DIR/templates/
    echo "Fichiers copiés depuis le répertoire courant"
else
    echo "ATTENTION: Fichiers backend/app.py et templates/index.html non trouvés"
    echo "Vous devrez les copier manuellement dans:"
    echo "  - $INSTALL_DIR/backend/app.py"
    echo "  - $INSTALL_DIR/templates/index.html"
fi

echo ""
echo "[6/8] Installation des dépendances Python"
echo "=========================================="
cd $INSTALL_DIR
python3 -m venv venv
source venv/bin/activate
pip install flask flask-cors gunicorn

echo ""
echo "[7/8] Configuration de Gunicorn et Systemd"
echo "=========================================="

# Créer le fichier de configuration Gunicorn
cat > /etc/systemd/system/portail.service << EOF
[Unit]
Description=Portail Web OpenStack
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
Environment="OS_AUTH_URL=http://$CONTROLLER_IP:5000/v3"
Environment="OS_USERNAME=$ADMIN_USER"
Environment="OS_PASSWORD=$ADMIN_PASS"
Environment="OS_PROJECT_NAME=$PROJECT_NAME"
Environment="OS_USER_DOMAIN_NAME=$DOMAIN_NAME"
Environment="OS_PROJECT_DOMAIN_NAME=$DOMAIN_NAME"
ExecStart=$INSTALL_DIR/venv/bin/gunicorn --workers 3 --bind 127.0.0.1:5000 backend.app:app
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Ajuster les permissions
chown -R www-data:www-data $INSTALL_DIR
chown -R www-data:www-data $LOG_DIR

echo ""
echo "[8/8] Configuration de Nginx"
echo "=========================================="

# Créer la configuration Nginx
cat > /etc/nginx/sites-available/portail << 'EOF'
server {
    listen 80;
    server_name _;

    access_log /var/log/portail/nginx-access.log;
    error_log /var/log/portail/nginx-error.log;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static {
        alias /var/www/portail/static;
        expires 30d;
    }
}
EOF

# Activer le site
ln -sf /etc/nginx/sites-available/portail /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# Tester la configuration
nginx -t

echo ""
echo "=========================================="
echo "Démarrage des services"
echo "=========================================="

systemctl daemon-reload
systemctl enable portail
systemctl start portail
systemctl restart nginx

echo ""
echo "=========================================="
echo "Installation terminée!"
echo "=========================================="
echo ""
echo "Le portail est maintenant accessible sur:"
echo "  http://$(hostname -I | awk '{print $1}')"
echo ""
echo "Vérifier l'état des services:"
echo "  systemctl status portail"
echo "  systemctl status nginx"
echo ""
echo "Logs du portail:"
echo "  journalctl -u portail -f"
echo "  tail -f $LOG_DIR/nginx-access.log"
echo ""
echo "Configuration OpenStack utilisée:"
echo "  Controller: $CONTROLLER_IP"
echo "  User: $ADMIN_USER"
echo "  Project: $PROJECT_NAME"
echo ""
