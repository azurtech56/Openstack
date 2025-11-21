#!/bin/bash
################################################################################
# INSTALLATION SIMPLIFIÉE - WebHDFS Phase 4.4
# Tout ce qu'il faut faire en une seule commande
################################################################################

set -e

echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                   WebHDFS Upload - Phase 4.4                              ║"
echo "║                     Installation Simplifiée                               ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo ""

# Configuration
PORTAIL_PATH="/var/www/portail-unified"
MANAGERS_PATH="${PORTAIL_PATH}/portail/managers"
FILENAME="hdfs_upload_proxy.py"
SERVICE_NAME="portail"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Couleurs
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Vérifier root
if [ "$EUID" -ne 0 ]; then
  echo -e "${RED}✗ Erreur: Doit être exécuté en tant que root (utilisez sudo)${NC}"
  exit 1
fi

# Fonction de log
log_step() {
  echo -e "${BLUE}[$(date +%H:%M:%S)]${NC} $1"
}

log_success() {
  echo -e "${GREEN}✓${NC} $1"
}

log_error() {
  echo -e "${RED}✗${NC} $1"
}

log_warning() {
  echo -e "${YELLOW}⚠${NC} $1"
}

# Étape 1: Vérifications
log_step "Vérification des prérequis..."
if [ ! -d "$MANAGERS_PATH" ]; then
  log_error "Répertoire Portail non trouvé: $MANAGERS_PATH"
  exit 1
fi

if [ ! -f "/tmp/$FILENAME" ]; then
  log_error "Fichier non trouvé: /tmp/$FILENAME"
  echo ""
  echo "Instructions:"
  echo "  1. Copie hdfs_upload_proxy.py vers /tmp/"
  echo "  2. Exécute: sudo $0"
  exit 1
fi

# Vérifier le contenu du fichier
if ! grep -q "_upload_via_webhdfs" "/tmp/$FILENAME"; then
  log_error "Fichier invalide - ne contient pas WebHDFS"
  exit 1
fi

log_success "Tous les prérequis OK"
echo ""

# Étape 2: Arrêter le service
log_step "Arrêt du service Portail..."
if systemctl is-active --quiet $SERVICE_NAME; then
  systemctl stop $SERVICE_NAME
  sleep 2
  log_success "Service arrêté"
else
  log_warning "Service était déjà arrêté"
fi
echo ""

# Étape 3: Sauvegarde
log_step "Création de la sauvegarde..."
BACKUP_FILE="${MANAGERS_PATH}/${FILENAME}.backup.${TIMESTAMP}"
if [ -f "$MANAGERS_PATH/$FILENAME" ]; then
  cp "$MANAGERS_PATH/$FILENAME" "$BACKUP_FILE"
  log_success "Sauvegarde créée: $BACKUP_FILE"
else
  log_warning "Aucun fichier existant à sauvegarder"
fi
echo ""

# Étape 4: Déploiement
log_step "Déploiement du nouveau fichier..."
cp "/tmp/$FILENAME" "$MANAGERS_PATH/$FILENAME"
chown www-data:www-data "$MANAGERS_PATH/$FILENAME"
chmod 644 "$MANAGERS_PATH/$FILENAME"
log_success "Fichier déployé"
echo ""

# Étape 5: Démarrage du service
log_step "Démarrage du service Portail..."
systemctl start $SERVICE_NAME
sleep 3

if systemctl is-active --quiet $SERVICE_NAME; then
  log_success "Service démarré avec succès"
else
  log_error "Le service n'a pas pu démarrer!"
  log_warning "Restauration de la sauvegarde..."
  cp "$BACKUP_FILE" "$MANAGERS_PATH/$FILENAME"
  systemctl start $SERVICE_NAME
  exit 1
fi
echo ""

# Étape 6: Vérification
log_step "Vérification du déploiement..."
if systemctl is-active --quiet $SERVICE_NAME; then
  log_success "Service est en cours d'exécution"
else
  log_error "Service ne fonctionne pas"
  exit 1
fi

if [ -f "$MANAGERS_PATH/$FILENAME" ]; then
  log_success "Fichier est présent"
else
  log_error "Fichier absent"
  exit 1
fi

if grep -q "_upload_via_webhdfs" "$MANAGERS_PATH/$FILENAME"; then
  log_success "Méthodes WebHDFS vérifiées"
else
  log_error "Méthodes WebHDFS non trouvées"
  exit 1
fi
echo ""

# Succès!
echo -e "${GREEN}"
echo "╔════════════════════════════════════════════════════════════════════════════╗"
echo "║                     ✅ DÉPLOIEMENT RÉUSSI!                                ║"
echo "╚════════════════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"
echo ""

echo "📊 Résumé du déploiement:"
echo "   Fichier: $MANAGERS_PATH/$FILENAME"
echo "   Sauvegarde: $BACKUP_FILE"
echo "   Service: $SERVICE_NAME (en cours d'exécution)"
echo ""

echo "🧪 Tester maintenant:"
echo "   1. Ouvre: http://192.168.10.25/bigdata/"
echo "   2. Va à l'onglet: 'Upload Files'"
echo "   3. Upload un fichier CSV de test"
echo "   4. Doit afficher: 'Upload successful'"
echo "   5. Vérifie dans 'File Browser': /user/uploads/"
echo ""

echo "📋 Commandes utiles:"
echo "   Status:     sudo systemctl status portail"
echo "   Logs:       tail -f /var/log/portail.log | grep -i webhdfs"
echo "   Test:       curl 'http://192.168.10.229:50070/webhdfs/v1/?op=LISTSTATUS'"
echo "   Rollback:   cp $BACKUP_FILE $MANAGERS_PATH/$FILENAME && systemctl restart portail"
echo ""

echo "═══════════════════════════════════════════════════════════════════════════════"
echo ""
