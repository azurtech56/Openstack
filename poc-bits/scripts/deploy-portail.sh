#!/bin/bash

# Script pour déployer la version debug sur la VM portail

VM_IP="192.168.10.25"
USER="max"

echo "Copie du fichier app.py avec debug complet..."
scp ./portail-web/backend/app.py ${USER}@${VM_IP}:~/portail-web/backend/

echo ""
echo "Déploiement sur la VM portail..."
ssh ${USER}@${VM_IP} << 'EOF'
# Copier le nouveau app.py
sudo cp ~/portail-web/backend/app.py /var/www/portail/backend/app.py
sudo chown www-data:www-data /var/www/portail/backend/app.py

# Redémarrer le service
sudo systemctl restart portail

# Attendre un peu
sleep 2

# Vérifier le statut
sudo systemctl status portail --no-pager -l
EOF

echo ""
echo "Déploiement terminé!"
echo "Testez maintenant la création d'une VM via le portail web"
echo "Puis consultez les logs avec: ssh ${USER}@${VM_IP} 'sudo journalctl -u portail -f'"
