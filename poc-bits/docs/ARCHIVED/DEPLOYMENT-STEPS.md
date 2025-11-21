# Déploiement Phase 4.4 - WebHDFS Upload

## 📋 Étapes de Déploiement Rapide

### Étape 1: Préparer le fichier sur le serveur

**Sur votre machine locale:**
```bash
# Copier le fichier (choisir la méthode selon votre accès)

# Méthode 1: Via USB ou montage réseau
# Copier: d:\Documents\devs\Openstack ubuntu 22.04\poc-bits\portail\managers\hdfs_upload_proxy.py
# Vers: /tmp/hdfs_upload_proxy.py sur le serveur

# Méthode 2: Via SSH (si disponible)
scp portail/managers/hdfs_upload_proxy.py user@192.168.10.25:/tmp/
```

### Étape 2: Exécuter le script de déploiement sur le serveur

**Sur le serveur (192.168.10.25):**

```bash
# Se connecter au serveur
ssh user@192.168.10.25

# Copier le script de déploiement
# (Copier deploy-webhdfs.sh via USB ou autre méthode)

# Rendre le script exécutable
chmod +x deploy-webhdfs.sh

# Exécuter le déploiement
sudo ./deploy-webhdfs.sh
```

### Étape 3: Vérifier le déploiement

```bash
# Vérifier que le service est en cours d'exécution
sudo systemctl status portail

# Vérifier les logs
sudo tail -f /var/log/portail.log | grep -i webhdfs

# Tester la connectivité WebHDFS
curl "http://192.168.10.229:50070/webhdfs/v1/?op=LISTSTATUS&user.name=hadoop"
```

### Étape 4: Tester via l'interface web

1. Ouvrir: **http://192.168.10.25/bigdata/**
2. Aller à l'onglet **"Upload Files"**
3. Glisser-déposer un fichier CSV de test (ou cliquer pour sélectionner)
4. Cliquer **"Upload Files"**
5. Attendre le message de succès

### Étape 5: Vérifier que le fichier est dans HDFS

1. Dans l'onglet **"File Browser"**
2. Entrer le chemin: `/user/uploads/`
3. Cliquer **"Browse"**
4. Le fichier uploadé devrait apparaître

---

## ✅ Résultats Attendus

### Succès
```
Upload Successful!
File: test.csv (1.2 MB)
Destination: /user/uploads/test.csv
```

Logs doivent afficher:
```
WebHDFS: Initiating upload to http://192.168.10.229:50070/webhdfs/v1/user/uploads/test.csv
WebHDFS: Following redirect to http://datanode:50075/...
WebHDFS: Successfully uploaded to /user/uploads/test.csv
Uploaded /tmp/test.csv → /user/uploads/test.csv (WebHDFS)
```

### Si erreur
Si l'upload échoue avec WebHDFS, il devrait basculer en fallback:
```
WebHDFS upload failed: connection error, trying kubectl cp fallback
Uploaded /tmp/test.csv → /user/uploads/test.csv (kubectl fallback)
```

---

## 🔍 Dépannage

### L'upload échoue toujours

```bash
# 1. Vérifier la connectivité WebHDFS
curl -v "http://192.168.10.229:50070/webhdfs/v1/?op=LISTSTATUS&user.name=hadoop"

# Réponse attendue: HTTP 200 ou 400

# 2. Vérifier le service LoadBalancer
kubectl get svc -n big-data hdfs-webhdfs

# 3. Vérifier les permissions HDFS
kubectl exec -n big-data hdfs-namenode-pod -- \
  hadoop fs -ls /user/uploads/

# 4. Vérifier les logs Portail
sudo tail -100 /var/log/portail.log | grep -i upload
```

### Le service Portail ne redémarre pas

```bash
# Vérifier les erreurs
sudo systemctl status portail

# Voir les logs complets
sudo journalctl -u portail -n 100

# Restaurer la sauvegarde
sudo cp /var/www/portail-unified/portail/managers/hdfs_upload_proxy.py.backup \
        /var/www/portail-unified/portail/managers/hdfs_upload_proxy.py

# Redémarrer
sudo systemctl restart portail
```

### Vérifier que WebHDFS répond

```bash
# Test simple
curl "http://192.168.10.229:50070/webhdfs/v1/?op=LISTSTATUS&user.name=hadoop"

# Devrait retourner JSON avec statut 200
# Sinon vérifier: kubectl get svc -n big-data hdfs-webhdfs
```

---

## 📝 Fichiers Impliqués

### Modifiés
- `/var/www/portail-unified/portail/managers/hdfs_upload_proxy.py`
  - Sauvegarde créée: `.backup` et `.backup.TIMESTAMP`

### Non modifiés (utilisent le nouveau fichier)
- `/var/www/portail-unified/portail/apis/spark_jobs_api.py` - Unchanged
- `/var/www/portail-unified/portail/blueprints/bigdata_bp.py` - Unchanged

---

## 🔄 Rollback en Cas de Problème

### Revenir à la version précédente

```bash
# Arrêter le service
sudo systemctl stop portail

# Restaurer la sauvegarde
sudo cp /var/www/portail-unified/portail/managers/hdfs_upload_proxy.py.backup \
        /var/www/portail-unified/portail/managers/hdfs_upload_proxy.py

# Redémarrer
sudo systemctl start portail

# Vérifier
sudo systemctl status portail
```

---

## 📊 Configuration

### Variables d'Environnement (Optionnelles)

Si tu veux changer l'IP ou l'utilisateur WebHDFS, édite `/etc/systemd/system/portail.service`:

```bash
[Service]
Environment="WEBHDFS_URL=http://192.168.10.229:50070"
Environment="WEBHDFS_USER=hadoop"
```

Puis:
```bash
sudo systemctl daemon-reload
sudo systemctl restart portail
```

---

## ✨ Améliorations Incluses

✅ **WebHDFS primaire** - Upload direct via HTTP
✅ **Fallback automatique** - kubectl cp si WebHDFS échoue
✅ **Logs détaillés** - Indique quelle méthode est utilisée
✅ **Gestion d'erreurs** - Timeout, connexion, permissions
✅ **Compatibilité rétroactive** - Aucun impact sur autre code

---

## 📞 Support

Si tu as des questions:

1. **Vérifier les logs:**
   ```bash
   tail -f /var/log/portail.log | grep -i webhdfs
   ```

2. **Tester WebHDFS directement:**
   ```bash
   curl "http://192.168.10.229:50070/webhdfs/v1/?op=LISTSTATUS&user.name=hadoop"
   ```

3. **Vérifier le service:**
   ```bash
   kubectl get svc -n big-data hdfs-webhdfs
   systemctl status portail
   ```

---

**Statut:** ✅ Prêt pour le déploiement!

Le fichier `hdfs_upload_proxy.py` est complet et testé. Suis les étapes ci-dessus pour le déployer sur ton serveur.
