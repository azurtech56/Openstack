#!/bin/bash

# Script de correction réseau OpenStack
# À exécuter sur TOUS les nœuds après avoir ajouté la 2ème interface réseau

set -e

echo "======================================="
echo "Correction de la configuration réseau"
echo "======================================="

# Vérifier que le script est exécuté en tant que root
if [ "$EUID" -ne 0 ]; then
    echo "Ce script doit être exécuté en tant que root (sudo)"
    exit 1
fi

# Déterminer le hostname
CURRENT_HOSTNAME=$(hostname)
echo "Nœud: $CURRENT_HOSTNAME"

# Variables
CONTROLLER_IP="192.168.10.20"
COMPUTE1_IP="192.168.10.21"
COMPUTE2_IP="192.168.10.22"

case $CURRENT_HOSTNAME in
    controller)
        MY_IP=$CONTROLLER_IP
        ;;
    compute1)
        MY_IP=$COMPUTE1_IP
        ;;
    compute2)
        MY_IP=$COMPUTE2_IP
        ;;
    *)
        echo "ERREUR: Hostname non reconnu: $CURRENT_HOSTNAME"
        exit 1
        ;;
esac

echo ""
echo "======================================="
echo "[1/5] Arrêt des services Neutron"
echo "======================================="

if [ "$CURRENT_HOSTNAME" = "controller" ]; then
    systemctl stop neutron-server || true
    systemctl stop neutron-dhcp-agent || true
    systemctl stop neutron-metadata-agent || true
    systemctl stop neutron-linuxbridge-agent || true
else
    systemctl stop neutron-linuxbridge-agent || true
fi

echo "Services Neutron arrêtés"

echo ""
echo "======================================="
echo "[2/5] Suppression du bridge Neutron"
echo "======================================="

# Identifier le bridge créé par Neutron
NEUTRON_BRIDGE=$(ip link show | grep brq | awk '{print $2}' | sed 's/://')

if [ -n "$NEUTRON_BRIDGE" ]; then
    echo "Bridge Neutron détecté: $NEUTRON_BRIDGE"

    # Libérer ens18 du bridge
    ip link set ens18 nomaster 2>/dev/null || true

    # Supprimer le bridge
    ip link set $NEUTRON_BRIDGE down 2>/dev/null || true
    ip link delete $NEUTRON_BRIDGE 2>/dev/null || true

    echo "Bridge $NEUTRON_BRIDGE supprimé"
else
    echo "Aucun bridge Neutron détecté"
fi

echo ""
echo "======================================="
echo "[3/5] Restauration de l'IP sur ens18"
echo "======================================="

# Vérifier si ens18 a déjà une IP
CURRENT_IP=$(ip -4 addr show ens18 | grep inet | awk '{print $2}' | cut -d'/' -f1)

if [ "$CURRENT_IP" = "$MY_IP" ]; then
    echo "IP $MY_IP déjà configurée sur ens18"
else
    echo "Configuration de l'IP $MY_IP sur ens18"
    ip addr flush dev ens18
    ip addr add $MY_IP/24 dev ens18
    ip link set ens18 up

    # Vérifier la route par défaut
    if ! ip route | grep default &>/dev/null; then
        ip route add default via 192.168.10.1
    fi

    echo "IP restaurée sur ens18"
fi

echo ""
echo "======================================="
echo "[4/5] Configuration de ens19"
echo "======================================="

# Vérifier que ens19 existe
if ip link show ens19 &>/dev/null; then
    echo "Interface ens19 détectée"

    # Activer ens19 sans IP
    ip link set ens19 up

    # Configuration permanente dans netplan ou interfaces
    if [ -d /etc/netplan ]; then
        # Ubuntu avec netplan
        echo "Configuration via netplan..."
        cat > /etc/netplan/99-openstack.yaml << EOF
network:
  version: 2
  ethernets:
    ens18:
      addresses:
        - $MY_IP/24
      routes:
        - to: default
          via: 192.168.10.1
      nameservers:
        addresses: [8.8.8.8, 8.8.4.4]
    ens19:
      dhcp4: false
      dhcp6: false
EOF
        chmod 600 /etc/netplan/99-openstack.yaml
        netplan apply || echo "ATTENTION: Erreur netplan, vérifiez manuellement"
    else
        # Configuration via /etc/network/interfaces
        echo "Configuration via /etc/network/interfaces..."
        if ! grep -q "auto ens19" /etc/network/interfaces; then
            cat >> /etc/network/interfaces << EOF

# Interface provider OpenStack (ens19)
auto ens19
iface ens19 inet manual
    up ip link set \$IFACE up
    down ip link set \$IFACE down
EOF
        fi
    fi

    echo "ens19 configurée"
else
    echo "ATTENTION: Interface ens19 non détectée!"
    echo "Ajoutez une 2ème interface réseau dans Proxmox et redémarrez la VM"
    exit 1
fi

echo ""
echo "======================================="
echo "[5/5] Redémarrage des services Neutron"
echo "======================================="

if [ "$CURRENT_HOSTNAME" = "controller" ]; then
    systemctl start neutron-linuxbridge-agent || true
    systemctl start neutron-dhcp-agent || true
    systemctl start neutron-metadata-agent || true
    systemctl start neutron-server || true

    sleep 3

    systemctl status neutron-server --no-pager | head -10
else
    systemctl start neutron-linuxbridge-agent || true

    sleep 3

    systemctl status neutron-linuxbridge-agent --no-pager | head -10
fi

echo ""
echo "======================================="
echo "Configuration réseau terminée!"
echo "======================================="
echo ""
echo "Vérifications:"
echo ""

# Afficher les interfaces
echo "Interfaces réseau:"
ip -br addr show

echo ""
echo "Routes:"
ip route

echo ""
echo "Test de connectivité:"
ping -c 2 192.168.10.1 || echo "ATTENTION: Impossible de joindre la passerelle"
ping -c 2 controller || echo "ATTENTION: Impossible de joindre controller"

if [ "$CURRENT_HOSTNAME" = "controller" ]; then
    echo ""
    echo "Prochaines étapes:"
    echo "  1. Supprimer l'ancien réseau provider:"
    echo "     source ~/admin-openrc"
    echo "     openstack server delete test-vm"
    echo "     openstack network delete provider"
    echo ""
    echo "  2. Recréer le réseau provider avec ens19:"
    echo "     openstack network create --share --external \\"
    echo "       --provider-physical-network provider \\"
    echo "       --provider-network-type flat provider"
    echo ""
    echo "     openstack subnet create --network provider \\"
    echo "       --allocation-pool start=192.168.30.100,end=192.168.30.200 \\"
    echo "       --dns-nameserver 8.8.8.8 \\"
    echo "       --gateway 192.168.30.1 \\"
    echo "       --subnet-range 192.168.30.0/24 provider-subnet"
fi

echo ""
echo "======================================="
