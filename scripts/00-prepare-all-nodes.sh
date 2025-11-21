#!/bin/bash

# Script de préparation à exécuter sur TOUS les nœuds (controller, compute1, compute2)
# Ce script configure les prérequis de base pour OpenStack

set -e

echo "================================"
echo "Préparation du nœud OpenStack"
echo "================================"

# Vérifier que le script est exécuté en tant que root
if [ "$EUID" -ne 0 ]; then
    echo "Ce script doit être exécuté en tant que root (sudo)"
    exit 1
fi

# Variables - À MODIFIER selon votre configuration
CONTROLLER_IP="192.168.10.20"
COMPUTE1_IP="192.168.10.21"
COMPUTE2_IP="192.168.10.22"

# Demander le nom d'hôte
echo ""
echo "Choisissez le nom d'hôte pour ce serveur:"
echo "1) controller (192.168.10.20)"
echo "2) compute1 (192.168.10.21)"
echo "3) compute2 (192.168.10.22)"
read -p "Entrez le numéro (1-3): " NODE_CHOICE

case $NODE_CHOICE in
    1)
        NEW_HOSTNAME="controller"
        NODE_IP=$CONTROLLER_IP
        ;;
    2)
        NEW_HOSTNAME="compute1"
        NODE_IP=$COMPUTE1_IP
        ;;
    3)
        NEW_HOSTNAME="compute2"
        NODE_IP=$COMPUTE2_IP
        ;;
    *)
        echo "Choix invalide"
        exit 1
        ;;
esac

echo ""
echo "Configuration:"
echo "  Hostname: $NEW_HOSTNAME"
echo "  IP: $NODE_IP"
echo ""
read -p "Continuer? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

# 1. Mise à jour du système
echo ""
echo "[1/8] Mise à jour du système..."
apt update && apt upgrade -y

# 2. Configuration du hostname
echo ""
echo "[2/8] Configuration du hostname..."
hostnamectl set-hostname $NEW_HOSTNAME
echo "127.0.0.1 localhost" > /etc/hosts
echo "$NODE_IP $NEW_HOSTNAME" >> /etc/hosts
echo "$CONTROLLER_IP controller" >> /etc/hosts
echo "$COMPUTE1_IP compute1" >> /etc/hosts
echo "$COMPUTE2_IP compute2" >> /etc/hosts

# 3. Installation des dépendances de base
echo ""
echo "[3/8] Installation des dépendances de base..."
apt install -y software-properties-common python3-pip chrony net-tools crudini

# 4. Configuration de NTP (chrony)
echo ""
echo "[4/8] Configuration de la synchronisation NTP..."
if [ "$NEW_HOSTNAME" = "controller" ]; then
    # Le contrôleur utilise les serveurs NTP publics
    cat > /etc/chrony/chrony.conf << EOF
pool 2.debian.pool.ntp.org iburst
driftfile /var/lib/chrony/drift
makestep 1.0 3
rtcsync
allow 192.168.10.0/24
EOF
else
    # Les nœuds compute utilisent le contrôleur comme serveur NTP
    cat > /etc/chrony/chrony.conf << EOF
server controller iburst
driftfile /var/lib/chrony/drift
makestep 1.0 3
rtcsync
EOF
fi

systemctl restart chrony
systemctl enable chrony

# 5. Mise à jour des paquets (OpenStack Yoga est inclus dans Ubuntu 22.04)
echo ""
echo "[5/8] Mise à jour des paquets..."
# OpenStack Yoga est disponible nativement dans les dépôts Ubuntu 22.04
apt update && apt dist-upgrade -y

# 6. Installation du client OpenStack
echo ""
echo "[6/8] Installation du client OpenStack..."
apt install -y python3-openstackclient

# 7. Désactivation du firewall (pour simplifier l'installation)
echo ""
echo "[7/8] Désactivation du firewall UFW..."
ufw disable || true

# 8. Vérification de la configuration réseau
echo ""
echo "[8/8] Vérification de la configuration réseau..."
echo "Interfaces réseau:"
ip -4 addr show
echo ""
echo "Résolution DNS:"
cat /etc/resolv.conf
echo ""
echo "Test de connectivité:"
ping -c 2 controller || echo "ATTENTION: Impossible de joindre controller"
ping -c 2 compute1 || echo "ATTENTION: Impossible de joindre compute1"
ping -c 2 compute2 || echo "ATTENTION: Impossible de joindre compute2"

echo ""
echo "================================"
echo "Préparation terminée!"
echo "================================"
echo ""
echo "Hostname: $(hostname)"
echo "IP: $(hostname -I)"
echo ""
echo "Prochaines étapes:"
if [ "$NEW_HOSTNAME" = "controller" ]; then
    echo "  - Exécuter le script 01-install-controller.sh sur ce nœud"
else
    echo "  - Attendre que le contrôleur soit installé"
    echo "  - Ensuite exécuter 02-install-compute.sh sur ce nœud"
fi
echo ""
echo "IMPORTANT: Un redémarrage est recommandé"
read -p "Redémarrer maintenant? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    reboot
fi
