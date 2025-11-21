#!/bin/bash
#
# Script de migration: Ancien portail OpenStack → Portail Unifié OpenStack + Kubernetes
# À exécuter sur 192.168.10.25 (VM Portail)
#
# Usage: sudo bash MIGRATION-PORTAIL.sh
#

set -e

echo "=========================================="
echo "Migration Portail OpenStack → Portail Unifié"
echo "=========================================="
echo ""
echo "⚠️  Ce script va:"
echo "1. Arrêter l'ancien portail OpenStack"
echo "2. Sauvegarder la base de données"
echo "3. Installer le nouveau portail unifié"
echo "4. Configurer et lancer le nouveau service"
echo ""
read -p "Êtes-vous sûr? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Annulation."
    exit 0
fi

echo ""
echo "[1/7] Arrêter l'ancien portail"
echo "=========================================="
sudo systemctl stop portail || echo "Service portail n'existe pas (OK)"
echo "✅ Portail arrêté"

echo ""
echo "[2/7] Sauvegarder les données"
echo "=========================================="
sudo mkdir -p /var/backups/portail
sudo cp -r /var/www/portail /var/backups/portail/backup-$(date +%Y%m%d-%H%M%S) || echo "Aucune donnée à sauvegarder (OK)"
echo "✅ Sauvegarde créée dans /var/backups/portail/"

echo ""
echo "[3/7] Créer la structure du nouveau portail"
echo "=========================================="
sudo mkdir -p /var/www/portail-unified
sudo chown www-data:www-data /var/www/portail-unified
sudo mkdir -p /var/www/portail-unified/data
sudo mkdir -p /var/log/portail
sudo chown www-data:www-data /var/log/portail
echo "✅ Répertoires créés"

echo ""
echo "[4/7] Installer les fichiers du nouveau portail"
echo "=========================================="
# Supposant que vous avez copié portail-kubernetes dans le répertoire courant
if [ ! -d "portail-kubernetes" ]; then
    echo "❌ ERREUR: Répertoire 'portail-kubernetes' non trouvé"
    echo "Assurez-vous que les fichiers sont dans le répertoire courant"
    exit 1
fi

sudo cp -r portail-kubernetes/* /var/www/portail-unified/
sudo chown -R www-data:www-data /var/www/portail-unified
echo "✅ Fichiers installés"

echo ""
echo "[5/7] Installer les dépendances Python"
echo "=========================================="

# Créer l'environnement virtuel avec le chemin absolu
sudo -u www-data python3 -m venv /var/www/portail-unified/venv

# Installer les packages
sudo -u www-data /var/www/portail-unified/venv/bin/pip install --upgrade pip
sudo -u www-data /var/www/portail-unified/venv/bin/pip install -r /var/www/portail-unified/requirements.txt
echo "✅ Dépendances installées"

echo ""
echo "[6/7] Configurer le nouveau portail"
echo "=========================================="
# Copier le fichier d'exemple
if [ ! -f "/var/www/portail-unified/.env" ]; then
    sudo cp /var/www/portail-unified/.env.example /var/www/portail-unified/.env
    sudo chown www-data:www-data /var/www/portail-unified/.env
    echo "⚠️  Fichier .env créé à partir de .env.example"
    echo "   Veuillez éditer: sudo nano /var/www/portail-unified/.env"
    echo "   Adapter les valeurs pour OpenStack et Kubernetes"
fi

# Initialiser la base de données
cd /var/www/portail-unified
sudo -u www-data /var/www/portail-unified/venv/bin/python3 -c "from app import init_db; init_db()"
echo "✅ Base de données initialisée"

echo ""
echo "[7/7] Créer et démarrer le service systemd"
echo "=========================================="

# Créer le service systemd
sudo tee /etc/systemd/system/portail.service > /dev/null <<'EOF'
[Unit]
Description=Portail Cloud Unifié - OpenStack + Kubernetes
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/var/www/portail-unified

# Environment variables - Adapter ces valeurs!
Environment="PATH=/var/www/portail-unified/venv/bin"
Environment="FLASK_ENV=production"
Environment="FLASK_DEBUG=False"
Environment="OS_AUTH_URL=http://controller:5000/v3"
Environment="OS_USERNAME=admin"
Environment="OS_PASSWORD=Xazerty1"
Environment="OS_PROJECT_NAME=admin"
Environment="OS_PROJECT_DOMAIN_NAME=Default"
Environment="OS_USER_DOMAIN_NAME=Default"
Environment="KUBECONFIG=/home/max/.kube/config"
Environment="DATABASE_PATH=/var/www/portail-unified/data/resources.db"

# Start command
ExecStart=/var/www/portail-unified/venv/bin/gunicorn \
    --workers 4 \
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

# Recharger systemd
sudo systemctl daemon-reload

# Activer le service au démarrage
sudo systemctl enable portail

# Démarrer le service
sudo systemctl start portail

# Attendre que le service démarre
sleep 3

# Vérifier le statut
sudo systemctl status portail --no-pager
echo "✅ Service démarré"

echo ""
echo "=========================================="
echo "✅ Migration terminée avec succès!"
echo "=========================================="
echo ""
echo "Prochaines étapes:"
echo "1. Vérifier la configuration:"
echo "   sudo nano /var/www/portail-unified/.env"
echo ""
echo "2. Redémarrer le service si vous avez modifié .env:"
echo "   sudo systemctl restart portail"
echo ""
echo "3. Accéder au portail:"
echo "   http://192.168.10.25"
echo ""
echo "4. Vérifier les logs:"
echo "   sudo journalctl -u portail -f"
echo "   ou"
echo "   tail -f /var/log/portail/error.log"
echo ""
echo "5. Tester l'API:"
echo "   curl http://192.168.10.25/api/health"
echo "   curl http://192.168.10.25/api/vm/list"
echo "   curl http://192.168.10.25/api/container/list"
echo ""
echo "⚠️  IMPORTANT:"
echo "- Adapter les variables d'environnement dans /var/www/portail-unified/.env"
echo "- S'assurer que KUBECONFIG pointe vers le bon fichier"
echo "- Vérifier que Nginx est configuré correctement"
echo ""
