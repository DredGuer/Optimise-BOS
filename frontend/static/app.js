// BrainStormer OS - Frontend JavaScript
// API Configuration
const API_BASE = window.location.hostname === 'localhost' ? 'http://localhost:8000/api/v1' : '/api/v1';
let API_TOKEN = '';
let currentProject = null;
let agentOn = true;
let projects = [];
let memoryData = [];
let memoryFilter = 'all';
let memorySearch = '';
let memoryProject = '';

// Initialize
async function init() {
    // Load token
    await loadToken();
    
    // Load projects
    await loadProjects();
    
    // Check Ollama
    checkOllama();
    
    // Start clock
    updateClock();
    setInterval(updateClock, 1000);
    
    // Load settings
    loadSettings();
    
    // Initialize API endpoints list
    initAPIEndpoints();
}

// Load API token
async function loadToken() {
    try {
        const response = await fetch('/api/token');
        if (response.ok) {
            const data = await response.json();
            API_TOKEN = data.token;
            document.getElementById('api-token').textContent = API_TOKEN.substring(0, 16) + '...';
        }
    } catch (e) {
        console.log('Using default auth');
    }
}

// API helper
async function apiCall(method, path, body = null) {
    const url = API_BASE + path;
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + API_TOKEN
        }
    };
    
    if (body) {
        options.body = JSON.stringify(body);
    }
    
    try {
        const response = await fetch(url, options);
        
        if (response.status === 401) {
            // Token might be expired, reload
            await loadToken();
            options.headers.Authorization = 'Bearer ' + API_TOKEN;
            return fetch(url, options);
        }
        
        if (!response.ok) {
            const error = await response.text();
            throw new Error(error || 'API error');
        }
        
        if (response.status === 204) {
            return { status: 'ok' };
        }
        
        return await response.json();
    } catch (e) {
        console.error('API call error:', e);
        showError('Erreur de connexion à l\'API: ' + e.message);
        throw e;
    }
}

// Tab management
const TABS = ['new', 'gen', 'res', 'mem', 'api', 'set'];
function showTab(t) {
    TABS.forEach(id => {
        const pn = document.getElementById('pn-' + id);
        const nb = document.getElementById('nb-' + id);
        if (pn) pn.classList.toggle('on', id === t);
        if (nb) nb.classList.toggle('on', id === t);
    });
    
    // Load tab-specific data
    if (t === 'res') {
        if (projects.length > 0) {
            loadProjectResults(projects[0].id);
        }
    } else if (t === 'mem') {
        loadMemory();
    } else if (t === 'gen') {
        loadProjectsForGeneration();
    }
}

// Agent toggle
function toggleAgent() {
    agentOn = !agentOn;
    const dot = document.getElementById('sdot');
    const txt = document.getElementById('stxt');
    const ico = document.getElementById('atico');
    const lbl = document.getElementById('atlbl');
    
    if (agentOn) {
        dot.style.background = 'var(--color-background-success)';
        dot.style.animation = 'pulse 1.8s infinite';
        txt.textContent = 'Agent actif';
        ico.className = 'ti ti-player-pause';
        lbl.textContent = 'Pause';
    } else {
        dot.style.background = 'var(--color-background-warning)';
        dot.style.animation = 'none';
        dot.style.opacity = '1';
        txt.textContent = 'Agent en pause';
        ico.className = 'ti ti-player-play';
        lbl.textContent = 'Reprendre';
    }
}

// Project management
async function loadProjects() {
    try {
        const data = await apiCall('GET', '/projects?limit=100');
        projects = data;
        updateProjectSelectors();
        
    } catch (e) {
        console.log('Error loading projects:', e);
    }
}

async function loadProjectsForGeneration() {
    await loadProjects();
    const select = document.getElementById('gen-proj');
    select.innerHTML = '<option value="">-- Choisir un projet --</option>';
    projects.forEach(p => {
        const option = document.createElement('option');
        option.value = p.id;
        option.textContent = p.title;
        select.appendChild(option);
    });
}

function updateProjectSelectors() {
    const selectors = ['mem-proj'];
    selectors.forEach(id => {
        const select = document.getElementById(id);
        if (select) {
            select.innerHTML = '<option value="">-- Tous --</option>';
            projects.forEach(p => {
                const option = document.createElement('option');
                option.value = p.id;
                option.textContent = p.title;
                select.appendChild(option);
            });
        }
    });
}

// Create project
async function createProject() {
    const title = document.getElementById('ptitle').value;
    const description = document.getElementById('pdesc').value;
    const constraints = document.getElementById('pconstr').value.split('\n').filter(c => c.trim());
    const objectives = document.getElementById('pobj').value.split('\n').filter(o => o.trim());
    const axes = document.getElementById('paxes').value.split(',').map(a => a.trim()).filter(a => a);
    const wildcards = document.getElementById('pwild').value.split(',').map(w => w.trim()).filter(w => w);
    const test_tools = [];
    
    if (document.getElementById('tool-mango').checked) test_tools.push('MangoHud');
    if (document.getElementById('tool-code').checked) test_tools.push('CodeCarbon');
    if (document.getElementById('tool-pytest').checked) test_tools.push('Pytest');
    if (document.getElementById('tool-custom').checked) test_tools.push('Script custom');
    
    // Device connection fields
    const device_type = document.getElementById('device-type')?.value || null;
    const device_host = document.getElementById('device-host')?.value || null;
    const device_port = parseInt(document.getElementById('device-port')?.value) || 22;
    const device_user = document.getElementById('device-user')?.value || null;
    const device_auth = document.getElementById('device-auth')?.value || 'password';
    const device_password = document.getElementById('device-password')?.value || null;
    const device_key_path = document.getElementById('device-key-path')?.value || null;
    
    // Custom commands
    const setup_commands = document.getElementById('setup-commands')?.value.split('\n').filter(c => c.trim()) || [];
    const measure_commands = document.getElementById('measure-commands')?.value.split('\n').filter(c => c.trim()) || [];
    const cleanup_commands = document.getElementById('cleanup-commands')?.value.split('\n').filter(c => c.trim()) || [];
    
    if (!title) {
        showError('Le titre est obligatoire');
        return;
    }
    
    const btn = document.getElementById('btn-create');
    btn.disabled = true;
    btn.innerHTML = '<span class="loading"></span> Création...';
    
    try {
        const data = await apiCall('POST', '/projects', {
            title: title,
            description: description,
            constraints: constraints,
            objectives: objectives,
            axes: axes,
            wildcards: wildcards,
            test_tools: test_tools,
            // Device connection
            device_type: device_type,
            device_host: device_host,
            device_port: device_port,
            device_user: device_user,
            device_auth_type: device_auth,
            device_password: device_password,
            device_key_path: device_key_path,
            // Custom commands
            setup_commands: setup_commands,
            measure_commands: measure_commands,
            cleanup_commands: cleanup_commands
        });
        
        document.getElementById('created-id').textContent = data.id;
        document.getElementById('project-created').style.display = 'block';
        
        // Reload projects
        await loadProjects();
        
        showSuccess('Projet créé avec succès !');
        
    } catch (e) {
        showError('Erreur: ' + e.message);
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<i class="ti ti-rocket" style="font-size:14px;" aria-hidden="true"></i>Créer le projet ↗';
    }
}

// Generate ideas
async function generateIdeas() {
    const projectId = document.getElementById('gen-proj').value;
    const numAxes = parseInt(document.getElementById('gen-axes').value) || 5;
    const numWildcards = parseInt(document.getElementById('gen-wild').value) || 3;
    
    if (!projectId) {
        showError('Veuillez sélectionner un projet');
        return;
    }
    
    document.getElementById('gen-loading').style.display = 'block';
    document.getElementById('gen-error').style.display = 'none';
    document.getElementById('gen-result').style.display = 'none';
    document.getElementById('roadmap-result').style.display = 'none';
    
    try {
        const data = await apiCall('POST', `/projects/${projectId}/ideas?num_axes=${numAxes}&num_wildcards=${numWildcards}`);
        
        displayIdeas(data.axes || [], data.wildcards || []);
        
    } catch (e) {
        document.getElementById('gen-error').textContent = 'Erreur: ' + e.message;
        document.getElementById('gen-error').style.display = 'block';
    } finally {
        document.getElementById('gen-loading').style.display = 'none';
    }
}

function displayIdeas(axes, wildcards) {
    const axesList = document.getElementById('gen-axes-list');
    const wildList = document.getElementById('gen-wild-list');
    
    axesList.innerHTML = '';
    axes.forEach(a => {
        const span = document.createElement('span');
        span.className = 'bd';
        span.style.background = 'var(--color-background-info)';
        span.style.color = 'var(--color-text-info)';
        span.textContent = a;
        axesList.appendChild(span);
    });
    
    wildList.innerHTML = '';
    wildcards.forEach(w => {
        const span = document.createElement('span');
        span.className = 'bd';
        span.style.background = 'var(--color-background-warning)';
        span.style.color = 'var(--color-text-warning)';
        span.textContent = w;
        wildList.appendChild(span);
    });
    
    document.getElementById('gen-result').style.display = 'block';
}

// Generate roadmap
async function generateRoadmap() {
    const projectId = document.getElementById('gen-proj').value;
    
    if (!projectId) {
        showError('Veuillez sélectionner un projet');
        return;
    }
    
    document.getElementById('roadmap-result').style.display = 'none';
    document.getElementById('gen-loading').style.display = 'block';
    
    try {
        const data = await apiCall('POST', `/projects/${projectId}/roadmap?num_steps=10`);
        
        displayRoadmap(data.steps || []);
        
    } catch (e) {
        showError('Erreur: ' + e.message);
    } finally {
        document.getElementById('gen-loading').style.display = 'none';
    }
}

function displayRoadmap(steps) {
    const stepsDiv = document.getElementById('roadmap-steps');
    stepsDiv.innerHTML = '';
    
    steps.forEach((s, i) => {
        const div = document.createElement('div');
        div.style.display = 'flex';
        div.style.alignItems = 'center';
        div.style.gap = '10px';
        div.style.padding = '8px 12px';
        div.style.background = 'var(--color-background-secondary)';
        div.style.borderRadius = 'var(--border-radius-md)';
        
        const num = document.createElement('span');
        num.style.fontSize = '12px';
        num.style.fontWeight = '500';
        num.style.color = 'var(--color-text-tertiary)';
        num.style.minWidth = '18px';
        num.textContent = i + 1;
        
        const label = document.createElement('span');
        label.style.flex = '1';
        label.style.fontSize = '13px';
        label.textContent = s.label;
        
        const type = document.createElement('span');
        type.className = 'bd';
        type.style.background = s.idea_type === 'wildcard' ? 'var(--color-background-warning)' : 'var(--color-background-info)';
        type.style.color = s.idea_type === 'wildcard' ? 'var(--color-text-warning)' : 'var(--color-text-info)';
        type.style.fontSize = '11px';
        type.textContent = s.idea_type;
        
        div.appendChild(num);
        div.appendChild(label);
        div.appendChild(type);
        
        stepsDiv.appendChild(div);
    });
    
    document.getElementById('roadmap-result').style.display = 'block';
}

// Validate roadmap and run tests
async function validateRoadmap() {
    const projectId = document.getElementById('gen-proj').value;
    
    if (!projectId) {
        showError('Veuillez sélectionner un projet');
        return;
    }
    
    // For now, just run tests
    showTab('res');
    currentProject = projectId;
    loadProjectResults(projectId);
    
    // Start tests
    startTests(projectId);
}

// Start tests
async function startTests(projectId) {
    try {
        const data = await apiCall('POST', `/projects/${projectId}/run`);
        
        // Poll for results
        pollResults(projectId);
        
        showSuccess('Tests démarrés !');
        
    } catch (e) {
        showError('Erreur: ' + e.message);
    }
}

// Poll for results
function pollResults(projectId) {
    loadProjectResults(projectId);
    
    // Check if tests are still running
    const interval = setInterval(async () => {
        try {
            const data = await apiCall('GET', `/projects/${projectId}`);
            if (data.status !== 'running') {
                clearInterval(interval);
                loadProjectResults(projectId);
            } else {
                loadProjectResults(projectId);
            }
        } catch (e) {
            clearInterval(interval);
        }
    }, 3000);
}

// Load project results
async function loadProjectResults(projectId) {
    if (!projectId) {
        if (projects.length > 0) {
            projectId = projects[0].id;
        } else {
            return;
        }
    }
    
    currentProject = projectId;
    
    try {
        const data = await apiCall('GET', `/projects/${projectId}/results`);
        
        // Update active project display
        const project = projects.find(p => p.id === projectId);
        if (project) {
            document.getElementById('res-proj-name').textContent = project.title;
            document.getElementById('active-proj').textContent = project.title;
        }
        
        // Update statistics
        const stats = data.statistics || { total: 0, successful: 0, failed: 0 };
        document.getElementById('stat-total').textContent = stats.total;
        document.getElementById('stat-success').textContent = stats.successful;
        document.getElementById('stat-fail').textContent = stats.failed;
        
        // Update best solution
        if (data.best_solution) {
            const best = data.best_solution;
            document.getElementById('stat-best').textContent = `${best.metrics.fps || '—'} FPS · ${best.metrics.autonomie || '—'}`;
        }
        
        // Update table
        const tbody = document.getElementById('res-body');
        tbody.innerHTML = '';
        
        (data.results || []).forEach(r => {
            const tr = document.createElement('tr');
            
            const statusColors = {
                success: 'var(--color-background-success)',
                failure: 'var(--color-background-danger)',
                rejected: 'var(--color-background-warning)',
                pending: 'var(--color-background-secondary)'
            };
            
            const statusLabels = {
                success: 'Optimale',
                failure: 'Échec',
                rejected: 'Rejeté',
                pending: 'En attente'
            };
            
            const statusTextColors = {
                success: 'var(--color-text-success)',
                failure: 'var(--color-text-danger)',
                rejected: 'var(--color-text-warning)',
                pending: 'var(--color-text-secondary)'
            };
            
            tr.innerHTML = `
                <td style="padding:9px 14px;font-size:13px;${r.status === 'success' ? 'font-weight:500;' : ''}">${r.idea}</td>
                <td style="padding:9px 8px;text-align:right;font-size:13px;">${r.metrics.fps || '—'}</td>
                <td style="padding:9px 8px;text-align:right;font-size:13px;">${r.metrics.autonomie || '—'}</td>
                <td style="padding:9px 8px;text-align:right;font-size:13px;">${r.metrics.temperature ? r.metrics.temperature + '°C' : '—'}</td>
                <td style="padding:9px 14px;text-align:center;">
                    <span class="bd" style="background:${statusColors[r.status] || 'var(--color-background-secondary)'};color:${statusTextColors[r.status] || 'var(--color-text-secondary)'};">
                        ${statusLabels[r.status] || r.status}
                    </span>
                </td>
            `;
            
            tbody.appendChild(tr);
        });
        
    } catch (e) {
        console.log('Error loading results:', e);
    }
}

// Memory management
async function loadMemory() {
    const projectId = document.getElementById('mem-proj').value;
    memoryProject = projectId;
    
    try {
        const path = projectId ? `/projects/${projectId}/memory` : '/projects/memory';
        const data = await apiCall('GET', path + '?limit=50');
        memoryData = data.memory || [];
        renderMem();
    } catch (e) {
        console.log('Error loading memory:', e);
    }
}

function setMF(f) {
    memoryFilter = f;
    ['all', 'success', 'failure', 'rejected'].forEach(id => {
        const el = document.getElementById('mf-' + id);
        if (el) el.classList.toggle('on', id === f);
    });
    renderMem();
}

function filterMem() {
    memorySearch = document.getElementById('msearch').value;
    renderMem();
}

function renderMem() {
    const filtered = memoryData.filter(m => {
        if (memoryFilter !== 'all' && m.status !== memoryFilter) return false;
        if (memorySearch && !m.idea.toLowerCase().includes(memorySearch.toLowerCase())) return false;
        return true;
    });
    
    const mlist = document.getElementById('mlist');
    mlist.innerHTML = '';
    
    if (filtered.length === 0) {
        mlist.innerHTML = '<div style="text-align:center;padding:24px;font-size:13px;color:var(--color-text-tertiary);">Aucun résultat</div>';
        return;
    }
    
    const mColors = { success: 'success', failure: 'danger', rejected: 'warning' };
    const mLabels = { success: 'Succès', failure: 'Échec', rejected: 'Rejeté' };
    const mTextColors = { success: 'var(--color-text-success)', failure: 'var(--color-text-danger)', rejected: 'var(--color-text-warning)' };
    
    filtered.forEach(m => {
        const div = document.createElement('div');
        div.style.display = 'flex';
        div.style.alignItems = 'flex-start';
        div.style.gap = '10px';
        div.style.padding = '10px 12px';
        div.style.background = 'var(--color-background-primary)';
        div.style.border = '0.5px solid var(--color-border-tertiary)';
        div.style.borderRadius = 'var(--border-radius-md)';
        
        const span = document.createElement('span');
        span.className = 'bd';
        span.style.background = `var(--color-background-${mColors[m.status] || 'info'})`;
        span.style.color = mTextColors[m.status] || 'var(--color-text-info)';
        span.style.marginTop = '1px';
        span.textContent = mLabels[m.status] || m.status;
        
        const div2 = document.createElement('div');
        div2.style.flex = '1';
        div2.style.minWidth = '0';
        
        const div3 = document.createElement('div');
        div3.style.fontSize = '13px';
        div3.style.fontWeight = '500';
        div3.style.overflow = 'hidden';
        div3.style.textOverflow = 'ellipsis';
        div3.style.whiteSpace = 'nowrap';
        div3.textContent = m.idea;
        
        const div4 = document.createElement('div');
        div4.style.fontSize = '12px';
        div4.style.color = 'var(--color-text-secondary)';
        div4.style.marginTop = '2px';
        div4.textContent = m.failure_details || m.failure_reason || 'Aucun détail';
        
        div2.appendChild(div3);
        div2.appendChild(div4);
        
        const span2 = document.createElement('span');
        span2.style.fontSize = '11px';
        span2.style.color = 'var(--color-text-tertiary)';
        span2.style.whiteSpace = 'nowrap';
        span2.textContent = new Date(m.created_at).toLocaleString('fr-FR');
        
        div.appendChild(span);
        div.appendChild(div2);
        div.appendChild(span2);
        
        mlist.appendChild(div);
    });
}

// Export results
async function exportResults() {
    if (!currentProject) return;
    
    try {
        const data = await apiCall('GET', `/projects/${currentProject}/export?format=markdown`);
        
        // Download
        const blob = new Blob([data.content], { type: 'text/markdown' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `brainstormer_${currentProject}_${new Date().toISOString().split('T')[0]}.md`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        showSuccess('Export effectué avec succès !');
        
    } catch (e) {
        showError('Erreur: ' + e.message);
    }
}

// Copy token
function copyToken() {
    if (!API_TOKEN) return;
    navigator.clipboard.writeText(API_TOKEN);
    showSuccess('Token copié dans le presse-papiers');
}

// Ollama check
async function checkOllama() {
    try {
        const data = await apiCall('GET', '/ollama/health');
        const statusEl = document.getElementById('ollama-status');
        if (data.connected) {
            statusEl.textContent = 'Connecté';
            statusEl.style.color = 'var(--color-text-success)';
        } else {
            statusEl.textContent = 'Non connecté';
            statusEl.style.color = 'var(--color-text-danger)';
        }
    } catch (e) {
        document.getElementById('ollama-status').textContent = 'Erreur';
    }
}

// Settings
function loadSettings() {
    const settings = JSON.parse(localStorage.getItem('brainstormer_settings') || '{}');
    
    if (settings.model) document.getElementById('set-model').value = settings.model;
    if (settings.port) document.getElementById('set-port').value = settings.port;
    if (settings.obsidian) document.getElementById('set-obsidian').value = settings.obsidian;
    if (settings.agent !== undefined) document.getElementById('set-agent').checked = settings.agent;
    if (settings.neo4j !== undefined) document.getElementById('set-neo4j').checked = settings.neo4j;
}

function saveSettings() {
    const settings = {
        model: document.getElementById('set-model').value,
        port: document.getElementById('set-port').value,
        obsidian: document.getElementById('set-obsidian').value,
        agent: document.getElementById('set-agent').checked,
        neo4j: document.getElementById('set-neo4j').checked
    };
    
    localStorage.setItem('brainstormer_settings', JSON.stringify(settings));
    showSuccess('Paramètres sauvegardés');
}

// Initialize API endpoints list
function initAPIEndpoints() {
    const endpoints = [
        { m: 'GET', p: '/health', d: 'Santé de l\'API' },
        { m: 'POST', p: '/projects', d: 'Créer un projet' },
        { m: 'GET', p: '/projects', d: 'Lister les projets' },
        { m: 'GET', p: '/projects/{id}', d: 'Détail d\'un projet' },
        { m: 'POST', p: '/projects/{id}/run', d: 'Lancer les tests' },
        { m: 'POST', p: '/projects/{id}/stop', d: 'Stopper les tests' },
        { m: 'POST', p: '/projects/{id}/resume', d: 'Reprendre les tests' },
        { m: 'GET', p: '/projects/{id}/results', d: 'Récupérer les résultats' },
        { m: 'GET', p: '/projects/{id}/memory', d: 'Consulter la mémoire' },
        { m: 'DELETE', p: '/projects/{id}', d: 'Supprimer un projet' },
        { m: 'POST', p: '/projects/{id}/ideas', d: 'Générer des idées' },
        { m: 'POST', p: '/projects/{id}/roadmap', d: 'Générer une roadmap' },
        { m: 'GET', p: '/token', d: 'Obtenir le token' },
        { m: 'POST', p: '/token/regenerate', d: 'Générer un nouveau token' },
        { m: 'GET', p: '/system/info', d: 'Informations système' },
        { m: 'GET', p: '/ollama/health', d: 'Vérifier Ollama' }
    ];
    
    const mc = { GET: 'success', POST: 'info', DELETE: 'danger', PUT: 'warning' };
    const apil = document.getElementById('apil');
    apil.innerHTML = endpoints.map(e => `
        <div style="display:flex;align-items:center;gap:10px;padding:9px 12px;background:var(--color-background-primary);border:0.5px solid var(--color-border-tertiary);border-radius:var(--border-radius-md);">
            <span class="bd" style="background:var(--color-background-${mc[e.m]||'info'});color:var(--color-text-${mc[e.m]||'info'});min-width:52px;text-align:center;font-family:var(--font-mono);">${e.m}</span>
            <code style="font-family:var(--font-mono);font-size:12px;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">/api/v1${e.p}</code>
            <span style="font-size:12px;color:var(--color-text-secondary);white-space:nowrap;">${e.d}</span>
        </div>
    `).join('');
}

// Utility functions
function showError(message) {
    const errorEl = document.createElement('div');
    errorEl.className = 'error';
    errorEl.textContent = message;
    
    const container = document.querySelector('.pn.on') || document.body;
    if (container.firstChild) {
        container.insertBefore(errorEl, container.firstChild);
    } else {
        container.appendChild(errorEl);
    }
    
    setTimeout(() => errorEl.remove(), 5000);
}

function showSuccess(message) {
    const successEl = document.createElement('div');
    successEl.className = 'success';
    successEl.textContent = message;
    
    const container = document.querySelector('.pn.on') || document.body;
    if (container.firstChild) {
        container.insertBefore(successEl, container.firstChild);
    } else {
        container.appendChild(successEl);
    }
    
    setTimeout(() => successEl.remove(), 5000);
}

function updateClock() {
    document.getElementById('fts').textContent = new Date().toLocaleTimeString('fr-FR');
}

// Load settings for project generation
async function loadProjectForGeneration() {
    // Just ensure projects are loaded
    await loadProjects();
}

// Initialize on page load
window.addEventListener('DOMContentLoaded', () => {
    init();
});
