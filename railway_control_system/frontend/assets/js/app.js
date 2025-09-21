// Main Application Controller
class RailwayControlApp {
    constructor() {
        this.currentPage = 'dashboard';
        this.systemData = {
            trains: new Map(),
            tracks: new Map(),
            signals: new Map(),
            alerts: []
        };
        this.updateInterval = null;
        this.isPaused = false;
        
        this.init();
    }

    async init() {
        try {
            // Show loading screen
            this.showLoadingScreen();
            
            // Initialize components
            await this.initializeComponents();
            
            // Setup event listeners
            this.setupEventListeners();
            
            // Setup WebSocket event handlers
            this.setupWebSocketHandlers();
            
            // Load initial data
            await this.loadInitialData();
            
            // Start periodic updates
            this.startPeriodicUpdates();
            
            // Hide loading screen and show app
            this.hideLoadingScreen();
            
            // Initialize AOS animations
            AOS.init({
                duration: 800,
                once: true
            });
            
            // Replace feather icons
            feather.replace();
            
            console.log('Railway Control System initialized successfully');
            
        } catch (error) {
            console.error('Error initializing application:', error);
            this.showError('Failed to initialize application. Please refresh the page.');
        }
    }

    showLoadingScreen() {
        document.getElementById('loadingScreen').classList.remove('hidden');
        document.getElementById('app').classList.add('hidden');
    }

    hideLoadingScreen() {
        document.getElementById('loadingScreen').classList.add('hidden');
        document.getElementById('app').classList.remove('hidden');
    }

    async initializeComponents() {
        // Initialize charts
        if (window.chartManager) {
            window.chartManager.init();
        }
        
        // Check system health
        try {
            const health = await apiService.healthCheck();
            if (health.status !== 'healthy') {
                this.showWarning('System is running in degraded mode');
            }
        } catch (error) {
            this.showError('Cannot connect to backend services');
        }
    }

    setupEventListeners() {
        // Navigation
        this.setupNavigation();
        
        // Action buttons
        this.setupActionButtons();
        
        // Search functionality
        this.setupSearch();
        
        // Emergency procedures
        this.setupEmergencyProcedures();
        
        // Filter buttons
        this.setupFilterButtons();
    }

    setupNavigation() {
        // Desktop navigation
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const href = item.getAttribute('href');
                const page = href.replace('#', '');
                this.navigateToPage(page);
            });
        });

        // Mobile navigation
        document.querySelectorAll('.mobile-nav-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const href = item.getAttribute('href');
                const page = href.replace('#', '');
                this.navigateToPage(page);
            });
        });
    }

    setupActionButtons() {
        // Refresh button
        document.getElementById('refreshBtn').addEventListener('click', () => {
            this.refreshData();
        });

        // Pause/Resume updates
        const pauseBtn = document.getElementById('pauseUpdatesBtn');
        if (pauseBtn) {
            pauseBtn.addEventListener('click', () => {
                this.togglePause();
            });
        }

        // Fullscreen toggle
        const fullscreenBtn = document.getElementById('fullscreenBtn');
        if (fullscreenBtn) {
            fullscreenBtn.addEventListener('click', () => {
                this.toggleFullscreen();
            });
        }

        // Logout
        document.getElementById('logoutBtn').addEventListener('click', () => {
            this.logout();
        });
    }

    setupSearch() {
        const searchInput = document.getElementById('searchInput');
        let searchTimeout;

        searchInput.addEventListener('input', (e) => {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                this.performSearch(e.target.value);
            }, 300);
        });
    }

    setupEmergencyProcedures() {
        const emergencyBtn = document.getElementById('emergencyBtn');
        const emergencyModal = document.getElementById('emergencyModal');
        const confirmBtn = document.getElementById('confirmEmergency');
        const cancelBtn = document.getElementById('cancelEmergency');

        emergencyBtn.addEventListener('click', () => {
            emergencyModal.classList.remove('hidden');
        });

        cancelBtn.addEventListener('click', () => {
            emergencyModal.classList.add('hidden');
        });

        confirmBtn.addEventListener('click', async () => {
            try {
                await apiService.activateEmergency({
                    reason: 'Manual activation',
                    timestamp: new Date().toISOString()
                });
                emergencyModal.classList.add('hidden');
                this.showSuccess('Emergency procedures activated');
            } catch (error) {
                this.showError('Failed to activate emergency procedures');
            }
        });
    }

    setupFilterButtons() {
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                // Update active state
                document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
                e.target.classList.add('active');
                
                // Apply filter
                const filter = e.target.getAttribute('data-filter');
                this.applyTrackFilter(filter);
            });
        });
    }

    setupWebSocketHandlers() {
        // Train updates
        wsManager.on('trainUpdate', (data) => {
            this.handleTrainUpdate(data);
        });

        // Signal updates
        wsManager.on('signalUpdate', (data) => {
            this.handleSignalUpdate(data);
        });

        // Alerts
        wsManager.on('alert', (data) => {
            this.handleAlert(data);
        });

        // System status
        wsManager.on('systemStatus', (data) => {
            this.handleSystemStatus(data);
        });

        // Emergency notifications
        wsManager.on('emergency', (data) => {
            this.handleEmergency(data);
        });

        // Connection status
        wsManager.on('connected', () => {
            this.showSuccess('Real-time connection established', 2000);
        });

        wsManager.on('disconnected', () => {
            this.showWarning('Real-time connection lost. Attempting to reconnect...');
        });
    }

    async loadInitialData() {
        try {
            // Load system metrics
            await this.updateSystemMetrics();
            
            // Load trains data
            await this.loadTrainsData();
            
            // Load tracks data
            await this.loadTracksData();
            
            // Load signals data
            await this.loadSignalsData();
            
            // Load recent alerts
            await this.loadAlertsData();
            
            // Initialize visualizations
            await this.initializeVisualizations();
            
        } catch (error) {
            console.error('Error loading initial data:', error);
            throw error;
        }
    }

    async updateSystemMetrics() {
        try {
            const metrics = await apiService.getSystemMetrics();
            
            // Update metric cards
            document.getElementById('totalTrains').textContent = metrics.trains.total;
            document.getElementById('runningTrains').textContent = metrics.trains.running;
            document.getElementById('avgDelay').textContent = metrics.performance.avg_delay.toFixed(1);
            document.getElementById('onTimePercentage').textContent = 
                `${metrics.performance.on_time_percentage}%`;
            document.getElementById('aiScore').textContent = 
                metrics.ai.accuracy ? `${(metrics.ai.accuracy * 100).toFixed(0)}%` : '--';
            
            // Store metrics for other components
            this.systemMetrics = metrics;
            
        } catch (error) {
            console.error('Error updating system metrics:', error);
        }
    }

    async loadTrainsData() {
        try {
            const trains = await apiService.getAllTrains();
            this.systemData.trains.clear();
            
            trains.forEach(train => {
                this.systemData.trains.set(train.train_id, train);
            });
            
            this.updateTrainDisplay();
            
        } catch (error) {
            console.error('Error loading trains data:', error);
        }
    }

    async loadTracksData() {
        try {
            const tracks = await apiService.getAllTracks();
            const utilization = await apiService.getTrackUtilization();
            
            this.systemData.tracks.clear();
            tracks.forEach(track => {
                this.systemData.tracks.set(track.track_id, track);
            });
            
            this.updateTrackUtilizationDisplay(utilization);
            
        } catch (error) {
            console.error('Error loading tracks data:', error);
        }
    }

    async loadSignalsData() {
        try {
            const signals = await apiService.getAllSignals();
            this.systemData.signals.clear();
            
            signals.forEach(signal => {
                this.systemData.signals.set(signal.signal_id, signal);
            });
            
        } catch (error) {
            console.error('Error loading signals data:', error);
        }
    }

    async loadAlertsData() {
        try {
            const alerts = await apiService.getAlerts(10);
            this.systemData.alerts = alerts;
            this.updateAlertsDisplay();
            
        } catch (error) {
            console.error('Error loading alerts data:', error);
        }
    }

    updateTrainDisplay() {
        const container = document.getElementById('liveTrainActivity');
        if (!container) return;
        
        container.innerHTML = '';
        
        const recentTrains = Array.from(this.systemData.trains.values())
            .filter(train => train.status === 'Running')
            .slice(0, 5);
        
        recentTrains.forEach(train => {
            const trainElement = this.createTrainActivityCard(train);
            container.appendChild(trainElement);
        });
    }

    createTrainActivityCard(train) {
        const div = document.createElement('div');
        const typeClass = `train-${train.train_type.toLowerCase()}`;
        const delayText = train.delay > 0 ? `Delay: ${train.delay.toFixed(1)}min` : 'On time';
        
        div.className = `${typeClass} glass-card p-4 rounded-lg`;
        div.innerHTML = `
            <div class="flex items-start">
                <div class="p-2 rounded-full bg-opacity-20 mr-3">
                    <i data-feather="${this.getTrainTypeIcon(train.train_type)}" class="w-5 h-5"></i>
                </div>
                <div>
                    <h3 class="font-bold mb-1">${train.train_id} - ${train.train_type}</h3>
                    <p class="text-sm">${train.track_id} | Position: ${train.current_position.toFixed(1)}km | Speed: ${train.speed}km/h</p>
                    <p class="text-xs text-gray-400 mt-2">${delayText}</p>
                </div>
            </div>
        `;
        
        return div;
    }

    updateTrackUtilizationDisplay(utilization) {
        const container = document.getElementById('trackUtilization');
        if (!container) return;
        
        container.innerHTML = '';
        
        utilization.forEach(track => {
            const trackElement = this.createTrackUtilizationCard(track);
            container.appendChild(trackElement);
        });
    }

    createTrackUtilizationCard(track) {
        const div = document.createElement('div');
        const trackClass = `track-${track.track_id.toLowerCase().replace('_', '-')}`;
        const utilizationColor = this.getUtilizationColor(track.utilization_percentage);
        
        div.className = `${trackClass} glass-card p-3 rounded-lg`;
        div.innerHTML = `
            <div class="flex justify-between items-center">
                <div>
                    <p class="text-sm font-medium">${track.track_id}</p>
                    <h3 class="text-xl font-bold">${track.utilization_percentage.toFixed(0)}%</h3>
                </div>
                <div class="w-10 h-10 rounded-full flex items-center justify-center bg-lighter">
                    <i data-feather="${this.getTrackTypeIcon(track.track_id)}" class="${utilizationColor}"></i>
                </div>
            </div>
            <div class="mt-2 h-2 bg-lighter rounded-full">
                <div class="h-2 rounded-full ${utilizationColor}" style="width: ${track.utilization_percentage}%"></div>
            </div>
        `;
        
        return div;
    }

    updateAlertsDisplay() {
        const container = document.getElementById('criticalAlerts');
        if (!container) return;
        
        container.innerHTML = '';
        
        const criticalAlerts = this.systemData.alerts
            .filter(alert => alert.severity === 'CRITICAL' || alert.severity === 'HIGH')
            .slice(0, 3);
        
        if (criticalAlerts.length === 0) {
            container.innerHTML = '<p class="text-gray-400">No critical alerts</p>';
            return;
        }
        
        criticalAlerts.forEach(alert => {
            const alertElement = this.createAlertCard(alert);
            container.appendChild(alertElement);
        });
    }

    createAlertCard(alert) {
        const div = document.createElement('div');
        const severityClass = `risk-${alert.severity.toLowerCase()}`;
        const icon = this.getAlertIcon(alert.alert_type);
        
        div.className = `${severityClass} glass-card p-4 rounded-lg`;
        div.innerHTML = `
            <div class="flex items-start">
                <div class="p-2 rounded-full bg-opacity-20 mr-3">
                    <i data-feather="${icon}" class="w-5 h-5"></i>
                </div>
                <div>
                    <h3 class="font-bold mb-1">${alert.alert_type.replace('_', ' ')}</h3>
                    <p class="text-sm">${alert.message}</p>
                    <p class="text-xs text-gray-400 mt-2">${this.formatTimestamp(alert.timestamp)}</p>
                </div>
            </div>
        `;
        
        return div;
    }

    async initializeVisualizations() {
        // Initialize network visualization
        if (window.chartManager) {
            await window.chartManager.createNetworkVisualization(
                Array.from(this.systemData.trains.values()),
                Array.from(this.systemData.tracks.values()),
                Array.from(this.systemData.signals.values())
            );
        }
    }

    // Event handlers
    handleTrainUpdate(data) {
        if (data.trains) {
            data.trains.forEach(train => {
                this.systemData.trains.set(train.train_id, train);
            });
            
            this.updateTrainDisplay();
            
            // Update network visualization
            if (window.chartManager) {
                window.chartManager.updateNetworkVisualization(data.trains);
            }
        }
    }

    handleSignalUpdate(data) {
        if (data.signal_id) {
            this.systemData.signals.set(data.signal_id, data);
        }
    }

    handleAlert(data) {
        this.systemData.alerts.unshift(data);
        this.updateAlertsDisplay();
        this.showNotification(data.alert, data.prediction?.risk_level || 'medium');
    }

    handleSystemStatus(data) {
        // Update system status indicators
        console.log('System status update:', data);
    }

    handleEmergency(data) {
        this.showNotification('Emergency procedures activated!', 'critical');
        // Add emergency overlay or mode
    }

    // Navigation
    navigateToPage(page) {
        if (this.currentPage === page) return;
        
        // Update navigation state
        document.querySelectorAll('.nav-item, .mobile-nav-item').forEach(item => {
            item.classList.remove('active');
        });
        
        document.querySelectorAll(`[href="#${page}"]`).forEach(item => {
            item.classList.add('active');
        });
        
        // Update page content
        document.querySelectorAll('.page-content').forEach(content => {
            content.classList.remove('active');
        });
        
        const targetContent = document.getElementById(`${page}-content`);
        if (targetContent) {
            targetContent.classList.add('active');
        }
        
        this.currentPage = page;
        
        // Load page-specific data
        this.loadPageData(page);
    }

    async loadPageData(page) {
        switch (page) {
            case 'analytics':
                await this.loadAnalyticsData();
                break;
            case 'ai-predictions':
                await this.loadPredictionsData();
                break;
            // Add other page-specific data loading
        }
    }

    // Utility methods
    startPeriodicUpdates() {
        this.updateInterval = setInterval(async () => {
            if (!this.isPaused) {
                await this.updateSystemMetrics();
            }
        }, 30000); // Update every 30 seconds
    }

    togglePause() {
        this.isPaused = !this.isPaused;
        const btn = document.getElementById('pauseUpdatesBtn');
        const icon = btn.querySelector('i');
        
        if (this.isPaused) {
            icon.setAttribute('data-feather', 'play');
            this.showInfo('Real-time updates paused');
        } else {
            icon.setAttribute('data-feather', 'pause');
            this.showInfo('Real-time updates resumed');
        }
        
        feather.replace();
    }

    async refreshData() {
        try {
            this.showInfo('Refreshing data...');
            await this.loadInitialData();
            this.showSuccess('Data refreshed');
        } catch (error) {
            this.showError('Failed to refresh data');
        }
    }

    toggleFullscreen() {
        if (!document.fullscreenElement) {
            document.documentElement.requestFullscreen();
        } else {
            document.exitFullscreen();
        }
    }

    async performSearch(query) {
        if (!query.trim()) return;
        
        try {
            const results = await apiService.search(query);
            this.displaySearchResults(results);
        } catch (error) {
            console.error('Search error:', error);
        }
    }

    applyTrackFilter(filter) {
        const cards = document.querySelectorAll('#trackUtilization > div');
        
        cards.forEach(card => {
            const trackId = card.querySelector('p').textContent;
            let show = true;
            
            if (filter === 'main' && !trackId.includes('MAIN')) show = false;
            if (filter === 'loop' && !trackId.includes('LOOP')) show = false;
            
            card.style.display = show ? 'block' : 'none';
        });
    }

    // Notification system
    showNotification(message, type = 'info', duration = 5000) {
        const toast = this.createToast(message, type);
        const container = document.getElementById('toastContainer');
        container.appendChild(toast);
        
        setTimeout(() => {
            if (toast.parentNode) {
                toast.remove();
            }
        }, duration);
    }

    createToast(message, type) {
        const div = document.createElement('div');
        const typeColors = {
            success: 'bg-green-600',
            error: 'bg-red-600',
            warning: 'bg-yellow-600',
            info: 'bg-blue-600',
            critical: 'bg-red-700'
        };
        
        div.className = `${typeColors[type] || typeColors.info} text-white px-4 py-3 rounded-lg shadow-lg max-w-sm`;
        div.innerHTML = `
            <div class="flex items-center">
                <i data-feather="info" class="mr-2"></i>
                <span>${message}</span>
                <button class="ml-2 text-white hover:text-gray-200" onclick="this.parentNode.parentNode.remove()">
                    <i data-feather="x" class="w-4 h-4"></i>
                </button>
            </div>
        `;
        
        feather.replace(div);
        return div;
    }

    showSuccess(message, duration) { this.showNotification(message, 'success', duration); }
    showError(message, duration) { this.showNotification(message, 'error', duration); }
    showWarning(message, duration) { this.showNotification(message, 'warning', duration); }
    showInfo(message, duration) { this.showNotification(message, 'info', duration); }

    // Helper methods
    getTrainTypeIcon(type) {
        const icons = {
            'Express': 'zap',
            'Local': 'users',
            'Freight': 'package',
            'Special': 'star'
        };
        return icons[type] || 'train';
    }

    getTrackTypeIcon(trackId) {
        if (trackId.includes('MAIN')) return 'arrow-right';
        if (trackId.includes('LOOP')) return 'repeat';
        if (trackId.includes('SIDING')) return 'corner-up-right';
        return 'minus';
    }

    getUtilizationColor(percentage) {
        if (percentage > 80) return 'text-red-500';
        if (percentage > 60) return 'text-yellow-500';
        if (percentage > 40) return 'text-blue-500';
        return 'text-green-500';
    }

    getAlertIcon(type) {
        const icons = {
            'COLLISION_RISK': 'alert-triangle',
            'DELAY_WARNING': 'clock',
            'SIGNAL_FAULT': 'traffic-cone',
            'CAPACITY_WARNING': 'alert-circle',
            'SYSTEM_ERROR': 'alert-octagon'
        };
        return icons[type] || 'alert-circle';
    }

    formatTimestamp(timestamp) {
        return new Date(timestamp).toLocaleString();
    }

    async logout() {
        try {
            await apiService.logout();
            localStorage.clear();
            window.location.reload();
        } catch (error) {
            console.error('Logout error:', error);
            window.location.reload();
        }
    }
}

// Initialize application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.railwayApp = new RailwayControlApp();
});

// Handle visibility change for performance optimization
document.addEventListener('visibilitychange', () => {
    if (window.railwayApp) {
        if (document.hidden) {
            window.railwayApp.isPaused = true;
        } else {
            window.railwayApp.isPaused = false;
            window.railwayApp.refreshData();
        }
    }
});