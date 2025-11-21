#!/bin/bash

# Script d'installation des nœuds COMPUTE OpenStack
# À exécuter sur 192.168.10.21 (compute1) et 192.168.10.22 (compute2)

set -e

echo "====================================="
echo "Installation OpenStack Compute Node"
echo "====================================="

# Vérifier que le script est exécuté en tant que root
if [ "$EUID" -ne 0 ]; then
    echo "Ce script doit être exécuté en tant que root (sudo)"
    exit 1
fi

# Vérifier que nous sommes sur un nœud compute
CURRENT_HOSTNAME=$(hostname)
if [ "$CURRENT_HOSTNAME" != "compute1" ] && [ "$CURRENT_HOSTNAME" != "compute2" ]; then
    echo "ERREUR: Ce script doit être exécuté sur compute1 ou compute2"
    echo "Hostname actuel: $CURRENT_HOSTNAME"
    exit 1
fi

# Charger les mots de passe
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ ! -f "$SCRIPT_DIR/passwords.env" ]; then
    echo "ERREUR: Fichier passwords.env non trouvé!"
    echo "Copiez le fichier passwords.env depuis le contrôleur"
    exit 1
fi

source "$SCRIPT_DIR/passwords.env"

# Vérifier que les variables sont définies
if [ -z "$NOVA_PASS" ] || [ -z "$NEUTRON_PASS" ]; then
    echo "ERREUR: Mots de passe non configurés dans passwords.env"
    exit 1
fi

# Déterminer l'IP du nœud
if [ "$CURRENT_HOSTNAME" = "compute1" ]; then
    MY_IP=$COMPUTE1_IP
else
    MY_IP=$COMPUTE2_IP
fi

echo "Configuration:"
echo "  Hostname: $CURRENT_HOSTNAME"
echo "  IP: $MY_IP"
echo "  Controller: $CONTROLLER_IP"
echo ""

# Vérifier la connectivité avec le contrôleur
echo "Vérification de la connectivité avec le contrôleur..."
if ! ping -c 2 controller &>/dev/null; then
    echo "ERREUR: Impossible de joindre le contrôleur"
    echo "Vérifiez que:"
    echo "  1. Le contrôleur est accessible"
    echo "  2. Le fichier /etc/hosts contient l'entrée pour 'controller'"
    exit 1
fi
echo "Contrôleur accessible"
echo ""

# ========================================
# ÉTAPE 1: Installation de Nova Compute
# ========================================
echo ""
echo "====================================="
echo "[1/2] Installation de Nova Compute"
echo "====================================="

apt install -y nova-compute

# Configuration de Nova
crudini --set /etc/nova/nova.conf DEFAULT transport_url "rabbit://openstack:$RABBIT_PASS@controller"
crudini --set /etc/nova/nova.conf api auth_strategy keystone
crudini --set /etc/nova/nova.conf keystone_authtoken www_authenticate_uri "http://controller:5000/"
crudini --set /etc/nova/nova.conf keystone_authtoken auth_url "http://controller:5000/"
crudini --set /etc/nova/nova.conf keystone_authtoken memcached_servers "controller:11211"
crudini --set /etc/nova/nova.conf keystone_authtoken auth_type password
crudini --set /etc/nova/nova.conf keystone_authtoken project_domain_name Default
crudini --set /etc/nova/nova.conf keystone_authtoken user_domain_name Default
crudini --set /etc/nova/nova.conf keystone_authtoken project_name service
crudini --set /etc/nova/nova.conf keystone_authtoken username nova
crudini --set /etc/nova/nova.conf keystone_authtoken password $NOVA_PASS
crudini --set /etc/nova/nova.conf DEFAULT my_ip $MY_IP
crudini --set /etc/nova/nova.conf vnc enabled true
crudini --set /etc/nova/nova.conf vnc server_listen 0.0.0.0
crudini --set /etc/nova/nova.conf vnc server_proxyclient_address '$my_ip'
crudini --set /etc/nova/nova.conf vnc novncproxy_base_url "http://$CONTROLLER_IP:6080/vnc_auto.html"
crudini --set /etc/nova/nova.conf glance api_servers "http://controller:9292"
crudini --set /etc/nova/nova.conf oslo_concurrency lock_path /var/lib/nova/tmp
crudini --set /etc/nova/nova.conf placement region_name RegionOne
crudini --set /etc/nova/nova.conf placement project_domain_name Default
crudini --set /etc/nova/nova.conf placement project_name service
crudini --set /etc/nova/nova.conf placement auth_type password
crudini --set /etc/nova/nova.conf placement user_domain_name Default
crudini --set /etc/nova/nova.conf placement auth_url "http://controller:5000/v3"
crudini --set /etc/nova/nova.conf placement username placement
crudini --set /etc/nova/nova.conf placement password $PLACEMENT_PASS

# Vérifier le support de virtualisation matérielle
echo ""
echo "Vérification du support de virtualisation..."
if egrep -c '(vmx|svm)' /proc/cpuinfo > /dev/null; then
    echo "Virtualisation matérielle détectée (KVM)"
    crudini --set /etc/nova/nova-compute.conf libvirt virt_type kvm
else
    echo "ATTENTION: Pas de virtualisation matérielle détectée"
    echo "Utilisation de QEMU (performances réduites)"
    crudini --set /etc/nova/nova-compute.conf libvirt virt_type qemu
fi

systemctl restart nova-compute
systemctl enable nova-compute

echo "Nova Compute installé et configuré"

# ========================================
# ÉTAPE 2: Installation de Neutron (Compute)
# ========================================
echo ""
echo "====================================="
echo "[2/2] Installation de Neutron (Compute)"
echo "====================================="

apt install -y neutron-linuxbridge-agent

# Configuration de Neutron
crudini --set /etc/neutron/neutron.conf DEFAULT transport_url "rabbit://openstack:$RABBIT_PASS@controller"
crudini --set /etc/neutron/neutron.conf DEFAULT auth_strategy keystone
crudini --set /etc/neutron/neutron.conf keystone_authtoken www_authenticate_uri "http://controller:5000"
crudini --set /etc/neutron/neutron.conf keystone_authtoken auth_url "http://controller:5000"
crudini --set /etc/neutron/neutron.conf keystone_authtoken memcached_servers "controller:11211"
crudini --set /etc/neutron/neutron.conf keystone_authtoken auth_type password
crudini --set /etc/neutron/neutron.conf keystone_authtoken project_domain_name Default
crudini --set /etc/neutron/neutron.conf keystone_authtoken user_domain_name Default
crudini --set /etc/neutron/neutron.conf keystone_authtoken project_name service
crudini --set /etc/neutron/neutron.conf keystone_authtoken username neutron
crudini --set /etc/neutron/neutron.conf keystone_authtoken password $NEUTRON_PASS
crudini --set /etc/neutron/neutron.conf oslo_concurrency lock_path /var/lib/neutron/tmp

# Configuration Linux Bridge
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini linux_bridge physical_interface_mappings "provider:$PROVIDER_INTERFACE"
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini vxlan enable_vxlan true
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini vxlan local_ip $MY_IP
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini vxlan l2_population true
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini securitygroup enable_security_group true
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini securitygroup firewall_driver neutron.agent.linux.iptables_firewall.IptablesFirewallDriver

# Configuration de Nova pour Neutron
crudini --set /etc/nova/nova.conf neutron auth_url "http://controller:5000"
crudini --set /etc/nova/nova.conf neutron auth_type password
crudini --set /etc/nova/nova.conf neutron project_domain_name Default
crudini --set /etc/nova/nova.conf neutron user_domain_name Default
crudini --set /etc/nova/nova.conf neutron region_name RegionOne
crudini --set /etc/nova/nova.conf neutron project_name service
crudini --set /etc/nova/nova.conf neutron username neutron
crudini --set /etc/nova/nova.conf neutron password $NEUTRON_PASS

systemctl restart nova-compute
systemctl restart neutron-linuxbridge-agent
systemctl enable neutron-linuxbridge-agent

echo "Neutron (Compute) installé et configuré"

# ========================================
# FIN DE L'INSTALLATION
# ========================================
echo ""
echo "====================================="
echo "INSTALLATION DU NŒUD COMPUTE TERMINÉE!"
echo "====================================="
echo ""
echo "Nœud: $CURRENT_HOSTNAME ($MY_IP)"
echo ""
echo "Services installés:"
echo "  - Nova Compute"
echo "  - Neutron Linux Bridge Agent"
echo ""
echo "Prochaines étapes:"
echo "  1. Sur le CONTRÔLEUR, découvrir ce nœud compute:"
echo "     # source /root/admin-openrc"
echo "     # openstack compute service list --service nova-compute"
echo "     # su -s /bin/sh -c \"nova-manage cell_v2 discover_hosts --verbose\" nova"
echo ""
echo "  2. Vérifier les agents réseau:"
echo "     # openstack network agent list"
echo ""
echo "  3. Si vous avez un autre nœud compute, installez-le maintenant"
echo "====================================="
