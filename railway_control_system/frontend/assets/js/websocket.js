// WebSocket Manager - Real-time communication with backend
class WebSocketManager {
    constructor() {
        this.ws = null;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        this.isConnecting = false;
        this.userId = this.getUserId();
        this.listeners = new Map();
        this.heartbeatInterval = null;
        this.messageQueue = [];
        
        this.connect();
    }

    getUserId() {
        // Get user ID from localStorage or generate a session ID
        let userId = localStorage.getItem('user_id');
        if (!userId) {
            userId = 'user_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('user_id', userId);
        }
        return userId;
    }

    getWebSocketURL() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        return `${protocol}//${host}/ws/${this.userId}`;
    }

    connect() {
        if (this.isConnecting || (this.ws && this.ws.readyState === WebSocket.CONNECTING)) {
            return;
        }

        this.isConnecting = true;
        
        try {
            this.ws = new WebSocket(this.getWebSocketURL());
            
            this.ws.onopen = (event) => {
                console.log('WebSocket connected');
                this.isConnecting = false;
                this.reconnectAttempts = 0;
                this.updateConnectionStatus('connected');
                
                // Start heartbeat
                this.startHeartbeat();
                
                // Send queued messages
                this.sendQueuedMessages();
                
                // Notify listeners
                this.emit('connected', { timestamp: new Date() });
            };

            this.ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleMessage(data);
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };

            this.ws.onclose = (event) => {
                console.log('WebSocket disconnected:', event.code, event.reason);
                this.isConnecting = false;
                this.updateConnectionStatus('disconnected');
                this.stopHeartbeat();
                
                // Attempt to reconnect
                this.scheduleReconnect();
                
                // Notify listeners
                this.emit('disconnected', { 
                    code: event.code, 
                    reason: event.reason,
                    timestamp: new Date()
                });
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.isConnecting = false;
                this.updateConnectionStatus('error');
                
                // Notify listeners
                this.emit('error', { error, timestamp: new Date() });
            };

        } catch (error) {
            console.error('Error creating WebSocket connection:', error);
            this.isConnecting = false;
            this.scheduleReconnect();
        }
    }

    scheduleReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.log('Max reconnection attempts reached');
            this.updateConnectionStatus('failed');
            return;
        }

        const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts);
        console.log(`Attempting to reconnect in ${delay}ms (attempt ${this.reconnectAttempts + 1})`);
        
        setTimeout(() => {
            this.reconnectAttempts++;
            this.connect();
        }, delay);
    }

    startHeartbeat() {
        this.heartbeatInterval = setInterval(() => {
            if (this.ws && this.ws.readyState === WebSocket.OPEN) {
                this.send({
                    type: 'ping',
                    timestamp: new Date().toISOString()
                });
            }
        }, 30000); // Send ping every 30 seconds
    }

    stopHeartbeat() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
            this.heartbeatInterval = null;
        }
    }

    send(data) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        } else {
            // Queue message for later
            this.messageQueue.push(data);
        }
    }

    sendQueuedMessages() {
        while (this.messageQueue.length > 0) {
            const message = this.messageQueue.shift();
            this.send(message);
        }
    }

    handleMessage(data) {
        const { type, ...payload } = data;
        
        switch (type) {
            case 'pong':
                // Heartbeat response - connection is alive
                break;
                
            case 'train_update':
                this.emit('trainUpdate', payload);
                break;
                
            case 'signal_update':
                this.emit('signalUpdate', payload);
                break;
                
            case 'alert':
            case 'ai_alert':
                this.emit('alert', payload);
                break;
                
            case 'system_status':
                this.emit('systemStatus', payload);
                break;
                
            case 'emergency_activated':
                this.emit('emergency', payload);
                break;
                
            case 'track_utilization':
                this.emit('trackUtilization', payload);
                break;
                
            case 'subscription_confirmed':
                console.log('Subscription confirmed:', payload.stream);
                break;
                
            default:
                console.warn('Unknown message type:', type);
                this.emit('unknown', { type, ...payload });
        }
    }

    // Subscribe to specific data streams
    subscribe(stream) {
        this.send({
            type: 'subscribe',
            stream: stream
        });
    }

    // Event listener management
    on(event, callback) {
        if (!this.listeners.has(event)) {
            this.listeners.set(event, []);
        }
        this.listeners.get(event).push(callback);
    }

    off(event, callback) {
        if (this.listeners.has(event)) {
            const callbacks = this.listeners.get(event);
            const index = callbacks.indexOf(callback);
            if (index > -1) {
                callbacks.splice(index, 1);
            }
        }
    }

    emit(event, data) {
        if (this.listeners.has(event)) {
            this.listeners.get(event).forEach(callback => {
                try {
                    callback(data);
                } catch (error) {
                    console.error(`Error in event listener for ${event}:`, error);
                }
            });
        }
    }

    updateConnectionStatus(status) {
        const indicator = document.getElementById('connectionIndicator');
        const text = document.getElementById('connectionText');
        const container = document.getElementById('connectionStatus');
        
        if (!indicator || !text || !container) return;
        
        container.classList.remove('hidden');
        
        switch (status) {
            case 'connected':
                indicator.className = 'w-3 h-3 rounded-full mr-2 bg-green-500';
                text.textContent = 'Connected';
                // Hide after 3 seconds if connected
                setTimeout(() => container.classList.add('hidden'), 3000);
                break;
            case 'disconnected':
                indicator.className = 'w-3 h-3 rounded-full mr-2 bg-yellow-500';
                text.textContent = 'Disconnected';
                break;
            case 'error':
                indicator.className = 'w-3 h-3 rounded-full mr-2 bg-red-500';
                text.textContent = 'Connection Error';
                break;
            case 'failed':
                indicator.className = 'w-3 h-3 rounded-full mr-2 bg-red-500';
                text.textContent = 'Connection Failed';
                break;
        }
    }

    disconnect() {
        this.stopHeartbeat();
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }
    }

    getConnectionState() {
        if (!this.ws) return 'disconnected';
        
        switch (this.ws.readyState) {
            case WebSocket.CONNECTING:
                return 'connecting';
            case WebSocket.OPEN:
                return 'connected';
            case WebSocket.CLOSING:
                return 'closing';
            case WebSocket.CLOSED:
                return 'closed';
            default:
                return 'unknown';
        }
    }
}

// Global WebSocket manager instance
window.wsManager = new WebSocketManager();

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = WebSocketManager;
}