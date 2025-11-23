/**
 * Shared Status Utility Module
 * Centralized status normalization to avoid duplication across files
 */

const StatusUtils = {
    /**
     * Normalize job status from various sources to standardized format
     * Maps both Kubernetes pod phases and Spark statuses
     *
     * @param {string} status - Raw status from API (e.g., "Succeeded", "submitted", "Running")
     * @returns {string} Normalized status (completed, running, failed, pending, cancelled)
     */
    normalize(status) {
        if (!status) return 'pending';

        const normalized = status.toLowerCase().trim();

        // Map to standard status
        const statusMap = {
            'succeeded': 'completed',
            'completed': 'completed',
            'running': 'running',
            'failed': 'failed',
            'failure': 'failed',
            'pending': 'pending',
            'unknown': 'pending',
            'submitted': 'running',
            'cancelled': 'cancelled'
        };

        return statusMap[normalized] || 'pending';
    },

    /**
     * Get Font Awesome icon class for status
     * @param {string} status - Status value
     * @returns {string} Font Awesome icon class
     */
    getIcon(status) {
        const normalized = this.normalize(status);

        const icons = {
            'pending': 'fas fa-hourglass-start',
            'running': 'fas fa-spinner fa-spin',
            'completed': 'fas fa-check-circle',
            'failed': 'fas fa-times-circle',
            'cancelled': 'fas fa-ban'
        };

        return icons[normalized] || 'fas fa-question-circle';
    },

    /**
     * Get CSS class for status styling
     * @param {string} status - Status value
     * @returns {string} CSS class for styling
     */
    getClass(status) {
        const normalized = this.normalize(status);

        const classes = {
            'pending': 'status-pending',
            'running': 'status-running',
            'completed': 'status-completed',
            'failed': 'status-failed',
            'cancelled': 'status-cancelled'
        };

        return classes[normalized] || 'status-unknown';
    },

    /**
     * Get human-readable status label
     * @param {string} status - Status value
     * @returns {string} Display label
     */
    getLabel(status) {
        const normalized = this.normalize(status);

        const labels = {
            'pending': 'En attente',
            'running': 'En cours',
            'completed': 'Complété',
            'failed': 'Échoué',
            'cancelled': 'Annulé'
        };

        return labels[normalized] || 'Inconnu';
    },

    /**
     * Get color for status (Bootstrap/Material style)
     * @param {string} status - Status value
     * @returns {string} Color name
     */
    getColor(status) {
        const normalized = this.normalize(status);

        const colors = {
            'pending': 'warning',
            'running': 'info',
            'completed': 'success',
            'failed': 'danger',
            'cancelled': 'secondary'
        };

        return colors[normalized] || 'dark';
    },

    /**
     * Check if status is terminal (won't change)
     * @param {string} status - Status value
     * @returns {boolean}
     */
    isTerminal(status) {
        const normalized = this.normalize(status);
        return ['completed', 'failed', 'cancelled'].includes(normalized);
    },

    /**
     * Check if status is in progress
     * @param {string} status - Status value
     * @returns {boolean}
     */
    isInProgress(status) {
        const normalized = this.normalize(status);
        return ['pending', 'running'].includes(normalized);
    }
};

// Export for different module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = StatusUtils;
}
