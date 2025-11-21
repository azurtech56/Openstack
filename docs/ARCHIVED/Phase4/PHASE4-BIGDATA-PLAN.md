# Phase 4: Big Data - Hadoop/Spark Architecture Plan

**Status:** In Planning
**Date:** November 19, 2025
**Architecture:** A - Static HDFS + Dynamic Spark Jobs
**Last Updated:** 2025-11-19

---

## 📋 Overview

This document outlines the implementation plan for Phase 4 of the POC BITS portal. We are implementing a Big Data solution using:

- **HDFS (Hadoop Distributed File System):** Static infrastructure running continuously on Kubernetes
- **Spark Jobs:** Dynamic, ephemeral containers created on-demand for data processing
- **Automatic Cleanup:** TTL-based file deletion mechanism to reclaim disk space

### Key Characteristics

| Aspect | Details |
|--------|---------|
| **HDFS Deployment** | StatefulSet (NameNode + 3 DataNodes) - Persistent |
| **Spark Execution** | Kubernetes Job or Pod - Ephemeral, auto-cleaned after completion |
| **File Lifecycle** | Upload → Process → Download Results → Auto-delete (after TTL) |
| **Storage** | PersistentVolumeClaim (PVC) for HDFS data |
| **Monitoring** | Job status, file listings, cleanup logs |

---

## 🏗️ Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    Kubernetes Cluster                        │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                  Stateful Infrastructure              │   │
│  │  ┌──────────────┐                                     │   │
│  │  │   NameNode   │                                     │   │
│  │  │   (Port 50070)──────────────────────┐             │   │
│  │  └──────┬───────┘                       │             │   │
│  │         │                               │             │   │
│  │   ┌─────┴─────────────────────┐         │             │   │
│  │   │    DataNode Network       │         │             │   │
│  │   │                           │         │             │   │
│  │  ┌┴──────┐  ┌──────────┐  ┌──┴──────┐  │             │   │
│  │  │DataN-1│  │ DataN-2  │  │ DataN-3 │  │             │   │
│  │  └───────┘  └──────────┘  └─────────┘  │             │   │
│  │                                         │             │   │
│  │  [Persistent Volumes for Data Storage] │             │   │
│  └─────────────────────────────────────────┘             │   │
│                       │                                   │   │
│  ┌────────────────────┴─────────────────────────────┐   │   │
│  │           Ephemeral Spark Environment             │   │   │
│  │  ┌──────────────────────────────────────────┐   │   │   │
│  │  │  Spark Job Pods (Created on-demand)      │   │   │   │
│  │  │  - Job 1 (running)   [Pod]               │   │   │   │
│  │  │  - Job 2 (waiting)   [Pod]               │   │   │   │
│  │  │  - Job 3 (completed) [deleted after TTL] │   │   │   │
│  │  └──────────────────────────────────────────┘   │   │   │
│  │                                                  │   │   │
│  │  ┌──────────────────────────────────────────┐   │   │   │
│  │  │  File Cleanup Service (CronJob)          │   │   │   │
│  │  │  - Scan HDFS for old files               │   │   │   │
│  │  │  - Delete files older than TTL           │   │   │   │
│  │  │  - Log cleanup operations                │   │   │   │
│  │  └──────────────────────────────────────────┘   │   │   │
│  └───────────────────────────────────────────────────┘   │   │
│                                                           │   │
│  ┌────────────────────────────────────────────────────┐  │   │
│  │           Web Portal UI (New Tab)                  │  │   │
│  │  - File Upload Form                               │  │   │
│  │  - Job Submission Interface                       │  │   │
│  │  - Job Status Monitoring                          │  │   │
│  │  - Result Download                                │  │   │
│  │  - HDFS File Browser                              │  │   │
│  └────────────────────────────────────────────────────┘  │   │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 User Workflow

```
1. User Upload Phase
   ├─ User selects file (CSV, JSON, Parquet, etc.)
   ├─ Portal validates file (size, format)
   ├─ File uploaded to HDFS:/user/uploads/[job-id]/
   └─ Return upload confirmation with job-id

2. Job Submission Phase
   ├─ User submits processing job
   ├─ Select Spark job template (WordCount, ETL, Analysis)
   ├─ Configure job parameters (partitions, executors, etc.)
   ├─ Portal creates Kubernetes Job
   └─ Return job status URL

3. Job Execution Phase
   ├─ Spark driver pod initializes
   ├─ Executors launch on worker nodes
   ├─ Job processes file from HDFS
   ├─ Intermediate results stored in HDFS:/jobs/[job-id]/
   ├─ Final results written to HDFS:/results/[job-id]/
   └─ Job completes or fails with status

4. Result Retrieval Phase
   ├─ Portal reads results from HDFS
   ├─ Formats results (CSV/JSON/Parquet)
   ├─ Makes available for download
   └─ Records download timestamp

5. Cleanup Phase
   ├─ TTL Cleaner runs periodically (CronJob)
   ├─ Scans HDFS for files older than TTL
   ├─ Deletes: old uploads, intermediate results
   ├─ Preserves: important outputs (configurable)
   └─ Logs cleanup operations
```

---

## 📐 Component Specifications

### 1. HDFS Cluster (Static)

#### Deployment Strategy
- **Type:** Kubernetes StatefulSet (ensures stable network identity)
- **Replicas:** 1 NameNode + 3 DataNodes
- **Namespace:** `big-data` (dedicated, isolated)
- **Persistence:** PersistentVolumeClaim for each DataNode

#### Resource Requirements
```
NameNode:
  - Requests: 2 CPU, 4 GB RAM
  - Limits: 4 CPU, 8 GB RAM
  - Storage: 50 GB (metadata)

DataNode (per node):
  - Requests: 1 CPU, 2 GB RAM
  - Limits: 4 CPU, 8 GB RAM
  - Storage: 100 GB (user data)

Total: ~350 GB storage capacity, distributed
```

#### Configuration
```yaml
# Key HDFS settings for Kubernetes
hdfs-site.xml:
  dfs.replication: 3
  dfs.blocksize: 128M
  dfs.namenode.handler.count: 100
  dfs.datanode.handler.count: 10
  dfs.namenode.safemode.threshold-pct: 0.999f

core-site.xml:
  fs.defaultFS: hdfs://hdfs-namenode-0.hdfs-namenode:8020
  hadoop.tmp.dir: /var/hadoop
  hadoop.http.staticuser.user: hadoop
```

#### Directory Structure
```
/
├── /user/
│   ├── /uploads/          # User file uploads
│   │   ├── /job-001/      # Job subdirectories
│   │   ├── /job-002/
│   │   └── ...
│   └── /results/          # Final output files
│       ├── /job-001/
│       └── ...
├── /jobs/                 # Job metadata & temp files
│   ├── /job-001/
│   │   ├── /input/
│   │   ├── /output/
│   │   └── metadata.json
│   └── ...
├── /tmp/                  # Temporary data
└── /system/               # HDFS system files
```

---

### 2. Spark Job Execution (Dynamic)

#### Submission Process
```python
# Spark Job Submission Flow
1. API receives job request
2. Validate input:
   - Check file exists in HDFS
   - Verify job template exists
   - Validate parameters
3. Generate Job manifest:
   - Create unique job-id
   - Set resource limits
   - Mount HDFS access
   - Configure output paths
4. Submit to Kubernetes:
   - kubectl apply -f spark-job-manifest.yaml
   - Return job status
5. Monitor execution:
   - Poll job status
   - Stream logs
   - Track resource usage
```

#### Spark Job Template (Kubernetes Job)
```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: spark-job-{{ job_id }}
  namespace: big-data
  labels:
    job-type: spark
    job-id: {{ job_id }}
spec:
  backoffLimit: 1
  ttlSecondsAfterFinished: 3600  # Auto-delete 1 hour after completion
  template:
    metadata:
      labels:
        job-type: spark
        job-id: {{ job_id }}
    spec:
      serviceAccountName: spark
      restartPolicy: Never
      containers:
      - name: spark-driver
        image: bitnami/spark:3.5.0
        imagePullPolicy: IfNotPresent
        env:
        - name: SPARK_MODE
          value: "driver"
        - name: SPARK_RPC_AUTHENTICATION_ENABLED
          value: "no"
        - name: SPARK_RPC_ENCRYPTION_ENABLED
          value: "no"
        - name: SPARK_SSL_ENABLED
          value: "no"
        - name: SPARK_USER
          value: spark
        command:
        - /bin/bash
        - -c
        - |
          /opt/spark/bin/spark-submit \
            --master local[*] \
            --deploy-mode client \
            --name "{{ job_name }}" \
            --driver-memory 2g \
            --total-executor-cores 4 \
            --executor-memory 1g \
            /opt/spark-jobs/{{ job_template }}.py \
            --input hdfs://hdfs-namenode-0.hdfs-namenode:8020/user/uploads/{{ job_id }}/ \
            --output hdfs://hdfs-namenode-0.hdfs-namenode:8020/user/results/{{ job_id }}/ \
            {{ additional_params }}
        volumeMounts:
        - name: spark-jobs
          mountPath: /opt/spark-jobs/
        - name: hadoop-config
          mountPath: /etc/hadoop/
        resources:
          requests:
            memory: "2Gi"
            cpu: "1"
          limits:
            memory: "4Gi"
            cpu: "2"
      volumes:
      - name: spark-jobs
        configMap:
          name: spark-job-scripts
      - name: hadoop-config
        configMap:
          name: hdfs-config
```

#### Job Templates (Spark Scripts)
```python
# Example: templates/wordcount.py
import sys
from pyspark.sql import SparkSession

def main():
    spark = SparkSession.builder.appName("WordCount").getOrCreate()

    input_path = sys.argv[1]
    output_path = sys.argv[2]

    # Read input file
    df = spark.read.text(input_path)

    # Process
    words = df.rdd.flatMap(lambda x: x[0].split(" "))
    result = words.map(lambda x: (x, 1)).reduceByKey(lambda a, b: a + b)

    # Write results
    result.saveAsTextFile(output_path)
    spark.stop()

if __name__ == "__main__":
    main()
```

---

### 3. File Cleanup Service (TTL-Based)

#### Cleanup Strategy
```
Files in HDFS are organized by type and timestamp:

1. Upload Files (SHORT TTL: 24 hours)
   Location: /user/uploads/[job-id]/[timestamp]/
   Action: Delete after 24h if not processed
   Reason: Reclaim space from unused uploads

2. Intermediate Files (SHORT TTL: 12 hours)
   Location: /jobs/[job-id]/intermediate/
   Action: Delete after job completes + 12h
   Reason: Job artifacts no longer needed

3. Result Files (LONG TTL: 30 days)
   Location: /user/results/[job-id]/
   Action: Delete after 30 days OR on user request
   Reason: Preserve for audit/reference

4. System/Temp Files (MEDIUM TTL: 7 days)
   Location: /tmp/[job-id]/
   Action: Auto-delete after 7 days
   Reason: Cleanup temporary processing data
```

#### CronJob Implementation
```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: hdfs-cleanup
  namespace: big-data
spec:
  schedule: "0 */6 * * *"  # Run every 6 hours
  jobTemplate:
    spec:
      template:
        spec:
          serviceAccountName: hdfs-admin
          restartPolicy: OnFailure
          containers:
          - name: cleanup
            image: alpine:latest
            command:
            - /bin/sh
            - -c
            - |
              apk add --no-cache curl

              # Call cleanup API endpoint
              curl -X POST http://portail-api:5000/api/bigdata/cleanup \
                -H "Content-Type: application/json" \
                -d '{
                  "dry_run": false,
                  "ttl_config": {
                    "uploads": 86400,
                    "intermediate": 43200,
                    "results": 2592000,
                    "temp": 604800
                  }
                }'
```

#### Cleanup Python Service
```python
# In app.py or separate module

class HDFSCleanupService:
    def __init__(self, hdfs_host, hdfs_port):
        self.hdfs_url = f"http://{hdfs_host}:{hdfs_port}"
        self.cleanup_log = []

    def cleanup(self, ttl_config, dry_run=False):
        """
        ttl_config = {
            'uploads': 86400,        # 24 hours in seconds
            'intermediate': 43200,   # 12 hours
            'results': 2592000,      # 30 days
            'temp': 604800           # 7 days
        }
        """
        current_time = time.time()
        deleted_files = []
        freed_space = 0

        # Scan each directory type
        paths_to_clean = {
            '/user/uploads': ttl_config['uploads'],
            '/jobs': ttl_config['intermediate'],
            '/tmp': ttl_config['temp'],
        }

        for hdfs_path, ttl_seconds in paths_to_clean.items():
            files = self._list_hdfs_files(hdfs_path)

            for file_info in files:
                file_mtime = file_info['modificationTime']
                file_age = current_time - (file_mtime / 1000)  # Convert ms to s

                if file_age > ttl_seconds:
                    if not dry_run:
                        self._delete_hdfs_file(file_info['path'])

                    deleted_files.append({
                        'path': file_info['path'],
                        'size_bytes': file_info['length'],
                        'age_hours': file_age / 3600
                    })
                    freed_space += file_info['length']

        return {
            'success': True,
            'deleted_count': len(deleted_files),
            'freed_space_mb': freed_space / (1024 * 1024),
            'deleted_files': deleted_files,
            'dry_run': dry_run
        }

    def _list_hdfs_files(self, hdfs_path):
        """List all files in HDFS path recursively"""
        response = requests.get(
            f"{self.hdfs_url}/webhdfs/v1{hdfs_path}?op=LISTSTATUS",
            params={'recursive': 'true'}
        )
        return response.json().get('FileStatuses', {}).get('FileStatus', [])

    def _delete_hdfs_file(self, hdfs_path):
        """Delete file from HDFS"""
        response = requests.delete(
            f"{self.hdfs_url}/webhdfs/v1{hdfs_path}?op=DELETE",
            params={'recursive': 'true'}
        )
        return response.status_code == 200
```

---

### 4. Database Schema (Job Metadata)

#### SQLite Tables
```sql
-- Job tracking
CREATE TABLE spark_jobs (
    job_id TEXT PRIMARY KEY,
    job_name TEXT NOT NULL,
    template_name TEXT NOT NULL,
    status TEXT DEFAULT 'pending',  -- pending, running, completed, failed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    duration_seconds INTEGER,
    input_file_path TEXT,
    output_file_path TEXT,
    result_size_bytes INTEGER,
    error_message TEXT,
    user_email TEXT,
    parameters JSON
);

-- File tracking
CREATE TABLE hdfs_files (
    file_id TEXT PRIMARY KEY,
    job_id TEXT,
    file_path TEXT NOT NULL,
    file_size_bytes INTEGER,
    file_type TEXT,  -- input, output, intermediate
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    accessed_at TIMESTAMP,
    ttl_expires_at TIMESTAMP,
    cleanup_scheduled BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (job_id) REFERENCES spark_jobs(job_id)
);

-- Cleanup log
CREATE TABLE cleanup_logs (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    cleanup_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    deleted_file_count INTEGER,
    freed_space_bytes INTEGER,
    duration_seconds FLOAT,
    status TEXT,  -- success, failed, partial
    details JSON
);

-- Job templates
CREATE TABLE job_templates (
    template_id TEXT PRIMARY KEY,
    template_name TEXT NOT NULL,
    description TEXT,
    script_path TEXT,
    required_parameters JSON,
    default_executors INTEGER DEFAULT 4,
    default_memory_gb INTEGER DEFAULT 2,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    active BOOLEAN DEFAULT TRUE
);
```

---

## 🔌 API Endpoints

### File Management
```
POST   /api/bigdata/upload              # Upload file to HDFS
GET    /api/bigdata/files               # List files in HDFS
GET    /api/bigdata/file/<file-id>      # Get file details
DELETE /api/bigdata/file/<file-id>      # Delete file from HDFS
```

### Job Operations
```
GET    /api/bigdata/templates           # List available job templates
POST   /api/bigdata/submit-job          # Submit Spark job
GET    /api/bigdata/jobs                # List all jobs
GET    /api/bigdata/job/<job-id>        # Get job status
GET    /api/bigdata/job/<job-id>/logs   # Get job logs
DELETE /api/bigdata/job/<job-id>        # Cancel job
```

### Results
```
GET    /api/bigdata/results/<job-id>    # List job results
GET    /api/bigdata/download/<job-id>   # Download result file
```

### Cleanup & Maintenance
```
GET    /api/bigdata/cleanup-status      # Get cleanup schedule/status
POST   /api/bigdata/cleanup             # Trigger manual cleanup
GET    /api/bigdata/storage-stats       # Get HDFS usage stats
```

---

## 🎨 UI Components (New Tab)

### Tab Layout
```
[Dashboard] [VMs] [Docker] [K8s] [Database] [Big Data] ← NEW TAB

┌─────────────────────────────────────────────────────┐
│  BIG DATA - Hadoop + Spark Processing               │
│                                                      │
│  ┌──────────────────┬──────────────────────────┐   │
│  │  File Management │  Job Submission         │   │
│  │                  │                          │   │
│  │  [Upload File]   │ Job Template: [Dropdown]│   │
│  │  [Browse Files]  │ Parameters: [Inputs]    │   │
│  │  [Storage Stats] │ [Submit Job]            │   │
│  └──────────────────┴──────────────────────────┘   │
│                                                      │
│  ┌────────────────────────────────────────────┐   │
│  │  Job Monitor                               │   │
│  │  Job ID    │ Status    │ Progress │ Actions│   │
│  │  job-001   │ Running   │ 45%      │ [View] │   │
│  │  job-002   │ Completed │ 100%     │ [DL]   │   │
│  │  job-003   │ Failed    │ -        │ [Logs] │   │
│  └────────────────────────────────────────────┘   │
│                                                      │
│  ┌────────────────────────────────────────────┐   │
│  │  HDFS Storage                              │   │
│  │  Used: 150 GB / Total: 350 GB (43%)        │   │
│  │  Files: 245 | Last Cleanup: 2h ago         │   │
│  └────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

### Key Sections

#### 1. File Upload Section
- Drag-and-drop file upload
- Format validation (CSV, JSON, Parquet, TXT)
- File size limit (1GB max)
- Progress bar
- Auto-upload to HDFS

#### 2. File Browser
- List files in HDFS (/user/uploads/, /user/results/)
- Show file size, upload date, job association
- Download button for results
- Delete button for old files

#### 3. Job Submission
- Template selector (WordCount, ETL, Custom)
- Parameter input form
- Resource specification (executors, memory)
- Submit button with validation

#### 4. Job Monitor
- Real-time job status table
- Job ID, Template, Status, Progress, Duration
- Status colors: Pending (gray), Running (blue), Completed (green), Failed (red)
- View logs link
- Cancel job button

#### 5. Storage Dashboard
- HDFS usage bar chart
- File count statistics
- Last cleanup timestamp
- Manual cleanup trigger button

---

## 📅 Implementation Phases

### Phase 4.1: HDFS Cluster Deployment (Week 1)
- [ ] Create Kubernetes StatefulSet manifests for HDFS
- [ ] Configure PersistentVolumeClaim for data storage
- [ ] Deploy NameNode and 3 DataNodes
- [ ] Verify HDFS web UI (port 50070)
- [ ] Create directory structure (/user/uploads, /user/results, etc.)
- [ ] Test basic HDFS operations (put, get, ls)
- [ ] Create SQLite tables for metadata tracking

**Deliverables:**
- Working HDFS cluster on Kubernetes
- Functional WebHDFS API
- Basic directory structure initialized

---

### Phase 4.2: Spark Job Submission API (Week 2)
- [ ] Implement `/api/bigdata/upload` endpoint
- [ ] Implement `/api/bigdata/submit-job` endpoint
- [ ] Create Spark job templates (WordCount, ETL)
- [ ] Create `kubernetes_bigdata_provisioner.py` module
- [ ] Implement job manifest generation
- [ ] Implement job status polling
- [ ] Implement log streaming
- [ ] Test job submission and execution

**Deliverables:**
- Working Spark job submission API
- Job tracking in database
- Log retrieval system
- Example job templates

---

### Phase 4.3: File Cleanup Service (Week 3)
- [ ] Implement `/api/bigdata/cleanup-status` endpoint
- [ ] Implement manual cleanup API endpoint
- [ ] Create `HDFSCleanupService` class
- [ ] Deploy cleanup CronJob to Kubernetes
- [ ] Implement TTL-based deletion logic
- [ ] Create cleanup logging system
- [ ] Test cleanup functionality

**Deliverables:**
- Automated cleanup service
- Manual cleanup trigger API
- Cleanup logs and statistics
- TTL configuration system

---

### Phase 4.4: Web UI & Integration (Week 4)
- [ ] Add "Big Data" tab to index.html
- [ ] Implement file upload form
- [ ] Implement file browser component
- [ ] Implement job submission form
- [ ] Implement job monitor table
- [ ] Implement storage dashboard
- [ ] Integrate all endpoints
- [ ] Test full workflow (upload → submit → execute → download → cleanup)

**Deliverables:**
- Fully functional Big Data tab in portal
- Complete workflow from file upload to result download
- User-friendly interface with real-time updates
- Integration with existing portal

---

## 🔧 Technical Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| HDFS | Apache Hadoop | 3.3.x |
| Spark | Apache Spark | 3.5.x |
| Container Runtime | Docker | Latest |
| Orchestration | Kubernetes | 1.27+ |
| Storage | PersistentVolumes | Standard |
| Metadata DB | SQLite | 3.x |
| API Framework | Flask | 2.x |
| Web Server | Gunicorn | 20.x |

---

## 🚀 Deployment Strategy

### Prerequisites
1. Kubernetes cluster running (3+ nodes recommended)
2. Storage class available for PersistentVolumes
3. Sufficient compute resources:
   - Min: 8 CPU, 16 GB RAM
   - Recommended: 16 CPU, 32 GB RAM
4. HDFS and Spark container images available

### Kubernetes Manifests Required
1. `hdfs-namespace.yaml` - Dedicated namespace
2. `hdfs-configmap.yaml` - HDFS configuration
3. `hdfs-pvc.yaml` - Persistent volume claims
4. `hdfs-statefulset.yaml` - NameNode + DataNodes
5. `hdfs-service.yaml` - Internal services
6. `spark-rbac.yaml` - ServiceAccount and RBAC
7. `spark-job-template.yaml` - Job template
8. `cleanup-cronjob.yaml` - Cleanup service
9. `bigdata-configmap.yaml` - Spark job scripts

### Deployment Steps
1. Create `big-data` namespace
2. Apply ConfigMaps for HDFS and Spark config
3. Create PersistentVolumeClaims
4. Deploy HDFS StatefulSet
5. Wait for NameNode readiness
6. Format HDFS namenode
7. Deploy DataNodes
8. Create directory structure
9. Deploy Spark RBAC resources
10. Deploy cleanup CronJob
11. Update Flask app with new API endpoints
12. Update web portal UI
13. Test entire workflow

---

## 📊 Expected Performance

### HDFS Performance
- **Write Speed:** ~50 MB/s per node
- **Read Speed:** ~100 MB/s per node
- **Replication Factor:** 3 (default)
- **Block Size:** 128 MB (standard)

### Spark Job Performance
- **Small Jobs (1-100 MB):** 30-60 seconds
- **Medium Jobs (100MB-1GB):** 2-5 minutes
- **Large Jobs (1GB+):** 5-30 minutes
- **Parallelism:** 4 executors default, configurable

### Storage
- **Total Capacity:** 300 GB (3 DataNodes × 100 GB)
- **Usable with Replication:** ~100 GB effective
- **Growth Rate:** Depends on cleanup TTL

---

## ✅ Testing Strategy

### Unit Tests
- HDFS file operations (put, get, delete)
- Spark job submission validation
- Cleanup TTL calculations
- Database query tests

### Integration Tests
- Full workflow: upload → submit → execute → download
- Multiple concurrent jobs
- Error handling (invalid input, failed jobs)
- Cleanup functionality

### Load Tests
- 10 concurrent file uploads
- 5 simultaneous Spark jobs
- Storage saturation scenarios
- Cleanup under high load

### User Acceptance Tests
- File upload with various formats
- Job completion and result download
- Historical job listing
- Storage statistics accuracy

---

## 🔒 Security Considerations

1. **File Access Control**
   - Implement user-based file isolation
   - Each user can only access own files

2. **Resource Limits**
   - Max file size: 1 GB per upload
   - Max concurrent jobs per user: 5
   - Max storage per user: 50 GB

3. **Audit Logging**
   - Log all file operations
   - Track job submissions and completions
   - Record cleanup operations

4. **HDFS Authentication**
   - Use Kerberos or simple auth
   - Restrict WebHDFS access to localhost

5. **Network Security**
   - HDFS traffic within cluster only
   - Portal API requires authentication (future)

---

## 📝 Configuration Files

### Config Keys to Add to app.py
```python
# Big Data Configuration
HDFS_NAMENODE_HOST = os.getenv('HDFS_NAMENODE_HOST', 'hdfs-namenode-0.hdfs-namenode')
HDFS_NAMENODE_PORT = int(os.getenv('HDFS_NAMENODE_PORT', 50070))
HDFS_WEBHDFS_PORT = int(os.getenv('HDFS_WEBHDFS_PORT', 50075))
SPARK_NAMESPACE = os.getenv('SPARK_NAMESPACE', 'big-data')
SPARK_IMAGE = os.getenv('SPARK_IMAGE', 'bitnami/spark:3.5.0')
CLEANUP_TTL_UPLOADS = int(os.getenv('CLEANUP_TTL_UPLOADS', 86400))        # 24h
CLEANUP_TTL_INTERMEDIATE = int(os.getenv('CLEANUP_TTL_INTERMEDIATE', 43200))  # 12h
CLEANUP_TTL_RESULTS = int(os.getenv('CLEANUP_TTL_RESULTS', 2592000))      # 30d
CLEANUP_TTL_TEMP = int(os.getenv('CLEANUP_TTL_TEMP', 604800))             # 7d
```

---

## 🎯 Success Criteria

1. ✅ HDFS cluster running stably on Kubernetes
2. ✅ Spark jobs execute successfully on-demand
3. ✅ Files persist in HDFS with replication
4. ✅ Automatic cleanup removes old files per TTL
5. ✅ Web UI provides full user workflow
6. ✅ Job execution time < 5 minutes for typical workloads
7. ✅ Storage utilization stays below 80% due to cleanup
8. ✅ Zero data loss from inadvertent deletion (preserve results)
9. ✅ Multiple concurrent jobs work without interference
10. ✅ Full integration with existing portal

---

## 📞 Support & Troubleshooting

### Common Issues

**HDFS NameNode not starting**
- Check PVC provisioning
- Verify namespace exists
- Check resource limits

**Spark job fails immediately**
- Check HDFS connectivity
- Verify file permissions
- Review job logs

**Cleanup deletes important files**
- Check TTL configuration
- Review cleanup logs
- Restore from backups if critical

**Storage fills up**
- Increase cleanup frequency
- Reduce TTL values
- Add more DataNode storage

---

## 📚 References

- [Hadoop Architecture](https://hadoop.apache.org/)
- [Spark Documentation](https://spark.apache.org/docs/)
- [Kubernetes StatefulSets](https://kubernetes.io/docs/concepts/workloads/controllers/statefulset/)
- [WebHDFS API](https://hadoop.apache.org/docs/current/hadoop-project-dist/hadoop-hdfs/WebHDFS.html)
- [Spark on Kubernetes](https://spark.apache.org/docs/latest/running-on-kubernetes.html)

---

**Next Steps:**
1. Review and approve this plan
2. Proceed with Phase 4.1 (HDFS Deployment)
3. Create Kubernetes manifests
4. Test HDFS cluster initialization
