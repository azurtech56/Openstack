# Openstack Ubuntu 22.04 - Cloud Management Infrastructure

Central directory containing OpenStack deployment and POC BITS cloud management portal.

## 📁 Directory Structure

```
.
├── README.md                    # This file
├── ARCHIVES/                    # Archived legacy projects
│   ├── README.md               # Archive documentation
│   └── portail-web-OLD/        # Obsolete v1 portal
│
├── poc-bits/                    # MAIN PROJECT - Active development
│   ├── README.md               # Project overview & quick start
│   ├── portail/                # Flask application (main API)
│   │   ├── app.py              # Flask entry point
│   │   ├── config.py           # Configuration
│   │   ├── managers/           # Business logic
│   │   │   ├── docker_manager.py
│   │   │   ├── database_manager.py
│   │   │   └── kubernetes_database_provisioner.py
│   │   ├── templates/          # HTML templates
│   │   └── static/             # CSS, JS, assets
│   │
│   ├── scripts/                # Deployment automation
│   │   ├── phase1/             # Infrastructure setup
│   │   ├── phase2/             # Portal installation
│   │   ├── phase3/             # Kubernetes database
│   │   ├── utils/              # Utility scripts
│   │   ├── SYNC-TO-SERVER.sh   # Production sync
│   │   └── *.sh                # Helper scripts
│   │
│   ├── kubernetes/             # K8s resources
│   │   └── manifests/          # YAML deployments
│   │
│   └── docs/                   # Documentation
│       ├── README.md           # Quick reference
│       └── ARCHIVED/           # Historical docs
│           ├── README.md       # Archive guide
│           ├── Deployment/     # Deployment guides
│           ├── Phase1/         # Phase 1 docs
│           ├── Phase2/         # Phase 2 docs
│           ├── Phase3/         # Phase 3 docs
│           ├── guides/         # API & guides
│           └── Scripts/        # Legacy scripts
│
└── scripts/                    # Root-level utility scripts
    └── *.sh                    # Generic deployment helpers
```

## 🚀 Quick Start

### Active Project: POC BITS

The main project is in `poc-bits/`. This is a unified cloud management portal with three components:

1. **OpenStack VM Management** - Provision and manage virtual machines
2. **Docker Container Management** - Deploy and manage containers
3. **Kubernetes Database Provisioning** - Deploy MariaDB/PostgreSQL on K8s

**To get started:**
```bash
cd poc-bits
cat README.md
```

### Access Portal

- **URL:** http://192.168.10.25/
- **Status:** Production Ready (v2.0)

## 📚 Documentation

### Quick Reference
- [POC BITS README](poc-bits/README.md) - Project overview
- [Docs Quick Reference](poc-bits/docs/README.md) - Essential information

### Historical Documentation (if needed)
- [Phase 1 Infrastructure](poc-bits/docs/ARCHIVED/Phase1/README-PHASE1.md)
- [Phase 2 Portal](poc-bits/docs/ARCHIVED/Phase2/PHASE2-COMPLETION-SUMMARY.md)
- [Deployment Guides](poc-bits/docs/ARCHIVED/Deployment/)
- [API & Operational Guides](poc-bits/docs/ARCHIVED/guides/)

## 🔧 API Endpoints

### Virtual Machines
```
GET  /api/vm/list              # List all VMs
POST /api/vm/create            # Create VM
DELETE /api/vm/<id>            # Delete VM
```

### Docker Containers
```
GET  /api/docker/list          # List containers
POST /api/docker/create        # Create container
DELETE /api/docker/<id>        # Delete container
```

### Kubernetes Databases
```
GET  /api/database/list-kubernetes           # List databases
POST /api/database/deploy-kubernetes         # Create database
GET  /api/database/details-kubernetes/<name> # Get details
DELETE /api/database/delete-kubernetes/<name> # Delete database
```

## 📊 Services Running

### Portal Server (192.168.10.25)
```bash
# Service status
ssh max@192.168.10.25
sudo systemctl status portail.service

# View logs
sudo journalctl -u portail.service -f

# Sync updates
bash poc-bits/scripts/SYNC-TO-SERVER.sh
```

## 🗂️ Legacy/Archived

**Old Projects:** See [ARCHIVES/README.md](ARCHIVES/README.md)
- `portail-web-OLD/` - Original v1 portal (archived)

**Legacy Docs:** See `poc-bits/docs/ARCHIVED/`

## 🔧 Troubleshooting

### Service Issues
```bash
# Check service status
sudo systemctl status portail.service

# View recent errors
sudo journalctl -u portail.service -n 100

# Restart service
sudo systemctl restart portail.service

# Clear cache and restart
cd /var/www/portail-unified
find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null
sudo systemctl restart portail.service
```

### API Issues
```bash
# Test API
curl http://192.168.10.25/api/vm/list

# Check connectivity
ssh ubuntu@192.168.30.176 "docker ps"
```

## 🔐 Security Notes

Current setup is for development/testing. For production:
- [ ] Enable HTTPS with valid certificates
- [ ] Change default passwords
- [ ] Implement authentication
- [ ] Configure firewall rules
- [ ] Add audit logging
- [ ] Use secrets management

## 📝 Recent Changes

- **Documentation cleanup**: Removed 50+ redundant files, kept only essential docs
- **ARCHIVED folder**: All historical docs organized and accessible
- **Clean structure**: Minimal active documentation for easy navigation

## 🎯 Current Status

**Version:** 2.0 (Phase 3b - Kubernetes Database Provisioning)
**Status:** ✅ Production Ready
**Last Updated:** 19 November 2025

---

**For active development, use:** `poc-bits/` directory
**For legacy projects, see:** `ARCHIVES/` directory
