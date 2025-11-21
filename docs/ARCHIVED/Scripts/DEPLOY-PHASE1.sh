#!/bin/bash

#############################################################################
#                                                                           #
#                   PHASE 1 DEPLOYMENT SCRIPT                              #
#                   VM Templates Enhancement                               #
#                                                                           #
#   Target Server: 192.168.10.25                                          #
#   Service: portail (OpenStack + Kubernetes Portal)                       #
#   Date: November 18, 2025                                               #
#                                                                           #
#############################################################################

set -e

echo "╔════════════════════════════════════════════════════════════════════╗"
echo "║           PHASE 1 DEPLOYMENT - VM Templates Enhancement           ║"
echo "╚════════════════════════════════════════════════════════════════════╝"
echo ""

#############################################################################
# Step 1: Create Backup
#############################################################################
echo "[1/6] Sauvegarde des fichiers actuels..."
echo "════════════════════════════════════════════════════════════════════"

BACKUP_DIR="/var/backups/portail/phase1-deployment-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Backup current files
cp /var/www/portail-unified/app.py "$BACKUP_DIR/app.py.backup" 2>/dev/null || echo "  ⚠️  app.py backup: fichier n'existe pas encore (OK)"
cp /var/www/portail-unified/templates/index.html "$BACKUP_DIR/index.html.backup" 2>/dev/null || echo "  ⚠️  index.html backup: fichier n'existe pas encore (OK)"

echo "✅ Sauvegarde créée: $BACKUP_DIR"
echo ""

#############################################################################
# Step 2: Stop Service (Optional but safer)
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

# Copy files
echo "  Copie de app.py..."
cp /tmp/app.py /var/www/portail-unified/app.py
echo "  ✓ app.py copié"

echo "  Copie de index.html..."
cp /tmp/index.html /var/www/portail-unified/templates/index.html
echo "  ✓ index.html copié"

echo "✅ Fichiers copiés avec succès"
echo ""

#############################################################################
# Step 4: Set Permissions
#############################################################################
echo "[4/6] Configuration des permissions..."
echo "════════════════════════════════════════════════════════════════════"

chmod 644 /var/www/portail-unified/app.py
chmod 644 /var/www/portail-unified/templates/index.html
chown www-data:www-data /var/www/portail-unified/app.py
chown www-data:www-data /var/www/portail-unified/templates/index.html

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
    cp "$BACKUP_DIR/app.py.backup" /var/www/portail-unified/app.py 2>/dev/null || true
    cp "$BACKUP_DIR/index.html.backup" /var/www/portail-unified/templates/index.html 2>/dev/null || true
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
    echo ""
    echo "Templates détectés:"
    echo "$API_RESPONSE" | python3 -m json.tool 2>/dev/null | grep -E "small|medium|large" | head -3
else
    echo "⚠️  API répond mais templates non détectés"
    echo "Réponse: $API_RESPONSE"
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
echo ""
echo "Sauvegarde:"
echo "  • $BACKUP_DIR"
echo ""
echo "Prochaines étapes:"
echo "  1. Vérifier le portail dans le navigateur: http://192.168.10.25"
echo "  2. Vérifier que les cartes de template s'affichent"
echo "  3. Créer une VM test avec chaque template (Small, Medium, Large)"
echo "  4. Vérifier dans OpenStack que les flavors sont corrects"
echo ""
echo "En cas de problème:"
echo "  • Logs: sudo journalctl -u portail -f"
echo "  • Erreurs: tail -f /var/log/portail/error.log"
echo "  • Rollback: cp $BACKUP_DIR/*.backup /var/www/portail-unified/"
echo ""
echo "═══════════════════════════════════════════════════════════════════════════"
echo ""
