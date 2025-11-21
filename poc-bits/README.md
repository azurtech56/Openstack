# POC BITS - Portail Cloud Unifié

**Portail de gestion cloud hybride** avec support OpenStack, Docker et Kubernetes

- **Version**: 2.0 (Phase 3b - Kubernetes Database Provisioning)
- **Status**: ✅ Production Ready
- **Serveur Principal**: 192.168.10.25

---

## 📋 Vue d'ensemble

POC BITS est une solution cloud unifiée qui permet:

- ✅ **Machines Virtuelles** - Provisionner des VMs OpenStack via web
- ✅ **Conteneurs Docker** - Gérer et déployer des images Docker
- ✅ **Bases de Données** - Provisionner MariaDB et PostgreSQL sur Kubernetes

---

## 🏗️ Architecture

```
┌─────────────────────────────────────┐
│   Portail Web Unifié (192.168.10.25)│
│     Flask + Gunicorn + Nginx        │
└──────────┬──────────────────────────┘
           │
    ┌──────┴──────┬─────────────┐
    │             │             │
    v             v             v
 OpenStack      Docker       Kubernetes
 (VMs)       (Standalone)    (Database)
```

---

## 🚀 Démarrage Rapide

### Pour l'Administration

```bash
# Accéder au portail
http://192.168.10.25/

# Vérifier le service
ssh max@192.168.10.25
sudo systemctl status portail.service

# Voir les logs
sudo journalctl -u portail.service -f
```

### Pour le Développement

```bash
# Structure locale
cd poc-bits/

# Modifier les sources
cd portail/managers/    # Python managers
cd scripts/             # Scripts déploiement

# Déployer les changements
bash scripts/SYNC-TO-SERVER.sh
```

---

## 📁 Structure du Projet

```
poc-bits/
├── portail/                    Application Flask
│   ├── app.py                  Application principale
│   ├── config.py               Configuration
│   ├── managers/               Business logic
│   │   ├── docker_manager.py
│   │   ├── database_manager.py
│   │   └── kubernetes_database_provisioner.py
│   ├── templates/              Pages HTML
│   └── static/                 CSS, JS, assets
│
├── scripts/                    Scripts de déploiement
│   ├── phase1/                 Infrastructure OpenStack
│   ├── phase2/                 Installation Portail
│   ├── phase3/                 Kubernetes Database
│   ├── utils/                  Utilitaires
│   └── SYNC-TO-SERVER.sh       Synchronisation
│
├── kubernetes/                 Ressources K8s
│   └── manifests/              YAML deployments
│
├── docs/                       Documentation
│   ├── PHASE3B-README.md       Phase 3b overview
│   ├── README-STRUCTURE.md     Guide structure
│   ├── REORGANISATION-COMPLETED.md
│   ├── NETTOYAGE-FAIT.md
│   └── ARCHIVED/               Documentation ancienne
│
└── openstack/                  Ressources OpenStack (legacy)
```

---

## 📚 Documentation

### Principale
- **[README-STRUCTURE.md](docs/README-STRUCTURE.md)** - Guide complet de la structure
- **[PHASE3B-README.md](docs/PHASE3B-README.md)** - Vue d'ensemble Phase 3b
- **[PHASE3B-SUMMARY.md](docs/PHASE3B-SUMMARY.md)** - Détails d'implémentation

### Déploiement
- **[REORGANISATION-COMPLETED.md](docs/REORGANISATION-COMPLETED.md)** - Changements récents
- **[NETTOYAGE-FAIT.md](docs/NETTOYAGE-FAIT.md)** - Nettoyage du code

### Documentation Archivée
Voir `docs/ARCHIVED/` pour l'ancienne documentation

---

## 🔧 Utilisation

### Créer une VM OpenStack
1. Aller sur le portail
2. Tab "Machines Virtuelles"
3. Remplir le formulaire
4. Cliquer "Créer la VM"

### Provisionner une Base de Données Kubernetes
1. Tab "Bases de Données"
2. Sélectionner: MariaDB ou PostgreSQL
3. Donner un nom à la base
4. Cliquer "Créer la Base de Données"

### Déployer un Conteneur Docker
1. Tab "Conteneurs"
2. Sélectionner une image
3. Configurer les paramètres
4. Lancer le déploiement

---

## 🔌 API Endpoints

### Machines Virtuelles
- `GET /api/vm/list` - Lister les VMs
- `POST /api/vm/create` - Créer une VM
- `DELETE /api/vm/<id>` - Supprimer une VM

### Conteneurs Docker
- `GET /api/docker/list` - Lister les conteneurs
- `POST /api/docker/create` - Créer un conteneur
- `DELETE /api/docker/<id>` - Supprimer un conteneur

### Bases de Données Kubernetes
- `GET /api/database/list-kubernetes` - Lister les DBs
- `POST /api/database/deploy-kubernetes` - Créer une DB
- `GET /api/database/details-kubernetes/<name>` - Détails
- `DELETE /api/database/delete-kubernetes/<name>` - Supprimer

---

## 🛠️ Dépannage

### Le service ne démarre pas
```bash
# Vérifier la syntaxe Python
python3 -m py_compile portail/app.py

# Voir les erreurs
sudo journalctl -u portail.service -n 50
```

### Les changements ne prennent pas effet
```bash
# Nettoyer le cache Python
find portail -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null

# Redémarrer le service
sudo systemctl restart portail.service
```

### L'API ne répond pas
```bash
# Vérifier le statut
curl http://192.168.10.25/api/vm/list

# Voir les logs
sudo journalctl -u portail.service -f
```

---

## 📊 Configuration

### Variables d'Environnement
Définies dans `/etc/systemd/system/portail.service`:

```bash
OS_AUTH_URL=http://192.168.10.20:5000/v3
OS_USERNAME=admin
OS_PASSWORD=***
OS_PROJECT_NAME=admin
KUBECONFIG=/var/www/portail-unified/.kube/config
```

### Base de Données SQLite
- **Emplacement**: `/var/www/portail-unified/data/vms.db`
- **Sauvegarde**: Voir `docs/` pour les scripts

---

## 🚀 Déploiement

### Phase 1 - Infrastructure
```bash
bash scripts/phase1/DEPLOY-PHASE1.sh
```

### Phase 2 - Portail
```bash
bash scripts/phase2/DEPLOY-PHASE2.sh
```

### Phase 3b - Kubernetes Database
```bash
bash scripts/phase3/DEPLOY-PHASE3B-KUBERNETES-DATABASE.sh
```

### Synchroniser les changements
```bash
bash scripts/SYNC-TO-SERVER.sh
```

---

## 🔐 Sécurité

### En Production
- [ ] Activer HTTPS avec certificat
- [ ] Changer les mots de passe par défaut
- [ ] Mettre en place une authentification utilisateur
- [ ] Configurer un firewall
- [ ] Ajouter des logs d'audit

---

## 📞 Support

**Pour les problèmes:**
1. Vérifier les logs: `journalctl -u portail.service -f`
2. Consulter la documentation
3. Vérifier la connectivité réseau
4. Vérifier les fichiers de configuration

---

## 🎯 Prochaines Étapes

- [ ] Tester PostgreSQL complet
- [ ] Ajouter monitoring Prometheus/Grafana
- [ ] Implémenter persistent storage
- [ ] Ajouter backup/restore
- [ ] Multi-cluster support

---

## 📝 Licence & Auteur

**POC BITS** - Proof of Concept | 2025

---

**Version Actuelle**: 2.0 (Phase 3b)
**Dernière Mise à Jour**: 19 Novembre 2025
**Status**: ✅ Production Ready
