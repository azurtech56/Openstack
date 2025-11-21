# Problèmes connus - Portail Web OpenStack

## Cloud-init ne fonctionne pas avec les templates small et large

### Symptômes
- **Template medium (2 vCPU, 2GB RAM)** : ✅ Fonctionne parfaitement
  - Hostname correctement appliqué
  - Mot de passe SSH fonctionnel

- **Template small (1 vCPU, 1GB RAM)** : ❌ Ne fonctionne pas
  - Hostname non appliqué (reste "localhost")
  - Mot de passe SSH ne fonctionne pas

- **Template large (4 vCPU, 4GB RAM)** : ❌ Ne fonctionne pas
  - Hostname non appliqué (reste "localhost")
  - Mot de passe SSH ne fonctionne pas

### Investigation

Les fichiers cloud-init générés sont **identiques** pour les 3 templates (seul le hostname diffère) :

```yaml
#cloud-config
hostname: {vm-name}
fqdn: {vm-name}.localdomain
manage_etc_hosts: true

users:
  - name: {username}
    groups: sudo
    shell: /bin/bash
    sudo: ALL=(ALL) NOPASSWD:ALL
    lock_passwd: false

ssh_pwauth: true

chpasswd:
  expire: false
  users:
    - name: {username}
      password: {password}
      type: text

package_update: true
package_upgrade: true

runcmd:
  - echo "VM créée via le portail OpenStack" > /etc/motd
  - hostnamectl set-hostname {vm-name}
  - sleep 5
```

### Hypothèses

Le problème n'est **pas** dans :
- ❌ Le code du portail (identique pour tous les templates)
- ❌ La configuration cloud-init (identique pour tous)
- ❌ Le flavor OpenStack (recréé, pas de propriétés spéciales)
- ❌ L'image Debian 13 (la même pour tous)

Le problème est probablement lié à :
- ✅ **Timing d'exécution de cloud-init** selon les ressources CPU/RAM
- ✅ Race condition dans cloud-init sur Debian 13
- ✅ Ordre d'exécution des modules cloud-init différent selon les ressources

### Tentatives de résolution

1. ✅ Utilisation de `plain_text_passwd` dans la section `users`
2. ✅ Utilisation de `chpasswd` avec format liste
3. ✅ Ajout de `manage_etc_hosts: true`
4. ✅ Ajout de délais avec `sleep` dans `runcmd`
5. ✅ Recréation du flavor large
6. ❌ Aucune n'a résolu le problème pour small et large

### Solution de contournement

**Utilisez uniquement le template medium pour le moment.**

Vous pouvez modifier les templates dans [app.py](backend/app.py) ligne 38-42 :

```python
TEMPLATES = {
    # 'small': {'flavor': 'small', 'vcpu': 1, 'ram': '1 GB', 'disk': '10 GB'},  # DÉSACTIVÉ
    'medium': {'flavor': 'medium', 'vcpu': 2, 'ram': '2 GB', 'disk': '20 GB'},
    # 'large': {'flavor': 'large', 'vcpu': 4, 'ram': '4 GB', 'disk': '40 GB'}   # DÉSACTIVÉ
}
```

Ou créer de nouveaux flavors "medium-small" (2 vCPU, 1GB, 10GB) et "medium-large" (2 vCPU, 4GB, 40GB) qui utiliseraient la même base de 2 vCPUs.

### Investigation future

Pour déboguer plus en détail, il faudrait :

1. **Vérifier les logs cloud-init sur les VMs small/large** :
```bash
ssh debian@<VM_IP>  # avec clé SSH ou accès console
sudo cat /var/log/cloud-init.log
sudo cat /var/log/cloud-init-output.log
sudo cloud-init analyze show
```

2. **Comparer les timings** :
```bash
sudo cloud-init analyze blame
```

3. **Tester avec Ubuntu 22.04** au lieu de Debian 13 pour voir si le problème persiste

4. **Vérifier les versions de cloud-init** :
```bash
cloud-init --version
```

### Références

- Documentation cloud-init : https://cloudinit.readthedocs.io/
- OpenStack metadata service : https://docs.openstack.org/nova/latest/user/metadata.html
- Issue similaire : Possiblement lié à https://bugs.launchpad.net/cloud-init/

---

**Statut** : Non résolu - Utiliser template medium uniquement
**Dernière mise à jour** : 17/11/2025
