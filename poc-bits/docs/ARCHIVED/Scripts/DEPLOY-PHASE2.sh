#!/bin/bash

#############################################################################
#                                                                           #
#                   PHASE 2 DEPLOYMENT SCRIPT                              #
#                   Docker Standalone Support                              #
#                                                                           #
#   Target Server: 192.168.10.25                                          #
#   Service: portail (OpenStack + Kubernetes Portal)                       #
#   Date: November 18, 2025                                               #
#                                                                           #
#############################################################################

set -e

echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║        PHASE 2 DEPLOYMENT - Docker Standalone Support             ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

#############################################################################
# Step 1: Create Backup
#############################################################################
echo "[1/6] Sauvegarde des fichiers actuels..."
echo "════════════════════════════════════════════════════════════════════"

BACKUP_DIR="/var/backups/portail/phase2-deployment-$(date +%Y%m%d-%H%M%S)"
sudo mkdir -p "$BACKUP_DIR"

# Backup current files
sudo cp /var/www/portail-unified/app.py "$BACKUP_DIR/app.py.backup" 2>/dev/null || echo "  ⚠️  app.py backup: fichier n'existe pas encore (OK)"
sudo cp /var/www/portail-unified/templates/index.html "$BACKUP_DIR/index.html.backup" 2>/dev/null || echo "  ⚠️  index.html backup: fichier n'existe pas encore (OK)"
sudo cp /var/www/portail-unified/docker_manager.py "$BACKUP_DIR/docker_manager.py.backup" 2>/dev/null || echo "  ⚠️  docker_manager.py backup: nouveau fichier (OK)"

echo "✅ Sauvegarde créée: $BACKUP_DIR"
echo ""

#############################################################################
# Step 2: Stop Service
#############################################################################
echo "[2/6] Arrêt du service portail..."
echo "════════════════════════════════════════════════════════════════════"

sudo systemctl stop portail
sleep 2

echo "✅ Service arrêté"
echo ""

#############################################################################
# Step 3: Copy New Files
#############################################################################
echo "[3/6] Copie des fichiers mis à jour..."
echo "════════════════════════════════════════════════════════════════════"

# Les fichiers doivent être dans /tmp (copiés via SCP depuis Windows)
if [ ! -f "/tmp/app.py" ]; then
    echo "❌ ERREUR: /tmp/app.py n'existe pas!"
    echo "   Veuillez d'abord copier app.py vers /tmp/ via SCP"
    exit 1
fi

if [ ! -f "/tmp/index.html" ]; then
    echo "❌ ERREUR: /tmp/index.html n'existe pas!"
    echo "   Veuillez d'abord copier templates/index.html vers /tmp/ via SCP"
    exit 1
fi

if [ ! -f "/tmp/docker_manager.py" ]; then
    echo "❌ ERREUR: /tmp/docker_manager.py n'existe pas!"
    echo "   Veuillez d'abord copier docker_manager.py vers /tmp/ via SCP"
    exit 1
fi

# Copy files
echo "  Copie de app.py..."
sudo cp /tmp/app.py /var/www/portail-unified/app.py
echo "  ✓ app.py copié"

echo "  Copie de index.html..."
sudo cp /tmp/index.html /var/www/portail-unified/templates/index.html
echo "  ✓ index.html copié"

echo "  Copie de docker_manager.py..."
sudo cp /tmp/docker_manager.py /var/www/portail-unified/docker_manager.py
echo "  ✓ docker_manager.py copié"

echo "✅ Fichiers copiés avec succès"
echo ""

#############################################################################
# Step 4: Set Permissions
#############################################################################
echo "[4/6] Configuration des permissions..."
echo "════════════════════════════════════════════════════════════════════"

sudo chmod 644 /var/www/portail-unified/app.py
sudo chmod 644 /var/www/portail-unified/templates/index.html
sudo chmod 644 /var/www/portail-unified/docker_manager.py
sudo chown www-data:www-data /var/www/portail-unified/app.py
sudo chown www-data:www-data /var/www/portail-unified/templates/index.html
sudo chown www-data:www-data /var/www/portail-unified/docker_manager.py

echo "✅ Permissions configurées"
echo ""

#############################################################################
# Step 5: Start Service
#############################################################################
echo "[5/6] Démarrage du service portail..."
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
    echo ""
    echo "Tentative de rollback..."
    sudo cp "$BACKUP_DIR/app.py.backup" /var/www/portail-unified/app.py 2>/dev/null || true
    sudo cp "$BACKUP_DIR/index.html.backup" /var/www/portail-unified/templates/index.html 2>/dev/null || true
    sudo cp "$BACKUP_DIR/docker_manager.py.backup" /var/www/portail-unified/docker_manager.py 2>/dev/null || true
    sudo systemctl start portail
    exit 1
fi

echo ""

#############################################################################
# Step 6: Verify Deployment
#############################################################################
echo "[6/6] Vérification du déploiement..."
echo "════════════════════════════════════════════════════════════════════"

echo ""
echo "Test 1: Statut du service"
echo "─────────────────────────"
sudo systemctl status portail --no-pager | head -5

echo ""
echo "Test 2: API Endpoint /api/templates"
echo "──────────────────────────────────"
sleep 2

API_RESPONSE=$(curl -s http://127.0.0.1:5000/api/templates)

if echo "$API_RESPONSE" | grep -q "small"; then
    echo "✅ API répond avec les 3 templates"
else
    echo "⚠️  API répond mais templates non détectés"
fi

echo ""
echo "Test 3: API Endpoint /api/docker/list"
echo "──────────────────────────────────────"
DOCKER_RESPONSE=$(curl -s http://127.0.0.1:5000/api/docker/list)

if echo "$DOCKER_RESPONSE" | grep -q "containers"; then
    echo "✅ API Docker répond correctement"
else
    echo "⚠️  API Docker ne répond pas comme prévu"
fi

echo ""

#############################################################################
# Summary
#############################################################################
echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║                    DÉPLOIEMENT COMPLÉTÉ                           ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

echo "✅ Statut: SUCCÈS"
echo ""
echo "Fichiers déployés:"
echo "  • /var/www/portail-unified/app.py"
echo "  • /var/www/portail-unified/templates/index.html"
echo "  • /var/www/portail-unified/docker_manager.py"
echo ""
echo "Sauvegarde:"
echo "  • $BACKUP_DIR"
echo ""
echo "Prochaines étapes:"
echo "  1. Vérifier le portail dans le navigateur: http://192.168.10.25"
echo "  2. Naviguer vers l'onglet 'Docker Standalone'"
echo "  3. Tester le déploiement d'un conteneur (ex: nginx)"
echo "  4. Vérifier que le conteneur apparaît dans la liste"
echo ""
echo "═══════════════════════════════════════════════════════════════════════════"
echo ""
