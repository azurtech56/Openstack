#!/bin/bash

#############################################################################
#                                                                           #
#                   PHASE 2 DEPLOYMENT SCRIPT                              #
#                   Docker Standalone VMs (CORRECTED)                      #
#                                                                           #
#   Target Server: 192.168.10.25                                          #
#   Service: portail (OpenStack + Kubernetes + Docker Portal)              #
#   Date: November 18, 2025                                               #
#                                                                           #
#############################################################################

set -e

echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║        PHASE 2 DEPLOYMENT - Docker Standalone VMs                 ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

#############################################################################
# Step 1: Create Backup
#############################################################################
echo "[1/5] Sauvegarde des fichiers actuels..."
echo "════════════════════════════════════════════════════════════════════"

BACKUP_DIR="/var/backups/portail/phase2-deployment-$(date +%Y%m%d-%H%M%S)"
sudo mkdir -p "$BACKUP_DIR"

# Backup current files
sudo cp /var/www/portail-unified/app.py "$BACKUP_DIR/app.py.backup" 2>/dev/null || echo "  ⚠️  app.py: première version"
sudo cp /var/www/portail-unified/templates/index.html "$BACKUP_DIR/index.html.backup" 2>/dev/null || echo "  ⚠️  index.html: première version"

echo "✅ Sauvegarde créée: $BACKUP_DIR"
echo ""

#############################################################################
# Step 2: Stop Service
#############################################################################
echo "[2/5] Arrêt du service portail..."
echo "════════════════════════════════════════════════════════════════════"

sudo systemctl stop portail
sleep 2

echo "✅ Service arrêté"
echo ""

#############################################################################
# Step 3: Copy New Files
#############################################################################
echo "[3/5] Copie des fichiers mis à jour..."
echo "════════════════════════════════════════════════════════════════════"

if [ ! -f "/tmp/app.py" ]; then
    echo "❌ ERREUR: /tmp/app.py n'existe pas!"
    exit 1
fi

if [ ! -f "/tmp/index.html" ]; then
    echo "❌ ERREUR: /tmp/index.html n'existe pas!"
    exit 1
fi

if [ ! -f "/tmp/cloud-init-docker.sh" ]; then
    echo "❌ ERREUR: /tmp/cloud-init-docker.sh n'existe pas!"
    exit 1
fi

echo "  Copie de app.py..."
sudo cp /tmp/app.py /var/www/portail-unified/app.py
echo "  ✓ app.py copié"

echo "  Copie de index.html..."
sudo cp /tmp/index.html /var/www/portail-unified/templates/index.html
echo "  ✓ index.html copié"

echo "  Copie de cloud-init-docker.sh..."
sudo cp /tmp/cloud-init-docker.sh /var/www/portail-unified/cloud-init-docker.sh
echo "  ✓ cloud-init-docker.sh copié"

echo "✅ Fichiers copiés avec succès"
echo ""

#############################################################################
# Step 4: Set Permissions
#############################################################################
echo "[4/5] Configuration des permissions..."
echo "════════════════════════════════════════════════════════════════════"

sudo chmod 644 /var/www/portail-unified/app.py
sudo chmod 644 /var/www/portail-unified/templates/index.html
sudo chmod 755 /var/www/portail-unified/cloud-init-docker.sh
sudo chown www-data:www-data /var/www/portail-unified/app.py
sudo chown www-data:www-data /var/www/portail-unified/templates/index.html
sudo chown www-data:www-data /var/www/portail-unified/cloud-init-docker.sh

echo "✅ Permissions configurées"
echo ""

#############################################################################
# Step 5: Start Service
#############################################################################
echo "[5/5] Démarrage du service portail..."
echo "════════════════════════════════════════════════════════════════════"

sudo systemctl start portail
sleep 3

# Check if service started successfully
if sudo systemctl is-active --quiet portail; then
    echo "✅ Service démarré avec succès"
else
    echo "❌ ERREUR: Le service ne s'est pas lancé!"
    echo ""
    echo "Vérification des logs:"
    sudo journalctl -u portail -n 20
    exit 1
fi

echo ""

#############################################################################
# Verification
#############################################################################
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║                 VÉRIFICATION DU DÉPLOIEMENT                        ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

sleep 2

echo "Test 1: Statut du service"
echo "─────────────────────────"
sudo systemctl status portail --no-pager | head -5
echo ""

echo "Test 2: API Templates"
echo "────────────────────"
curl -s http://127.0.0.1:5000/api/templates | python3 -m json.tool 2>/dev/null | head -5
echo ""

echo "Test 3: Onglet Docker dans HTML"
echo "──────────────────────────────"
curl -s http://127.0.0.1:5000/ | grep -q "Docker Standalone" && echo "✅ Onglet Docker trouvé" || echo "⚠️  Onglet Docker absent"
echo ""

#############################################################################
# Summary
#############################################################################
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║              PHASE 2 DÉPLOYÉE AVEC SUCCÈS                         ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

echo "✅ Statut: SUCCÈS"
echo ""
echo "Fichiers déployés:"
echo "  • /var/www/portail-unified/app.py"
echo "  • /var/www/portail-unified/templates/index.html"
echo "  • /var/www/portail-unified/cloud-init-docker.sh"
echo ""
echo "Sauvegarde:"
echo "  • $BACKUP_DIR"
echo ""
echo "Template Docker ajouté:"
echo "  • Flavor: docker (2 vCPU, 4GB RAM, 30GB Disk)"
echo "  • Cloud-init installe Docker + Docker-Compose automatiquement"
echo ""
echo "Prochaines étapes:"
echo "  1. Vérifier le portail: http://192.168.10.25"
echo "  2. Naviguer vers onglet 'Docker Standalone'"
echo "  3. Tester: Sélectionner image, définir ports/volumes"
echo "  4. Vérifier la VM déployée dans OpenStack"
echo ""
echo "═══════════════════════════════════════════════════════════════════════════"
echo ""
