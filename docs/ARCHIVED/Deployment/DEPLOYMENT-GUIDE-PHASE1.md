# DEPLOYMENT GUIDE - PHASE 1
## VM Templates Enhancement (Small, Medium, Large)

**Date:** November 18, 2025
**Target Server:** 192.168.10.25
**Service Name:** portail
**Estimated Downtime:** < 1 minute

---

## Quick Start

### Files to Deploy
```
Source Files (Local):
  └─ portail-kubernetes/
     ├─ app.py (updated)
     └─ templates/
        └─ index.html (updated)

Target Location (Server):
  └─ /var/www/portail-unified/
     ├─ app.py
     └─ templates/
        └─ index.html
```

### Quick Deployment Command (from server console)
```bash
# If you have the files in /tmp:
sudo cp /tmp/app.py /var/www/portail-unified/
sudo cp /tmp/index.html /var/www/portail-unified/templates/
sudo chown www-data:www-data /var/www/portail-unified/app.py
sudo chown www-data:www-data /var/www/portail-unified/templates/index.html
sudo systemctl restart portail
```

---

## Detailed Step-by-Step Deployment

### Step 1: Transfer Files to Server

#### Option A: Using SCP (SSH)
```bash
# From your local machine:
scp app.py user@192.168.10.25:/tmp/
scp templates/index.html user@192.168.10.25:/tmp/
```

#### Option B: Using SSH Console (if already connected)
If you're already on the server, you can:
- Use a file transfer tool (WinSCP, SFTP, etc.)
- Mount a network share
- Or use heredoc to create the files directly

### Step 2: Stop the Service (optional but safer)
```bash
sudo systemctl stop portail
```

### Step 3: Backup Current Version
```bash
sudo cp /var/www/portail-unified/app.py /var/www/portail-unified/app.py.backup
sudo cp /var/www/portail-unified/templates/index.html /var/www/portail-unified/templates/index.html.backup
echo "Backups created:"
ls -lh /var/www/portail-unified/*.backup
```

### Step 4: Copy Updated Files
```bash
# Assuming files are in /tmp:
sudo cp /tmp/app.py /var/www/portail-unified/app.py
sudo cp /tmp/index.html /var/www/portail-unified/templates/index.html
```

### Step 5: Verify File Permissions
```bash
sudo chown www-data:www-data /var/www/portail-unified/app.py
sudo chown www-data:www-data /var/www/portail-unified/templates/index.html
sudo chmod 644 /var/www/portail-unified/app.py
sudo chmod 644 /var/www/portail-unified/templates/index.html
```

### Step 6: Start the Service
```bash
sudo systemctl start portail
sleep 2
sudo systemctl status portail
```

### Step 7: Verify Startup
```bash
# Check if service is running
sudo systemctl is-active portail

# Check for errors in logs
sudo journalctl -u portail -n 20
```

---

## Verification & Testing

### Test 1: API Endpoint
```bash
# Should return JSON with 3 templates
curl http://192.168.10.25/api/templates | jq
```

**Expected Response:**
```json
{
  "small": {
    "flavor": "small",
    "vcpu": 1,
    "ram": "1 GB",
    "disk": "10 GB",
    "type": "vm",
    "description": "Small - 1 vCPU, 1GB RAM, 10GB Disk - Pour applications léères et développement",
    "price": "25€/mois"
  },
  "medium": { ... },
  "large": { ... }
}
```

### Test 2: Web Interface
1. Open browser: `http://192.168.10.25`
2. Navigate to "Machines Virtuelles" tab
3. Verify you see **3 clickable template cards** instead of dropdown
4. Check that each card displays:
   - ✅ Template name (Small, Medium, Large)
   - ✅ CPU icon and count (1, 2, 4 vCPU)
   - ✅ Memory icon and amount (1GB, 2GB, 4GB)
   - ✅ Disk icon and size (10GB, 20GB, 40GB)
   - ✅ Monthly price (25€, 50€, 100€)
   - ✅ Description text

### Test 3: Template Selection
1. Click on "Small" card → Should highlight blue
2. Click on "Medium" card → Should highlight blue
3. Click on "Large" card → Should highlight blue
4. Verify only one card is highlighted at a time

### Test 4: VM Creation
```bash
# Test creating a VM with Small template:
curl -X POST http://192.168.10.25/api/vm/create \
  -H "Content-Type: application/json" \
  -d '{
    "username": "debian",
    "vm_name": "test-small-vm",
    "vm_password": "TestPass123!",
    "template": "small"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "id": "<vm-id>",
  "message": "VM test-small-vm en cours de création"
}
```

### Test 5: Verify in OpenStack
```bash
# On OpenStack controller:
openstack server list

# Should show VM with 'small' flavor
```

### Test 6: Browse Console Logs
```bash
# Check for JavaScript errors:
# 1. Open browser Developer Tools (F12)
# 2. Go to Console tab
# 3. Should see NO red errors
# 4. Should see template cards loading message (if debug enabled)
```

---

## Monitoring During Deployment

### Real-time Log Viewing
```bash
# Watch logs as they're created:
sudo journalctl -u portail -f

# In another terminal, test the API:
curl http://192.168.10.25/api/templates
```

### Check Service Metrics
```bash
# CPU/Memory usage:
sudo systemctl status portail

# Process details:
ps aux | grep gunicorn

# Port listening:
sudo netstat -tlnp | grep 5000
```

---

## Common Issues & Troubleshooting

### Issue 1: Service Won't Start
**Symptom:** `sudo systemctl status portail` shows `failed`

**Solution:**
```bash
# Check error logs
sudo journalctl -u portail -n 50
sudo tail -f /var/log/portail/error.log

# Check syntax errors in app.py
python3 -m py_compile /var/www/portail-unified/app.py
```

### Issue 2: Template Cards Not Showing
**Symptom:** Web page shows empty space instead of cards

**Solution:**
```bash
# Check if index.html was copied correctly
cat /var/www/portail-unified/templates/index.html | grep "templateCardsContainer"

# Verify file was uploaded with correct encoding
file /var/www/portail-unified/templates/index.html
```

### Issue 3: 404 on /api/templates
**Symptom:** Curl returns 404 error

**Solution:**
```bash
# Verify Flask app loaded correctly
sudo journalctl -u portail | grep "templates"

# Check if service is really running
curl http://192.168.10.25/api/health
```

### Issue 4: JavaScript Errors in Browser
**Symptom:** Console shows errors, template cards don't load

**Solution:**
1. Press F12 to open Developer Tools
2. Check Console tab for errors
3. Check Network tab to see if API calls succeed
4. Clear browser cache and reload (Ctrl+Shift+R)

---

## Rollback Procedure

If anything goes wrong:

```bash
# 1. Stop the service
sudo systemctl stop portail

# 2. Restore from backup
sudo cp /var/www/portail-unified/app.py.backup /var/www/portail-unified/app.py
sudo cp /var/www/portail-unified/templates/index.html.backup /var/www/portail-unified/templates/index.html

# 3. Restart
sudo systemctl start portail

# 4. Verify
curl http://192.168.10.25/api/templates
```

---

## Success Criteria

Phase 1 deployment is **SUCCESSFUL** when:

- ✅ Service starts without errors
- ✅ Web interface loads without JavaScript errors
- ✅ `/api/templates` endpoint returns 3 templates (small, medium, large)
- ✅ Template cards display correctly in web UI
- ✅ Can select different templates by clicking cards
- ✅ Can create VMs with each template size
- ✅ VMs appear in OpenStack with correct flavors
- ✅ Delete VM button works
- ✅ No errors in service logs

---

## Performance Notes

**Expected Performance:**
- Page load time: < 2 seconds
- Template card rendering: < 500ms
- VM creation: 30-60 seconds (depends on OpenStack)
- No noticeable performance degradation from Phase 0

**Resource Usage:**
- Memory: No increase (same venv, same dependencies)
- CPU: No increase
- Disk: +44 bytes (two files slightly larger)

---

## Post-Deployment

After successful deployment:

### 1. Document the Deployment
```bash
# Note when Phase 1 was deployed:
echo "Phase 1 deployed: $(date)" >> /var/www/portail-unified/VERSION.txt
```

### 2. Plan Phase 2
Next phase is "Docker Standalone Deployment"
- Estimated work: 3 days
- New functionality: Deploy Docker containers on specific VM hosts
- Dependencies: Phase 1 (none directly, but nice to have working first)

### 3. Keep Backups
```bash
# Backups are at:
ls -lh /var/www/portail-unified/*.backup
```

### 4. Schedule Regular Backups
```bash
# If not already automated
sudo cp -r /var/www/portail-unified /var/backups/portail/phase1-stable-$(date +%Y%m%d)
```

---

## Documentation Files

This deployment includes:

1. **PHASE1-CHANGES-SUMMARY.md** - Detailed technical changes
2. **DEPLOYMENT-GUIDE-PHASE1.md** - This file (step-by-step instructions)
3. **POC-EVOLUTION-ROADMAP.md** - Overall project roadmap
4. **MIGRATION-PORTAIL.sh** - Original deployment script (reference)

---

## Support & Questions

If you encounter issues:

1. Check the logs: `sudo journalctl -u portail -f`
2. Review error.log: `/var/log/portail/error.log`
3. Test API: `curl http://192.168.10.25/api/health`
4. Verify permissions: `ls -la /var/www/portail-unified/`

---

## Deployment Checklist

Print this and check off as you go:

```
PRE-DEPLOYMENT:
[ ] Backup existing files
[ ] Have updated app.py ready
[ ] Have updated index.html ready
[ ] Know server IP (192.168.10.25)

DEPLOYMENT:
[ ] Copy app.py to server
[ ] Copy index.html to server
[ ] Verify file permissions (www-data owner)
[ ] Restart portail service

VERIFICATION:
[ ] Check service status (systemctl status portail)
[ ] Test API endpoint (/api/templates)
[ ] Open web browser and verify UI
[ ] Test template selection (click cards)
[ ] Create test VM with Small template
[ ] Verify VM appears in OpenStack
[ ] Create test VM with Large template
[ ] Check browser console (F12) for errors

FINALIZE:
[ ] Document deployment time
[ ] Keep backups
[ ] Update project status
[ ] Plan Phase 2
```

---

**Deployment prepared by:** Claude Code
**Date:** November 18, 2025
**Status:** ✅ Ready for Production
**Estimated Duration:** 5 minutes total
