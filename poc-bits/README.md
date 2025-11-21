# POC BITS - Portail Cloud Unifié

**Portail de gestion cloud hybride** avec support OpenStack, Docker et Kubernetes

- **Version**: 2.0 (Phase 3b - Kubernetes Database Provisioning)
- **Status**: ✅ Production Ready
- **Serveur Principal**: 192.168.10.25 (Debian 13)

---

## ⚡ Quick Start

```bash
# Accéder au portail
http://192.168.10.25/

# Vérifier le service
ssh max@192.168.10.25
sudo systemctl status portail.service

# Déployer les changements
bash scripts/SYNC-TO-SERVER.sh
```

---

## 📁 Structure du Projet

```
poc-bits/
├── portail/                    Application Flask
│   ├── app.py                  Entry point
│   ├── config.py               Configuration
│   ├── managers/               Business logic
│   ├── templates/              HTML pages
│   └── static/                 CSS, JS
│
├── scripts/                    Deployment automation
│   ├── SYNC-TO-SERVER.sh       Push changes
│   ├── phase1/                 Infrastructure
│   ├── phase2/                 Portal
│   ├── phase3/                 Kubernetes DB
│   └── utils/                  Utilities
│
├── kubernetes/                 K8s resources
│   └── manifests/              YAML deployments
│
└── docs/                       Documentation
    └── ARCHIVED/               Historical docs
```

---

## 🎯 Key Features

✅ **Virtual Machines** - Provision OpenStack VMs via web UI
✅ **Docker Containers** - Deploy and manage containers
✅ **Kubernetes Databases** - Deploy MariaDB/PostgreSQL on K8s

---

## 📚 Full Documentation

**Main docs (active)**: See root [../docs/README.md](../docs/README.md)

| Document | Purpose |
|----------|---------|
| [../docs/GETTING-STARTED.md](../docs/GETTING-STARTED.md) | Quick reference |
| [../docs/API-ENDPOINTS.md](../docs/API-ENDPOINTS.md) | API reference |
| [../docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) | System design |
| [../docs/DEPLOYMENT.md](../docs/DEPLOYMENT.md) | How to deploy |
| [../docs/TROUBLESHOOTING.md](../docs/TROUBLESHOOTING.md) | Solve problems |

---

## 🔌 API Endpoints (Quick Reference)

```bash
# Virtual Machines
GET  /api/vm/list
POST /api/vm/create
DELETE /api/vm/<id>

# Docker Containers
GET  /api/docker/list
POST /api/docker/create
DELETE /api/docker/<id>

# Kubernetes Databases
GET    /api/database/list-kubernetes
POST   /api/database/deploy-kubernetes
GET    /api/database/details-kubernetes/<name>
DELETE /api/database/delete-kubernetes/<name>
```

**Full API Reference**: [../docs/API-ENDPOINTS.md](../docs/API-ENDPOINTS.md)

---

## 🚀 Development

### Edit Code

```bash
# Python managers
portail/managers/*.py

# HTML templates
portail/templates/*.html

# CSS/JS
portail/static/css/
portail/static/js/
```

### Deploy Changes

```bash
bash scripts/SYNC-TO-SERVER.sh
```

---

## 🛠️ Admin

### Check Status
```bash
ssh max@192.168.10.25
sudo systemctl status portail.service
```

### View Logs
```bash
sudo journalctl -u portail.service -f
```

### Restart
```bash
sudo systemctl restart portail.service
```

---

## 🐛 Troubleshooting

**Service not starting?**
```bash
sudo journalctl -u portail.service -n 50
python3 -m py_compile portail/app.py
```

**Changes not working?**
```bash
find portail -name "__pycache__" -type d -exec rm -rf {} +
bash scripts/SYNC-TO-SERVER.sh
```

**API errors?**
```bash
curl http://192.168.10.25/api/vm/list
```

**More help**: [../docs/TROUBLESHOOTING.md](../docs/TROUBLESHOOTING.md)

---

## 📝 For More Information

→ Go back to [../README.md](../README.md) for main documentation
→ See [../docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md) for system design
→ See [../docs/DEPLOYMENT.md](../docs/DEPLOYMENT.md) for deployment

---

**Version**: 2.0 (Phase 3b)
**Last Updated**: 21 November 2025
**Status**: ✅ Production Ready
