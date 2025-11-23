/**
 * Big Data Dashboard - Main JavaScript
 * Handles all UI interactions and dashboard functionality
 */

// ============================================
// Global State
// ============================================

let currentJobId = null;
let autoScroll = true;
let charts = {};

// ============================================
// Initialization
// ============================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard initialized');

    // Setup event listeners
    setupTabNavigation();
    setupUploadHandlers();
    setupJobSubmissionHandlers();
    setupFileBrowserHandlers();

    // Load initial data
    refreshClusterStatus();
    loadRecentJobs();
    initializeCharts();

    // Setup auto-refresh
    setInterval(refreshClusterStatus, 30000); // Every 30 seconds
    setInterval(loadRecentJobs, 15000); // Every 15 seconds
});

// ============================================
// Tab Navigation
// ============================================

function setupTabNavigation() {
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            const tabName = this.getAttribute('data-tab');
            switchTab(tabName);
        });
    });
}

function switchTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });

    // Deactivate all nav items
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
    });

    // Show selected tab
    const selectedTab = document.getElementById(tabName);
    if (selectedTab) {
        selectedTab.classList.add('active');
    }

    // Activate nav item
    const navItem = document.querySelector(`[data-tab="${tabName}"]`);
    if (navItem) {
        navItem.classList.add('active');
    }

    // Trigger any tab-specific initialization
    if (tabName === 'monitoring') {
        updateCharts();
    }
}

// ============================================
// Cluster Status
// ============================================

async function refreshClusterStatus() {
    try {
        const status = await apiClient.getClusterStatus();

        if (status.status === 'healthy' || status.status === 'degraded') {
            document.getElementById('statusIndicator').style.backgroundColor =
                status.status === 'healthy' ? '#10b981' : '#f59e0b';
            document.getElementById('statusText').textContent =
                status.status === 'healthy' ? 'Cluster Healthy' : 'Cluster Degraded';
        }

        // Update storage info from real API data
        const totalCapacity = status.total_capacity || 117.5;
        const usedStorage = status.used_storage || 0;
        const available = totalCapacity - usedStorage;
        const datanodeCount = status.datanode_count || 0;

        document.getElementById('totalCapacity').textContent = totalCapacity.toFixed(1) + ' GB';
        document.getElementById('datanodeCount').textContent = datanodeCount.toString();
        document.getElementById('usedStorage').textContent = usedStorage.toFixed(1) + ' GB';
        document.getElementById('availableStorage').textContent = available.toFixed(1) + ' GB';

        const percentage = totalCapacity > 0 ? Math.round((usedStorage / totalCapacity) * 100) : 0;
        document.getElementById('storageProgress').textContent = percentage + '%';
        document.getElementById('storageProgress').style.width = percentage + '%';

    } catch (error) {
        console.error('Failed to refresh cluster status:', error);
        logMessage('Failed to refresh cluster status', 'error');
    }
}

// ============================================
// Upload Handling
// ============================================

function setupUploadHandlers() {
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');

    // Click to select files
    uploadArea.addEventListener('click', () => fileInput.click());

    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('drag-over');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('drag-over');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('drag-over');
        handleFiles(e.dataTransfer.files);
    });

    // File input change
    fileInput.addEventListener('change', (e) => {
        handleFiles(e.target.files);
    });

    // Upload button
    document.getElementById('uploadBtn').addEventListener('click', uploadFiles);
}

function handleFiles(files) {
    const fileList = Array.from(files);
    const uploadQueue = document.getElementById('uploadQueue');
    const uploadItems = document.getElementById('uploadItems');

    if (fileList.length === 0) return;

    uploadQueue.style.display = 'block';

    for (const file of fileList) {
        const fileId = Date.now() + Math.random();
        uploadTracker.startUpload(fileId, file.name, file.size);

        const item = document.createElement('div');
        item.className = 'upload-item';
        item.id = `upload-${fileId}`;
        item.innerHTML = `
            <div class="upload-item-name">${file.name}</div>
            <div class="upload-item-progress">
                <div class="upload-item-progress-bar" style="width: 0%"></div>
            </div>
            <div style="min-width: 60px; text-align: right;">
                <span class="upload-percent">0%</span>
            </div>
        `;

        uploadItems.appendChild(item);

        // Simulate progress for UI
        simulateUploadProgress(fileId);
    }
}

function simulateUploadProgress(fileId) {
    const item = document.getElementById(`upload-${fileId}`);
    if (!item) return;

    let progress = 0;
    const interval = setInterval(() => {
        progress += Math.random() * 30;
        if (progress > 100) progress = 100;

        uploadTracker.updateProgress(fileId, progress);

        const progressBar = item.querySelector('.upload-item-progress-bar');
        const percentSpan = item.querySelector('.upload-percent');

        if (progressBar && percentSpan) {
            progressBar.style.width = progress + '%';
            percentSpan.textContent = Math.round(progress) + '%';
        }

        if (progress >= 100) {
            clearInterval(interval);
            uploadTracker.completeUpload(fileId, true);
            item.classList.add('success');
            addToUploadHistory(uploadTracker.getUpload(fileId).fileName);
        }
    }, 200);
}

async function uploadFiles() {
    const jobId = document.getElementById('jobIdInput').value || null;
    const destination = document.getElementById('destinationInput').value || '/user/uploads';
    const fileInput = document.getElementById('fileInput');
    const files = fileInput.files;

    if (files.length === 0) {
        notificationManager.warning('No files selected');
        return;
    }

    for (const file of files) {
        try {
            const result = await apiClient.uploadFile(file, jobId, destination);
            notificationManager.success(`Uploaded ${file.name}`);
            logMessage(`File uploaded: ${file.name} to ${result.destination}`, 'success');
        } catch (error) {
            notificationManager.error(`Failed to upload ${file.name}`);
            logMessage(`Upload failed: ${file.name} - ${error.message}`, 'error');
        }
    }

    // Clear input
    fileInput.value = '';
    setTimeout(() => {
        document.getElementById('uploadQueue').style.display = 'none';
        document.getElementById('uploadItems').innerHTML = '';
    }, 2000);
}

function clearUploadArea() {
    document.getElementById('fileInput').value = '';
    document.getElementById('uploadQueue').style.display = 'none';
    document.getElementById('uploadItems').innerHTML = '';
    uploadTracker.clearAll();
}

function addToUploadHistory(fileName) {
    const historyList = document.getElementById('uploadHistory');
    if (historyList.querySelector('.empty-message')) {
        historyList.innerHTML = '';
    }

    const item = document.createElement('div');
    item.className = 'history-item';
    item.innerHTML = `
        <div>
            <div class="history-item-name">
                <i class="fas fa-file"></i> ${fileName}
            </div>
        </div>
        <div class="history-item-time">${new Date().toLocaleTimeString()}</div>
    `;

    historyList.insertBefore(item, historyList.firstChild);

    // Keep only last 10 items
    while (historyList.children.length > 10) {
        historyList.removeChild(historyList.lastChild);
    }
}

// ============================================
// Job Submission
// ============================================

function setupJobSubmissionHandlers() {
    // Job type selection
    document.querySelectorAll('.job-type-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const jobType = this.getAttribute('data-job-type');

            // Update buttons
            document.querySelectorAll('.job-type-btn').forEach(b => {
                b.classList.remove('active');
            });
            this.classList.add('active');

            // Update forms
            document.querySelectorAll('.job-form').forEach(form => {
                form.classList.remove('active');
            });
            document.getElementById(`${jobType}Form`).classList.add('active');
        });
    });

    // Form submissions
    document.getElementById('wordcountForm').addEventListener('submit', submitWordCountJob);
    document.getElementById('etlForm').addEventListener('submit', submitETLJob);
    document.getElementById('analysisForm').addEventListener('submit', submitAnalysisJob);

    // Job filters
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const filter = this.getAttribute('data-filter');

            document.querySelectorAll('.filter-btn').forEach(b => {
                b.classList.remove('active');
            });
            this.classList.add('active');

            filterJobs(filter);
        });
    });
}

async function submitWordCountJob(e) {
    e.preventDefault();

    const inputFile = document.getElementById('wcInputFile').value;
    const jobName = document.getElementById('wcJobName').value || null;
    const outputFormat = document.getElementById('wcOutputFormat').value;

    if (!inputFile) {
        notificationManager.warning('Input file is required');
        return;
    }

    try {
        const result = await apiClient.submitWordCountJob(inputFile, jobName, outputFormat);

        if (result.status === 'success') {
            notificationManager.success(`WordCount job submitted: ${result.job_id}`);
            logMessage(`Job submitted: ${result.job_id}`, 'success');

            // Reset form
            e.target.reset();

            // Reload jobs
            loadRecentJobs();

            // Start polling
            jobPoller.startPolling(result.job_id, updateJobStatus);
        } else {
            notificationManager.error(result.error || 'Failed to submit job');
        }
    } catch (error) {
        notificationManager.error(`Job submission failed: ${error.message}`);
        logMessage(`Job submission error: ${error.message}`, 'error');
    }
}

async function submitETLJob(e) {
    e.preventDefault();

    const inputFile = document.getElementById('etlInputFile').value;
    const jobName = document.getElementById('etlJobName').value || null;
    const outputFormat = document.getElementById('etlOutputFormat').value;
    const transformationsJson = document.getElementById('etlTransformations').value;

    if (!inputFile || !transformationsJson) {
        notificationManager.warning('Input file and transformations are required');
        return;
    }

    try {
        const transformations = JSON.parse(transformationsJson);
        const result = await apiClient.submitETLJob(inputFile, transformations, jobName, outputFormat);

        if (result.status === 'success') {
            notificationManager.success(`ETL job submitted: ${result.job_id}`);
            logMessage(`Job submitted: ${result.job_id}`, 'success');

            e.target.reset();
            loadRecentJobs();
            jobPoller.startPolling(result.job_id, updateJobStatus);
        } else {
            notificationManager.error(result.error || 'Failed to submit job');
        }
    } catch (error) {
        notificationManager.error(`Job submission failed: ${error.message}`);
        logMessage(`Job submission error: ${error.message}`, 'error');
    }
}

async function submitAnalysisJob(e) {
    e.preventDefault();

    const inputFile = document.getElementById('anInputFile').value;
    const jobName = document.getElementById('anJobName').value || null;
    const analysisType = document.getElementById('anAnalysisType').value;
    const outputFormat = document.getElementById('anOutputFormat').value;
    const parametersJson = document.getElementById('anParameters').value;

    if (!inputFile || !analysisType) {
        notificationManager.warning('Input file and analysis type are required');
        return;
    }

    try {
        const parameters = parametersJson ? JSON.parse(parametersJson) : {};
        const result = await apiClient.submitAnalysisJob(
            inputFile,
            analysisType,
            parameters,
            jobName,
            outputFormat
        );

        if (result.status === 'success') {
            notificationManager.success(`Analysis job submitted: ${result.job_id}`);
            logMessage(`Job submitted: ${result.job_id}`, 'success');

            e.target.reset();
            loadRecentJobs();
            jobPoller.startPolling(result.job_id, updateJobStatus);
        } else {
            notificationManager.error(result.error || 'Failed to submit job');
        }
    } catch (error) {
        notificationManager.error(`Job submission failed: ${error.message}`);
        logMessage(`Job submission error: ${error.message}`, 'error');
    }
}

// ============================================
// Job Management
// ============================================

async function loadRecentJobs() {
    try {
        const result = await apiClient.listJobs();

        const table = document.getElementById('recentJobsTable');
        const jobsList = document.getElementById('jobsList');

        if (!result.jobs || result.jobs.length === 0) {
            table.innerHTML = '<tr><td colspan="5" class="empty-message">No jobs yet</td></tr>';
            jobsList.innerHTML = '<p class="empty-message">No jobs submitted yet</p>';
            return;
        }

        // Update recent jobs table
        table.innerHTML = result.jobs.slice(0, 5).map(job => `
            <tr>
                <td><code>${job.job_id}</code></td>
                <td>${job.metadata?.type || 'unknown'}</td>
                <td><span class="job-card-status ${getStatusClass(job.status)}">${job.status}</span></td>
                <td>${formatDate(job.created_at)}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="viewJobDetails('${job.job_id}')">
                        <i class="fas fa-eye"></i> View
                    </button>
                </td>
            </tr>
        `).join('');

        // Update jobs list
        jobsList.innerHTML = result.jobs.map(job => `
            <div class="job-card ${normalizeJobStatus(job.status)}" onclick="viewJobDetails('${job.job_id}')">
                <div class="job-card-header">
                    <div class="job-card-title">${job.metadata?.job_name || job.job_id}</div>
                    <span class="job-card-status ${getStatusClass(job.status)}">
                        <i class="${getStatusIcon(job.status)}"></i> ${job.status}
                    </span>
                </div>
                <div class="job-card-meta">
                    <span><strong>Type:</strong> ${job.metadata?.type || 'unknown'}</span>
                    <span><strong>Created:</strong> ${formatDate(job.created_at)}</span>
                </div>
            </div>
        `).join('');

        // Update stats
        document.getElementById('activeJobsCount').textContent =
            result.jobs.filter(j => normalizeJobStatus(j.status) === 'running').length;
        document.getElementById('completedTodayCount').textContent =
            result.jobs.filter(j => normalizeJobStatus(j.status) === 'completed').length;
        document.getElementById('failedJobsCount').textContent =
            result.jobs.filter(j => normalizeJobStatus(j.status) === 'failed').length;

    } catch (error) {
        console.error('Failed to load jobs:', error);
        logMessage('Failed to load jobs', 'error');
    }
}

/**
 * Normalize job status values from different sources
 * Kubernetes pod phases: Pending, Running, Succeeded, Failed, Unknown
 * Spark job statuses: pending, submitted, running, completed, failed, cancelled
 * UI expects: pending, running, completed, failed, cancelled
 */
function normalizeJobStatus(status) {
    if (!status) return 'pending';

    const normalized = status.toLowerCase().trim();

    // Map Kubernetes pod phases to UI status
    if (normalized === 'succeeded') return 'completed';
    if (normalized === 'failed' || normalized === 'failure') return 'failed';
    if (normalized === 'running') return 'running';
    if (normalized === 'pending') return 'pending';
    if (normalized === 'unknown') return 'pending';

    // Map Spark job manager statuses (already lowercase)
    if (normalized === 'completed') return 'completed';
    if (normalized === 'submitted') return 'running';
    if (normalized === 'cancelled') return 'cancelled';

    // Default fallback
    return 'pending';
}

function filterJobs(status) {
    const jobCards = document.querySelectorAll('.job-card');

    jobCards.forEach(card => {
        if (status === 'all') {
            card.style.display = 'block';
        } else {
            card.style.display = card.classList.contains(status) ? 'block' : 'none';
        }
    });
}

async function viewJobDetails(jobId) {
    currentJobId = jobId;

    try {
        const result = await apiClient.getJobStatus(jobId);
        const metadata = result.metadata || {};

        // Calculate duration if job has started
        let duration = 'N/A';
        if (result.created_at) {
            const startTime = new Date(result.created_at);
            const endTime = new Date();
            const diffSeconds = Math.floor((endTime - startTime) / 1000);
            duration = formatDuration(diffSeconds);
        }

        const details = document.getElementById('jobDetails');
        details.innerHTML = `
            <div class="detail-row">
                <span class="detail-label">Job ID:</span>
                <span class="detail-value"><code>${jobId}</code></span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Name:</span>
                <span class="detail-value">${metadata.job_name || 'N/A'}</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Type:</span>
                <span class="detail-value">${metadata.type || 'unknown'}</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Status:</span>
                <span class="detail-value">
                    <span class="job-card-status ${getStatusClass(result.status)}">
                        <i class="${getStatusIcon(result.status)}"></i> ${result.status}
                    </span>
                </span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Pod Status:</span>
                <span class="detail-value">${result.pod_status || 'unknown'}</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Submitted:</span>
                <span class="detail-value">${result.created_at ? formatDate(result.created_at) : 'N/A'}</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Duration:</span>
                <span class="detail-value">${duration}</span>
            </div>
            <div class="detail-row">
                <span class="detail-label">Input File:</span>
                <span class="detail-value"><code>${metadata.input_file || 'N/A'}</code></span>
            </div>
            ${metadata.output_file ? `
            <div class="detail-row">
                <span class="detail-label">Output File:</span>
                <span class="detail-value"><code>${metadata.output_file}</code></span>
            </div>
            ` : ''}
            ${metadata.parameters ? `
            <div class="detail-row">
                <span class="detail-label">Parameters:</span>
                <span class="detail-value"><code>${JSON.stringify(metadata.parameters, null, 2)}</code></span>
            </div>
            ` : ''}
        `;

        // Show modal
        document.getElementById('jobDetailsModal').classList.add('active');

        // Start polling if job is running
        if (!['completed', 'failed', 'cancelled'].includes(result.status)) {
            jobPoller.startPolling(jobId, (status) => {
                // Recalculate duration on each poll
                let updatedDuration = 'N/A';
                if (result.created_at) {
                    const startTime = new Date(result.created_at);
                    const endTime = new Date();
                    const diffSeconds = Math.floor((endTime - startTime) / 1000);
                    updatedDuration = formatDuration(diffSeconds);
                }

                details.innerHTML = `
                    <div class="detail-row">
                        <span class="detail-label">Status:</span>
                        <span class="detail-value">
                            <span class="job-card-status ${getStatusClass(status.status)}">
                                <i class="${getStatusIcon(status.status)}"></i> ${status.status}
                            </span>
                        </span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Pod Status:</span>
                        <span class="detail-value">${status.pod_status || 'unknown'}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Duration:</span>
                        <span class="detail-value">${updatedDuration}</span>
                    </div>
                `;
            });
        }

    } catch (error) {
        notificationManager.error('Failed to load job details');
        logMessage(`Error loading job details: ${error.message}`, 'error');
    }
}

async function cancelCurrentJob() {
    if (!currentJobId) return;

    if (!confirm('Cancel this job?')) return;

    try {
        await apiClient.cancelJob(currentJobId);
        notificationManager.success('Job cancelled');
        jobPoller.stopPolling(currentJobId);
        closeModal('jobDetailsModal');
        loadRecentJobs();
    } catch (error) {
        notificationManager.error('Failed to cancel job');
        logMessage(`Error cancelling job: ${error.message}`, 'error');
    }
}

async function viewJobLogs() {
    if (!currentJobId) {
        notificationManager.error('No job selected');
        return;
    }

    try {
        // Show loading indicator
        notificationManager.info('Loading logs...');

        // Fetch logs from API
        const logs = await apiClient.getJobLogs(currentJobId, 500);

        // Display logs in the log viewer
        const logViewer = document.getElementById('logViewer');
        if (logViewer) {
            // Clear previous logs
            logViewer.innerHTML = '';

            if (logs && typeof logs === 'string' && logs.trim()) {
                // Split logs by lines and create log entries
                const logLines = logs.split('\n');
                let loadedLineCount = 0;

                logLines.forEach((line) => {
                    // Add all lines including empty ones for better formatting
                    const logEntry = document.createElement('p');
                    logEntry.className = 'log-entry log-info';
                    logEntry.textContent = line || '(empty)';
                    logViewer.appendChild(logEntry);

                    // Count only non-empty lines
                    if (line.trim()) {
                        loadedLineCount++;
                    }
                });

                if (loadedLineCount > 0) {
                    notificationManager.success(`Loaded ${loadedLineCount} log lines for job ${currentJobId}`);
                } else {
                    notificationManager.warning('No log content found (only empty lines)');
                }
            } else {
                const emptyMsg = document.createElement('p');
                emptyMsg.className = 'log-entry log-warning';
                emptyMsg.textContent = '[WARNING] No logs available for this job';
                logViewer.appendChild(emptyMsg);
                notificationManager.warning('No logs available for this job');
            }
        }

        // Close the modal
        closeModal('jobDetailsModal');

        // Switch to Monitoring tab to show logs
        switchTab('monitoring');

    } catch (error) {
        console.error('Failed to load logs:', error);
        notificationManager.error(`Failed to load logs: ${error.message}`);
    }
}

function updateJobStatus() {
    loadRecentJobs();
    updateCharts();
}

// ============================================
// File Browser
// ============================================

function setupFileBrowserHandlers() {
    const pathInput = document.getElementById('pathInput');
    pathInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            browsePath();
        }
    });
}

async function browsePath() {
    const path = document.getElementById('pathInput').value || '/user/uploads';

    try {
        const result = await apiClient.listFiles(path);

        if (result.status === 'success') {
            const table = document.getElementById('filesTable');

            if (!result.files || result.files.length === 0) {
                table.innerHTML = '<tr><td colspan="5" class="empty-message">No files in this directory</td></tr>';
            } else {
                table.innerHTML = result.files.map((file) => `
                    <tr>
                        <td>
                            <i class="file-icon ${getFileIcon(file.name)}"></i>
                        </td>
                        <td><code>${file.name}</code></td>
                        <td>${formatBytes(parseInt(file.size) || 0)}</td>
                        <td>${file.modified || 'N/A'}</td>
                        <td class="file-actions">
                            <button class="btn btn-sm" onclick="deleteFile('${file.path}')">
                                <i class="fas fa-trash"></i>
                            </button>
                        </td>
                    </tr>
                `).join('');
            }

            logMessage(`Browsed: ${path} (${result.files?.length || 0} files)`, 'success');

        } else {
            notificationManager.error(result.error || 'Failed to browse directory');
        }
    } catch (error) {
        notificationManager.error(`Browse failed: ${error.message}`);
        logMessage(`Browse error: ${error.message}`, 'error');
    }
}

function refreshFileBrowser() {
    browsePath();
}

async function deleteFile(filePath) {
    if (!confirm(`Delete ${filePath}?`)) return;

    try {
        await apiClient.deleteFile(filePath);
        notificationManager.success('File deleted');
        browsePath();
        logMessage(`File deleted: ${filePath}`, 'success');
    } catch (error) {
        notificationManager.error('Failed to delete file');
        logMessage(`Delete error: ${error.message}`, 'error');
    }
}

function getFileIcon(fileName) {
    if (fileName.endsWith('.csv')) return 'fas fa-file-csv';
    if (fileName.endsWith('.json')) return 'fas fa-file-code';
    if (fileName.endsWith('.txt')) return 'fas fa-file-alt';
    if (fileName.endsWith('.parquet')) return 'fas fa-database';
    return 'fas fa-file';
}

// ============================================
// Monitoring & Charts
// ============================================

function initializeCharts() {
    // Storage Chart
    charts.storage = new Chart(
        document.getElementById('storageChart'),
        {
            type: 'doughnut',
            data: {
                labels: ['Used', 'Available'],
                datasets: [{
                    data: [42.7, 74.8],
                    backgroundColor: ['#2563eb', '#10b981'],
                    borderColor: '#fff',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'bottom' }
                }
            }
        }
    );

    // Jobs Chart
    charts.jobs = new Chart(
        document.getElementById('jobsChart'),
        {
            type: 'doughnut',
            data: {
                labels: ['Completed', 'Running', 'Failed', 'Pending'],
                datasets: [{
                    data: [5, 2, 1, 3],
                    backgroundColor: ['#10b981', '#06b6d4', '#ef4444', '#f59e0b'],
                    borderColor: '#fff',
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: 'bottom' }
                }
            }
        }
    );

    // DataNodes Chart
    charts.datanodes = new Chart(
        document.getElementById('datanodesChart'),
        {
            type: 'bar',
            data: {
                labels: ['DataNode 1', 'DataNode 2', 'DataNode 3'],
                datasets: [{
                    label: 'Storage Used (GB)',
                    data: [35, 38, 40],
                    backgroundColor: '#2563eb',
                    borderColor: '#1e40af',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: { beginAtZero: true, max: 50 }
                },
                plugins: {
                    legend: { display: false }
                }
            }
        }
    );
}

async function updateCharts() {
    try {
        // Fetch real data from API
        const status = await apiClient.getClusterStatus();
        const jobs = await apiClient.listJobs();

        // Update storage chart with real data
        if (charts.storage && status) {
            const used = status.used_storage || 0;
            const available = (status.total_capacity || 0) - used;
            charts.storage.data.datasets[0].data = [used, available];
            charts.storage.update();
        }

        // Update jobs chart with real status counts
        if (charts.jobs && jobs && jobs.jobs) {
            // Optimized: Single pass O(n) instead of O(4n)
            const counts = {
                completed: 0,
                running: 0,
                failed: 0,
                pending: 0
            };

            jobs.jobs.forEach(job => {
                const status = normalizeJobStatus(job.status);
                if (counts.hasOwnProperty(status)) {
                    counts[status]++;
                }
            });

            charts.jobs.data.datasets[0].data = [
                counts.completed,
                counts.running,
                counts.failed,
                counts.pending
            ];
            charts.jobs.update();
        }
    } catch (error) {
        console.error('Failed to update charts:', error);
        logMessage('Failed to update charts', 'error');
    }
}

// ============================================
// Logging
// ============================================

function logMessage(message, type = 'info') {
    const logViewer = document.getElementById('logViewer');
    const entry = document.createElement('div');
    entry.className = `log-entry log-${type}`;
    entry.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;

    logViewer.appendChild(entry);

    if (autoScroll) {
        logViewer.scrollTop = logViewer.scrollHeight;
    }

    // Keep last 100 entries
    while (logViewer.children.length > 100) {
        logViewer.removeChild(logViewer.firstChild);
    }
}

function clearLogs() {
    document.getElementById('logViewer').innerHTML =
        '<p class="log-entry log-info">[INFO] Logs cleared</p>';
}

function toggleAutoScroll() {
    autoScroll = !autoScroll;
    const btn = document.getElementById('autoScrollBtn');
    if (btn) {
        btn.textContent = autoScroll ?
            '⬇ Auto-scroll: ON' :
            '⬇ Auto-scroll: OFF';
    }
}

// ============================================
// Modal Management
// ============================================

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
    if (currentJobId) {
        jobPoller.stopPolling(currentJobId);
    }
}

// Close modal on ESC key
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
        document.querySelectorAll('.modal.active').forEach(modal => {
            modal.classList.remove('active');
        });
    }
});

// ============================================
// Utility Functions
// ============================================

window.switchTab = switchTab;
window.refreshClusterStatus = refreshClusterStatus;
window.clearUploadArea = clearUploadArea;
window.browsePath = browsePath;
window.refreshFileBrowser = refreshFileBrowser;
window.deleteFile = deleteFile;
window.viewJobDetails = viewJobDetails;
window.cancelCurrentJob = cancelCurrentJob;
window.viewJobLogs = viewJobLogs;
window.clearLogs = clearLogs;
window.toggleAutoScroll = toggleAutoScroll;
window.closeModal = closeModal;
