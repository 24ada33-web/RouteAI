const API_BASE = 'http://127.0.0.1:5000/api';

// State
let network = null;
let graphNodes = new vis.DataSet();
let graphEdges = new vis.DataSet();
let originalEdges = [];

// DOM Elements
const startSelect = document.getElementById('start-node');
const endSelect = document.getElementById('end-node');
const calcBtn = document.getElementById('calculate-btn');
const resultsPanel = document.getElementById('results-panel');
const statusText = document.getElementById('status-text');

// Initialize
async function init() {
    try {
        updateStatus('Loading graph...', 'pulse');
        const response = await fetch(`${API_BASE}/graph`);
        if (!response.ok) throw new Error('Failed to load graph');
        
        const data = await response.json();
        
        // Populate network datasets
        data.nodes.forEach(n => graphNodes.add({ 
            id: n.id, 
            label: n.id.replace('_', ','),
            x: n.x,
            y: n.y,
            color: { background: '#1e293b', border: '#3b82f6' },
            font: { color: '#f8fafc' }
        }));
        
        data.edges.forEach(e => {
            const edgeData = {
                id: e.id,
                from: e.from,
                to: e.to,
                color: { color: 'rgba(148, 163, 184, 0.3)' },
                width: 2,
                arrows: { to: { enabled: true, scaleFactor: 0.5 } }
            };
            graphEdges.add(edgeData);
            originalEdges.push(edgeData);
        });

        // Initialize Select Dropdowns
        data.nodes.forEach(n => {
            const opt1 = new Option(n.id.replace('_', ','), n.id);
            const opt2 = new Option(n.id.replace('_', ','), n.id);
            startSelect.add(opt1);
            endSelect.add(opt2);
        });
        
        // Set default end node to something else
        if (endSelect.options.length > 5) {
            endSelect.selectedIndex = 5;
        }

        drawGraph();
        updateStatus('System Ready', '');
    } catch (err) {
        console.error(err);
        updateStatus('Error connecting to backend', '');
        document.querySelector('.dot').style.backgroundColor = 'var(--danger-color)';
    }
}

function drawGraph() {
    const container = document.getElementById('network-canvas');
    const data = { nodes: graphNodes, edges: graphEdges };
    
    const options = {
        nodes: {
            shape: 'dot',
            size: 16,
            borderWidth: 2,
            shadow: true
        },
        physics: false, // fixed layout based on grid
        interaction: {
            zoomView: true,
            dragView: true,
            hover: true
        }
    };
    
    network = new vis.Network(container, data, options);
}

function updateStatus(text, animationClass) {
    statusText.innerText = text;
    const dot = document.querySelector('.dot');
    if (animationClass) {
        dot.classList.add(animationClass);
    } else {
        dot.classList.remove('pulse');
    }
}

// Calculate Route
calcBtn.addEventListener('click', async () => {
    const start = startSelect.value;
    const end = endSelect.value;
    
    if (start === end) {
        alert("Start and Destination cannot be the same.");
        return;
    }
    
    updateStatus('Calculating AI Optimized Route...', 'pulse');
    calcBtn.disabled = true;
    calcBtn.innerHTML = 'Calculating...';
    
    try {
        const payload = {
            start,
            end,
            time_of_day: parseInt(document.getElementById('time-of-day').value),
            day_of_week: parseInt(document.getElementById('day-of-week').value),
            weather: document.getElementById('weather').value
        };
        
        const response = await fetch(`${API_BASE}/route`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) throw new Error('Failed to calculate route');
        
        const result = await response.json();
        
        displayResults(result);
        visualizeRoutes(result);
        
        updateStatus('Optimization Complete', '');
    } catch (err) {
        console.error(err);
        updateStatus('Error calculating route', '');
    } finally {
        calcBtn.disabled = false;
        calcBtn.innerHTML = '<span>Calculate Routes</span>';
    }
});

function displayResults(data) {
    resultsPanel.classList.remove('hidden');
    
    document.getElementById('static-time').innerText = `${data.static_route.travel_time} mins`;
    document.getElementById('static-dist').innerText = `${data.static_route.distance}`;
    
    document.getElementById('dynamic-time').innerText = `${data.dynamic_route.travel_time} mins`;
    
    const savings = data.static_route.travel_time - data.dynamic_route.travel_time;
    const savingsBox = document.getElementById('savings-box');
    
    if (savings > 0) {
        savingsBox.classList.remove('hidden');
        document.getElementById('time-saved').innerText = `${savings.toFixed(2)} mins!`;
    } else {
        savingsBox.classList.add('hidden');
    }
}

function visualizeRoutes(data) {
    // Reset edges
    graphEdges.update(originalEdges);
    
    // Reset nodes
    const nodeUpdates = graphNodes.get().map(n => ({
        id: n.id,
        color: { background: '#1e293b', border: '#3b82f6' }
    }));
    graphNodes.update(nodeUpdates);

    // Color edges based on current load (simulated traffic)
    const edgeUpdates = [];
    Object.keys(data.edge_loads).forEach(edgeId => {
        const load = data.edge_loads[edgeId];
        let edgeColor = 'rgba(148, 163, 184, 0.2)'; // light gray default
        
        if (load > 0.8) {
            edgeColor = 'rgba(239, 68, 68, 0.4)'; // Red (heavy traffic)
        } else if (load > 0.5) {
            edgeColor = 'rgba(245, 158, 11, 0.4)'; // Orange (moderate)
        }
        
        edgeUpdates.push({
            id: edgeId,
            color: { color: edgeColor }
        });
    });
    
    // Highlight Static Route
    data.static_route.edges.forEach(edgeId => {
        edgeUpdates.push({
            id: edgeId,
            color: { color: '#f59e0b', opacity: 0.8 },
            width: 4
        });
    });
    
    // Highlight Dynamic Route (AI Optimized)
    // Draw this second so it sits on top if they overlap
    data.dynamic_route.edges.forEach(edgeId => {
        edgeUpdates.push({
            id: edgeId,
            color: { color: '#10b981', opacity: 1 },
            width: 6,
            shadow: {
                enabled: true,
                color: 'rgba(16, 185, 129, 0.5)',
                size: 10
            }
        });
    });
    
    graphEdges.update(edgeUpdates);
    
    // Highlight start and end nodes
    graphNodes.update([
        { id: data.dynamic_route.path[0], color: { background: '#10b981', border: '#059669' } },
        { id: data.dynamic_route.path[data.dynamic_route.path.length - 1], color: { background: '#3b82f6', border: '#2563eb' } }
    ]);
}

// Start
init();
