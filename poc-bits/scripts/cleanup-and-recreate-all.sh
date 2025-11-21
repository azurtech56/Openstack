#!/bin/bash
#
# Script pour nettoyer et recréer tous les templates OpenStack
#

echo "==========================================="
echo "Nettoyage complet et recréation"
echo "==========================================="
echo ""

# Charger les variables d'environnement OpenStack
source ~/admin-openrc

echo "[1/6] Suppression de toutes les VMs de test..."
echo "==========================================="
# Lister et supprimer toutes les VMs de test
openstack server list -f value -c ID -c Name | grep -E "(test-|vm-test-|debug-)" | while read id name; do
    echo "Suppression de la VM: $name (ID: $id)"
    openstack server delete $id 2>/dev/null || true
done

echo ""
echo "Attente de la suppression des VMs (10 secondes)..."
sleep 10

echo ""
echo "[2/6] Suppression des flavors existants..."
echo "==========================================="
# Supprimer les flavors small, medium, large
for flavor in small medium large; do
    echo "Suppression du flavor: $flavor"
    openstack flavor delete $flavor 2>/dev/null || echo "  -> Flavor $flavor n'existe pas ou déjà supprimé"
done

echo ""
echo "[3/6] Suppression de l'image Debian-13..."
echo "==========================================="
openstack image delete Debian-13 2>/dev/null || echo "Image Debian-13 n'existe pas ou déjà supprimée"

echo ""
echo "Attente de la suppression de l'image (5 secondes)..."
sleep 5

echo ""
echo "[4/6] Téléchargement de l'image Debian 13..."
echo "==========================================="
cd /tmp
wget -O debian-13-genericcloud-amd64.qcow2 https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2

echo ""
echo "[5/6] Import de l'image dans Glance..."
echo "==========================================="
openstack image create \
    --disk-format qcow2 \
    --container-format bare \
    --public \
    --file debian-13-genericcloud-amd64.qcow2 \
    Debian-13

echo ""
echo "[6/6] Création des nouveaux flavors..."
echo "==========================================="

echo "Création du flavor small (1 vCPU, 1 GB RAM, 10 GB disk)..."
openstack flavor create \
    --vcpus 1 \
    --ram 1024 \
    --disk 10 \
    --public \
    small

echo ""
echo "Création du flavor medium (2 vCPU, 2 GB RAM, 20 GB disk)..."
openstack flavor create \
    --vcpus 2 \
    --ram 2048 \
    --disk 20 \
    --public \
    medium

echo ""
echo "Création du flavor large (4 vCPU, 4 GB RAM, 40 GB disk)..."
openstack flavor create \
    --vcpus 4 \
    --ram 4096 \
    --disk 40 \
    --public \
    large

echo ""
echo "==========================================="
echo "Vérification finale"
echo "==========================================="

echo ""
echo "Images disponibles:"
openstack image list

echo ""
echo "Flavors disponibles:"
openstack flavor list --long

echo ""
echo "VMs actuelles:"
openstack server list

echo ""
echo "==========================================="
echo "Nettoyage et recréation terminés!"
echo "==========================================="
echo ""
echo "Vous pouvez maintenant:"
echo "1. Nettoyer les VMs de test dans le portail web"
echo "2. Créer de nouvelles VMs de test avec les 3 templates"
echo "3. Vérifier que hostname et mot de passe fonctionnent pour tous"
echo ""
