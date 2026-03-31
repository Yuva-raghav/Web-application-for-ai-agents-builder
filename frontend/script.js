const canvasContainer = document.getElementById('canvas-container');
const canvasInner = document.getElementById('canvas-inner');
const nodesLayer = document.getElementById('nodes-layer');
const edgesLayer = document.getElementById('edges-layer');
const paletteItems = document.querySelectorAll('.palette-item');

const runBtn = document.getElementById('run-btn');
const logsContainer = document.getElementById('logs-container');
const finalOutput = document.getElementById('final-output');
const userInput = document.getElementById('user-input');

// Graph State
let nodes = [];
let edges = [];
let nextNodeId = 1;

// Pan/Zoom State
let scale = 1;
let panX = 0;
let panY = 0;
let isPanning = false;
let startPan = { x: 0, y: 0 };

// Dragging state
let isDraggingNode = false;
let draggedNodeEl = null;
let offset = { x: 0, y: 0 };

// Edge drawing state
let isDrawingEdge = false;
let currentEdgeStartNode = null;
let currentTempEdge = null;

// Modal state
const modal = document.getElementById('config-modal');
const labelInput = document.getElementById('node-label-input');
const roleInput = document.getElementById('node-role-input');
let activeSettingsNodeId = null;

// Initialize
initPanZoom();
initDragAndDrop();
initModal();

function updateTransform() {
    canvasInner.style.transform = `translate(${panX}px, ${panY}px) scale(${scale})`;
}

function initPanZoom() {
    canvasContainer.addEventListener('wheel', (e) => {
        if(e.ctrlKey) e.preventDefault();
        
        const zoomIntensity = 0.1;
        const wheel = e.deltaY < 0 ? 1 : -1;
        
        let zoomFactor = Math.exp(wheel * zoomIntensity);
        
        const rect = canvasContainer.getBoundingClientRect();
        const cursorX = e.clientX - rect.left;
        const cursorY = e.clientY - rect.top;
        
        // Calculate point under mouse before zoom
        const xBefore = (cursorX - panX) / scale;
        const yBefore = (cursorY - panY) / scale;
        
        scale *= zoomFactor;
        scale = Math.max(0.2, Math.min(scale, 3.0));
        
        // Re-calculate pan to keep point under mouse
        panX = cursorX - xBefore * scale;
        panY = cursorY - yBefore * scale;
        
        updateTransform();
    }, { passive: false });

    // Panning
    canvasContainer.addEventListener('mousedown', (e) => {
        if (e.target === canvasContainer || e.target === canvasInner || e.target === edgesLayer) {
            isPanning = true;
            startPan = { x: e.clientX - panX, y: e.clientY - panY };
        }
    });

    document.addEventListener('mousemove', (e) => {
        if (isPanning) {
            panX = e.clientX - startPan.x;
            panY = e.clientY - startPan.y;
            updateTransform();
        }
    });

    document.addEventListener('mouseup', () => {
        isPanning = false;
    });
}

function initDragAndDrop() {
    paletteItems.forEach(item => {
        item.addEventListener('dragstart', (e) => {
            e.dataTransfer.setData('type', item.dataset.type);
            if (item.dataset.tool) {
                e.dataTransfer.setData('toolName', item.dataset.tool);
            }
        });
    });

    canvasContainer.addEventListener('dragover', (e) => e.preventDefault());

    canvasContainer.addEventListener('drop', (e) => {
        e.preventDefault();
        const type = e.dataTransfer.getData('type');
        if(!type) return;

        const toolName = e.dataTransfer.getData('toolName');
        const rect = canvasContainer.getBoundingClientRect();
        
        // Convert screen coordinates to canvas inner coordinates
        const x = (e.clientX - rect.left - panX) / scale;
        const y = (e.clientY - rect.top - panY) / scale;

        createNode(type, toolName, x, y);
    });

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
}

function createNode(type, toolName, x, y) {
    const id = 'node_' + nextNodeId++;
    
    let label = type.charAt(0).toUpperCase() + type.slice(1);
    if (type === 'tool' && toolName) label += ` (${toolName})`;

    const nodeData = { 
        id, type, x, y, 
        data: { label, tool_name: toolName || null, role: '' } 
    };
    nodes.push(nodeData);

    const el = document.createElement('div');
    el.className = `canvas-node node-type-${type}`;
    el.id = id;
    el.style.left = `${x}px`;
    el.style.top = `${y}px`;

    let html = `
        <div class="node-header">
            <span>${label}</span>
            <div class="node-btn-group">
                ${type === 'agent' ? `<button class="node-btn" onclick="openSettings('${id}')">⚙️</button>` : ''}
                <button class="node-btn delete-btn" onclick="deleteNode('${id}')">🗑️</button>
            </div>
        </div>
        <div class="node-label" id="label_${id}"></div>
    `;

    if (type !== 'input') html += `<div class="node-port port-in" data-nodeid="${id}" data-porttype="in"></div>`;
    if (type !== 'output') html += `<div class="node-port port-out" data-nodeid="${id}" data-porttype="out"></div>`;

    el.innerHTML = html;

    // Drag node
    el.addEventListener('mousedown', (e) => {
        if (e.target.classList.contains('node-port') || e.target.closest('button')) return;
        isDraggingNode = true;
        draggedNodeEl = el;
        
        const rect = el.getBoundingClientRect();
        // Calculate offset in scalable coordinates
        offset.x = (e.clientX - rect.left) / scale;
        offset.y = (e.clientY - rect.top) / scale;
        el.classList.add('dragging');
    });

    nodesLayer.appendChild(el);

    const ports = el.querySelectorAll('.node-port');
    ports.forEach(port => {
        port.addEventListener('mousedown', (e) => {
            e.stopPropagation(); // prevent panning/dragging
            if (port.dataset.porttype === 'out') {
                isDrawingEdge = true;
                currentEdgeStartNode = id;
                startTempEdge();
                updateTempEdge(e.clientX, e.clientY);
            }
        });
        port.addEventListener('mouseup', (e) => {
            e.stopPropagation();
            if (isDrawingEdge && currentEdgeStartNode && currentEdgeStartNode !== id && port.dataset.porttype === 'in') {
                createEdge(currentEdgeStartNode, id);
            }
        });
    });
}

function handleMouseMove(e) {
    if (isDraggingNode && draggedNodeEl) {
        const rect = canvasContainer.getBoundingClientRect();
        
        // Exact position mapped backward into the scaled layer
        let x = (e.clientX - rect.left - panX) / scale - offset.x;
        let y = (e.clientY - rect.top - panY) / scale - offset.y;
        
        draggedNodeEl.style.left = `${x}px`;
        draggedNodeEl.style.top = `${y}px`;

        const nodeData = nodes.find(n => n.id === draggedNodeEl.id);
        if (nodeData) {
            nodeData.x = x;
            nodeData.y = y;
        }
        redrawEdges();
    } else if (isDrawingEdge && currentTempEdge) {
        updateTempEdge(e.clientX, e.clientY);
    }
}

function handleMouseUp() {
    if (isDraggingNode && draggedNodeEl) {
        isDraggingNode = false;
        draggedNodeEl.classList.remove('dragging');
        draggedNodeEl = null;
    }
    if (isDrawingEdge) {
        isDrawingEdge = false;
        if (currentTempEdge) currentTempEdge.remove();
        currentTempEdge = null;
        currentEdgeStartNode = null;
    }
}

function startTempEdge() {
    currentTempEdge = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    currentTempEdge.classList.add('edge-path');
    currentTempEdge.style.pointerEvents = 'none'; // prevent hover flicker while dragging
    edgesLayer.appendChild(currentTempEdge);
}

function updateTempEdge(screenX, screenY) {
    if(!currentEdgeStartNode || !currentTempEdge) return;
    const rect = canvasContainer.getBoundingClientRect();
    const startNodeEl = document.getElementById(currentEdgeStartNode);
    const startPort = startNodeEl.querySelector('.port-out').getBoundingClientRect();
    
    // Convert to scaled layer logic
    const x1 = (startPort.left + 7 - rect.left - panX) / scale;
    const y1 = (startPort.top + 7 - rect.top - panY) / scale;
    
    const x2 = (screenX - rect.left - panX) / scale;
    const y2 = (screenY - rect.top - panY) / scale;

    updatePath(currentTempEdge, x1, y1, x2, y2);
}

function createEdge(source, target) {
    if (edges.find(e => e.source === source && e.target === target)) return;
    const edgeObj = { source, target };
    edges.push(edgeObj);
    
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.classList.add('edge-path');
    path.dataset.source = source;
    path.dataset.target = target;
    
    // Add delete functionality on click
    path.addEventListener('click', (e) => {
        e.stopPropagation();
        deleteEdge(source, target, path);
    });

    edgesLayer.appendChild(path);
    redrawEdges();
}

function deleteEdge(source, target, pathElement) {
    edges = edges.filter(e => !(e.source === source && e.target === target));
    if (pathElement) pathElement.remove();
}

window.deleteNode = function(nodeId) {
    // 1. Remove node from state
    nodes = nodes.filter(n => n.id !== nodeId);
    
    // 2. Remove node from DOM
    const el = document.getElementById(nodeId);
    if(el) el.remove();

    // 3. Find attached edges, remove them physically and from state
    const edgesToRemove = edges.filter(e => e.source === nodeId || e.target === nodeId);
    edgesToRemove.forEach(e => {
        // Find path mapped to this
        const pathObj = edgesLayer.querySelector(`path[data-source="${e.source}"][data-target="${e.target}"]`);
        deleteEdge(e.source, e.target, pathObj);
    });
}

function redrawEdges() {
    const rect = canvasContainer.getBoundingClientRect();
    const paths = edgesLayer.querySelectorAll('.edge-path');
    paths.forEach(path => {
        if (!path.dataset.source) return; // ignore temp edge
        const sourceNode = document.getElementById(path.dataset.source);
        const targetNode = document.getElementById(path.dataset.target);
        
        if (sourceNode && targetNode) {
            const outPort = sourceNode.querySelector('.port-out').getBoundingClientRect();
            const inPort = targetNode.querySelector('.port-in').getBoundingClientRect();
            
            // Map the screen coords of the ports back to exactly scaled inner canvas coords
            const x1 = (outPort.left + 7 - rect.left - panX) / scale;
            const y1 = (outPort.top + 7 - rect.top - panY) / scale;
            const x2 = (inPort.left + 7 - rect.left - panX) / scale;
            const y2 = (inPort.top + 7 - rect.top - panY) / scale;
            
            updatePath(path, x1, y1, x2, y2);
        }
    });
}

function updatePath(path, x1, y1, x2, y2) {
    // Optional: make curved
    const cpX = (x1 + x2) / 2;
    path.setAttribute('d', `M ${x1} ${y1} C ${cpX} ${y1}, ${cpX} ${y2}, ${x2} ${y2}`);
}

// Modal handling
function initModal() {
    document.getElementById('close-modal-btn').addEventListener('click', closeModal);
    document.getElementById('save-config-btn').addEventListener('click', saveModal);
}

window.openSettings = function(nodeId) {
    activeSettingsNodeId = nodeId;
    const nodeData = nodes.find(n => n.id === nodeId);
    labelInput.value = nodeData.data.label || '';
    roleInput.value = nodeData.data.role || '';
    modal.classList.remove('hidden');
}

function closeModal() {
    modal.classList.add('hidden');
    activeSettingsNodeId = null;
}

function saveModal() {
    if (activeSettingsNodeId) {
        const nodeData = nodes.find(n => n.id === activeSettingsNodeId);
        nodeData.data.label = labelInput.value;
        nodeData.data.role = roleInput.value;
        const el = document.getElementById(activeSettingsNodeId);
        el.querySelector('.node-header span').textContent = labelInput.value;
        
        const labelEl = el.querySelector('.node-label');
        // Preview string limit for the little node view
        let shortRole = roleInput.value;
        if(shortRole.length > 50) shortRole = shortRole.substring(0, 47) + '...';
        labelEl.textContent = shortRole;
    }
    closeModal();
}

// Execution
runBtn.addEventListener('click', async () => {
    const input = userInput.value.trim();
    if (!input) {
        appendLog("> Error: User input is empty.", 'text-danger');
        return;
    }

    const workflow = { nodes, edges };
    
    logsContainer.innerHTML = '';
    finalOutput.innerHTML = '<i>Running AI workflow. Please wait...</i>';
    runBtn.disabled = true;
    appendLog("> Starting workflow execution...");

    try {
        const response = await fetch('http://127.0.0.1:8000/execute-workflow', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ workflow, user_input: input })
        });
        
        const data = await response.json();
        
        if (data.logs) {
            data.logs.forEach(log => appendLog(log));
        }

        if (response.ok) {
            // Render structured markdown output!
            const rawResult = data.result || "Workflow finished without result.";
            finalOutput.innerHTML = marked.parse(rawResult);
        } else {
            console.error(data);
            finalOutput.textContent = `Error: ${data.detail || data.error || 'Server error'}`;
            appendLog("> Execution failed.");
        }
    } catch (e) {
        finalOutput.textContent = `Network Error: Could not connect to backend.`;
        appendLog("> Network error: " + e.message, 'text-danger');
    } finally {
        runBtn.disabled = false;
    }
});

function appendLog(text) {
    const p = document.createElement('p');
    p.textContent = text;
    logsContainer.appendChild(p);
    logsContainer.scrollTop = logsContainer.scrollHeight;
}
