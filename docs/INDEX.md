# 📑 Documentation Index

**Complete guide to all documentation in the POC BITS project**

---

## 🎯 Quick Navigation

### 👤 I'm a...

**🚀 New User** → Start here:
1. [GETTING-STARTED.md](GETTING-STARTED.md) - 5 min quick start
2. [ARCHITECTURE.md](ARCHITECTURE.md) - Understand the system
3. [API-ENDPOINTS.md](API-ENDPOINTS.md) - See what's possible

**👨‍💼 System Administrator** → Use these:
1. [GETTING-STARTED.md](GETTING-STARTED.md) - Service management
2. [DEPLOYMENT.md](DEPLOYMENT.md) - How to deploy
3. [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Fix problems

**👨‍💻 Developer** → You need:
1. [ARCHITECTURE.md](ARCHITECTURE.md) - System design
2. [API-ENDPOINTS.md](API-ENDPOINTS.md) - API reference
3. Code in `../poc-bits/portail/` - Direct development

**📚 Researcher/Student** → Check:
1. [ARCHITECTURE.md](ARCHITECTURE.md) - Overall design
2. [ARCHIVED/](ARCHIVED/) - Historical documentation
3. [../poc-bits/](../poc-bits/) - Source code

---

## 📁 Active Documentation (Root /docs/)

### 🚀 Getting Started
**[GETTING-STARTED.md](GETTING-STARTED.md)**
- 5-minute quick start
- Quick reference commands
- Common admin tasks
- FAQ & troubleshooting

### 🔌 API Reference
**[API-ENDPOINTS.md](API-ENDPOINTS.md)**
- All endpoints documented
- Request/response examples
- Parameter reference
- Error codes
- Integration examples

### 🏗️ System Architecture
**[ARCHITECTURE.md](ARCHITECTURE.md)**
- System overview diagram
- Component explanations
- Data flow & interactions
- Security notes
- Performance considerations

### 🚀 Deployment
**[DEPLOYMENT.md](DEPLOYMENT.md)**
- Prerequisites checklist
- Phase-by-phase deployment
- Automated & manual options
- Post-deployment verification
- Security hardening

### 🐛 Troubleshooting
**[TROUBLESHOOTING.md](TROUBLESHOOTING.md)**
- Common issues & solutions
- Service problems
- Connectivity issues
- Database problems
- Log analysis
- Debug mode

---

## 📚 Archived Documentation (/docs/ARCHIVED/)

### Phase 1 - Infrastructure
**[ARCHIVED/Phase1/README-PHASE1.md](ARCHIVED/Phase1/README-PHASE1.md)**
- Initial OpenStack setup
- Infrastructure preparation
- Network configuration

### Phase 2 - Portal
**[ARCHIVED/Phase2/PHASE2-COMPLETION-SUMMARY.md](ARCHIVED/Phase2/PHASE2-COMPLETION-SUMMARY.md)**
- Original Flask portal
- Docker integration
- Initial API

### Phase 3 - Kubernetes
**[ARCHIVED/guides/PHASE3B-KUBERNETES-DATABASE.md](ARCHIVED/guides/PHASE3B-KUBERNETES-DATABASE.md)**
- K8s cluster integration
- Database deployment
- Persistent storage

### Deployment Guides
**[ARCHIVED/Deployment/](ARCHIVED/Deployment/)**
- DEPLOYMENT-GUIDE-PHASE1.md
- PORTAIL-DEPLOY.md

### API & Database
**[ARCHIVED/guides/](ARCHIVED/guides/)**
- DATABASE-SQL-CLIENTS.md
- DATABASE-API-USAGE.md

### HDFS & Big Data
**[ARCHIVED/](ARCHIVED/)**
- HDFS-REBUILD-PLAN.md
- HDFS-SOLUTIONS-COMPARISON.md
- PHASE-4B-COMPLETION-REPORT.md

---

## 🗺️ Complete Map

```
Openstack/
│
├── README.md                      ⭐ Start here
│
├── docs/                          📚 MAIN DOCUMENTATION
│   ├── INDEX.md                  📑 This file
│   ├── GETTING-STARTED.md        🚀 Quick start (5 min)
│   ├── API-ENDPOINTS.md          🔌 API reference
│   ├── ARCHITECTURE.md           🏗️ System design
│   ├── DEPLOYMENT.md             🛠️ How to deploy
│   ├── TROUBLESHOOTING.md        🐛 Fix problems
│   │
│   └── ARCHIVED/                 📜 Historical docs
│       ├── README.md             📑 Archive index
│       ├── Phase1/
│       ├── Phase2/
│       ├── Deployment/
│       ├── guides/
│       ├── Scripts/
│       └── [Other files]
│
├── poc-bits/                      💻 SOURCE CODE
│   ├── README.md                 Quick reference
│   │
│   ├── portail/                  Flask application
│   │   ├── app.py
│   │   ├── config.py
│   │   ├── managers/             Business logic
│   │   ├── templates/            HTML pages
│   │   └── static/               CSS, JS
│   │
│   ├── scripts/                  Deployment
│   │   ├── SYNC-TO-SERVER.sh     Push changes
│   │   ├── phase1/, phase2/, phase3/
│   │   └── utils/
│   │
│   └── kubernetes/               K8s manifests
│       └── manifests/
│
├── ARCHIVES/                      Legacy projects (v1)
│   └── portail-web-OLD/
│
└── scripts/                       Root-level scripts
```

---

## 🔍 Find by Topic

### How to...

| Task | Document |
|------|----------|
| Get started quickly | [GETTING-STARTED.md](GETTING-STARTED.md) |
| Deploy the system | [DEPLOYMENT.md](DEPLOYMENT.md) |
| Understand the architecture | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Use the API | [API-ENDPOINTS.md](API-ENDPOINTS.md) |
| Fix a problem | [TROUBLESHOOTING.md](TROUBLESHOOTING.md) |
| Access admin tools | [GETTING-STARTED.md](GETTING-STARTED.md#administration) |
| Develop locally | [ARCHITECTURE.md](ARCHITECTURE.md) + Source code |
| Deploy to production | [DEPLOYMENT.md](DEPLOYMENT.md#securité-post-déploiement) |

### By Component

| Component | Document |
|-----------|----------|
| OpenStack VMs | [API-ENDPOINTS.md](API-ENDPOINTS.md#machines-virtuelles-openstack) + [ARCHITECTURE.md](ARCHITECTURE.md#openstack-infrastructure-vms) |
| Docker Containers | [API-ENDPOINTS.md](API-ENDPOINTS.md#conteneurs-docker-standalone) + [ARCHITECTURE.md](ARCHITECTURE.md#docker-conteneurs) |
| Kubernetes Database | [API-ENDPOINTS.md](API-ENDPOINTS.md#bases-de-données-kubernetes) + [ARCHITECTURE.md](ARCHITECTURE.md#kubernetes-bases-de-données) |
| Flask Portal | [ARCHITECTURE.md](ARCHITECTURE.md#portail-web-flask-application) |

### By Topic

| Topic | Document |
|-------|----------|
| Security | [DEPLOYMENT.md](DEPLOYMENT.md#sécurité-post-déploiement) + [ARCHITECTURE.md](ARCHITECTURE.md#sécurité---architecture-actuelle) |
| Performance | [ARCHITECTURE.md](ARCHITECTURE.md#performances--scaling) |
| High Availability | [DEPLOYMENT.md](DEPLOYMENT.md#haute-disponibilité) |
| Monitoring | [DEPLOYMENT.md](DEPLOYMENT.md#monitoring--logging) |
| Backups | [DEPLOYMENT.md](DEPLOYMENT.md#configurer-les-backups) |
| API Integration | [API-ENDPOINTS.md](API-ENDPOINTS.md#intégrations-courantes) |

---

## 📊 Documentation Statistics

**Active Documentation:**
- 5 main guides (GETTING-STARTED, API, ARCHITECTURE, DEPLOYMENT, TROUBLESHOOTING)
- ~80 pages total
- ~2,500 lines of detailed content

**Archived Documentation:**
- 25+ historical documents
- All phases 1-4 covered
- Reference implementations
- Legacy scripts

**Code Documentation:**
- Python code in `portail/managers/`
- HTML templates in `portail/templates/`
- API endpoints in `portail/app.py`

---

## 🔗 External Links

- **Portal**: http://192.168.10.25
- **OpenStack**: http://192.168.10.20:5000
- **GitHub**: (if applicable)

---

## 📝 Document Versions

All documents:
- **Version**: 2.0 (Phase 3b - Kubernetes Database)
- **Last Updated**: 21 November 2025
- **Status**: Production Ready

---

## ✅ Checklist for Users

### First Time Here?
- [ ] Read [GETTING-STARTED.md](GETTING-STARTED.md)
- [ ] Access the portal at http://192.168.10.25
- [ ] Create a test VM/Container/Database
- [ ] Read [ARCHITECTURE.md](ARCHITECTURE.md)

### Administrator Setup?
- [ ] Read [DEPLOYMENT.md](DEPLOYMENT.md)
- [ ] Deploy Phase 1-3
- [ ] Verify all services
- [ ] Configure backups
- [ ] Read [TROUBLESHOOTING.md](TROUBLESHOOTING.md)

### Developer Onboarding?
- [ ] Read [ARCHITECTURE.md](ARCHITECTURE.md)
- [ ] Review [API-ENDPOINTS.md](API-ENDPOINTS.md)
- [ ] Clone the repo
- [ ] Set up local development
- [ ] Read source code in `portail/`

### Going to Production?
- [ ] Complete [DEPLOYMENT.md](DEPLOYMENT.md)
- [ ] Review security section in [ARCHITECTURE.md](ARCHITECTURE.md)
- [ ] Set up monitoring
- [ ] Configure HTTPS
- [ ] Implement authentication

---

## 🆘 Need Help?

1. **Check this index** - Find the relevant document above
2. **Search the docs** - Use Ctrl+F in your editor
3. **Read TROUBLESHOOTING.md** - Solutions for common issues
4. **Check logs** - `sudo journalctl -u portail.service -f`
5. **Review ARCHITECTURE.md** - Understand how things work

---

**Last Updated**: 21 November 2025
**Version**: 2.0
**Status**: ✅ Production Ready

👉 **Start here**: [../README.md](../README.md) or [GETTING-STARTED.md](GETTING-STARTED.md)
