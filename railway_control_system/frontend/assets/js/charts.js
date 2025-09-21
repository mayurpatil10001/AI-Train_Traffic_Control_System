// Chart Manager - Handles all visualizations and chart updates
class ChartManager {
    constructor() {
        this.charts = new Map();
        this.plotlyConfig = {
            displayModeBar: false,
            responsive: true,
            showTips: false
        };
        this.colorScheme = {
            primary: '#00ff88',
            secondary: '#4488ff',
            danger: '#ff4444',
            warning: '#ffaa00',
            background: '#1E1E1E',
            paper: '#2D2D2D'
        };
        this.trackColors = {
            'MAIN_UP': '#00ff88',
            'MAIN_DOWN': '#ff8800',
            'LOOP_1': '#4488ff',
            'LOOP_2': '#ff44aa',
            'SIDING_A': '#ffaa44',
            'SIDING_B': '#aa44ff'
        };
    }

    init() {
        // Set default Plotly configuration
        if (typeof Plotly !== 'undefined') {
            Plotly.setPlotConfig({
                plotlyServerURL: false,
                showTips: false
            });
        }
        
        console.log('Chart Manager initialized');
    }

    // Network Visualization
    async createNetworkVisualization(trains = [], tracks = [], signals = []) {
        const container = document.getElementById('network-visualization');
        if (!container) return;

        const traces = [];
        
        // Add track lines
        tracks.forEach(track => {
            traces.push({
                x: [0, track.length],
                y: [track.y_position, track.y_position],
                mode: 'lines',
                line: {
                    color: this.trackColors[track.track_id] || '#888888',
                    width: 6
                },
                name: track.track_name,
                hoverinfo: 'name',
                showlegend: true,
                legendgroup: 'tracks'
            });
            
            // Add track labels
            traces.push({
                x: [track.length + 5],
                y: [track.y_position],
                mode: 'text',
                text: [track.track_name],
                textposition: 'middle right',
                showlegend: false,
                hoverinfo: 'skip',
                textfont: {
                    color: 'white',
                    size: 10
                }
            });
        });

        // Add signals
        signals.forEach(signal => {
            const track = tracks.find(t => t.track_id === signal.track_id);
            if (!track) return;

            const signalColor = this.getSignalColor(signal.status);
            
            traces.push({
                x: [signal.position],
                y: [track.y_position + 0.1],
                mode: 'markers',
                marker: {
                    color: signalColor,
                    size: 10,
                    symbol: 'diamond',
                    line: {
                        color: 'white',
                        width: 1
                    }
                },
                name: 'Signals',
                hovertext: `${signal.signal_id}: ${signal.status}`,
                showlegend: false,
                legendgroup: 'signals'
            });
        });

        // Add trains
        trains.forEach(train => {
            const track = tracks.find(t => t.track_id === train.track_id);
            if (!track || train.status !== 'Running') return;

            const trainColor = this.getTrainColor(train.train_type);
            const symbol = train.direction === 'UP' ? 'triangle-right' : 'triangle-left';
            
            traces.push({
                x: [train.current_position],
                y: [track.y_position],
                mode: 'markers+text',
                marker: {
                    color: trainColor,
                    size: 16,
                    symbol: symbol,
                    line: {
                        color: 'white',
                        width: 1
                    }
                },
                text: [train.train_id],
                textposition: track.y_position >= 0 ? 'top center' : 'bottom center',
                textfont: {
                    color: 'white',
                    size: 10,
                    family: 'monospace'
                },
                name: `${train.train_id} (${train.train_type})`,
                hovertext: this.createTrainHoverText(train),
                showlegend: false,
                legendgroup: 'trains'
            });
        });

        const layout = {
            title: {
                text: 'Multi-Track Railway Network - Real-time View',
                font: { color: 'white', size: 16 }
            },
            xaxis: {
                title: 'Distance (km)',
                range: [0, 130],
                gridcolor: '#444444',
                tickcolor: 'white',
                tickfont: { color: 'white' },
                titlefont: { color: 'white' }
            },
            yaxis: {
                range: [-1.8, 1.8],
                showticklabels: false,
                showgrid: false,
                zeroline: false
            },
            plot_bgcolor: 'rgba(0,0,0,0)',
            paper_bgcolor: this.colorScheme.paper,
            font: { color: 'white' },
            legend: {
                orientation: 'h',
                y: -0.2,
                font: { color: 'white' }
            },
            margin: { t: 50, b: 60, l: 40, r: 40 },
            hovermode: 'closest'
        };

        await Plotly.newPlot('network-visualization', traces, layout, this.plotlyConfig);
        this.charts.set('network-visualization', { traces, layout });
        
        // Add click handler for train selection
        container.on('plotly_click', (data) => {
            if (data.points && data.points.length > 0) {
                const point = data.points[0];
                if (point.data.name && point.data.name.includes('(')) {
                    const trainId = point.data.name.split(' (')[0];
                    this.onTrainClick(trainId);
                }
            }
        });
    }

    updateNetworkVisualization(trains = []) {
        const container = document.getElementById('network-visualization');
        if (!container || !this.charts.has('network-visualization')) return;

        // Find train traces and update positions
        const currentChart = this.charts.get('network-visualization');
        const updatedTraces = [...currentChart.traces];
        
        // Remove old train traces
        const trainTraceIndices = [];
        updatedTraces.forEach((trace, index) => {
            if (trace.legendgroup === 'trains') {
                trainTraceIndices.push(index);
            }
        });
        
        // Remove in reverse order to maintain