#!/usr/bin/env python3
"""
Portail Web OpenStack - Backend API
Permet la création et gestion de VMs via une interface web
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import os
import subprocess
import json
import sqlite3
from datetime import datetime
import secrets
import string

# Déterminer le chemin du dossier templates
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')

app = Flask(__name__, template_folder=TEMPLATE_DIR)
CORS(app)

# Configuration OpenStack
OPENSTACK_AUTH_URL = os.getenv('OS_AUTH_URL', 'http://controller:5000/v3')
OPENSTACK_USERNAME = os.getenv('OS_USERNAME', 'admin')
OPENSTACK_PASSWORD = os.getenv('OS_PASSWORD', 'Xazerty1')
OPENSTACK_PROJECT = os.getenv('OS_PROJECT_NAME', 'admin')
OPENSTACK_DOMAIN = os.getenv('OS_USER_DOMAIN_NAME', 'Default')

# Configuration réseau
NETWORK_NAME = 'provider'

# Chemin complet de la commande openstack
OPENSTACK_CMD = '/usr/bin/openstack'

# Templates disponibles
TEMPLATES = {
    'small': {'flavor': 'small', 'vcpu': 1, 'ram': '1 GB', 'disk': '10 GB'},
    'medium': {'flavor': 'medium', 'vcpu': 2, 'ram': '2 GB', 'disk': '20 GB'},
    'large': {'flavor': 'large', 'vcpu': 4, 'ram': '4 GB', 'disk': '40 GB'}
}

# Base de données
DB_PATH = '/var/www/portail/data/vms.db'

def init_db():
    """Initialise la base de données"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS vm_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(100) NOT NULL,
            vm_name VARCHAR(100) NOT NULL,
            vm_password VARCHAR(100) NOT NULL,
            template VARCHAR(20) NOT NULL,
            status VARCHAR(20) DEFAULT 'pending',
            openstack_id VARCHAR(100),
            ip_address VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            deleted_at TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def run_openstack_command(cmd):
    """Exécute une commande OpenStack"""
    env = os.environ.copy()
    env.update({
        'OS_AUTH_URL': OPENSTACK_AUTH_URL,
        'OS_USERNAME': OPENSTACK_USERNAME,
        'OS_PASSWORD': OPENSTACK_PASSWORD,
        'OS_PROJECT_NAME': OPENSTACK_PROJECT,
        'OS_USER_DOMAIN_NAME': OPENSTACK_DOMAIN,
        'OS_PROJECT_DOMAIN_NAME': OPENSTACK_DOMAIN,
        'OS_IDENTITY_API_VERSION': '3'
    })

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            env=env,
            timeout=30
        )
        return result.stdout, result.stderr, result.returncode
    except Exception as e:
        return '', str(e), 1

def generate_password(length=16):
    """Génère un mot de passe aléatoire sécurisé"""
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def create_cloud_init_config(username, password, hostname):
    """Crée la configuration cloud-init pour l'utilisateur"""
    cloud_config = f"""#cloud-config
hostname: {hostname}
fqdn: {hostname}.localdomain
manage_etc_hosts: true

users:
  - name: {username}
    groups: sudo
    shell: /bin/bash
    sudo: ALL=(ALL) NOPASSWD:ALL
    lock_passwd: false

ssh_pwauth: true

chpasswd:
  expire: false
  users:
    - name: {username}
      password: {password}
      type: text

package_update: true
package_upgrade: true

runcmd:
  - echo "VM créée via le portail OpenStack" > /etc/motd
  - hostnamectl set-hostname {hostname}
  - sleep 5
"""
    return cloud_config

@app.route('/')
def index():
    """Page d'accueil"""
    return render_template('index.html')

@app.route('/api/templates', methods=['GET'])
def get_templates():
    """Retourne la liste des templates disponibles"""
    return jsonify(TEMPLATES)

@app.route('/api/vm/create', methods=['POST'])
def create_vm():
    """Crée une nouvelle VM"""
    data = request.json

    # Validation des données
    username = data.get('username', '').strip()
    vm_name = data.get('vm_name', '').strip()
    vm_password = data.get('vm_password', '').strip()
    template = data.get('template', '').strip()

    if not username or not vm_name or not vm_password or not template:
        return jsonify({'error': 'Tous les champs sont requis'}), 400

    if template not in TEMPLATES:
        return jsonify({'error': 'Template invalide'}), 400

    # Validation du nom de VM (alphanumérique + tirets)
    if not vm_name.replace('-', '').replace('_', '').isalnum():
        return jsonify({'error': 'Nom de VM invalide (alphanumérique et tirets uniquement)'}), 400

    # Créer la configuration cloud-init
    cloud_config = create_cloud_init_config(username, vm_password, vm_name)
    cloud_init_file = f'/tmp/cloud-init-{vm_name}.yaml'

    try:
        with open(cloud_init_file, 'w') as f:
            f.write(cloud_config)

        # Récupérer l'ID du réseau
        net_cmd = f"{OPENSTACK_CMD} network list -f value -c ID -c Name | /usr/bin/grep provider | /usr/bin/awk '{{print $1}}'"
        net_id, stderr, rc = run_openstack_command(net_cmd)
        net_id = net_id.strip()

        if not net_id:
            return jsonify({'error': 'Réseau provider non trouvé'}), 500

        # Récupérer l'ID du security group default du projet admin
        sg_cmd = f"{OPENSTACK_CMD} security group list --project admin -f value -c ID -c Name | /usr/bin/grep default | /usr/bin/awk '{{print $1}}'"
        sg_id, _, sg_rc = run_openstack_command(sg_cmd)
        sg_id = sg_id.strip()

        # Créer la VM
        flavor = TEMPLATES[template]['flavor']
        # Si on a trouvé un security group, l'utiliser, sinon ne pas en spécifier
        if sg_id and sg_rc == 0:
            create_cmd = f"""
{OPENSTACK_CMD} server create \\
  --flavor {flavor} \\
  --image Debian-13 \\
  --nic net-id={net_id} \\
  --security-group {sg_id} \\
  --user-data {cloud_init_file} \\
  {vm_name} \\
  -f json
"""
        else:
            # Pas de security group spécifique, OpenStack utilisera le défaut
            create_cmd = f"""
{OPENSTACK_CMD} server create \\
  --flavor {flavor} \\
  --image Debian-13 \\
  --nic net-id={net_id} \\
  --user-data {cloud_init_file} \\
  {vm_name} \\
  -f json
"""

        stdout, stderr, rc = run_openstack_command(create_cmd)

        if rc != 0:
            return jsonify({'error': f'Erreur création VM: {stderr}'}), 500

        # Parser le résultat
        vm_info = json.loads(stdout)
        openstack_id = vm_info.get('id', '')

        # Enregistrer dans la DB
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            INSERT INTO vm_requests (username, vm_name, vm_password, template, status, openstack_id)
            VALUES (?, ?, ?, ?, 'creating', ?)
        ''', (username, vm_name, vm_password, template, openstack_id))
        conn.commit()
        vm_id = c.lastrowid
        conn.close()

        # Nettoyer le fichier cloud-init
        os.remove(cloud_init_file)

        return jsonify({
            'success': True,
            'id': vm_id,
            'message': f'VM {vm_name} en cours de création',
            'openstack_id': openstack_id
        })

    except Exception as e:
        if os.path.exists(cloud_init_file):
            os.remove(cloud_init_file)
        return jsonify({'error': str(e)}), 500

@app.route('/api/vm/list', methods=['GET'])
def list_vms():
    """Liste toutes les VMs"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('''
        SELECT id, username, vm_name, template, status, ip_address, created_at, openstack_id
        FROM vm_requests
        WHERE deleted_at IS NULL
        ORDER BY created_at DESC
    ''')
    vms = [dict(row) for row in c.fetchall()]
    conn.close()

    # Mettre à jour les statuts et IPs
    for vm in vms:
        if vm['openstack_id'] and vm['status'] != 'active':
            # Récupérer le statut actuel
            cmd = f"{OPENSTACK_CMD} server show {vm['openstack_id']} -f json"
            stdout, stderr, rc = run_openstack_command(cmd)

            if rc == 0:
                try:
                    server_info = json.loads(stdout)
                    status = server_info.get('status', '').lower()
                    addresses = server_info.get('addresses', {})

                    # Extraire l'IP depuis le dictionnaire addresses
                    ip = None
                    if isinstance(addresses, dict):
                        # Récupérer la première IP du réseau provider
                        provider_ips = addresses.get('provider', [])
                        if provider_ips and len(provider_ips) > 0:
                            ip = provider_ips[0]

                    if ip:
                        vm['ip_address'] = ip

                        # Mettre à jour la DB
                        conn = sqlite3.connect(DB_PATH)
                        c = conn.cursor()
                        c.execute('UPDATE vm_requests SET status=?, ip_address=? WHERE id=?',
                                (status, ip, vm['id']))
                        conn.commit()
                        conn.close()

                    vm['status'] = status
                except:
                    pass

    return jsonify(vms)

@app.route('/api/vm/<int:vm_id>', methods=['DELETE'])
def delete_vm(vm_id):
    """Supprime une VM"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT openstack_id, vm_name FROM vm_requests WHERE id=?', (vm_id,))
    row = c.fetchone()

    if not row:
        conn.close()
        return jsonify({'error': 'VM non trouvée'}), 404

    openstack_id, vm_name = row

    # Supprimer dans OpenStack
    if openstack_id:
        cmd = f"{OPENSTACK_CMD} server delete {openstack_id}"
        run_openstack_command(cmd)

    # Marquer comme supprimée dans la DB
    c.execute('UPDATE vm_requests SET deleted_at=?, status=? WHERE id=?',
              (datetime.now().isoformat(), 'deleted', vm_id))
    conn.commit()
    conn.close()

    return jsonify({'success': True, 'message': f'VM {vm_name} supprimée'})

@app.route('/api/vm/<int:vm_id>/status', methods=['GET'])
def get_vm_status(vm_id):
    """Récupère le statut d'une VM"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM vm_requests WHERE id=?', (vm_id,))
    vm = c.fetchone()
    conn.close()

    if not vm:
        return jsonify({'error': 'VM non trouvée'}), 404

    return jsonify(dict(vm))

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
