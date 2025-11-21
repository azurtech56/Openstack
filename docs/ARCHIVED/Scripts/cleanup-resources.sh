#!/bin/bash
#
# Script de nettoyage des ressources du POC
# Supprime les VMs et conteneurs de test
#

set -e

echo "=========================================="
echo "Nettoyage des ressources POC BITS"
echo "=========================================="
echo ""

# Configuration
OPENSTACK_ENV="${OPENSTACK_ENV:-~/admin-openrc}"
KUBECONFIG="${KUBECONFIG:-~/.kube/config}"

# Charger l'environnement OpenStack
if [ -f "$OPENSTACK_ENV" ]; then
    source "$OPENSTACK_ENV"
else
    echo "ATTENTION: $OPENSTACK_ENV non trouvé"
    echo "Certaines commandes OpenStack peuvent échouer"
fi

echo "[1/3] Suppression des VMs OpenStack de test"
echo "=========================================="

# Lister les VMs
echo "VMs actuelles:"
openstack server list

echo ""
read -p "Êtes-vous sûr de vouloir supprimer TOUTES les VMs? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Annulation."
    exit 0
fi

# Supprimer les VMs
openstack server list -f value -c ID | while read vm_id; do
    echo "Suppression VM: $vm_id"
    openstack server delete $vm_id || true
done

echo ""
echo "[2/3] Suppression des Deployments Kubernetes"
echo "=========================================="

# Lister les namespaces
echo "Namespaces Kubernetes:"
kubectl get ns

echo ""
echo "Suppression des deployments dans poc (sauf système):"

for ns in poc production staging; do
    kubectl get deployments -n $ns 2>/dev/null || continue
    kubectl delete deployments --all -n $ns || true
    kubectl delete pods --all -n $ns || true
done

echo ""
echo "[3/3] Suppression des services OpenStack (optionnel)"
echo "=========================================="

echo ""
echo "Services à nettoyer (manuellement si besoin):"
echo "- Security groups: openstack security group list"
echo "- Networks: openstack network list"
echo "- Volumes: openstack volume list"
echo ""

echo "=========================================="
echo "✅ Nettoyage terminé!"
echo "=========================================="
echo ""
echo "Pour nettoyer les VMs:"
echo "  openstack server delete <vm-id>"
echo ""
echo "Pour nettoyer les pods Kubernetes:"
echo "  kubectl delete pod <pod-name> -n <namespace>"
echo ""
