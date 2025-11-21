#!/usr/bin/env python3
"""
Portail Web Intégré - OpenStack + Kubernetes
POC BITS: Cloud Privé Hybride
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from dotenv import load_dotenv
import os
import subprocess
import json
import sqlite3
from datetime import datetime
import secrets
import string
import time

# ============================================
# Configuration des Chemins
# ============================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, 'templates')
STATIC_DIR = os.path.join(BASE_DIR, 'static')
MANAGERS_DIR = os.path.join(BASE_DIR, 'managers')

app = Flask(__name__, template_folder=TEMPLATE_DIR, static_folder=STATIC_DIR)
load_dotenv()
CORS(app)

# ============================================
# Configuration OpenStack
# ============================================
OPENSTACK_AUTH_URL = os.getenv('OS_AUTH_URL', 'http://controller:5000/v3')
OPENSTACK_USERNAME = os.getenv('OS_USERNAME', 'admin')
OPENSTACK_PASSWORD = os.getenv('OS_PASSWORD')
if not OPENSTACK_PASSWORD:
    raise ValueError("CRITICAL: OS_PASSWORD environment variable must be set!")
OPENSTACK_PROJECT = os.getenv('OS_PROJECT_NAME', 'admin')
OPENSTACK_DOMAIN = os.getenv('OS_USER_DOMAIN_NAME', 'Default')
OPENSTACK_CMD = '/usr/bin/openstack'

# ============================================
# Configuration Kubernetes
# ============================================
KUBECONFIG = os.getenv('KUBECONFIG', '/var/www/portail-unified/.kube/config')
KUBECTL_CMD = '/usr/bin/kubectl'

# ============================================
# Import des Managers
# ============================================
import sys
sys.path.insert(0, MANAGERS_DIR)

# Import Big Data Managers (Phase 4.2)
try:
    from spark_job_manager import SparkJobManager
    from hdfs_upload_proxy import HDFSUploadAPI
    from result_download_manager import ResultDownloadManager
    print("✓ Spark Job Manager, HDFS Upload Proxy, Result Download Manager initialized (Phase 4.2)")
except (ImportError, Exception) as e:
    print(f"⚠ Phase 4.2 managers not available: {e}")

# Import Database Provisioner (Phase 3)
try:
    from database_manager import DatabaseManager
    DB_PROVISIONER = DatabaseManager()
    print("✓ DatabaseManager initialized (OpenStack VMs)")
except (ImportError, Exception) as e:
    DB_PROVISIONER = None
    print(f"⚠ DatabaseManager not available: {e}")

# Import Kubernetes Database Provisioner (Phase 3b)
try:
    from kubernetes_database_provisioner import KubernetesDatabaseProvisioner
    K8S_DB_PROVISIONER = KubernetesDatabaseProvisioner(kubeconfig=KUBECONFIG)
    K8S_PROVISIONER_READY = True
    print(f"✓ KubernetesDatabaseProvisioner initialized with KUBECONFIG={KUBECONFIG}")
except (ImportError, Exception) as e:
    K8S_DB_PROVISIONER = None
    K8S_PROVISIONER_READY = False
    print(f"⚠ KubernetesDatabaseProvisioner not available: {e}")

# ============================================
# Templates et Namespaces
# ============================================
TEMPLATES = {
    'small': {
        'flavor': 'small',
        'vcpu': 1,
        'ram': '1 GB',
        'disk': '10 GB',
        'type': 'vm',
        'description': 'Small - 1 vCPU, 1GB RAM, 10GB Disk - Pour applications légères et développement'
    },
    'medium': {
        'flavor': 'medium',
        'vcpu': 2,
        'ram': '2 GB',
        'disk': '20 GB',
        'type': 'vm',
        'description': 'Medium - 2 vCPU, 2GB RAM, 20GB Disk - Pour applications standard'
    },
    'large': {
        'flavor': 'large',
        'vcpu': 4,
        'ram': '4 GB',
        'disk': '40 GB',
        'type': 'vm',
        'description': 'Large - 4 vCPU, 4GB RAM, 40GB Disk - Pour applications critiques'
    },
    'docker': {
        'flavor': 'docker',
        'vcpu': 2,
        'ram': '4 GB',
        'disk': '30 GB',
        'type': 'docker',
        'description': 'Docker Host - 2 vCPU, 4GB RAM, 30GB Disk - VM avec Docker et Docker-Compose préinstallés'
    }
}

K8S_NAMESPACES = {
    'poc': {'name': 'poc', 'label': 'POC BITS'},
    'production': {'name': 'production', 'label': 'Production'},
    'staging': {'name': 'staging', 'label': 'Staging'}
}

# ============================================
# Base de données
# ============================================
DB_PATH = '/var/www/portail-unified/data/resources.db'

def init_db():
    """Initialise la base de données"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Table pour les VMs
    c.execute('''
        CREATE TABLE IF NOT EXISTS vm_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(100) NOT NULL,
            vm_name VARCHAR(100) NOT NULL,
            template VARCHAR(20) NOT NULL,
            status VARCHAR(20) DEFAULT 'creating',
            openstack_id VARCHAR(100),
            ip_address VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Table pour les conteneurs Kubernetes
    c.execute('''
        CREATE TABLE IF NOT EXISTS container_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(100) NOT NULL,
            app_name VARCHAR(100) NOT NULL,
            image VARCHAR(255) NOT NULL,
            namespace VARCHAR(50) DEFAULT 'poc',
            replicas INTEGER DEFAULT 1,
            status VARCHAR(20) DEFAULT 'creating',
            pod_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Table pour les déploiements Docker Standalone (VM + Conteneur)
    c.execute('''
        CREATE TABLE IF NOT EXISTS docker_deployments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(100) NOT NULL,
            container_name VARCHAR(100) UNIQUE NOT NULL,
            image VARCHAR(255) NOT NULL,
            ports TEXT,
            volumes TEXT,
            env_vars TEXT,
            vm_id VARCHAR(100),
            vm_name VARCHAR(100),
            vm_ip VARCHAR(50),
            container_id VARCHAR(255),
            status VARCHAR(20) DEFAULT 'creating',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Table pour les déploiements de bases de données (Phase 3)
    c.execute('''
        CREATE TABLE IF NOT EXISTS database_deployments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(100) NOT NULL,
            vm_id VARCHAR(100) UNIQUE,
            vm_name VARCHAR(100),
            database_type VARCHAR(20) NOT NULL,
            database_name VARCHAR(100) NOT NULL,
            admin_user VARCHAR(100),
            admin_password VARCHAR(255),
            app_user VARCHAR(100),
            app_password VARCHAR(255),
            port INTEGER,
            vm_ip VARCHAR(50),
            status VARCHAR(20) DEFAULT 'creating',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Table pour les déploiements de bases de données Kubernetes (Phase 3b)
    c.execute('''
        CREATE TABLE IF NOT EXISTS kubernetes_deployments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username VARCHAR(100) NOT NULL,
            deployment_name VARCHAR(100) UNIQUE,
            service_name VARCHAR(100),
            database_type VARCHAR(20) NOT NULL,
            database_name VARCHAR(100) NOT NULL,
            admin_password VARCHAR(255),
            app_user VARCHAR(100),
            app_password VARCHAR(255),
            port INTEGER,
            service_ip VARCHAR(50),
            status VARCHAR(20) DEFAULT 'deploying',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()

def run_command(cmd, env=None):
    """Exécute une commande shell"""
    try:
        full_env = os.environ.copy()
        if env:
            full_env.update(env)

        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            env=full_env,
            timeout=30
        )
        return result.stdout, result.stderr, result.returncode
    except Exception as e:
        return '', str(e), 1

def run_openstack_command(cmd):
    """Exécute une commande OpenStack"""
    env = {
        'OS_AUTH_URL': OPENSTACK_AUTH_URL,
        'OS_USERNAME': OPENSTACK_USERNAME,
        'OS_PASSWORD': OPENSTACK_PASSWORD,
        'OS_PROJECT_NAME': OPENSTACK_PROJECT,
        'OS_USER_DOMAIN_NAME': OPENSTACK_DOMAIN,
        'OS_PROJECT_DOMAIN_NAME': OPENSTACK_DOMAIN,
        'OS_IDENTITY_API_VERSION': '3'
    }
    return run_command(cmd, env)

def run_kubectl_command(cmd):
    """Exécute une commande kubectl"""
    env = {'KUBECONFIG': KUBECONFIG}
    return run_command(cmd, env)

# ============================================
# Blueprint Registration - Spark Jobs API (Phase 4.2)
# ============================================

try:
    from apis.spark_jobs_api import spark_api
    app.register_blueprint(spark_api)
    print("✓ Spark Jobs API Blueprint registered (Phase 4.2)")
except (ImportError, Exception) as e:
    print(f"⚠ Spark Jobs API Blueprint not available: {e}")

# ============================================
# Blueprint Registration - Big Data (Phase 4.3)
# ============================================

try:
    from blueprints.bigdata_bp import register_bigdata_blueprint
    register_bigdata_blueprint(app)
    print("✓ Big Data Blueprint registered (Phase 4.3)")
except (ImportError, Exception) as e:
    print(f"⚠ Big Data Blueprint not available: {e}")

# ============================================
# Routes - Dashboard
# ============================================

@app.route('/')
def index():
    """Page d'accueil"""
    return render_template('index.html')

@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    """Retourne les stats du dashboard"""
    try:
        # Stats OpenStack
        vm_cmd = f"{OPENSTACK_CMD} server list -f json"
        vm_output, _, _ = run_openstack_command(vm_cmd)
        vm_count = len(json.loads(vm_output)) if vm_output else 0

        # Stats Kubernetes
        pod_cmd = f"{KUBECTL_CMD} get pods --all-namespaces --output json"
        pod_output, _, _ = run_kubectl_command(pod_cmd)
        pod_count = len(json.loads(pod_output).get('items', [])) if pod_output else 0

        # Stats Kubernetes Databases
        db_count = 0
        if K8S_DB_PROVISIONER:
            databases = K8S_DB_PROVISIONER.list_databases()
            db_count = len(databases) if databases else 0

        return jsonify({
            'vms': {'count': vm_count, 'platform': 'OpenStack'},
            'containers': {'count': pod_count, 'platform': 'Kubernetes'},
            'databases': {'count': db_count, 'platform': 'Kubernetes'},
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================
# Routes - OpenStack VMs
# ============================================

@app.route('/api/templates', methods=['GET'])
def get_templates():
    """Retourne les templates disponibles"""
    return jsonify(TEMPLATES)

@app.route('/api/vm/create', methods=['POST'])
def create_vm():
    """Crée une VM OpenStack"""
    data = request.json
    username = data.get('username', '').strip()
    vm_name = data.get('vm_name', '').strip()
    vm_password = data.get('vm_password', '').strip()
    template = data.get('template', 'medium')

    if not username or not vm_name or not vm_password:
        return jsonify({'error': 'Tous les champs sont requis'}), 400

    try:
        # Créer la VM via OpenStack
        flavor = TEMPLATES[template]['flavor']
        create_cmd = f"""
{OPENSTACK_CMD} server create \\
  --flavor {flavor} \\
  --image Debian-13 \\
  --nic net-id=provider \\
  {vm_name} \\
  -f json
"""

        output, stderr, rc = run_openstack_command(create_cmd)
        if rc != 0:
            return jsonify({'error': f'Erreur OpenStack: {stderr}'}), 500

        vm_data = json.loads(output)
        vm_id = vm_data['id']

        # Enregistrer dans la BD
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            INSERT INTO vm_requests (username, vm_name, template, status, openstack_id)
            VALUES (?, ?, ?, ?, ?)
        ''', (username, vm_name, template, 'creating', vm_id))
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'id': vm_id,
            'message': f'VM {vm_name} en cours de création'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/vm/list', methods=['GET'])
def list_vms():
    """Liste les VMs"""
    try:
        list_cmd = f"{OPENSTACK_CMD} server list -f json"
        output, _, _ = run_openstack_command(list_cmd)

        if not output:
            return jsonify({'vms': []})

        vms = json.loads(output)
        return jsonify({'vms': vms})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/vm/delete/<vm_id>', methods=['DELETE'])
def delete_vm(vm_id):
    """Supprime une VM"""
    try:
        delete_cmd = f"{OPENSTACK_CMD} server delete {vm_id}"
        _, stderr, rc = run_openstack_command(delete_cmd)

        if rc != 0:
            return jsonify({'error': f'Erreur OpenStack: {stderr}'}), 500

        return jsonify({'success': True, 'message': f'VM {vm_id} supprimée'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================
# Routes - Kubernetes Conteneurs
# ============================================

@app.route('/api/k8s/namespaces', methods=['GET'])
def get_k8s_namespaces():
    """Retourne les namespaces Kubernetes"""
    return jsonify(K8S_NAMESPACES)

@app.route('/api/container/create', methods=['POST'])
def create_container():
    """Crée un conteneur Kubernetes"""
    data = request.json
    username = data.get('username', '').strip()
    app_name = data.get('app_name', '').strip()
    image = data.get('image', '').strip()
    namespace = data.get('namespace', 'poc')
    replicas = data.get('replicas', 1)

    if not username or not app_name or not image:
        return jsonify({'error': 'Tous les champs sont requis'}), 400

    try:
        # Créer le namespace s'il n'existe pas
        ns_cmd = f"{KUBECTL_CMD} create namespace {namespace} --dry-run=client -o yaml | {KUBECTL_CMD} apply -f -"
        run_kubectl_command(ns_cmd)

        # Créer le deployment
        deploy_cmd = f"""
{KUBECTL_CMD} create deployment {app_name} \\
  --image={image} \\
  --replicas={replicas} \\
  -n {namespace} \\
  --dry-run=client -o yaml | {KUBECTL_CMD} apply -f -
"""

        output, stderr, rc = run_kubectl_command(deploy_cmd)
        if rc != 0:
            return jsonify({'error': f'Erreur Kubernetes: {stderr}'}), 500

        # Enregistrer dans la BD
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            INSERT INTO container_requests (username, app_name, image, namespace, replicas, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (username, app_name, image, namespace, replicas, 'creating'))
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'app': app_name,
            'namespace': namespace,
            'image': image,
            'replicas': replicas,
            'message': f'Déploiement {app_name} en cours'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/container/list', methods=['GET'])
def list_containers():
    """Liste les conteneurs/deployments des namespaces pertinents"""
    try:
        # Namespaces to display (user/application namespaces only)
        allowed_namespaces = ['production', 'pre-production', 'developpement']

        deployments_cmd = f"{KUBECTL_CMD} get deployments -A -o json"
        output, _, _ = run_kubectl_command(deployments_cmd)

        if not output:
            return jsonify({'containers': []})

        deployments = json.loads(output)

        # Filter deployments to only include allowed namespaces
        filtered_deployments = [
            item for item in deployments.get('items', [])
            if item.get('metadata', {}).get('namespace') in allowed_namespaces
        ]

        return jsonify({'containers': filtered_deployments})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/container/logs/<app_name>/<namespace>', methods=['GET'])
def get_container_logs(app_name, namespace):
    """Retourne les logs d'un conteneur"""
    try:
        logs_cmd = f"{KUBECTL_CMD} logs -l app={app_name} -n {namespace} --tail=100"
        output, stderr, rc = run_kubectl_command(logs_cmd)

        return jsonify({
            'app': app_name,
            'namespace': namespace,
            'logs': output if rc == 0 else stderr
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/container/delete/<app_name>/<namespace>', methods=['DELETE'])
def delete_container(app_name, namespace):
    """Supprime un déploiement Kubernetes"""
    try:
        delete_cmd = f"{KUBECTL_CMD} delete deployment {app_name} -n {namespace}"
        _, stderr, rc = run_kubectl_command(delete_cmd)

        if rc != 0:
            return jsonify({'error': f'Erreur Kubernetes: {stderr}'}), 500

        return jsonify({'success': True, 'message': f'Déploiement {app_name} supprimé'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================
# Routes - Docker Standalone (VM + Container)
# ============================================

@app.route('/api/docker/deploy', methods=['POST'])
def deploy_docker():
    """Déploie une VM Docker avec un conteneur"""
    data = request.json
    container_name = data.get('container_name', '').strip()
    image = data.get('image', '').strip()
    ports = data.get('ports', '').strip()
    volumes = data.get('volumes', '').strip()
    env_vars = data.get('env_vars', {})
    username = data.get('username', '').strip()

    if not container_name or not image or not username:
        return jsonify({'error': 'Champs requis: container_name, image, username'}), 400

    try:
        # Define vm_name early so it's available throughout the function
        vm_name = f"docker-{container_name}"

        # Use provided password or generate a secure one
        ssh_password = data.get('ssh_password', '').strip()
        if ssh_password:
            password = ssh_password
        else:
            password = secrets.token_urlsafe(16)

        # 1. Créer un script cloud-init avec les paramètres du conteneur
        # Use single braces so Python f-string will interpolate the variables
        cloud_init_script = f"""#!/bin/bash

echo "=== Déploiement VM Docker avec Conteneur ==="
echo "VM: {vm_name}"
echo "Conteneur: {container_name}"
echo "Date: $(date)"
echo

# ----------------------------
# 1. Mise à jour rapide
# ----------------------------
echo "[1/8] Mise à jour du système..."
apt-get update -y
apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release

# ----------------------------
# 2. Installation Docker
# ----------------------------
echo "[2/8] Installation de Docker..."

# Ajout clé Docker
curl -fsSL https://download.docker.com/linux/debian/gpg \\
    | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg 2>/dev/null

# Ajout dépôt (utilise bookworm car Trixie n'est pas supporté)
echo \\
"deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] \\
https://download.docker.com/linux/debian bookworm stable" \\
    | tee /etc/apt/sources.list.d/docker.list > /dev/null

apt-get update -y
apt-get install -y docker-ce docker-ce-cli containerd.io 2>/dev/null

# ----------------------------
# 3. Démarrage de Docker
# ----------------------------
echo "[3/8] Démarrage de Docker..."
systemctl enable --now docker

# ----------------------------
# 4. Configuration du hostname
# ----------------------------
echo "[4/8] Configuration du hostname..."
hostnamectl set-hostname {vm_name}

sed -i "s/^127.0.1.1.*/127.0.1.1 {vm_name}/" /etc/hosts

# ----------------------------
# 5. Création de l'utilisateur
# ----------------------------
echo "[5/8] Configuration du compte utilisateur..."

useradd -m -s /bin/bash -G docker {username} 2>/dev/null || true
echo "{username}:{password}" | chpasswd
usermod -aG docker {username}

# Enable SSH password authentication
# More robust method that works with various sshd_config formats
if ! grep -q "^PasswordAuthentication yes" /etc/ssh/sshd_config; then
    # Comment out any existing PasswordAuthentication no
    sed -i 's/^PasswordAuthentication no/#PasswordAuthentication no/g' /etc/ssh/sshd_config
    # Add PasswordAuthentication yes if not present
    echo "PasswordAuthentication yes" >> /etc/ssh/sshd_config
fi
# Restart SSH daemon
systemctl restart ssh 2>/dev/null || systemctl restart sshd 2>/dev/null || true
sleep 1

# ----------------------------
# 6. Déploiement du conteneur Docker
# ----------------------------
echo "[6/8] Déploiement du conteneur Docker..."
CONTAINER_NAME="{container_name}"
IMAGE="{image}"
PORTS="{ports}"
VOLUMES="{volumes}"
ENV_VARS='{json.dumps(env_vars) if env_vars else "{{}}"}'

# Construire la commande docker run
DOCKER_CMD="docker run -d --name $CONTAINER_NAME"

# Ajouter les ports
if [ ! -z "$PORTS" ] && [ "$PORTS" != "None" ]; then
    IFS=',' read -ra PORT_ARRAY <<< "$PORTS"
    for port in "${{PORT_ARRAY[@]}}"; do
        [ ! -z "$port" ] && DOCKER_CMD="$DOCKER_CMD -p $port"
    done
fi

# Ajouter les volumes
if [ ! -z "$VOLUMES" ] && [ "$VOLUMES" != "None" ]; then
    IFS=',' read -ra VOLUME_ARRAY <<< "$VOLUMES"
    for volume in "${{VOLUME_ARRAY[@]}}"; do
        [ ! -z "$volume" ] && DOCKER_CMD="$DOCKER_CMD -v $volume"
    done
fi

# Ajouter les variables d'environnement
if [ ! -z "$ENV_VARS" ] && [ "$ENV_VARS" != "{{}}" ]; then
    # Parse JSON environment variables and add as -e flags
    ENV_JSON=$(echo "$ENV_VARS" | python3 -c "import sys, json; d=json.load(sys.stdin); print(' '.join(['-e '+k+'='+v for k,v in d.items()]))" 2>/dev/null || echo "")
    [ ! -z "$ENV_JSON" ] && DOCKER_CMD="$DOCKER_CMD $ENV_JSON"
fi

# Ajouter l'image et démarrer
DOCKER_CMD="$DOCKER_CMD $IMAGE"

echo "[7/8] Démarrage du conteneur..."
eval $DOCKER_CMD
sleep 2

# Vérification
echo "[8/8] Vérification et finalisation..."
docker ps | grep $CONTAINER_NAME && echo "✅ Conteneur Docker déployé: $CONTAINER_NAME" || echo "⚠️ Vérification du conteneur..."

echo ""
echo "=== Déploiement Terminé ==="
echo "VM: {vm_name}"
echo "Conteneur: {container_name}"
echo "Utilisateur: {username}"
echo "Mot de passe: (masqué)"
echo "Date: $(date)"

# Debug: Vérifier que l'utilisateur existe et peut se connecter
echo ""
echo "=== Vérification de l'utilisateur ==="
id {username} 2>/dev/null && echo "✅ Utilisateur {username} créé" || echo "⚠️ Utilisateur non trouvé"
grep "^{username}:" /etc/passwd && echo "✅ Utilisateur dans /etc/passwd" || echo "⚠️ Utilisateur pas dans /etc/passwd"
grep "^{username}:" /etc/shadow && echo "✅ Utilisateur dans /etc/shadow" || echo "⚠️ Utilisateur pas dans /etc/shadow"
"""

        # 2. Créer une VM avec le template Docker
        # Write cloud-init script to file and pass it to OpenStack CLI
        # (OpenStack CLI will read it and send to Nova)

        try:
            # Save script to file for OpenStack CLI to read
            scripts_dir = '/tmp/cloud-init-scripts'
            os.makedirs(scripts_dir, exist_ok=True)
            cloud_init_filename = f"docker-{container_name}-{int(time.time())}.sh"
            cloud_init_file = f"{scripts_dir}/{cloud_init_filename}"

            with open(cloud_init_file, 'w') as f:
                f.write(cloud_init_script)

            create_vm_cmd = f"""
{OPENSTACK_CMD} server create \\
  --flavor medium \\
  --image Debian-13 \\
  --nic net-id=provider \\
  --user-data {cloud_init_file} \\
  --format json \\
  {vm_name} \\
  -f json
"""

            stdout, stderr, rc = run_openstack_command(create_vm_cmd)

            if rc != 0:
                return jsonify({'error': f'Erreur OpenStack: {stderr}'}), 500

            vm_data = json.loads(stdout)
            vm_id = vm_data.get('id')

            # 3. Enregistrer en base de données (status: creating)
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('''
                INSERT INTO docker_deployments
                (username, container_name, image, ports, volumes, env_vars, vm_id, vm_name, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                username,
                container_name,
                image,
                ports if ports else None,
                volumes if volumes else None,
                json.dumps(env_vars) if env_vars else None,
                vm_id,
                vm_name,
                'creating'
            ))
            conn.commit()
            conn.close()

            # Format a user-friendly response with SSH credentials
            ssh_details = f"""✅ Déploiement lancé avec succès!

Informations d'accès SSH:
─────────────────────
Utilisateur: {username}
Mot de passe: {password}

VM: {vm_name}
Conteneur: {container_name}

⏳ La VM démarre en ce moment...
Attendez 1-2 minutes avant de vous connecter par SSH.

Commande SSH: ssh {username}@<adresse_ip_vm>

⚠️ Sécurité: Changez ce mot de passe dès que possible!"""

            return jsonify({
                'success': True,
                'vm_id': vm_id,
                'vm_name': vm_name,
                'container_name': container_name,
                'status': 'creating',
                'credentials': {
                    'username': username,
                    'password': password,
                    'note': 'Changez ce mot de passe dès que possible pour la sécurité'
                },
                'message': f"Déploiement Docker '{container_name}' en cours. La VM {vm_name} sera prête dans 1-2 minutes.",
                'vm_access': f"SSH: ssh {username}@<vm_ip>",
                'details': ssh_details
            })

        finally:
            # Keep the file for debugging, but note: you may want to clean it up periodically
            # For now, we'll leave it so OpenStack can potentially access it later
            # In production, add a cleanup task that removes files older than 1 hour
            pass

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/docker/list', methods=['GET'])
def list_docker():
    """Liste les déploiements Docker"""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT * FROM docker_deployments ORDER BY created_at DESC')
        rows = c.fetchall()
        conn.close()

        deployments = []
        for row in rows:
            deployments.append({
                'id': row[0],
                'username': row[1],
                'container_name': row[2],
                'image': row[3],
                'ports': row[4],
                'volumes': row[5],
                'env_vars': row[6],
                'vm_id': row[7],
                'vm_name': row[8],
                'vm_ip': row[9],
                'container_id': row[10],
                'status': row[11],
                'created_at': row[12]
            })

        return jsonify({
            'deployments': deployments,
            'count': len(deployments)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/docker/delete/<int:deployment_id>', methods=['DELETE'])
def delete_docker(deployment_id):
    """Supprime un déploiement Docker (VM + Conteneur)"""
    try:
        # 1. Récupérer les infos du déploiement
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT vm_id, vm_name, container_id FROM docker_deployments WHERE id = ?', (deployment_id,))
        row = c.fetchone()

        if not row:
            conn.close()
            return jsonify({'error': 'Déploiement non trouvé'}), 404

        vm_id, vm_name, container_id = row

        # 2. Supprimer la VM OpenStack (supprime aussi le conteneur)
        delete_vm_cmd = f"{OPENSTACK_CMD} server delete --force {vm_id}"
        _, stderr, rc = run_openstack_command(delete_vm_cmd)

        if rc != 0:
            conn.close()
            return jsonify({'error': f'Erreur suppression VM: {stderr}'}), 500

        # 3. Supprimer de la base de données
        c.execute('DELETE FROM docker_deployments WHERE id = ?', (deployment_id,))
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': f"VM Docker {vm_name} et conteneur supprimés avec succès"
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================
# Routes - Database Provisioning (Phase 3)
# ============================================

@app.route('/api/database/deploy', methods=['POST'])
def deploy_database():
    """Déploie une base de données (MariaDB ou PostgreSQL)"""
    if not DB_PROVISIONER:
        return jsonify({'error': 'Database provisioner not available'}), 500

    data = request.json
    username = data.get('username', '').strip()
    db_type = data.get('database_type', '').lower()
    db_name = data.get('database_name', '').strip()
    admin_password = data.get('admin_password', '')
    app_user = data.get('app_user', 'appuser').strip()
    app_password = data.get('app_password', '')
    port = data.get('port', None)
    flavor = data.get('flavor', 'medium')

    # Validation
    if not username or not db_type or not db_name:
        return jsonify({'error': 'username, database_type, and database_name are required'}), 400

    if db_type not in ['mariadb', 'postgresql']:
        return jsonify({'error': 'database_type must be "mariadb" or "postgresql"'}), 400

    try:
        # Créer la VM avec base de données
        result = DB_PROVISIONER.create_database_vm(
            db_type=db_type,
            db_name=db_name,
            admin_password=admin_password if admin_password else None,
            app_user=app_user,
            app_password=app_password if app_password else None,
            port=port,
            flavor=flavor
        )

        if 'error' in result:
            return jsonify(result), 500

        # Enregistrer dans la BD
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            INSERT INTO database_deployments
            (username, vm_id, vm_name, database_type, database_name,
             admin_user, admin_password, app_user, app_password, port, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            username,
            result.get('vm_id'),
            result.get('vm_name'),
            db_type,
            db_name,
            result.get('admin_user'),
            result.get('admin_password'),
            app_user,
            result.get('app_password'),
            result.get('port'),
            'creating'
        ))
        conn.commit()
        conn.close()

        # Retourner les infos avec instructions de connexion
        connection_help = f"""
Database is being deployed. Please wait 2-3 minutes for full initialization.

Once ready, connect with:

FOR {db_type.upper()}:
- Host: <VM_IP_ADDRESS>
- Port: {result.get('port')}
- Database: {db_name}
- Username: {app_user}
- Password: (provided above)

SQL Command:
{'mysql -h <VM_IP> -P ' + str(result.get('port')) + ' -u ' + app_user + ' -p' + db_name if db_type == 'mariadb' else 'PGPASSWORD="' + result.get('app_password') + '" psql -h <VM_IP> -p ' + str(result.get('port')) + ' -U ' + app_user + ' -d ' + db_name}

Check VM status:
openstack server show {result.get('vm_id')}
"""

        return jsonify({
            'success': True,
            'vm_id': result.get('vm_id'),
            'vm_name': result.get('vm_name'),
            'database_type': db_type,
            'database_name': db_name,
            'admin_user': result.get('admin_user'),
            'admin_password': result.get('admin_password'),
            'app_user': app_user,
            'app_password': result.get('app_password'),
            'port': result.get('port'),
            'status': 'creating',
            'message': result.get('message'),
            'connection_help': connection_help.strip()
        }), 201

    except Exception as e:
        return jsonify({'error': f'Deployment failed: {str(e)}'}), 500


@app.route('/api/database/list', methods=['GET'])
def list_databases():
    """Liste les bases de données déployées"""
    if not DB_PROVISIONER:
        return jsonify({'error': 'Database provisioner not available'}), 500

    try:
        # Récupérer depuis la base de données locale
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT * FROM database_deployments ORDER BY created_at DESC')

        rows = c.fetchall()
        columns = [description[0] for description in c.description]

        databases = []
        for row in rows:
            db_dict = dict(zip(columns, row))
            databases.append(db_dict)

        conn.close()

        return jsonify({
            'databases': databases,
            'count': len(databases)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/database/<db_id>', methods=['GET'])
def get_database(db_id):
    """Récupère les détails d'une base de données"""
    if not DB_PROVISIONER:
        return jsonify({'error': 'Database provisioner not available'}), 500

    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT * FROM database_deployments WHERE id = ?', (db_id,))

        row = c.fetchone()
        conn.close()

        if not row:
            return jsonify({'error': 'Database not found'}), 404

        columns = ['id', 'username', 'vm_id', 'vm_name', 'database_type',
                  'database_name', 'admin_user', 'admin_password', 'app_user',
                  'app_password', 'port', 'vm_ip', 'status', 'created_at', 'updated_at']

        db_dict = dict(zip(columns, row))

        # Récupérer l'IP depuis OpenStack si disponible
        if db_dict.get('vm_id') and not db_dict.get('vm_ip'):
            vm_details = DB_PROVISIONER.get_vm_details(db_dict['vm_id'])
            if 'addresses' in vm_details:
                try:
                    addresses = vm_details['addresses']
                    for network_name, addrs in addresses.items():
                        if addrs and len(addrs) > 0:
                            db_dict['vm_ip'] = addrs[0]['addr']
                            db_dict['status'] = 'active'
                            # Mettre à jour en BD
                            conn = sqlite3.connect(DB_PATH)
                            c = conn.cursor()
                            c.execute('UPDATE database_deployments SET vm_ip = ?, status = ? WHERE id = ?',
                                    (db_dict['vm_ip'], 'active', db_id))
                            conn.commit()
                            conn.close()
                            break
                except:
                    pass

        return jsonify(db_dict)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/database/<int:db_id>', methods=['DELETE'])
def delete_database(db_id):
    """Supprime une base de données"""
    if not DB_PROVISIONER:
        return jsonify({'error': 'Database provisioner not available'}), 500

    try:
        # Récupérer les infos de la BD
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('SELECT vm_id, vm_name FROM database_deployments WHERE id = ?', (db_id,))
        row = c.fetchone()

        if not row:
            conn.close()
            return jsonify({'error': 'Database not found'}), 404

        vm_id, vm_name = row

        # Supprimer la VM OpenStack
        result = DB_PROVISIONER.delete_database(vm_id)

        if not result.get('success'):
            conn.close()
            return jsonify({'error': result.get('error')}), 500

        # Supprimer de la BD locale
        c.execute('DELETE FROM database_deployments WHERE id = ?', (db_id,))
        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': f'Database {vm_name} deleted successfully',
            'vm_id': vm_id
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================
# Routes - Kubernetes Database Provisioning (Phase 3b)
# ============================================

@app.route('/api/database/deploy-kubernetes', methods=['POST'])
def deploy_kubernetes_database():
    """Deploy a database on Kubernetes"""
    try:
        if not K8S_DB_PROVISIONER:
            return jsonify({'error': 'Kubernetes database provisioner not available'}), 503

        data = request.get_json()

        # Required parameters
        db_type = data.get('database_type', '').lower()
        db_name = data.get('database_name', '').strip()

        if not db_type or not db_name:
            return jsonify({'error': 'database_type and database_name are required'}), 400

        if db_type not in ['mariadb', 'postgresql']:
            return jsonify({'error': 'database_type must be "mariadb" or "postgresql"'}), 400

        # Optional parameters
        admin_password = data.get('admin_password')
        app_user = data.get('app_user', 'appuser')
        app_password = data.get('app_password')
        port = data.get('port')

        # Get username from request or session
        username = data.get('username', 'anonymous')

        # Deploy database on Kubernetes
        result = K8S_DB_PROVISIONER.create_database(
            db_type=db_type,
            db_name=db_name,
            admin_password=admin_password,
            app_user=app_user,
            app_password=app_password,
            port=port
        )

        if 'error' in result:
            return jsonify(result), 400

        # Store in database for tracking
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('''
                INSERT INTO kubernetes_deployments
                (username, deployment_name, service_name, database_type, database_name,
                 admin_password, app_user, app_password, port, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                username,
                result.get('deployment_name'),
                result.get('service_name'),
                db_type,
                db_name,
                result.get('admin_password'),
                result.get('app_user'),
                result.get('app_password'),
                result.get('port'),
                'deploying'
            ))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Warning: Failed to store deployment in database: {e}")

        return jsonify(result), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/database/list-kubernetes', methods=['GET'])
def list_kubernetes_databases():
    """List all Kubernetes database deployments"""
    try:
        if not K8S_DB_PROVISIONER:
            return jsonify({'error': 'Kubernetes database provisioner not available'}), 503

        databases = K8S_DB_PROVISIONER.list_databases()

        return jsonify({
            'databases': databases,
            'count': len(databases)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/database/details-kubernetes/<deployment_name>', methods=['GET'])
def get_kubernetes_database_details(deployment_name):
    """Get details of a Kubernetes database deployment"""
    try:
        if not K8S_DB_PROVISIONER:
            return jsonify({'error': 'Kubernetes database provisioner not available'}), 503

        details = K8S_DB_PROVISIONER.get_database_details(deployment_name)

        if 'error' in details:
            return jsonify(details), 404

        return jsonify(details), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/database/delete-kubernetes/<deployment_name>', methods=['DELETE'])
def delete_kubernetes_database(deployment_name):
    """Delete a Kubernetes database deployment"""
    try:
        if not K8S_DB_PROVISIONER:
            return jsonify({'error': 'Kubernetes database provisioner not available'}), 503

        result = K8S_DB_PROVISIONER.delete_database(deployment_name)

        if 'error' in result:
            return jsonify(result), 400

        # Update database record
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('''
                UPDATE kubernetes_deployments
                SET status = 'deleted'
                WHERE deployment_name = ?
            ''', (deployment_name,))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Warning: Failed to update deployment status: {e}")

        return jsonify(result), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============================================
# Routes - Status et Health
# ============================================

@app.route('/api/health', methods=['GET'])
def health():
    """Vérification de santé"""
    try:
        # Vérifier OpenStack
        os_cmd = f"{OPENSTACK_CMD} token issue -f json"
        _, _, os_rc = run_openstack_command(os_cmd)

        # Vérifier Kubernetes
        k8s_cmd = f"{KUBECTL_CMD} cluster-info"
        _, _, k8s_rc = run_kubectl_command(k8s_cmd)

        return jsonify({
            'status': 'ok' if (os_rc == 0 and k8s_rc == 0) else 'degraded',
            'openstack': 'ok' if os_rc == 0 else 'error',
            'kubernetes': 'ok' if k8s_rc == 0 else 'error',
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ============================================
# Static File Deployment Endpoint
# ============================================

@app.route('/api/admin/deploy-static', methods=['POST'])
def deploy_static_file():
    """Deploy static files (dashboard, etc.)

    Request:
        - file: The file to upload
        - path: Relative path in static/ directory
    """
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'status': 'error', 'error': 'No file provided'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'status': 'error', 'error': 'Empty filename'}), 400

        # Get target path from query parameter
        target_path = request.args.get('path', '')
        if not target_path:
            return jsonify({'status': 'error', 'error': 'path parameter required'}), 400

        # Security: prevent directory traversal
        if '..' in target_path or target_path.startswith('/'):
            return jsonify({'status': 'error', 'error': 'Invalid path'}), 400

        # Construct full path
        full_path = os.path.join(STATIC_DIR, target_path)

        # Create directories if needed
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        # Save file
        file.save(full_path)

        return jsonify({
            'status': 'success',
            'message': f'File deployed to {target_path}',
            'path': full_path,
            'size': os.path.getsize(full_path)
        }), 200

    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500

# ============================================
# Initialisation
# ============================================

# Initialize database (called for both Gunicorn and direct python execution)
init_db()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
