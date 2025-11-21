# Archives - Projets Obsolètes

Ce dossier contient les anciens projets qui ne sont plus utilisés en production.

## Contenu

### portail-web-OLD
**Statut**: ❌ OBSOLÈTE
**Date d'archivage**: 19 Novembre 2025
**Description**: Ancien portail OpenStack simple (v1)

**Fonctionnalités**:
- Création de VMs OpenStack via web
- Interface basique HTML/CSS
- Scripts de déploiement simples

**Remplacé par**: `poc-bits/` (portail amélioré v2 avec Docker, Kubernetes, Database Provisioning)

---

## Pourquoi Archivé?

- Le portail principal est maintenant dans `poc-bits/`
- `poc-bits` offre plus de fonctionnalités:
  - ✅ Gestion des VMs OpenStack
  - ✅ Gestion des conteneurs Docker
  - ✅ Provisioning de bases de données sur Kubernetes
  - ✅ Interface web unifiée
  - ✅ Meilleure organisation du code

---

## Si vous avez besoin de récupérer quelque chose

Les fichiers sont toujours accessibles dans ce dossier:

```
ARCHIVES/portail-web-OLD/
├── README.md
├── DEPLOIEMENT.md
├── ARCHITECTURE_PORTAIL.md
├── KNOWN_ISSUES.md
├── VM_SPECS.md
├── install-portal.sh
├── setup-templates.sh
├── backend/
│   └── app.py
└── templates/
```

---

## Projet Actuel

👉 **Utilisez `poc-bits/` pour tout nouveau travail**

Structure:
```
poc-bits/
├── portail/           # Application Flask (principale)
├── scripts/           # Scripts de déploiement
├── kubernetes/        # Manifests K8s
└── docs/              # Documentation
```

---

**Création**: 2025-11-19
**Raison**: Consolidation des projets et nettoyage
