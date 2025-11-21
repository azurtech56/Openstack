#!/bin/bash

# Script d'installation du nœud CONTRÔLEUR OpenStack
# À exécuter sur 192.168.10.20 (controller)

set -e

echo "======================================="
echo "Installation OpenStack Controller Node"
echo "======================================="

# Vérifier que le script est exécuté en tant que root
if [ "$EUID" -ne 0 ]; then
    echo "Ce script doit être exécuté en tant que root (sudo)"
    exit 1
fi

# Vérifier que nous sommes sur le contrôleur
CURRENT_HOSTNAME=$(hostname)
if [ "$CURRENT_HOSTNAME" != "controller" ]; then
    echo "ERREUR: Ce script doit être exécuté sur le nœud 'controller'"
    echo "Hostname actuel: $CURRENT_HOSTNAME"
    exit 1
fi

# Charger les mots de passe
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ ! -f "$SCRIPT_DIR/passwords.env" ]; then
    echo "ERREUR: Fichier passwords.env non trouvé!"
    echo "Copiez passwords.env.example vers passwords.env et configurez vos mots de passe"
    exit 1
fi

source "$SCRIPT_DIR/passwords.env"

# Vérifier que les variables sont définies
if [ -z "$ADMIN_PASS" ] || [ -z "$DBPASS" ]; then
    echo "ERREUR: Mots de passe non configurés dans passwords.env"
    exit 1
fi

echo "Configuration chargée depuis passwords.env"
echo ""

# ========================================
# ÉTAPE 1: Installation de MariaDB
# ========================================
echo ""
echo "======================================="
echo "[1/9] Installation de MariaDB"
echo "======================================="

apt install -y mariadb-server python3-pymysql

# Configuration de MariaDB
cat > /etc/mysql/mariadb.conf.d/99-openstack.cnf << EOF
[mysqld]
bind-address = $CONTROLLER_IP
default-storage-engine = innodb
innodb_file_per_table = on
max_connections = 4096
collation-server = utf8_general_ci
character-set-server = utf8
EOF

systemctl restart mysql
systemctl enable mysql

# Sécurisation de MariaDB (compatible MariaDB 10.6+)
# Essayer sans mot de passe d'abord (première installation)
if mysql -u root -e "SELECT 1" &>/dev/null; then
    mysql << EOF
ALTER USER 'root'@'localhost' IDENTIFIED BY '$DBPASS';
DELETE FROM mysql.global_priv WHERE User='';
DELETE FROM mysql.global_priv WHERE User='root' AND Host NOT IN ('localhost', '127.0.0.1', '::1');
DROP DATABASE IF EXISTS test;
DELETE FROM mysql.db WHERE Db='test' OR Db='test\\_%';
FLUSH PRIVILEGES;
EOF
else
    # Si le mot de passe est déjà configuré, l'utiliser
    mysql -u root -p$DBPASS << EOF
DELETE FROM mysql.global_priv WHERE User='';
DELETE FROM mysql.global_priv WHERE User='root' AND Host NOT IN ('localhost', '127.0.0.1', '::1');
DROP DATABASE IF EXISTS test;
DELETE FROM mysql.db WHERE Db='test' OR Db='test\\_%';
FLUSH PRIVILEGES;
EOF
fi

echo "MariaDB installé et configuré"

# ========================================
# ÉTAPE 2: Installation de RabbitMQ
# ========================================
echo ""
echo "======================================="
echo "[2/9] Installation de RabbitMQ"
echo "======================================="

apt install -y rabbitmq-server

systemctl enable rabbitmq-server
systemctl start rabbitmq-server

# Création de l'utilisateur openstack
rabbitmqctl add_user openstack $RABBIT_PASS 2>/dev/null || true
rabbitmqctl set_permissions openstack ".*" ".*" ".*"

echo "RabbitMQ installé et configuré"

# ========================================
# ÉTAPE 3: Installation de Memcached
# ========================================
echo ""
echo "======================================="
echo "[3/9] Installation de Memcached"
echo "======================================="

apt install -y memcached python3-memcache

sed -i "s/-l 127.0.0.1/-l $CONTROLLER_IP/" /etc/memcached.conf

systemctl restart memcached
systemctl enable memcached

echo "Memcached installé et configuré"

# ========================================
# ÉTAPE 4: Installation de Keystone
# ========================================
echo ""
echo "======================================="
echo "[4/9] Installation de Keystone (Identity)"
echo "======================================="

# Création de la base de données
mysql -u root -p$DBPASS << EOF
CREATE DATABASE IF NOT EXISTS keystone;
GRANT ALL PRIVILEGES ON keystone.* TO 'keystone'@'localhost' IDENTIFIED BY '$KEYSTONE_DBPASS';
GRANT ALL PRIVILEGES ON keystone.* TO 'keystone'@'%' IDENTIFIED BY '$KEYSTONE_DBPASS';
FLUSH PRIVILEGES;
EOF

# Installation des paquets
apt install -y keystone

# Configuration de Keystone
crudini --set /etc/keystone/keystone.conf database connection "mysql+pymysql://keystone:$KEYSTONE_DBPASS@controller/keystone"
crudini --set /etc/keystone/keystone.conf token provider fernet

# Initialisation de la base de données
su -s /bin/sh -c "keystone-manage db_sync" keystone

# Initialisation des clés Fernet
keystone-manage fernet_setup --keystone-user keystone --keystone-group keystone
keystone-manage credential_setup --keystone-user keystone --keystone-group keystone

# Bootstrap de Keystone
keystone-manage bootstrap --bootstrap-password $ADMIN_PASS \
  --bootstrap-admin-url http://controller:5000/v3/ \
  --bootstrap-internal-url http://controller:5000/v3/ \
  --bootstrap-public-url http://controller:5000/v3/ \
  --bootstrap-region-id RegionOne

# Configuration d'Apache
echo "ServerName controller" >> /etc/apache2/apache2.conf

systemctl restart apache2

# Création du fichier adminrc
cat > /root/admin-openrc << EOF
export OS_USERNAME=admin
export OS_PASSWORD=$ADMIN_PASS
export OS_PROJECT_NAME=admin
export OS_USER_DOMAIN_NAME=Default
export OS_PROJECT_DOMAIN_NAME=Default
export OS_AUTH_URL=http://controller:5000/v3
export OS_IDENTITY_API_VERSION=3
export OS_IMAGE_API_VERSION=2
EOF

# Copier aussi dans le home de l'utilisateur qui a lancé sudo (si applicable)
if [ -n "$SUDO_USER" ]; then
    USER_HOME=$(eval echo ~$SUDO_USER)
    cp /root/admin-openrc "$USER_HOME/admin-openrc"
    chown $SUDO_USER:$SUDO_USER "$USER_HOME/admin-openrc"
    chmod 600 "$USER_HOME/admin-openrc"
    echo "Fichier admin-openrc copié dans $USER_HOME/admin-openrc"
fi

# Sourcer les credentials
source /root/admin-openrc

# Création du projet service
openstack project create --domain default --description "Service Project" service 2>/dev/null || true

echo "Keystone installé et configuré"

# ========================================
# ÉTAPE 5: Installation de Glance
# ========================================
echo ""
echo "======================================="
echo "[5/9] Installation de Glance (Image)"
echo "======================================="

# Création de la base de données
mysql -u root -p$DBPASS << EOF
CREATE DATABASE IF NOT EXISTS glance;
GRANT ALL PRIVILEGES ON glance.* TO 'glance'@'localhost' IDENTIFIED BY '$GLANCE_DBPASS';
GRANT ALL PRIVILEGES ON glance.* TO 'glance'@'%' IDENTIFIED BY '$GLANCE_DBPASS';
FLUSH PRIVILEGES;
EOF

source /root/admin-openrc

# Création de l'utilisateur et service
openstack user create --domain default --password $GLANCE_PASS glance 2>/dev/null || true
openstack role add --project service --user glance admin 2>/dev/null || true
openstack service create --name glance --description "OpenStack Image" image 2>/dev/null || true

# Création des endpoints
openstack endpoint create --region RegionOne image public http://controller:9292 2>/dev/null || true
openstack endpoint create --region RegionOne image internal http://controller:9292 2>/dev/null || true
openstack endpoint create --region RegionOne image admin http://controller:9292 2>/dev/null || true

# Installation des paquets
apt install -y glance

# Configuration de Glance
crudini --set /etc/glance/glance-api.conf database connection "mysql+pymysql://glance:$GLANCE_DBPASS@controller/glance"
crudini --set /etc/glance/glance-api.conf keystone_authtoken www_authenticate_uri "http://controller:5000"
crudini --set /etc/glance/glance-api.conf keystone_authtoken auth_url "http://controller:5000"
crudini --set /etc/glance/glance-api.conf keystone_authtoken memcached_servers "controller:11211"
crudini --set /etc/glance/glance-api.conf keystone_authtoken auth_type password
crudini --set /etc/glance/glance-api.conf keystone_authtoken project_domain_name Default
crudini --set /etc/glance/glance-api.conf keystone_authtoken user_domain_name Default
crudini --set /etc/glance/glance-api.conf keystone_authtoken project_name service
crudini --set /etc/glance/glance-api.conf keystone_authtoken username glance
crudini --set /etc/glance/glance-api.conf keystone_authtoken password $GLANCE_PASS
crudini --set /etc/glance/glance-api.conf paste_deploy flavor keystone
crudini --set /etc/glance/glance-api.conf glance_store stores "file,http"
crudini --set /etc/glance/glance-api.conf glance_store default_store file
crudini --set /etc/glance/glance-api.conf glance_store filesystem_store_datadir /var/lib/glance/images/

# Initialisation de la base de données
su -s /bin/sh -c "glance-manage db_sync" glance

systemctl restart glance-api
systemctl enable glance-api

echo "Glance installé et configuré"

# ========================================
# ÉTAPE 6: Installation de Placement
# ========================================
echo ""
echo "======================================="
echo "[6/9] Installation de Placement"
echo "======================================="

# Création de la base de données
mysql -u root -p$DBPASS << EOF
CREATE DATABASE IF NOT EXISTS placement;
GRANT ALL PRIVILEGES ON placement.* TO 'placement'@'localhost' IDENTIFIED BY '$PLACEMENT_DBPASS';
GRANT ALL PRIVILEGES ON placement.* TO 'placement'@'%' IDENTIFIED BY '$PLACEMENT_DBPASS';
FLUSH PRIVILEGES;
EOF

source /root/admin-openrc

# Création de l'utilisateur et service
openstack user create --domain default --password $PLACEMENT_PASS placement 2>/dev/null || true
openstack role add --project service --user placement admin 2>/dev/null || true
openstack service create --name placement --description "Placement API" placement 2>/dev/null || true

# Création des endpoints
openstack endpoint create --region RegionOne placement public http://controller:8778 2>/dev/null || true
openstack endpoint create --region RegionOne placement internal http://controller:8778 2>/dev/null || true
openstack endpoint create --region RegionOne placement admin http://controller:8778 2>/dev/null || true

# Installation des paquets
apt install -y placement-api

# Configuration de Placement
crudini --set /etc/placement/placement.conf placement_database connection "mysql+pymysql://placement:$PLACEMENT_DBPASS@controller/placement"
crudini --set /etc/placement/placement.conf api auth_strategy keystone
crudini --set /etc/placement/placement.conf keystone_authtoken auth_url "http://controller:5000/v3"
crudini --set /etc/placement/placement.conf keystone_authtoken memcached_servers "controller:11211"
crudini --set /etc/placement/placement.conf keystone_authtoken auth_type password
crudini --set /etc/placement/placement.conf keystone_authtoken project_domain_name Default
crudini --set /etc/placement/placement.conf keystone_authtoken user_domain_name Default
crudini --set /etc/placement/placement.conf keystone_authtoken project_name service
crudini --set /etc/placement/placement.conf keystone_authtoken username placement
crudini --set /etc/placement/placement.conf keystone_authtoken password $PLACEMENT_PASS

# Initialisation de la base de données
su -s /bin/sh -c "placement-manage db sync" placement

systemctl restart apache2

echo "Placement installé et configuré"

# ========================================
# ÉTAPE 7: Installation de Nova (Controller)
# ========================================
echo ""
echo "======================================="
echo "[7/9] Installation de Nova (Compute - Controller)"
echo "======================================="

# Création de la base de données
mysql -u root -p$DBPASS << EOF
CREATE DATABASE IF NOT EXISTS nova_api;
CREATE DATABASE IF NOT EXISTS nova;
CREATE DATABASE IF NOT EXISTS nova_cell0;
GRANT ALL PRIVILEGES ON nova_api.* TO 'nova'@'localhost' IDENTIFIED BY '$NOVA_DBPASS';
GRANT ALL PRIVILEGES ON nova_api.* TO 'nova'@'%' IDENTIFIED BY '$NOVA_DBPASS';
GRANT ALL PRIVILEGES ON nova.* TO 'nova'@'localhost' IDENTIFIED BY '$NOVA_DBPASS';
GRANT ALL PRIVILEGES ON nova.* TO 'nova'@'%' IDENTIFIED BY '$NOVA_DBPASS';
GRANT ALL PRIVILEGES ON nova_cell0.* TO 'nova'@'localhost' IDENTIFIED BY '$NOVA_DBPASS';
GRANT ALL PRIVILEGES ON nova_cell0.* TO 'nova'@'%' IDENTIFIED BY '$NOVA_DBPASS';
FLUSH PRIVILEGES;
EOF

source /root/admin-openrc

# Création de l'utilisateur et service
openstack user create --domain default --password $NOVA_PASS nova 2>/dev/null || true
openstack role add --project service --user nova admin 2>/dev/null || true
openstack service create --name nova --description "OpenStack Compute" compute 2>/dev/null || true

# Création des endpoints
openstack endpoint create --region RegionOne compute public http://controller:8774/v2.1 2>/dev/null || true
openstack endpoint create --region RegionOne compute internal http://controller:8774/v2.1 2>/dev/null || true
openstack endpoint create --region RegionOne compute admin http://controller:8774/v2.1 2>/dev/null || true

# Installation des paquets
apt install -y nova-api nova-conductor nova-novncproxy nova-scheduler

# Configuration de Nova
crudini --set /etc/nova/nova.conf api_database connection "mysql+pymysql://nova:$NOVA_DBPASS@controller/nova_api"
crudini --set /etc/nova/nova.conf database connection "mysql+pymysql://nova:$NOVA_DBPASS@controller/nova"
crudini --set /etc/nova/nova.conf DEFAULT transport_url "rabbit://openstack:$RABBIT_PASS@controller:5672/"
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
crudini --set /etc/nova/nova.conf DEFAULT my_ip $CONTROLLER_IP
crudini --set /etc/nova/nova.conf vnc enabled true
crudini --set /etc/nova/nova.conf vnc server_listen '$my_ip'
crudini --set /etc/nova/nova.conf vnc server_proxyclient_address '$my_ip'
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

# Initialisation des bases de données
su -s /bin/sh -c "nova-manage api_db sync" nova
su -s /bin/sh -c "nova-manage cell_v2 map_cell0" nova
su -s /bin/sh -c "nova-manage cell_v2 create_cell --name=cell1 --verbose" nova 2>/dev/null || true
su -s /bin/sh -c "nova-manage db sync" nova
su -s /bin/sh -c "nova-manage cell_v2 list_cells" nova

systemctl restart nova-api nova-scheduler nova-conductor nova-novncproxy
systemctl enable nova-api nova-scheduler nova-conductor nova-novncproxy

echo "Nova (Controller) installé et configuré"

# ========================================
# ÉTAPE 8: Installation de Neutron (Controller)
# ========================================
echo ""
echo "======================================="
echo "[8/9] Installation de Neutron (Network - Controller)"
echo "======================================="

# Création de la base de données
mysql -u root -p$DBPASS << EOF
CREATE DATABASE IF NOT EXISTS neutron;
GRANT ALL PRIVILEGES ON neutron.* TO 'neutron'@'localhost' IDENTIFIED BY '$NEUTRON_DBPASS';
GRANT ALL PRIVILEGES ON neutron.* TO 'neutron'@'%' IDENTIFIED BY '$NEUTRON_DBPASS';
FLUSH PRIVILEGES;
EOF

source /root/admin-openrc

# Création de l'utilisateur et service
openstack user create --domain default --password $NEUTRON_PASS neutron 2>/dev/null || true
openstack role add --project service --user neutron admin 2>/dev/null || true
openstack service create --name neutron --description "OpenStack Networking" network 2>/dev/null || true

# Création des endpoints
openstack endpoint create --region RegionOne network public http://controller:9696 2>/dev/null || true
openstack endpoint create --region RegionOne network internal http://controller:9696 2>/dev/null || true
openstack endpoint create --region RegionOne network admin http://controller:9696 2>/dev/null || true

# Installation des paquets
apt install -y neutron-server neutron-plugin-ml2 neutron-linuxbridge-agent neutron-dhcp-agent neutron-metadata-agent

# Configuration de Neutron
crudini --set /etc/neutron/neutron.conf database connection "mysql+pymysql://neutron:$NEUTRON_DBPASS@controller/neutron"
crudini --set /etc/neutron/neutron.conf DEFAULT core_plugin ml2
crudini --set /etc/neutron/neutron.conf DEFAULT service_plugins router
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
crudini --set /etc/neutron/neutron.conf DEFAULT notify_nova_on_port_status_changes true
crudini --set /etc/neutron/neutron.conf DEFAULT notify_nova_on_port_data_changes true
crudini --set /etc/neutron/neutron.conf nova auth_url "http://controller:5000"
crudini --set /etc/neutron/neutron.conf nova auth_type password
crudini --set /etc/neutron/neutron.conf nova project_domain_name Default
crudini --set /etc/neutron/neutron.conf nova user_domain_name Default
crudini --set /etc/neutron/neutron.conf nova region_name RegionOne
crudini --set /etc/neutron/neutron.conf nova project_name service
crudini --set /etc/neutron/neutron.conf nova username nova
crudini --set /etc/neutron/neutron.conf nova password $NOVA_PASS
crudini --set /etc/neutron/neutron.conf oslo_concurrency lock_path /var/lib/neutron/tmp

# Configuration ML2
crudini --set /etc/neutron/plugins/ml2/ml2_conf.ini ml2 type_drivers "flat,vlan,vxlan"
crudini --set /etc/neutron/plugins/ml2/ml2_conf.ini ml2 tenant_network_types vxlan
crudini --set /etc/neutron/plugins/ml2/ml2_conf.ini ml2 mechanism_drivers "linuxbridge,l2population"
crudini --set /etc/neutron/plugins/ml2/ml2_conf.ini ml2 extension_drivers port_security
crudini --set /etc/neutron/plugins/ml2/ml2_conf.ini ml2_type_flat flat_networks provider
crudini --set /etc/neutron/plugins/ml2/ml2_conf.ini ml2_type_vxlan vni_ranges "1:1000"
crudini --set /etc/neutron/plugins/ml2/ml2_conf.ini securitygroup enable_ipset true

# Configuration Linux Bridge
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini linux_bridge physical_interface_mappings "provider:$PROVIDER_INTERFACE"
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini vxlan enable_vxlan true
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini vxlan local_ip $CONTROLLER_IP
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini vxlan l2_population true
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini securitygroup enable_security_group true
crudini --set /etc/neutron/plugins/ml2/linuxbridge_agent.ini securitygroup firewall_driver neutron.agent.linux.iptables_firewall.IptablesFirewallDriver

# Configuration DHCP Agent
crudini --set /etc/neutron/dhcp_agent.ini DEFAULT interface_driver linuxbridge
crudini --set /etc/neutron/dhcp_agent.ini DEFAULT dhcp_driver neutron.agent.linux.dhcp.Dnsmasq
crudini --set /etc/neutron/dhcp_agent.ini DEFAULT enable_isolated_metadata true

# Configuration Metadata Agent
crudini --set /etc/neutron/metadata_agent.ini DEFAULT nova_metadata_host controller
crudini --set /etc/neutron/metadata_agent.ini DEFAULT metadata_proxy_shared_secret $METADATA_SECRET

# Configuration de Nova pour Neutron
crudini --set /etc/nova/nova.conf neutron auth_url "http://controller:5000"
crudini --set /etc/nova/nova.conf neutron auth_type password
crudini --set /etc/nova/nova.conf neutron project_domain_name Default
crudini --set /etc/nova/nova.conf neutron user_domain_name Default
crudini --set /etc/nova/nova.conf neutron region_name RegionOne
crudini --set /etc/nova/nova.conf neutron project_name service
crudini --set /etc/nova/nova.conf neutron username neutron
crudini --set /etc/nova/nova.conf neutron password $NEUTRON_PASS
crudini --set /etc/nova/nova.conf neutron service_metadata_proxy true
crudini --set /etc/nova/nova.conf neutron metadata_proxy_shared_secret $METADATA_SECRET

# Initialisation de la base de données
su -s /bin/sh -c "neutron-db-manage --config-file /etc/neutron/neutron.conf --config-file /etc/neutron/plugins/ml2/ml2_conf.ini upgrade head" neutron

systemctl restart nova-api
systemctl restart neutron-server neutron-linuxbridge-agent neutron-dhcp-agent neutron-metadata-agent
systemctl enable neutron-server neutron-linuxbridge-agent neutron-dhcp-agent neutron-metadata-agent

echo "Neutron (Controller) installé et configuré"

# ========================================
# ÉTAPE 9: Installation de Horizon (Dashboard)
# ========================================
echo ""
echo "======================================="
echo "[9/9] Installation de Horizon (Dashboard)"
echo "======================================="

apt install -y openstack-dashboard

# Configuration de Horizon
cat >> /etc/openstack-dashboard/local_settings.py << EOF

# Configuration personnalisée
OPENSTACK_HOST = "controller"
OPENSTACK_KEYSTONE_URL = "http://%s:5000/v3" % OPENSTACK_HOST
OPENSTACK_KEYSTONE_MULTIDOMAIN_SUPPORT = False
OPENSTACK_API_VERSIONS = {
    "identity": 3,
    "image": 2,
    "volume": 3,
}
OPENSTACK_KEYSTONE_DEFAULT_DOMAIN = "Default"
OPENSTACK_KEYSTONE_DEFAULT_ROLE = "user"
TIME_ZONE = "Europe/Paris"
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
CACHES = {
    'default': {
         'BACKEND': 'django.core.cache.backends.memcached.MemcachedCache',
         'LOCATION': 'controller:11211',
    }
}
EOF

# Rechargement d'Apache
systemctl reload apache2
systemctl restart apache2

echo "Horizon installé et configuré"

# ========================================
# FIN DE L'INSTALLATION
# ========================================
echo ""
echo "======================================="
echo "INSTALLATION DU CONTRÔLEUR TERMINÉE!"
echo "======================================="
echo ""
echo "Services installés:"
echo "  - MariaDB"
echo "  - RabbitMQ"
echo "  - Memcached"
echo "  - Keystone (Identity)"
echo "  - Glance (Image)"
echo "  - Placement"
echo "  - Nova (Compute API)"
echo "  - Neutron (Network)"
echo "  - Horizon (Dashboard)"
echo ""
echo "Accès au Dashboard:"
echo "  URL: http://$CONTROLLER_IP/horizon"
echo "  Utilisateur: admin"
echo "  Mot de passe: (voir passwords.env - ADMIN_PASS)"
echo ""
echo "Vérification des services:"
source /root/admin-openrc
openstack service list
echo ""
echo "Prochaines étapes:"
echo "  1. Vérifier que tous les services sont opérationnels"
echo "  2. Installer les nœuds compute avec 02-install-compute.sh"
echo "======================================="
