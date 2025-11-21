# Spécifications de la VM Portail Web

## Configuration requise

### VM Portail
- **OS:** Debian 13 (Trixie)
- **vCPUs:** 2
- **RAM:** 2 GB
- **Disque:** 20 GB
- **Réseau:**
  - Interface 1: 192.168.10.0/24 (management - accès OpenStack)
  - Doit pouvoir accéder au contrôleur OpenStack (192.168.10.20)

### Logiciels à installer
- Python 3.11+
- Flask
- Gunicorn
- Nginx
- SQLite3
- OpenStack CLI

### Ports réseau
- **80** - HTTP (Nginx)
- **443** - HTTPS (Nginx) - optionnel
- **5000** - Flask (interne uniquement)

### Accès réseau requis
- **Sortant vers 192.168.10.20:5000** (Keystone API)
- **Sortant vers 192.168.10.20:8774** (Nova API)
- **Sortant vers 192.168.10.20:9292** (Glance API)
- **Sortant vers 192.168.10.20:9696** (Neutron API)

### Stockage
- `/var/www/portail` - Application web (500 MB)
- `/var/www/portail/data` - Base de données SQLite (100 MB estimé)
- `/var/log/portail` - Logs (200 MB)

## Création de la VM portail sur Proxmox

La VM portail doit être créée sur **Proxmox** (à côté des VMs OpenStack), pas dans OpenStack.

### Configuration Proxmox
```bash
# Sur Proxmox, créer une VM avec:
# - OS: Debian 13 (Trixie)
# - Processeur: 2 cores
# - RAM: 2048 MB
# - Disque: 20 GB
# - Réseau: Bridge vmbr0 ou vmbr1 (selon votre config)
#   - IP statique recommandée (ex: 192.168.10.25)
#   - Accès vers 192.168.10.20 (contrôleur OpenStack)
```

### Configuration réseau requise
La VM portail doit pouvoir communiquer avec:
- **192.168.10.20** - Contrôleur OpenStack (ports 5000, 8774, 9292, 9696)
- Être accessible depuis votre LAN pour les utilisateurs

## Extension future - Kubernetes

### Pour la phase 2 (conteneurs)
La VM devra également avoir accès à:
- **Cluster Kubernetes** (port 6443)
- **kubectl** installé
- **Credentials** Kubernetes configurés

### Ressources supplémentaires nécessaires
- RAM: +1 GB (total 3 GB)
- vCPUs: inchangé (2)
- Disque: +10 GB (total 30 GB) pour images conteneurs

## Estimation de charge

### Utilisation légère (< 10 utilisateurs)
- Specs actuelles suffisantes
- ~20-30 VMs gérées simultanément

### Utilisation moyenne (10-50 utilisateurs)
- Augmenter RAM à 4 GB
- Augmenter vCPUs à 4
- Considérer un load balancer

### Utilisation intensive (50+ utilisateurs)
- Multiple instances du portail
- Load balancer (HAProxy/Nginx)
- Base de données PostgreSQL au lieu de SQLite
- Cache Redis
