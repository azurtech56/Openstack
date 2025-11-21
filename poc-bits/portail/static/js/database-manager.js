/**
 * Database Manager - Web UI for database provisioning
 * Manages MariaDB and PostgreSQL deployments on Kubernetes
 */

class DatabaseManager {
    constructor() {
        this.databases = [];
        this.isLoading = false;
        this.refreshInterval = null;
        this.init();
    }

    init() {
        console.log('Initializing Database Manager...');

        // Wait for form elements to exist before loading
        const checkElements = () => {
            const dbType = document.getElementById('dbType');
            const dbName = document.getElementById('dbName');
            const createBtn = document.querySelector('[data-action="create-database"]');

            if (dbType && dbName && createBtn) {
                console.log('[DatabaseManager] All form elements found, initializing...');
                this.loadDatabases();
                // Auto-refresh every 10 seconds
                this.refreshInterval = setInterval(() => this.loadDatabases(), 10000);
            } else {
                console.log('[DatabaseManager] Waiting for form elements...', {dbType: !!dbType, dbName: !!dbName, createBtn: !!createBtn});
                setTimeout(checkElements, 100);
            }
        };

        checkElements();
    }

    /**
     * Load all databases from API
     */
    async loadDatabases() {
        if (this.isLoading) return;

        this.isLoading = true;
        try {
            const response = await fetch('/api/database/list-kubernetes');
            if (!response.ok) throw new Error('Failed to load databases');

            const data = await response.json();
            this.databases = data.databases || [];
            this.render();
        } catch (error) {
            console.error('Error loading databases:', error);
            this.showError('Failed to load databases: ' + error.message);
        } finally {
            this.isLoading = false;
        }
    }

    /**
     * Create a new database
     */
    async createDatabase(dbType, dbName, port) {
        if (!dbType || !dbName) {
            this.showError('Database type and name are required');
            return;
        }

        // Disable button during creation
        const btn = document.querySelector('[data-action="create-database"]');
        if (btn) btn.disabled = true;

        try {
            const payload = {
                database_type: dbType,
                database_name: dbName,
                port: port || (dbType === 'mariadb' ? 3306 : 5432)
            };

            const response = await fetch('/api/database/deploy-kubernetes', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (data.success) {
                this.showSuccess(`Database ${dbName} is being deployed...`);
                // Clear form
                document.getElementById('dbType').value = 'mariadb';
                document.getElementById('dbName').value = '';
                document.getElementById('dbPort').value = '';
                // Reload databases
                setTimeout(() => this.loadDatabases(), 1000);
            } else {
                this.showError('Failed to create database: ' + (data.error || 'Unknown error'));
            }
        } catch (error) {
            console.error('Error creating database:', error);
            this.showError('Error creating database: ' + error.message);
        } finally {
            if (btn) btn.disabled = false;
        }
    }

    /**
     * Delete a database
     */
    async deleteDatabase(deploymentName) {
        if (!confirm(`Are you sure you want to delete database "${deploymentName}"? This cannot be undone.`)) {
            return;
        }

        try {
            const response = await fetch(`/api/database/delete-kubernetes/${deploymentName}`, {
                method: 'DELETE'
            });

            const data = await response.json();

            if (data.success) {
                this.showSuccess(`Database ${deploymentName} is being deleted...`);
                // Reload databases
                setTimeout(() => this.loadDatabases(), 1000);
            } else {
                this.showError('Failed to delete database: ' + (data.error || 'Unknown error'));
            }
        } catch (error) {
            console.error('Error deleting database:', error);
            this.showError('Error deleting database: ' + error.message);
        }
    }

    /**
     * Get database details
     */
    async getDetails(deploymentName) {
        try {
            const response = await fetch(`/api/database/details-kubernetes/${deploymentName}`);
            if (!response.ok) throw new Error('Failed to get details');

            const data = await response.json();
            this.showDetailsModal(data);
        } catch (error) {
            console.error('Error getting details:', error);
            this.showError('Failed to get database details: ' + error.message);
        }
    }

    /**
     * Show details modal
     */
    showDetailsModal(db) {
        const modal = document.getElementById('detailsModal');
        if (!modal) return;

        const content = document.getElementById('modalContent');
        if (!content) return;

        const statusBadge = this.getStatusBadge(db.status);
        const connectionInfo = this.getConnectionCommand(db);

        content.innerHTML = `
            <h3>${db.database_name} (${db.database_type})</h3>
            <div class="details-group">
                <label>Status:</label>
                <span>${statusBadge}</span>
            </div>
            <div class="details-group">
                <label>Deployment:</label>
                <span>${db.deployment_name}</span>
            </div>
            <div class="details-group">
                <label>Database Type:</label>
                <span>${db.database_type}</span>
            </div>
            <div class="details-group">
                <label>Service:</label>
                <span>${db.service_name}</span>
            </div>
            <div class="details-group">
                <label>Service IP:</label>
                <span class="code">${db.service_ip || 'Pending'}</span>
            </div>
            <div class="details-group">
                <label>Service Port:</label>
                <span class="code">${db.service_port}</span>
            </div>
            <div class="details-group">
                <label>Database Name:</label>
                <span class="code">${db.database_name}</span>
            </div>
            <div class="details-group">
                <label>Admin User:</label>
                <span class="code">root</span>
            </div>
            <div class="details-group">
                <label>App User:</label>
                <span class="code">appuser</span>
            </div>
            ${db.service_ip ? `
                <div class="connection-section">
                    <h4>Connection Command</h4>
                    <pre class="code-block">${connectionInfo}</pre>
                    <button onclick="navigator.clipboard.writeText(\`${connectionInfo}\`)" class="btn-small">Copy Command</button>
                </div>
            ` : '<p class="info">Service IP will be available when deployment is ready</p>'}
            <div class="modal-actions">
                <button onclick="this.closest('.modal').style.display='none'" class="btn">Close</button>
            </div>
        `;

        modal.style.display = 'flex';
    }

    /**
     * Get connection command based on database type
     */
    getConnectionCommand(db) {
        if (!db.service_ip) return 'Service IP not yet assigned';

        if (db.database_type === 'mariadb') {
            return `mysql -h ${db.service_ip} -P ${db.service_port} -u appuser -p`;
        } else {
            return `PGPASSWORD="password" psql -h ${db.service_ip} -p ${db.service_port} -U appuser -d ${db.database_name}`;
        }
    }

    /**
     * Get HTML badge for status
     */
    getStatusBadge(status) {
        const badges = {
            'ready': '<span class="badge badge-success">Ready</span>',
            'deploying': '<span class="badge badge-info">Deploying...</span>',
            'failed': '<span class="badge badge-danger">Failed</span>',
            'pending': '<span class="badge badge-warning">Pending</span>'
        };
        return badges[status] || `<span class="badge">${status}</span>`;
    }

    /**
     * Render the UI
     */
    render() {
        const container = document.getElementById('databaseList');
        if (!container) return;

        if (this.databases.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <p>No databases deployed yet</p>
                    <p class="secondary">Create a new database using the form above</p>
                </div>
            `;
            return;
        }

        const html = this.databases.map(db => this.renderDatabase(db)).join('');
        container.innerHTML = html;
    }

    /**
     * Render a single database card
     */
    renderDatabase(db) {
        const statusBadge = this.getStatusBadge(db.status);
        const isReady = db.status === 'ready';

        return `
            <div class="database-card">
                <div class="card-header">
                    <h3>${db.database_name}</h3>
                    ${statusBadge}
                </div>
                <div class="card-body">
                    <div class="info-row">
                        <span class="label">Type:</span>
                        <span class="value">${db.database_type}</span>
                    </div>
                    <div class="info-row">
                        <span class="label">Deployment:</span>
                        <span class="value code">${db.deployment_name}</span>
                    </div>
                    ${isReady ? `
                        <div class="info-row">
                            <span class="label">Host:</span>
                            <span class="value code">${db.service_ip}</span>
                        </div>
                        <div class="info-row">
                            <span class="label">Port:</span>
                            <span class="value code">${db.service_port}</span>
                        </div>
                    ` : `
                        <div class="info-row">
                            <span class="label">Status:</span>
                            <span class="value">Deployment in progress...</span>
                        </div>
                    `}
                    <div class="info-row">
                        <span class="label">Replicas:</span>
                        <span class="value">${db.replicas_ready || 0}/${db.replicas_desired || 1}</span>
                    </div>
                </div>
                <div class="card-footer">
                    <button onclick="dbManager.getDetails('${db.deployment_name}')" class="btn btn-info">Details</button>
                    <button onclick="dbManager.deleteDatabase('${db.deployment_name}')" class="btn btn-danger">Delete</button>
                </div>
            </div>
        `;
    }

    /**
     * Show success message
     */
    showSuccess(message) {
        this.showNotification(message, 'success');
    }

    /**
     * Show error message
     */
    showError(message) {
        this.showNotification(message, 'error');
    }

    /**
     * Show notification
     */
    showNotification(message, type = 'info') {
        const container = document.getElementById('notificationContainer');
        if (!container) return;

        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.textContent = message;

        container.appendChild(notification);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            notification.classList.add('fade-out');
            setTimeout(() => notification.remove(), 300);
        }, 5000);
    }

    /**
     * Cleanup
     */
    destroy() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }
    }
}

// Initialize when DOM is ready
let dbManager;

// Debug: Log all clicks to verify event delegation is working
document.addEventListener('click', function(e) {
    if (e.target && (e.target.tagName === 'BUTTON' || e.target.hasAttribute('data-action'))) {
        console.log('[DatabaseManager DEBUG] Click detected on:', e.target.tagName, 'data-action:', e.target.getAttribute('data-action'));
    }
});

// Use event delegation for dynamic content
document.addEventListener('click', function(e) {
    // Check if the click target is the button or a child of the button
    let button = e.target;
    if (button && (button.tagName === 'SPAN' || button.tagName === 'I')) {
        button = button.closest('button');
    }

    if (button && button.getAttribute('data-action') === 'create-database') {
        e.preventDefault();
        console.log('[DatabaseManager] Create button clicked!', button);

        // Initialize manager if not already done
        if (!dbManager) {
            console.log('[DatabaseManager] Initializing new DatabaseManager instance');
            dbManager = new DatabaseManager();
        }

        const dbType = document.getElementById('dbType');
        const dbName = document.getElementById('dbName');
        const dbPort = document.getElementById('dbPort');

        console.log('[DatabaseManager] Form elements check:', {
            dbType: !!dbType,
            dbName: !!dbName,
            dbPort: !!dbPort
        });

        if (!dbType || !dbName) {
            console.error('[DatabaseManager] Form elements not found!', {dbType: !!dbType, dbName: !!dbName});
            alert('Erreur: Les éléments du formulaire ne sont pas trouvés. Recharger la page.');
            return;
        }

        const typeValue = dbType.value;
        const nameValue = dbName.value;
        const portValue = dbPort ? dbPort.value : '';

        console.log('[DatabaseManager] Submitting form with values:', {
            type: typeValue,
            name: nameValue,
            port: portValue || 'default'
        });

        dbManager.createDatabase(typeValue, nameValue, portValue);
    }
});

document.addEventListener('DOMContentLoaded', function() {
    console.log('[DatabaseManager] DOMContentLoaded event fired');

    // Initialize manager on page load
    if (!dbManager) {
        dbManager = new DatabaseManager();
    }

    // Close modal when clicking outside
    const modal = document.getElementById('detailsModal');
    if (modal) {
        window.addEventListener('click', function(event) {
            if (event.target === modal) {
                modal.style.display = 'none';
            }
        });
    }
});

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    if (dbManager) {
        dbManager.destroy();
    }
});
