/**
 * Spark Jobs API Client
 * Handles all API communication with the Big Data backend
 */

class SparkAPIClient {
    constructor(baseURL = '/api/v1/spark') {
        this.baseURL = baseURL;
        this.timeout = 30000; // 30 seconds
    }

    /**
     * Make API request
     */
    async request(method, endpoint, data = null, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        const config = {
            method,
            headers,
            timeout: this.timeout
        };

        if (data && (method === 'POST' || method === 'PUT' || method === 'PATCH')) {
            config.body = JSON.stringify(data);
        }

        try {
            const response = await fetch(url, config);

            if (!response.ok) {
                const error = await response.json().catch(() => ({}));
                throw new Error(error.error || `HTTP ${response.status}`);
            }

            // Handle empty responses
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                return await response.json();
            }

            return await response.text();
        } catch (error) {
            console.error(`API Error [${method} ${endpoint}]:`, error);
            throw error;
        }
    }

    // ============================================
    // Health & Status Endpoints
    // ============================================

    async getHealth() {
        return this.request('GET', '/health');
    }

    async getClusterStatus() {
        return this.request('GET', '/cluster/status');
    }

    // ============================================
    // File Operations
    // ============================================

    async uploadFile(file, jobId = null, destination = '/user/uploads') {
        const formData = new FormData();
        formData.append('file', file);

        let url = `/upload?destination=${encodeURIComponent(destination)}`;
        if (jobId) {
            url += `&job_id=${encodeURIComponent(jobId)}`;
        }

        const uploadUrl = `${this.baseURL}${url}`;

        try {
            const response = await fetch(uploadUrl, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                throw new Error(`Upload failed: HTTP ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error('File upload error:', error);
            throw error;
        }
    }

    async listFiles(path = '/user/uploads') {
        return this.request('GET', `/files?path=${encodeURIComponent(path)}`);
    }

    async deleteFile(path) {
        return this.request('DELETE', `/delete?path=${encodeURIComponent(path)}`);
    }

    // ============================================
    // Job Submission
    // ============================================

    async submitWordCountJob(inputFile, jobName = null, outputFormat = 'csv') {
        return this.request('POST', '/jobs/wordcount', {
            input_file: inputFile,
            job_name: jobName,
            output_format: outputFormat
        });
    }

    async submitETLJob(inputFile, transformations, jobName = null, outputFormat = 'parquet') {
        return this.request('POST', '/jobs/etl', {
            input_file: inputFile,
            transformations: transformations,
            job_name: jobName,
            output_format: outputFormat
        });
    }

    async submitAnalysisJob(inputFile, analysisType, parameters, jobName = null, outputFormat = 'json') {
        return this.request('POST', '/jobs/analysis', {
            input_file: inputFile,
            analysis_type: analysisType,
            parameters: parameters,
            job_name: jobName,
            output_format: outputFormat
        });
    }

    // ============================================
    // Job Monitoring
    // ============================================

    async getJobStatus(jobId) {
        return this.request('GET', `/jobs/${jobId}`);
    }

    async getJobLogs(jobId, tail = 100) {
        return this.request('GET', `/jobs/${jobId}/logs?tail=${tail}`);
    }

    async listJobs(status = null) {
        let url = '/jobs';
        if (status) {
            url += `?status=${encodeURIComponent(status)}`;
        }
        return this.request('GET', url);
    }

    async cancelJob(jobId) {
        return this.request('DELETE', `/jobs/${jobId}`);
    }

    // ============================================
    // Results
    // ============================================

    async getResults(jobId, format = null) {
        let url = `/results/${jobId}`;
        if (format) {
            url += `?format=${encodeURIComponent(format)}`;
        }
        return this.request('GET', url);
    }

    // ============================================
    // Cleanup
    // ============================================

    async triggerCleanup() {
        return this.request('POST', '/cleanup');
    }
}

// Create global instance
const apiClient = new SparkAPIClient();

/**
 * Upload progress tracking
 */
class FileUploadTracker {
    constructor() {
        this.uploads = new Map();
    }

    startUpload(fileId, fileName, fileSize) {
        this.uploads.set(fileId, {
            fileName,
            fileSize,
            progress: 0,
            status: 'pending',
            startTime: Date.now(),
            speed: 0
        });
    }

    updateProgress(fileId, progress) {
        if (this.uploads.has(fileId)) {
            const upload = this.uploads.get(fileId);
            upload.progress = progress;
            upload.status = 'uploading';

            // Calculate speed
            const elapsed = (Date.now() - upload.startTime) / 1000;
            const bytes = (upload.fileSize * progress) / 100;
            upload.speed = (bytes / elapsed) / 1024 / 1024; // MB/s
        }
    }

    completeUpload(fileId, success = true) {
        if (this.uploads.has(fileId)) {
            const upload = this.uploads.get(fileId);
            upload.status = success ? 'success' : 'error';
            upload.progress = success ? 100 : upload.progress;
            upload.duration = (Date.now() - upload.startTime) / 1000;
        }
    }

    getUpload(fileId) {
        return this.uploads.get(fileId);
    }

    getAllUploads() {
        return Array.from(this.uploads.values());
    }

    clearUpload(fileId) {
        this.uploads.delete(fileId);
    }

    clearAll() {
        this.uploads.clear();
    }
}

const uploadTracker = new FileUploadTracker();

/**
 * Job status polling
 */
class JobPoller {
    constructor(apiClient, pollInterval = 3000) {
        this.apiClient = apiClient;
        this.pollInterval = pollInterval;
        this.activePolls = new Map();
    }

    startPolling(jobId, callback) {
        if (this.activePolls.has(jobId)) {
            return; // Already polling
        }

        const pollFn = async () => {
            try {
                const status = await this.apiClient.getJobStatus(jobId);
                callback(status);

                // Continue polling if job is still running
                if (!['completed', 'failed', 'cancelled'].includes(status.status)) {
                    const timeoutId = setTimeout(pollFn, this.pollInterval);
                    this.activePolls.set(jobId, timeoutId);
                } else {
                    this.activePolls.delete(jobId);
                }
            } catch (error) {
                console.error(`Polling error for job ${jobId}:`, error);
                callback({ status: 'error', error: error.message });
                this.activePolls.delete(jobId);
            }
        };

        // Start first poll immediately
        pollFn();
    }

    stopPolling(jobId) {
        if (this.activePolls.has(jobId)) {
            clearTimeout(this.activePolls.get(jobId));
            this.activePolls.delete(jobId);
        }
    }

    stopAllPolling() {
        for (const [jobId, timeoutId] of this.activePolls.entries()) {
            clearTimeout(timeoutId);
        }
        this.activePolls.clear();
    }
}

const jobPoller = new JobPoller(apiClient);

/**
 * Notification system
 */
class NotificationManager {
    constructor(containerId = 'toastContainer') {
        this.container = document.getElementById(containerId);
        this.notifications = [];
    }

    show(message, type = 'info', duration = 3000) {
        const id = Date.now();
        const toast = this._createToast(id, message, type);

        this.container.appendChild(toast);
        this.notifications.push({ id, element: toast });

        if (duration > 0) {
            setTimeout(() => this.remove(id), duration);
        }

        return id;
    }

    success(message, duration = 3000) {
        return this.show(message, 'success', duration);
    }

    error(message, duration = 5000) {
        return this.show(message, 'error', duration);
    }

    warning(message, duration = 4000) {
        return this.show(message, 'warning', duration);
    }

    info(message, duration = 3000) {
        return this.show(message, 'info', duration);
    }

    remove(id) {
        const index = this.notifications.findIndex(n => n.id === id);
        if (index !== -1) {
            this.notifications[index].element.remove();
            this.notifications.splice(index, 1);
        }
    }

    clear() {
        for (const notification of this.notifications) {
            notification.element.remove();
        }
        this.notifications = [];
    }

    _createToast(id, message, type) {
        const icons = {
            success: 'fas fa-check-circle',
            error: 'fas fa-times-circle',
            warning: 'fas fa-exclamation-circle',
            info: 'fas fa-info-circle'
        };

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <i class="toast-icon ${icons[type]}"></i>
            <div class="toast-message">${message}</div>
            <button class="toast-close" onclick="notificationManager.remove(${id})">×</button>
        `;

        return toast;
    }
}

const notificationManager = new NotificationManager();

/**
 * Utility functions
 */

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString();
}

function formatDuration(seconds) {
    if (seconds < 60) return Math.round(seconds) + 's';
    if (seconds < 3600) return Math.round(seconds / 60) + 'm';
    return Math.round(seconds / 3600) + 'h';
}

function getStatusIcon(status) {
    // Normalize status (handle Kubernetes pod phases and Spark statuses)
    let normalized = 'pending';
    if (typeof status === 'string' && status) {
        const lower = status.toLowerCase().trim();
        // Kubernetes pod phases
        if (lower === 'succeeded') normalized = 'completed';
        else if (lower === 'failed' || lower === 'failure') normalized = 'failed';
        else if (lower === 'running') normalized = 'running';
        else if (lower === 'pending') normalized = 'pending';
        else if (lower === 'unknown') normalized = 'pending';
        // Spark job statuses
        else if (lower === 'completed') normalized = 'completed';
        else if (lower === 'submitted') normalized = 'running';
        else if (lower === 'cancelled') normalized = 'cancelled';
        else normalized = lower;
    }

    const icons = {
        pending: 'fas fa-hourglass-start',
        submitted: 'fas fa-paper-plane',
        running: 'fas fa-spinner',
        completed: 'fas fa-check-circle',
        failed: 'fas fa-times-circle',
        cancelled: 'fas fa-ban'
    };
    return icons[normalized] || 'fas fa-question-circle';
}

function getStatusClass(status) {
    // Normalize status (handle Kubernetes pod phases and Spark statuses)
    let normalized = 'pending';
    if (typeof status === 'string' && status) {
        const lower = status.toLowerCase().trim();
        // Kubernetes pod phases
        if (lower === 'succeeded') normalized = 'completed';
        else if (lower === 'failed' || lower === 'failure') normalized = 'failed';
        else if (lower === 'running') normalized = 'running';
        else if (lower === 'pending') normalized = 'pending';
        else if (lower === 'unknown') normalized = 'pending';
        // Spark job statuses
        else if (lower === 'completed') normalized = 'completed';
        else if (lower === 'submitted') normalized = 'running';
        else if (lower === 'cancelled') normalized = 'cancelled';
        else normalized = lower;
    }

    const classes = {
        pending: 'pending',
        submitted: 'info',
        running: 'info',
        completed: 'success',
        failed: 'danger',
        cancelled: 'warning'
    };
    return classes[normalized] || 'secondary';
}
