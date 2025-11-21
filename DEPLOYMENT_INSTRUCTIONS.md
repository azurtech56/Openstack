# BigData Dashboard - Deployment Instructions

## Status
Files have been updated locally and need to be deployed to the server at `192.168.10.25`.

## Files to Deploy

### 1. **Dashboard JavaScript** (CRITICAL - Client Side)
   - **Source**: `d:\Documents\devs\Openstack\poc-bits\portail\static\js\bigdata-dashboard.js`
   - **Destination**: `/var/www/portail-unified/portail/static/js/bigdata-dashboard.js`
   - **Size**: ~35 KB
   - **Changes**:
     - Improved `viewJobDetails()` function with Pod Status, Duration, Output File, and Parameters display
     - Fixed `viewJobLogs()` function to properly count and display logs
     - Status normalization for job filtering

### 2. **Spark Jobs API** (CRITICAL - Server Side)
   - **Source**: `d:\Documents\devs\Openstack\poc-bits\portail\apis\spark_jobs_api.py`
   - **Destination**: `/var/www/portail-unified/portail/apis/spark_jobs_api.py`
   - **Size**: ~20 KB
   - **Changes**:
     - Added new endpoint: `/api/v1/spark/deploy/static` for deploying static files
     - Includes directory traversal protection
     - Auto-creates directories as needed

### 3. **Flask App** (OPTIONAL - Alternate Method)
   - **Source**: `d:\Documents\devs\Openstack\poc-bits\portail\app.py`
   - **Destination**: `/var/www/portail-unified/portail/app.py`
   - **Alternative to Spark Jobs API**: Adds `/api/admin/deploy-static` endpoint
   - Only deploy if spark_jobs_api.py cannot be deployed

## Deployment Methods

### Method 1: Using SCP (Recommended)
```bash
# Copy dashboard
scp d:\Documents\devs\Openstack\poc-bits\portail\static\js\bigdata-dashboard.js \
    root@192.168.10.25:/var/www/portail-unified/portail/static/js/

# Copy API
scp d:\Documents\devs\Openstack\poc-bits\portail\apis\spark_jobs_api.py \
    root@192.168.10.25:/var/www/portail-unified/portail/apis/

# Restart service
ssh root@192.168.10.25 'systemctl restart portail'
```

### Method 2: Using SFTP/FTP
Upload both files to their respective locations on the server.

### Method 3: Using the New Deploy Endpoint (Once spark_jobs_api.py is deployed)
```bash
# This will work after step 1 above is completed
curl -X POST "http://192.168.10.25/api/v1/spark/deploy/static?path=js/bigdata-dashboard.js" \
  -F "file=@d:\Documents\devs\Openstack\poc-bits\portail\static\js\bigdata-dashboard.js"
```

### Method 4: Manual Copy (If on server)
```bash
# As root on the server:
cp /source/path/bigdata-dashboard.js /var/www/portail-unified/portail/static/js/
cp /source/path/spark_jobs_api.py /var/www/portail-unified/portail/apis/
systemctl restart portail
```

## Verification Steps

After deployment, verify the changes are working:

1. **Test API Health**
   ```bash
   curl http://192.168.10.25/api/v1/spark/health
   ```
   Should return: `{"status": "healthy", ...}`

2. **Test Deploy Endpoint** (if spark_jobs_api.py was updated)
   ```bash
   curl -X POST "http://192.168.10.25/api/v1/spark/deploy/static?path=test.txt" \
     -F "file=@/etc/hostname"
   ```
   Should return: `{"status": "success", ...}`

3. **Test Dashboard**
   ```bash
   # Open in browser: http://192.168.10.25/bigdata/
   # Clear browser cache (Ctrl+F5)
   # Check browser console for errors (F12)
   ```

4. **Test View Logs Feature**
   - Click on a job to open Job Details modal
   - Click "View Logs" button
   - Should show logs in the Real-time Logs section
   - Should display correct count of log lines

## Restart Service

After deployment, restart the Flask service:

```bash
# If using systemd
systemctl restart portail

# If using Gunicorn
pkill -f gunicorn
cd /var/www/portail-unified && gunicorn -b 0.0.0.0:5000 portail.app:app

# If running directly
python3 /var/www/portail-unified/portail/app.py
```

## Rollback

If something goes wrong, restore the previous versions:

```bash
# Check git history (if using git)
cd /var/www/portail-unified
git log --oneline
git checkout HEAD~1 portail/apis/spark_jobs_api.py
git checkout HEAD~1 portail/static/js/bigdata-dashboard.js
systemctl restart portail
```

## Key Changes Explained

### Dashboard Improvements (bigdata-dashboard.js)

**New fields in Job Details Modal:**
- `Pod Status` - Shows Kubernetes pod phase (Pending, Running, Succeeded, Failed)
- `Duration` - Calculates elapsed time since job submission
- `Output File` - Shows output file path if available
- `Parameters` - Shows job parameters in JSON format

**Log Display Fix:**
- Now correctly counts non-empty lines vs total lines
- Displays all lines (including empty for structure preservation)
- Shows meaningful status messages for empty logs
- Properly closes modal and switches to Monitoring tab

**Status Normalization:**
- Maps all status variants (Kubernetes: "Succeeded" → "completed")
- Handles all Spark statuses (submitted → running)
- Applied consistently across all UI elements

### API Improvements (spark_jobs_api.py)

**New Deploy Endpoint:**
- Route: `/api/v1/spark/deploy/static`
- Method: POST
- Parameters:
  - `path`: Target file path (relative to static/)
  - `file`: File content (multipart)
- Returns: Deployment status with file info
- Security: Prevents directory traversal attacks

## Support

If you encounter issues:

1. Check Flask logs: `journalctl -u portail -f`
2. Check browser console: Press F12 in browser
3. Verify file permissions: `ls -la /var/www/portail-unified/portail/`
4. Verify API accessibility: `curl http://192.168.10.25/api/v1/spark/health`

## Files Modified Summary

| File | Type | Size | Changes |
|------|------|------|---------|
| bigdata-dashboard.js | JS | 35 KB | +Job Details fields, fix log display |
| spark_jobs_api.py | Python | 20 KB | +Deploy endpoint |
| app.py | Python | 40 KB | +Deploy endpoint (alt) |

All changes are backward compatible and add new functionality without breaking existing features.
