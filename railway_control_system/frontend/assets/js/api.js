// API Service Module - Handles all HTTP requests to the backend
class APIService {
    constructor() {
        this.baseURL = window.location.origin;
        this.apiURL = `${this.baseURL}/api`;
        this.token = localStorage.getItem('auth_token');
        
        // Request interceptor setup
        this.setupInterceptors();
    }

    setupInterceptors() {
        // Add token to headers if available
        this.defaultHeaders = {
            'Content-Type': 'application/json',
        };
        
        if (this.token) {
            this.defaultHeaders['Authorization'] = `Bearer ${this.token}`;
        }
    }

    async request(endpoint, options = {}) {
        const url = `${this.apiURL}${endpoint}`;
        const config = {
            headers: { ...this.defaultHeaders, ...options.headers },
            ...options
        };

        try {
            const response = await fetch(url, config);
            
            // Handle HTTP errors
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ message: 'Request failed' }));
                throw new Error(errorData.message || `HTTP ${response.status}`);
            }

            // Handle different content types
            const contentType = response.headers.get('content-type');
            if (contentType && contentType.includes('application/json')) {
                return await response.json();
            }
            
            return await response.text();
        } catch (error) {
            console.error(`API Error (${endpoint}):`, error);
            
            // Handle network errors
            if (!navigator.onLine) {
                throw new Error('No internet connection');
            }
            
            throw error;
        }
    }

    // GET request
    async get(endpoint) {
        return this.request(endpoint, { method: 'GET' });
    }

    // POST request
    async post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    // PUT request
    async put(endpoint, data) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    // DELETE request
    async delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    }

    // Health check
    async healthCheck() {
        return this.get('/health');
    }

    // System metrics
    async getSystemMetrics() {
        return this.get('/system/metrics');
    }

    // Train operations
    async getAllTrains() {
        return this.get('/trains');
    }

    async getTrain(trainId) {
        return this.get(`/trains/${trainId}`);
    }

    async createTrain(trainData) {
        return this.post('/trains', trainData);
    }

    async updateTrain(trainId, updateData) {
        return this.put(`/trains/${trainId}`, updateData);
    }

    async deleteTrain(trainId) {
        return this.delete(`/trains/${trainId}`);
    }

    // Track operations
    async getAllTracks() {
        return this.get('/tracks');
    }

    async getTrack(trackId) {
        return this.get(`/tracks/${trackId}`);
    }

    async getTrackUtilization() {
        return this.get('/tracks/utilization');
    }

    // Signal operations
    async getAllSignals() {
        return this.get('/signals');
    }

    async updateSignal(signalId, status) {
        return this.put(`/signals/${signalId}`, { status });
    }

    async getSignalRecommendations() {
        return this.get('/signals/recommendations');
    }

    // AI predictions
    async predictDelay(features) {
        return this.post('/predict/delay', features);
    }

    async predictCongestion(features) {
        return this.post('/predict/congestion', features);
    }

    // Analytics
    async getAnalytics(timeRange = '24h') {
        return this.get(`/analytics?range=${timeRange}`);
    }

    async getTrainMetrics(trainId) {
        return this.get(`/analytics/trains/${trainId}`);
    }

    async getTrackMetrics(trackId) {
        return this.get(`/analytics/tracks/${trackId}`);
    }

    // Alerts
    async getAlerts(limit = 50) {
        return this.get(`/alerts?limit=${limit}`);
    }

    async createAlert(alertData) {
        return this.post('/alerts', alertData);
    }

    async resolveAlert(alertId) {
        return this.put(`/alerts/${alertId}/resolve`);
    }

    // Authentication
    async login(username, password) {
        const response = await this.post('/auth/login', { username, password });
        if (response.access_token) {
            this.token = response.access_token;
            this.defaultHeaders['Authorization'] = `Bearer ${this.token}`;
            localStorage.setItem('auth_token', this.token);
        }
        return response;
    }

    async logout() {
        this.token = null;
        delete this.defaultHeaders['Authorization'];
        localStorage.removeItem('auth_token');
        return this.post('/auth/logout');
    }

    async getCurrentUser() {
        return this.get('/auth/me');
    }

    // Emergency procedures
    async activateEmergency(data) {
        return this.post('/emergency/activate', data);
    }

    async deactivateEmergency() {
        return this.post('/emergency/deactivate');
    }

    // Export/Import data
    async exportData(format = 'json', dateRange = null) {
        const params = new URLSearchParams({ format });
        if (dateRange) {
            params.append('start_date', dateRange.start);
            params.append('end_date', dateRange.end);
        }
        return this.get(`/export?${params}`);
    }

    async importData(file) {
        const formData = new FormData();
        formData.append('file', file);
        
        return this.request('/import', {
            method: 'POST',
            headers: { ...this.defaultHeaders },
            body: formData
        });
    }

    // Search functionality
    async search(query, filters = {}) {
        const params = new URLSearchParams({ q: query, ...filters });
        return this.get(`/search?${params}`);
    }

    // Batch operations
    async batchUpdateTrains(updates) {
        return this.post('/trains/batch-update', updates);
    }

    async batchUpdateSignals(updates) {
        return this.post('/signals/batch-update', updates);
    }
}

// Error handling utility
class APIError extends Error {
    constructor(message, status, endpoint) {
        super(message);
        this.name = 'APIError';
        this.status = status;
        this.endpoint = endpoint;
    }
}

// Rate limiting utility
class RateLimiter {
    constructor(maxRequests = 60, timeWindow = 60000) {
        this.requests = [];
        this.maxRequests = maxRequests;
        this.timeWindow = timeWindow;
    }

    canMakeRequest() {
        const now = Date.now();
        this.requests = this.requests.filter(time => now - time < this.timeWindow);
        return this.requests.length < this.maxRequests;
    }

    recordRequest() {
        this.requests.push(Date.now());
    }
}

// Cache manager for API responses
class CacheManager {
    constructor(defaultTTL = 300000) { // 5 minutes default
        this.cache = new Map();
        this.defaultTTL = defaultTTL;
    }

    set(key, data, ttl = this.defaultTTL) {
        const expiry = Date.now() + ttl;
        this.cache.set(key, { data, expiry });
    }

    get(key) {
        const item = this.cache.get(key);
        if (!item) return null;
        
        if (Date.now() > item.expiry) {
            this.cache.delete(key);
            return null;
        }
        
        return item.data;
    }

    clear() {
        this.cache.clear();
    }

    delete(key) {
        this.cache.delete(key);
    }
}

// Global API service instance
window.apiService = new APIService();
window.cacheManager = new CacheManager();
window.rateLimiter = new RateLimiter();

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { APIService, APIError, RateLimiter, CacheManager };
}