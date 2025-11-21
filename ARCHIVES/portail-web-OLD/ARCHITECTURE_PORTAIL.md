# Architecture du Portail Web OpenStack

## Vue d'ensemble

Portail self-service permettant aux utilisateurs de déployer des VMs via une interface web simple.

## Stack technique

### Backend
- **Python 3** avec **Flask** (API REST)
- **OpenStack SDK** (python-openstackclient)
- **SQLite** (base de données des demandes)
- **Gunicorn** (serveur WSGI production)

### Frontend
- **HTML5/CSS3/JavaScript** (interface responsive)
- **Bootstrap 5** (framework CSS)
- **Fetch API** (communication avec le backend)

### Déploiement
- **VM Debian 13** dédiée
- **Nginx** (reverse proxy)
- **Systemd** (gestion du service)

## Fonctionnalités

### Phase 1 - VMs
- Formulaire de demande de VM
- 3 templates prédéfinis: Small, Medium, Large
- Choix de l'OS: Debian 13
- Visualisation des VMs créées
- Suppression de VMs

### Phase 2 - Conteneurs (futur)
- Support Docker/Podman
- Templates de conteneurs

## Templates de VMs

### Small
- **vCPUs:** 1
- **RAM:** 1 GB
- **Disque:** 10 GB
- **Usage:** Tests, dev légers

### Medium
- **vCPUs:** 2
- **RAM:** 2 GB
- **Disque:** 20 GB
- **Usage:** Applications web, bases de données légères

### Large
- **vCPUs:** 4
- **RAM:** 4 GB
- **Disque:** 40 GB
- **Usage:** Applications exigeantes, bases de données

## Architecture réseau

```
Internet/LAN
     |
     v
  Nginx (port 80/443)
     |
     v
  Flask App (port 5000)
     |
     v
OpenStack API (192.168.10.20:5000)
     |
     v
  VMs créées (réseau 192.168.30.0/24)
```

## Sécurité

- Authentification basique (Phase 1)
- Clés API OpenStack sécurisées
- HTTPS via Nginx (certificat auto-signé pour lab)
- Validation des entrées utilisateur
- Quotas par utilisateur

## Base de données

### Table: vm_requests
- id (PRIMARY KEY)
- username (VARCHAR)
- template (ENUM: small, medium, large)
- hostname (VARCHAR)
- status (ENUM: pending, creating, active, error, deleted)
- openstack_id (VARCHAR)
- ip_address (VARCHAR)
- created_at (TIMESTAMP)
- deleted_at (TIMESTAMP)

## API Endpoints

- `GET /` - Page d'accueil
- `GET /api/templates` - Liste des templates
- `POST /api/vm/create` - Créer une VM
- `GET /api/vm/list` - Liste des VMs
- `DELETE /api/vm/<id>` - Supprimer une VM
- `GET /api/vm/<id>/status` - Statut d'une VM

## Installation

VM requise:
- Debian 13
- 2 vCPUs, 2 GB RAM minimum
- Accès réseau vers le contrôleur OpenStack (192.168.10.20)
