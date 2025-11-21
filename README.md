# 🚀 POC BITS - Cloud Management Platform

**Unified cloud management portal for OpenStack, Docker, and Kubernetes**

- **Version**: 2.0 (Phase 3b - Kubernetes Database Provisioning)
- **Status**: ✅ Production Ready
- **Server**: http://192.168.10.25 (Debian 13)
- **Last Updated**: 21 November 2025

---

## ⚡ Quick Start (5 Minutes)

### 1️⃣ Access the Portal
```
http://192.168.10.25
```

### 2️⃣ Create a VM
```
Tab: Machines Virtuelles → Fill form → Create
```

### 3️⃣ Create a Database
```
Tab: Bases de Données → Choose MariaDB/PostgreSQL → Create
```

### 4️⃣ Deploy a Container
```
Tab: Conteneurs → Select image → Configure → Deploy
```

---

## 📚 Documentation

**Start here for everything you need:**

| Document | Purpose |
|----------|---------|
| [GETTING-STARTED.md](docs/GETTING-STARTED.md) | 🚀 Quick reference & 5-min setup |
| [API-ENDPOINTS.md](docs/API-ENDPOINTS.md) | 🔌 Complete API reference |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | 🏗️ System design & components |
| [DEPLOYMENT.md](docs/DEPLOYMENT.md) | 🛠️ How to deploy (all phases) |
| [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | 🐛 Solve common issues |
| [docs/ARCHIVED/](docs/ARCHIVED/) | 📜 Historical documentation |

---

## 📁 Project Structure

```
Openstack/
├── README.md                          # This file
├── docs/                              # ⭐ Main documentation
│   ├── GETTING-STARTED.md
│   ├── API-ENDPOINTS.md
│   ├── ARCHITECTURE.md
│   ├── DEPLOYMENT.md
│   ├── TROUBLESHOOTING.md
│   └── ARCHIVED/                      # Historical docs
│
├── poc-bits/                          # ⭐ Main project
│   ├── portail/                       # Flask app
│   │   ├── app.py
│   │   ├── managers/                  # Business logic
│   │   ├── templates/                 # HTML pages
│   │   └── static/                    # CSS, JS
│   │
│   ├── scripts/                       # Deployment
│   │   ├── SYNC-TO-SERVER.sh          # Push changes
│   │   ├── phase1/                    # Infrastructure
│   │   ├── phase2/                    # Portal
│   │   └── phase3/                    # Kubernetes DB
│   │
│   └── kubernetes/                    # K8s manifests
│       └── manifests/
│
├── ARCHIVES/                          # Old projects (v1)
│   └── portail-web-OLD/
│
└── scripts/                           # Root-level scripts
```

---

## 🎯 Key Features

✅ **Virtual Machines**
- Provision VMs on OpenStack via web UI
- Manage resources, SSH access, images

✅ **Docker Containers**
- Deploy and manage standalone containers
- Configure ports, volumes, environment vars

✅ **Kubernetes Databases**
- Provision MariaDB or PostgreSQL on K8s
- Persistent storage, auto-scaling, service networking

---

## 🔌 API Endpoints (Overview)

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

**Full Reference:** See [API-ENDPOINTS.md](docs/API-ENDPOINTS.md)

---

## 🚀 Service Management

### Check Status
```bash
ssh max@192.168.10.25
sudo systemctl status portail.service
```

### View Logs
```bash
sudo journalctl -u portail.service -f
```

### Deploy Changes
```bash
cd poc-bits
bash scripts/SYNC-TO-SERVER.sh
```

### Restart Service
```bash
sudo systemctl restart portail.service
```

---

## 🏗️ Infrastructure

| Component | Location | Status |
|-----------|----------|--------|
| **Portal** | 192.168.10.25 (Debian 13) | ✅ Running |
| **OpenStack** | 192.168.10.20 | ✅ Active |
| **Kubernetes** | 192.168.10.50+ | ✅ Active |
| **Docker** | Standalone | ✅ Ready |

---

## 🐛 Troubleshooting

### Common Issues

**Portal not accessible?**
```bash
curl http://192.168.10.25/
sudo systemctl status portail.service
sudo journalctl -u portail.service -n 50
```

**API returning errors?**
```bash
curl http://192.168.10.25/api/vm/list
```

**Changes not taking effect?**
```bash
cd poc-bits
bash scripts/SYNC-TO-SERVER.sh
```

**More help:** See [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)

---

## 📖 For Different Roles

### 👨‍💼 Admin / DevOps
→ [GETTING-STARTED.md](docs/GETTING-STARTED.md) - Service management
→ [DEPLOYMENT.md](docs/DEPLOYMENT.md) - How to deploy
→ [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) - Problem solving

### 👨‍💻 Developer
→ [ARCHITECTURE.md](docs/ARCHITECTURE.md) - System design
→ [API-ENDPOINTS.md](docs/API-ENDPOINTS.md) - API reference
→ Code in `poc-bits/portail/` - Direct development

### 📚 New to Project?
→ [GETTING-STARTED.md](docs/GETTING-STARTED.md) - Start here
→ [ARCHITECTURE.md](docs/ARCHITECTURE.md) - Learn the system
→ [API-ENDPOINTS.md](docs/API-ENDPOINTS.md) - Understand capabilities

---

## 🔒 Security Status

⚠️ **Current Setup**: Development/Testing

**For Production**:
- [ ] Enable HTTPS with valid certificates
- [ ] Implement authentication (JWT/OAuth2)
- [ ] Change default passwords
- [ ] Configure firewall rules
- [ ] Add audit logging
- [ ] Use secrets management

---

## 📞 Support

1. **Check logs first**
   ```bash
   sudo journalctl -u portail.service -f
   ```

2. **Read the docs**
   - [GETTING-STARTED.md](docs/GETTING-STARTED.md)
   - [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)

3. **Test connectivity**
   ```bash
   curl http://192.168.10.25/api/vm/list
   ```

4. **Check infrastructure**
   ```bash
   ping 192.168.10.20      # OpenStack
   kubectl get nodes        # Kubernetes
   docker ps               # Docker
   ```

---

## 🎯 Next Steps

- [ ] Deploy Phase 1-3 (see [DEPLOYMENT.md](docs/DEPLOYMENT.md))
- [ ] Create test VM / Container / Database
- [ ] Read [ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [ ] Review [API-ENDPOINTS.md](docs/API-ENDPOINTS.md)
- [ ] Set up monitoring & backups

---

## 📜 Legacy Projects

Old v1 Portal: See [ARCHIVES/README.md](ARCHIVES/README.md)

---

**Active Development**: `poc-bits/` directory
**Main Documentation**: `docs/` directory
**Legacy Files**: `ARCHIVES/` directory
