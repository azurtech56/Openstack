# POC BITS Documentation

POC BITS v2.0 - Cloud Management Platform (OpenStack + Kubernetes + Docker)

## 🚀 Quick Access

**Portal**: http://192.168.10.25

## 📋 What is POC BITS?

Unified cloud management platform that provides:
- **VM Management** - Provision VMs on OpenStack
- **Container Management** - Deploy Docker containers
- **Database Provisioning** - Deploy MariaDB/PostgreSQL on Kubernetes

## 🔧 API Endpoints

```
VMs:          GET /api/vm/list
              POST /api/vm/create
              DELETE /api/vm/<id>

Containers:   GET /api/docker/list
              POST /api/docker/create
              DELETE /api/docker/<id>

Databases:    GET /api/database/list-kubernetes
              POST /api/database/deploy-kubernetes
              DELETE /api/database/delete-kubernetes/<name>
```

## 📊 Current Status

- **Portal Server**: 192.168.10.25 ✅
- **OpenStack Controller**: 192.168.10.20 ✅
- **Kubernetes Cluster**: 192.168.10.50+ ✅
- **Version**: 2.0 (Phase 3b) ✅

## 🔧 Service Management

```bash
# Check service
ssh max@192.168.10.25
sudo systemctl status portail.service

# View logs
sudo journalctl -u portail.service -f

# Restart
sudo systemctl restart portail.service

# Clear cache & restart
find /var/www/portail-unified -name "__pycache__" -type d -exec rm -rf {} +
sudo systemctl restart portail.service
```

## 📁 Project Structure

```
poc-bits/
├── portail/               Flask application
│   ├── app.py            Main entry point
│   ├── managers/         Business logic
│   ├── templates/        HTML pages
│   └── static/           CSS, JS
├── scripts/              Deployment scripts
├── kubernetes/           K8s resources
└── docs/                 Documentation (archived)
```

## 🧹 Documentation

All detailed documentation is archived in `docs/ARCHIVED/` for reference:
- Phase 1, 2, 3 deployment guides
- API usage examples
- Database guides
- Troubleshooting notes

**For active development**, refer to code comments and this README.

## 📝 Last Updated

19 November 2025 - Version 2.0 Production Ready
