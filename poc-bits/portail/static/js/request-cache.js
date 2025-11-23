/**
 * Request Caching and Deduplication Module
 * Prevents duplicate API calls and caches responses
 */

class RequestCache {
    constructor(ttl = 5000) {
        this.cache = new Map();
        this.pending = new Map();
        this.ttl = ttl;
    }

    /**
     * Generate cache key from URL and options
     */
    _getKey(url, options = {}) {
        const key = `${url}:${JSON.stringify(options)}`;
        return key;
    }

    /**
     * Check if cache entry is still valid
     */
    _isValid(entry) {
        return Date.now() - entry.timestamp < this.ttl;
    }

    /**
     * Get cached response or null if expired
     */
    get(url, options = {}) {
        const key = this._getKey(url, options);
        const entry = this.cache.get(key);

        if (entry && this._isValid(entry)) {
            return Promise.resolve(entry.data);
        }

        if (entry) {
            this.cache.delete(key);
        }

        return null;
    }

    /**
     * Set cache entry
     */
    set(url, data, options = {}) {
        const key = this._getKey(url, options);
        this.cache.set(key, {
            data,
            timestamp: Date.now()
        });
    }

    /**
     * Execute request with deduplication
     * If same request is already in flight, return pending promise
     */
    async fetchOnce(url, options = {}) {
        const key = this._getKey(url, options);

        // Check cache first
        const cached = await this.get(url, options);
        if (cached) return cached;

        // Check if request already in flight
        if (this.pending.has(key)) {
            return this.pending.get(key);
        }

        // Execute request and store promise
        const promise = fetch(url, options)
            .then(res => {
                if (!res.ok) throw new Error(`HTTP ${res.status}`);
                return res.json();
            })
            .then(data => {
                this.set(url, data, options);
                this.pending.delete(key);
                return data;
            })
            .catch(error => {
                this.pending.delete(key);
                throw error;
            });

        this.pending.set(key, promise);
        return promise;
    }

    /**
     * Invalidate cache entry
     */
    invalidate(url, options = {}) {
        const key = this._getKey(url, options);
        this.cache.delete(key);
    }

    /**
     * Clear all cache
     */
    clear() {
        this.cache.clear();
        this.pending.clear();
    }

    /**
     * Get cache statistics
     */
    getStats() {
        return {
            cachedEntries: this.cache.size,
            pendingRequests: this.pending.size,
            totalSize: this.cache.size + this.pending.size
        };
    }
}

// Export for use
if (typeof module !== 'undefined' && module.exports) {
    module.exports = RequestCache;
}
