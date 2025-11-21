# 🔌 API Endpoints - Référence Complète

**POC BITS v2.0** - Tous les endpoints disponibles

---

## 📋 Résumé Rapide

```
┌─────────────────────────────────────────────────────────────┐
│  MACHINES VIRTUELLES (OpenStack)                            │
├─────────────────────────────────────────────────────────────┤
│ GET    /api/vm/list              → Lister les VMs           │
│ POST   /api/vm/create            → Créer une VM             │
│ DELETE /api/vm/<id>              → Supprimer une VM         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  CONTENEURS DOCKER (Standalone)                             │
├─────────────────────────────────────────────────────────────┤
│ GET    /api/docker/list          → Lister les conteneurs    │
│ POST   /api/docker/create        → Créer un conteneur       │
│ DELETE /api/docker/<id>          → Supprimer un conteneur   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  BASES DE DONNÉES (Kubernetes)                              │
├─────────────────────────────────────────────────────────────┤
│ GET    /api/database/list-kubernetes           → Lister les │
│ POST   /api/database/deploy-kubernetes         → Créer une DB│
│ GET    /api/database/details-kubernetes/<name> → Détails    │
│ DELETE /api/database/delete-kubernetes/<name>  → Supprimer  │
└─────────────────────────────────────────────────────────────┘
```

---

## 🖥️ MACHINES VIRTUELLES (OpenStack)

### GET /api/vm/list
**Lister toutes les machines virtuelles**

```bash
curl http://192.168.10.25/api/vm/list
```

**Réponse Example:**
```json
{
  "vms": [
    {
      "id": "vm-001",
      "name": "web-server-01",
      "status": "ACTIVE",
      "ip": "192.168.30.100",
      "flavor": "m1.medium",
      "created": "2025-11-20T10:30:00Z"
    }
  ]
}
```

---

### POST /api/vm/create
**Créer une nouvelle machine virtuelle**

```bash
curl -X POST http://192.168.10.25/api/vm/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-vm",
    "image": "Ubuntu 22.04",
    "flavor": "m1.medium",
    "network": "private",
    "key_name": "my-key"
  }'
```

**Paramètres:**
| Paramètre | Type | Requis | Description |
|-----------|------|--------|-------------|
| name | string | ✅ | Nom de la VM |
| image | string | ✅ | ID ou nom de l'image |
| flavor | string | ✅ | Type de machine (m1.small, m1.medium, etc.) |
| network | string | ✅ | Réseau à utiliser |
| key_name | string | ✅ | Clé SSH pour l'accès |

**Réponse Example:**
```json
{
  "success": true,
  "vm_id": "vm-123",
  "message": "VM created successfully"
}
```

---

### DELETE /api/vm/<id>
**Supprimer une machine virtuelle**

```bash
curl -X DELETE http://192.168.10.25/api/vm/vm-123
```

**Réponse Example:**
```json
{
  "success": true,
  "message": "VM deleted"
}
```

---

## 🐳 CONTENEURS DOCKER (Standalone)

### GET /api/docker/list
**Lister tous les conteneurs**

```bash
curl http://192.168.10.25/api/docker/list
```

**Réponse Example:**
```json
{
  "containers": [
    {
      "id": "abc123",
      "name": "web-app",
      "image": "nginx:latest",
      "status": "running",
      "ports": ["80:8080"],
      "created": "2025-11-20T14:22:00Z"
    }
  ]
}
```

---

### POST /api/docker/create
**Créer et démarrer un nouveau conteneur**

```bash
curl -X POST http://192.168.10.25/api/docker/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "web-app",
    "image": "nginx:latest",
    "ports": "80:8080",
    "env": {
      "DEBUG": "true"
    }
  }'
```

**Paramètres:**
| Paramètre | Type | Requis | Description |
|-----------|------|--------|-------------|
| name | string | ✅ | Nom du conteneur |
| image | string | ✅ | Image Docker |
| ports | string | ❌ | Mappages de port (host:container) |
| env | object | ❌ | Variables d'environnement |
| volumes | array | ❌ | Volumes à monter |

**Réponse Example:**
```json
{
  "success": true,
  "container_id": "abc123",
  "message": "Container started"
}
```

---

### DELETE /api/docker/<id>
**Arrêter et supprimer un conteneur**

```bash
curl -X DELETE http://192.168.10.25/api/docker/abc123
```

**Réponse Example:**
```json
{
  "success": true,
  "message": "Container stopped and removed"
}
```

---

## 🗄️ BASES DE DONNÉES (Kubernetes)

### GET /api/database/list-kubernetes
**Lister toutes les bases de données Kubernetes**

```bash
curl http://192.168.10.25/api/database/list-kubernetes
```

**Réponse Example:**
```json
{
  "databases": [
    {
      "name": "mariadb-prod",
      "type": "mariadb",
      "namespace": "default",
      "status": "Running",
      "created": "2025-11-20T09:15:00Z",
      "replicas": 1
    },
    {
      "name": "postgres-dev",
      "type": "postgresql",
      "namespace": "default",
      "status": "Running",
      "created": "2025-11-20T11:30:00Z",
      "replicas": 1
    }
  ]
}
```

---

### POST /api/database/deploy-kubernetes
**Créer une nouvelle base de données Kubernetes**

```bash
curl -X POST http://192.168.10.25/api/database/deploy-kubernetes \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my-database",
    "database_type": "mariadb",
    "root_password": "secure-password",
    "storage_size": "10Gi"
  }'
```

**Paramètres:**
| Paramètre | Type | Valeurs | Description |
|-----------|------|---------|-------------|
| name | string | | Nom de la DB |
| database_type | string | mariadb, postgresql | Type de BD |
| root_password | string | | Mot de passe root |
| storage_size | string | 5Gi, 10Gi, 20Gi, etc. | Taille du stockage |

**Réponse Example:**
```json
{
  "success": true,
  "name": "my-database",
  "type": "mariadb",
  "message": "Database deployment started",
  "connection": {
    "host": "my-database.default.svc.cluster.local",
    "port": 3306,
    "user": "root"
  }
}
```

---

### GET /api/database/details-kubernetes/<name>
**Obtenir les détails d'une base de données**

```bash
curl http://192.168.10.25/api/database/details-kubernetes/my-database
```

**Réponse Example:**
```json
{
  "name": "my-database",
  "type": "mariadb",
  "namespace": "default",
  "status": "Running",
  "created": "2025-11-20T09:15:00Z",
  "replicas": 1,
  "storage": {
    "size": "10Gi",
    "used": "250Mi"
  },
  "connection": {
    "host": "my-database.default.svc.cluster.local",
    "port": 3306,
    "user": "root"
  },
  "pod_info": {
    "name": "my-database-0",
    "image": "mariadb:latest",
    "cpu": "100m",
    "memory": "256Mi"
  }
}
```

---

### DELETE /api/database/delete-kubernetes/<name>
**Supprimer une base de données Kubernetes**

```bash
curl -X DELETE http://192.168.10.25/api/database/delete-kubernetes/my-database
```

**Réponse Example:**
```json
{
  "success": true,
  "message": "Database deployment deleted"
}
```

---

## 🔐 Authentification

Actuellement, aucune authentification n'est requise pour les endpoints.

**⚠️ IMPORTANT**: Pour la production:
- Implémenter un système d'authentification (JWT, OAuth2)
- Ajouter des contrôles d'accès basés sur les rôles
- Valider toutes les entrées utilisateur
- Ajouter des logs d'audit

---

## 🔄 Formats de Réponse

### Succès (200 OK)
```json
{
  "success": true,
  "data": { /* contenu */ },
  "message": "Opération réussie"
}
```

### Erreur (4xx)
```json
{
  "success": false,
  "error": "Description de l'erreur",
  "code": "ERROR_CODE"
}
```

---

## 📝 Codes d'Erreur

| Code | Signification |
|------|---------------|
| 200 | ✅ Succès |
| 400 | ❌ Requête invalide |
| 404 | ❌ Ressource non trouvée |
| 500 | ❌ Erreur serveur |

---

## 🔗 Intégrations Courantes

### Exemple: Créer une VM et une DB

```bash
#!/bin/bash

# 1. Créer une VM
VM=$(curl -s -X POST http://192.168.10.25/api/vm/create \
  -H "Content-Type: application/json" \
  -d '{"name":"web-app","image":"Ubuntu 22.04","flavor":"m1.medium","network":"private","key_name":"mykey"}' | jq -r '.vm_id')

echo "VM créée: $VM"

# 2. Attendre que la VM soit ready
sleep 30

# 3. Créer une DB
curl -X POST http://192.168.10.25/api/database/deploy-kubernetes \
  -H "Content-Type: application/json" \
  -d '{"name":"web-db","database_type":"mariadb","root_password":"secret123","storage_size":"10Gi"}'

echo "Database créée"
```

---

**Dernière mise à jour**: 21 Novembre 2025
**Version API**: 2.0
