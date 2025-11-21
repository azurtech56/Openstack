# Portail Web OpenStack

Portail self-service pour la création et gestion de machines virtuelles via une interface web.

## Installation rapide

### 1. Créer les templates OpenStack

```bash
# Sur le contrôleur OpenStack
source ~/admin-openrc

# Créer les templates (flavors) et télécharger Debian 13
bash setup-templates.sh
```

### 2. Créer la VM du portail sur Proxmox

**Via l'interface web Proxmox:**
- Créer une VM avec 2 vCPU, 2 GB RAM, 20 GB disque
- Installer Debian 13
- Configurer une IP statique (ex: 192.168.10.25) sur le réseau management
- S'assurer qu'elle peut accéder au contrôleur OpenStack (192.168.10.20)

### 3. Installer le portail sur la VM

```bash
# Copier les fichiers du portail
scp -r portail-web user@192.168.10.25:~/

# Se connecter à la VM portail
ssh user@192.168.10.25

# Installer le portail
cd ~/portail-web
sudo bash install-portal.sh
```

### 4. Accéder au portail

Ouvrez votre navigateur et accédez à:
```
http://192.168.10.25
```
(ou l'IP que vous avez configurée pour la VM portail)

## Utilisation

### Créer une VM

1. Remplissez le formulaire:
   - **Nom d'utilisateur**: Votre nom d'utilisateur (lettres minuscules, chiffres, tirets)
   - **Nom de la VM**: Nom de votre machine virtuelle
   - **Mot de passe VM**: Mot de passe pour l'utilisateur (minimum 8 caractères)

2. Sélectionnez un template:
   - **Small**: 1 vCPU, 1 GB RAM, 10 GB disque
   - **Medium**: 2 vCPU, 2 GB RAM, 20 GB disque
   - **Large**: 4 vCPU, 4 GB RAM, 40 GB disque

3. Cliquez sur "Créer la VM"

4. Attendez que la VM soit créée (status: Création → Active)

5. Connectez-vous à votre VM:
```bash
ssh <username>@<IP_VM>
```

### Gérer vos VMs

- **Liste des VMs**: La table affiche toutes vos VMs avec leur statut et IP
- **Actualiser**: Cliquez sur le bouton "Actualiser" pour mettre à jour la liste
- **Supprimer**: Cliquez sur l'icône poubelle pour supprimer une VM

## Templates disponibles

Les templates sont définis dans OpenStack et correspondent aux flavors:

| Template | vCPUs | RAM   | Disque | Usage recommandé |
|----------|-------|-------|--------|------------------|
| Small    | 1     | 1 GB  | 10 GB  | Tests, dev légers |
| Medium   | 2     | 2 GB  | 20 GB  | Applications web |
| Large    | 4     | 4 GB  | 40 GB  | Apps exigeantes  |

## Configuration

### Variables d'environnement

Le portail utilise les variables suivantes (définies dans `/etc/systemd/system/portail.service`):

```bash
OS_AUTH_URL=http://192.168.10.20:5000/v3
OS_USERNAME=admin
OS_PASSWORD=Xazerty1
OS_PROJECT_NAME=admin
OS_USER_DOMAIN_NAME=Default
```

Pour modifier la configuration:

```bash
sudo systemctl edit portail
# Modifier les variables Environment
sudo systemctl restart portail
```

### Base de données

Le portail utilise SQLite pour stocker les demandes de VMs:

- **Emplacement**: `/var/www/portail/data/vms.db`
- **Sauvegarde**:
```bash
sudo sqlite3 /var/www/portail/data/vms.db .dump > backup.sql
```

## Logs

### Journaux du portail
```bash
journalctl -u portail -f
```

### Journaux Nginx
```bash
tail -f /var/log/portail/nginx-access.log
tail -f /var/log/portail/nginx-error.log
```

## Dépannage

### Le portail ne démarre pas

```bash
# Vérifier le statut
sudo systemctl status portail

# Vérifier les logs
journalctl -u portail -n 50
```

### Impossible de créer des VMs

1. Vérifier la connexion à OpenStack:
```bash
source /var/www/portail/venv/bin/activate
export OS_AUTH_URL=http://192.168.10.20:5000/v3
export OS_USERNAME=admin
export OS_PASSWORD=Xazerty1
export OS_PROJECT_NAME=admin
export OS_USER_DOMAIN_NAME=Default
openstack server list
```

2. Vérifier les templates:
```bash
openstack flavor list
openstack image list
```

### Erreur 502 Bad Gateway

```bash
# Vérifier que Gunicorn est démarré
sudo systemctl status portail

# Redémarrer le service
sudo systemctl restart portail
sudo systemctl restart nginx
```

## API Endpoints

Le portail expose une API REST:

- `GET /api/templates` - Liste des templates disponibles
- `POST /api/vm/create` - Créer une VM
- `GET /api/vm/list` - Liste des VMs
- `DELETE /api/vm/<id>` - Supprimer une VM
- `GET /api/vm/<id>/status` - Statut d'une VM

### Exemple avec curl

```bash
# Créer une VM
curl -X POST http://<IP_PORTAIL>/api/vm/create \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "vm_name": "test-vm",
    "vm_password": "MyPassword123!",
    "template": "medium"
  }'

# Liste des VMs
curl http://<IP_PORTAIL>/api/vm/list
```

## Architecture

```
Internet/LAN
     |
     v
  Nginx (port 80/443)
     |
     v
  Gunicorn + Flask (port 5000)
     |
     v
  OpenStack API (192.168.10.20)
     |
     v
  VMs créées (réseau provider)
```

## Sécurité

### Pour un environnement de production

1. **Activer HTTPS**:
```bash
# Installer certbot
sudo apt install certbot python3-certbot-nginx

# Obtenir un certificat
sudo certbot --nginx -d votre-domaine.com
```

2. **Changer les mots de passe**:
   - Modifier `OS_PASSWORD` dans `/etc/systemd/system/portail.service`
   - Utiliser des mots de passe forts et uniques

3. **Ajouter une authentification utilisateur**:
   - Implémenter un système de connexion
   - Limiter les quotas par utilisateur
   - Ajouter des logs d'audit

4. **Firewall**:
```bash
# Autoriser uniquement HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

## Extension future - Kubernetes

Le portail pourra être étendu pour supporter le déploiement de conteneurs via Kubernetes:

- Ajout d'un onglet "Conteneurs"
- Templates de conteneurs prédéfinis
- Intégration avec kubectl
- Gestion des pods et services

## Support

Pour les problèmes et questions:
- Vérifier les logs: `journalctl -u portail -f`
- Consulter la documentation OpenStack
- Vérifier la connectivité réseau vers le contrôleur

## Fichiers importants

- `/var/www/portail/backend/app.py` - Application Flask
- `/var/www/portail/templates/index.html` - Interface web
- `/var/www/portail/data/vms.db` - Base de données
- `/etc/systemd/system/portail.service` - Service systemd
- `/etc/nginx/sites-available/portail` - Configuration Nginx
- `/var/log/portail/` - Logs
