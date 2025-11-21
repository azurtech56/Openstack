# Guide de déploiement - Portail Web OpenStack

Guide pas à pas pour déployer le portail web sur une VM Debian 13.

## Prérequis

- Cluster OpenStack fonctionnel
- Contrôleur accessible sur 192.168.10.20
- Credentials admin OpenStack

## Étape 1: Créer les templates OpenStack

Sur le **contrôleur OpenStack** (192.168.10.20):

```bash
# Se connecter au contrôleur
ssh user@192.168.10.20

# Copier le script de création des templates
# (depuis votre machine de développement)

# Rendre le script exécutable
chmod +x setup-templates.sh

# Exécuter le script
source ~/admin-openrc
sudo bash setup-templates.sh
```

Ce script va:
- Télécharger l'image Debian 13 (Trixie)
- Créer 3 flavors: small, medium, large
- Importer l'image dans Glance

**Durée**: ~5-10 minutes (téléchargement de l'image)

## Étape 2: Créer la VM du portail sur Proxmox

Sur **Proxmox** (interface web ou CLI):

### Via l'interface web Proxmox:
1. Cliquer sur "Create VM"
2. Configuration:
   - **Name**: portail-web
   - **OS**: Debian 13 (Trixie) - ISO à télécharger
   - **CPU**: 2 cores
   - **RAM**: 2048 MB
   - **Disk**: 20 GB
   - **Network**: Bridge vmbr0 ou vmbr1 (selon votre config)

3. Démarrer la VM et installer Debian 13

4. Configurer une IP statique (recommandé):
```bash
# Sur la VM portail, éditer /etc/network/interfaces
auto ens18
iface ens18 inet static
    address 192.168.10.25
    netmask 255.255.255.0
    gateway 192.168.10.1
    dns-nameservers 8.8.8.8

# Redémarrer le réseau
sudo systemctl restart networking
```

### Via CLI Proxmox (optionnel):
```bash
# Sur l'hôte Proxmox
qm create 200 --name portail-web --memory 2048 --cores 2 --net0 virtio,bridge=vmbr0
qm set 200 --scsi0 local-lvm:20
qm set 200 --ide2 local:iso/debian-13-amd64-netinst.iso,media=cdrom
qm start 200
```

**Note**: L'IP de la VM portail sera probablement sur le réseau 192.168.10.0/24 (management)

## Étape 3: Configurer l'accès SSH

```bash
# Installer SSH si non présent (durant l'installation Debian)
sudo apt install openssh-server

# Depuis votre machine, se connecter
ssh user@192.168.10.25

# Remplacer 192.168.10.25 par l'IP réelle de votre VM portail
VM_IP=192.168.10.25
```

## Étape 4: Copier les fichiers du portail

Depuis votre **machine de développement**:

```bash
# Définir l'IP de la VM portail
VM_IP=192.168.30.XXX

# Copier tous les fichiers du portail
scp -r portail-web debian@$VM_IP:~/

# Vérifier que les fichiers sont copiés
ssh debian@$VM_IP "ls -la ~/portail-web"
```

## Étape 5: Installer le portail

Sur la **VM portail**:

```bash
# Se connecter à la VM
ssh debian@$VM_IP

# Aller dans le répertoire
cd ~/portail-web

# Rendre le script d'installation exécutable
chmod +x install-portal.sh

# Exécuter l'installation (en root)
sudo bash install-portal.sh
```

Le script va:
1. Mettre à jour le système
2. Installer Python, Nginx, SQLite
3. Installer OpenStack CLI
4. Créer les répertoires nécessaires
5. Copier les fichiers
6. Installer les dépendances Python (Flask, Gunicorn)
7. Configurer Systemd
8. Configurer Nginx
9. Démarrer les services

**Durée**: ~5-10 minutes

## Étape 6: Vérifier l'installation

```bash
# Vérifier le service portail
sudo systemctl status portail

# Vérifier Nginx
sudo systemctl status nginx

# Vérifier les logs
sudo journalctl -u portail -n 20

# Tester l'API
curl http://localhost/api/templates
```

## Étape 7: Accéder au portail

Depuis votre **navigateur**:

```
http://192.168.30.XXX
```

Vous devriez voir l'interface du portail avec:
- Formulaire de création de VM
- 3 templates (Small, Medium, Large)
- Table des VMs créées

## Étape 8: Créer votre première VM via le portail

1. Remplir le formulaire:
   - Nom d'utilisateur: `testuser`
   - Nom de la VM: `test-vm-1`
   - Mot de passe: `TestPassword123!`

2. Sélectionner le template **Medium**

3. Cliquer sur **Créer la VM**

4. Attendre que le status passe de "Création" à "Active" (1-2 minutes)

5. Se connecter à la VM créée:
```bash
ssh testuser@<IP_AFFICHEE>
# Mot de passe: TestPassword123!
```

## Configuration avancée (optionnel)

### Changer les credentials OpenStack

```bash
sudo systemctl edit portail
```

Ajouter:
```ini
[Service]
Environment="OS_AUTH_URL=http://192.168.10.20:5000/v3"
Environment="OS_USERNAME=votre_user"
Environment="OS_PASSWORD=votre_password"
Environment="OS_PROJECT_NAME=votre_projet"
```

Redémarrer:
```bash
sudo systemctl restart portail
```

### Activer HTTPS (certificat auto-signé pour lab)

```bash
# Générer un certificat auto-signé
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/ssl/private/portail.key \
  -out /etc/ssl/certs/portail.crt

# Modifier la configuration Nginx
sudo nano /etc/nginx/sites-available/portail
```

Ajouter:
```nginx
server {
    listen 443 ssl;
    server_name _;

    ssl_certificate /etc/ssl/certs/portail.crt;
    ssl_certificate_key /etc/ssl/private/portail.key;

    # ... reste de la configuration
}

server {
    listen 80;
    server_name _;
    return 301 https://$server_name$request_uri;
}
```

Redémarrer Nginx:
```bash
sudo systemctl restart nginx
```

### Sauvegarder la base de données

```bash
# Créer une sauvegarde
sudo sqlite3 /var/www/portail/data/vms.db .dump > ~/vms-backup-$(date +%Y%m%d).sql

# Restaurer une sauvegarde
sudo sqlite3 /var/www/portail/data/vms.db < ~/vms-backup-YYYYMMDD.sql
```

## Dépannage

### Le portail ne démarre pas

```bash
# Vérifier les logs détaillés
sudo journalctl -u portail -xe

# Vérifier les permissions
sudo chown -R www-data:www-data /var/www/portail
sudo chown -R www-data:www-data /var/log/portail

# Redémarrer
sudo systemctl restart portail
```

### Erreur 502 Bad Gateway

```bash
# Le service Flask n'est pas démarré
sudo systemctl start portail
sudo systemctl status portail
```

### Impossible de créer des VMs

```bash
# Tester la connexion OpenStack manuellement
export OS_AUTH_URL=http://192.168.10.20:5000/v3
export OS_USERNAME=admin
export OS_PASSWORD=Xazerty1
export OS_PROJECT_NAME=admin
export OS_USER_DOMAIN_NAME=Default

openstack server list
openstack flavor list
openstack image list
```

### Les VMs restent en status "Création"

```bash
# Vérifier sur le contrôleur OpenStack
ssh user@192.168.10.20
source ~/admin-openrc
openstack server list --all

# Vérifier les logs Nova
sudo tail -f /var/log/nova/nova-compute.log
```

## Checklist de déploiement

- [ ] OpenStack cluster opérationnel
- [ ] Templates créés (setup-templates.sh exécuté)
- [ ] Image Debian 13 disponible dans Glance
- [ ] VM portail créée et ACTIVE
- [ ] Fichiers du portail copiés sur la VM
- [ ] Script install-portal.sh exécuté avec succès
- [ ] Service portail démarré (systemctl status portail)
- [ ] Nginx démarré (systemctl status nginx)
- [ ] Portail accessible depuis le navigateur
- [ ] Première VM de test créée avec succès
- [ ] Connexion SSH à la VM de test réussie

## Résumé des commandes

```bash
# Sur le contrôleur OpenStack - Créer les templates
ssh user@192.168.10.20
sudo bash setup-templates.sh

# Sur Proxmox - Créer la VM portail (interface web)
# - Créer VM: 2 vCPU, 2GB RAM, 20GB disk
# - Installer Debian 13
# - Configurer IP statique: 192.168.10.25

# Depuis votre machine - Copier les fichiers
scp -r portail-web user@192.168.10.25:~/

# Sur la VM portail - Installer
ssh user@192.168.10.25
cd ~/portail-web
sudo bash install-portal.sh

# Accéder au portail
# http://192.168.10.25
```

## Temps estimé

- Création des templates OpenStack: 5-10 min
- Création de la VM portail sur Proxmox: 10-15 min (installation Debian)
- Copie des fichiers: 1 min
- Installation du portail: 5-10 min
- Test de la première VM: 2 min

**Total: 25-40 minutes**
