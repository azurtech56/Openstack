#!/bin/bash

# Script de création des templates OpenStack pour le portail web
# À exécuter sur le contrôleur OpenStack

set -e

echo "=========================================="
echo "Création des templates OpenStack"
echo "=========================================="

# Vérifier les credentials OpenStack
if [ ! -f ~/admin-openrc ]; then
    echo "ERREUR: Fichier admin-openrc non trouvé"
    exit 1
fi

source ~/admin-openrc

echo ""
echo "[1/4] Téléchargement de l'image Debian 13"
echo "=========================================="

# Télécharger Debian 13 (Trixie) cloud image
cd /tmp
wget -c https://cloud.debian.org/images/cloud/trixie/latest/debian-13-generic-amd64.qcow2

echo ""
echo "[2/4] Import de l'image dans Glance"
echo "=========================================="

# Importer l'image dans OpenStack
openstack image create "Debian-13" \
  --file debian-13-generic-amd64.qcow2 \
  --disk-format qcow2 \
  --container-format bare \
  --public \
  --property os_type=linux \
  --property os_distro=debian \
  --property os_version=13

# Nettoyer
rm -f debian-13-generic-amd64.qcow2

echo ""
echo "[3/4] Création des flavors (templates)"
echo "=========================================="

# Supprimer les flavors si elles existent déjà
openstack flavor delete small 2>/dev/null || true
openstack flavor delete medium 2>/dev/null || true
openstack flavor delete large 2>/dev/null || true

# Créer les flavors
echo "Création flavor 'small'..."
openstack flavor create small \
  --ram 1024 \
  --disk 10 \
  --vcpus 1 \
  --public

echo "Création flavor 'medium'..."
openstack flavor create medium \
  --ram 2048 \
  --disk 20 \
  --vcpus 2 \
  --public

echo "Création flavor 'large'..."
openstack flavor create large \
  --ram 4096 \
  --disk 40 \
  --vcpus 4 \
  --public

echo ""
echo "[4/4] Vérification"
echo "=========================================="

echo ""
echo "Images disponibles:"
openstack image list

echo ""
echo "Flavors disponibles:"
openstack flavor list

echo ""
echo "=========================================="
echo "Templates créés avec succès!"
echo "=========================================="
echo ""
echo "Templates disponibles:"
echo "  - small:  1 vCPU,  1 GB RAM, 10 GB disk"
echo "  - medium: 2 vCPU,  2 GB RAM, 20 GB disk"
echo "  - large:  4 vCPU,  4 GB RAM, 40 GB disk"
echo ""
echo "Image: Debian-13 (Trixie)"
echo ""
