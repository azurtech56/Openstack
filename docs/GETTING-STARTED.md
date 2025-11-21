# 🚀 POC BITS - Démarrage Rapide

**POC BITS v2.0** - Portail de gestion cloud hybride unifié

---

## 📍 Accès Rapide

| Service | URL / Commande | Status |
|---------|---------------|--------|
| **Portail Web** | http://192.168.10.25 | ✅ Production |
| **OpenStack** | http://192.168.10.20:5000 | ✅ Actif |
| **Kubernetes** | kubectl cluster | ✅ Actif |

---

## ⚡ 5 Minutes pour Démarrer

### 1️⃣ Accéder au Portail

```bash
# Ouvrir dans votre navigateur
http://192.168.10.25
```

### 2️⃣ Créer une Machine Virtuelle (OpenStack)

```
1. Tab "Machines Virtuelles"
2. Remplir le formulaire
3. Cliquer "Créer la VM"
```

### 3️⃣ Provisionner une Base de Données (Kubernetes)

```
1. Tab "Bases de Données"
2. Choisir: MariaDB ou PostgreSQL
3. Donner un nom
4. Cliquer "Créer la Base de Données"
```

### 4️⃣ Déployer un Conteneur Docker

```
1. Tab "Conteneurs"
2. Sélectionner une image
3. Configurer les paramètres
4. Lancer le déploiement
```

---

## 🔧 Pour l'Administration

### Vérifier le Service

```bash
ssh max@192.168.10.25
sudo systemctl status portail.service
```

### Voir les Logs

```bash
sudo journalctl -u portail.service -f
```

### Redémarrer le Service

```bash
sudo systemctl restart portail.service
```

### Nettoyer le Cache et Redémarrer

```bash
find /var/www/portail-unified -name "__pycache__" -type d -exec rm -rf {} +
sudo systemctl restart portail.service
```

---

## 💾 Pour le Développement

### Modifier le Code

```bash
cd d:\Documents\devs\Openstack\poc-bits\

# Editer les managers
nano portail/managers/*.py

# Ou les templates
nano portail/templates/*.html
```

### Déployer les Changements

```bash
# Synchroniser avec le serveur
bash scripts/SYNC-TO-SERVER.sh

# Redémarrer le service
ssh max@192.168.10.25
sudo systemctl restart portail.service
```

---

## 🆘 Problèmes Courants

### Le portail ne répond pas

```bash
# 1. Vérifier le statut
curl http://192.168.10.25/

# 2. Voir les erreurs
sudo journalctl -u portail.service -n 50

# 3. Redémarrer
sudo systemctl restart portail.service
```

### L'API retourne une erreur

```bash
# Tester les endpoints
curl http://192.168.10.25/api/vm/list
curl http://192.168.10.25/api/docker/list
curl http://192.168.10.25/api/database/list-kubernetes
```

### Les changements de code ne prennent pas effet

```bash
# Nettoyer le cache Python
find /var/www/portail-unified -name "__pycache__" -type d -exec rm -rf {} +

# Redémarrer
sudo systemctl restart portail.service
```

---

## 📚 Documentation Complète

| Document | Contenu |
|----------|---------|
| [API-ENDPOINTS.md](API-ENDPOINTS.md) | Référence complète des endpoints |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Vue d'ensemble technique |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Guide de déploiement |
| [TROUBLESHOOTING.md](TROUBLESHOOTING.md) | Dépannage avancé |
| [ARCHIVED/](ARCHIVED/) | Documentation historique |

---

## 🎯 Prochaines Étapes

- [ ] Lire [ARCHITECTURE.md](ARCHITECTURE.md) pour comprendre le système
- [ ] Consulter [API-ENDPOINTS.md](API-ENDPOINTS.md) pour les intégrations
- [ ] Voir [DEPLOYMENT.md](DEPLOYMENT.md) pour déployer en production
- [ ] Vérifier [TROUBLESHOOTING.md](TROUBLESHOOTING.md) si problèmes

---

**Version**: 2.0 (Phase 3b - Kubernetes Database)
**Dernière mise à jour**: 21 Novembre 2025
**Status**: ✅ Production Ready
