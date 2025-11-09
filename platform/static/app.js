// Global state
let currentUser = null;
let currentMode = null;
let sessionId = null;
let selectedBlueprint = null;
let currentStep = 'basic';
let wizardConfig = {};

const API_BASE = 'http://localhost:8000/api';
const SESSION_STORAGE_KEY = 'aioneks_session';

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    checkSession();
    setupWizardHandlers();
    
    // Check session periodically
    setInterval(checkSessionSilent, 60000); // Check every minute
    
    // Add keyboard support for modals
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            const modal = document.getElementById('blueprints-modal');
            if (modal && modal.classList.contains('active')) {
                closeBlueprintsModal();
            }
        }
    });
});

// Session management
async function checkSession() {
    try {
        // First try to restore from localStorage
        const storedSession = localStorage.getItem(SESSION_STORAGE_KEY);
        if (storedSession) {
            try {
                const sessionData = JSON.parse(storedSession);
                currentUser = sessionData;
                sessionId = sessionData.session_id;
                currentMode = sessionData.user_mode || 'beginner';
            } catch (e) {
                console.error('Error parsing stored session:', e);
                localStorage.removeItem(SESSION_STORAGE_KEY);
            }
        }
        
        // Verify session with backend
        const response = await fetch(`${API_BASE}/auth/session`, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            currentUser = data;
            sessionId = data.session_id;
            currentMode = data.user_mode || 'beginner';
            
            // Store in localStorage
            localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify({
                session_id: data.session_id,
                user_id: data.user_id,
                user_mode: data.user_mode,
                expires_at: data.expires_at,
                aws_account_id: data.aws_account_id
            }));
            
            showAuthenticatedUI();
        } else {
            // Session invalid, clear storage
            localStorage.removeItem(SESSION_STORAGE_KEY);
            showLoginPage();
        }
    } catch (error) {
        console.error('Session check error:', error);
        // If we have stored session, try to use it
        if (currentUser && sessionId) {
            showAuthenticatedUI();
        } else {
            showLoginPage();
        }
    }
}

async function checkSessionSilent() {
    // Silent check - don't redirect if session expires
    try {
        const response = await fetch(`${API_BASE}/auth/session`, {
            credentials: 'include'
        });
        if (response.ok) {
            const data = await response.json();
            currentUser = data;
            sessionId = data.session_id;
            currentMode = data.user_mode || 'beginner';
            
            // Update localStorage
            localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify({
                session_id: data.session_id,
                user_id: data.user_id,
                user_mode: data.user_mode,
                expires_at: data.expires_at,
                aws_account_id: data.aws_account_id
            }));
        }
    } catch (error) {
        // Silent fail
        console.error('Silent session check error:', error);
    }
}

function showLoginPage() {
    document.getElementById('login-page').classList.add('active');
    document.getElementById('dashboard-page').classList.remove('active');
    document.getElementById('deploy-page').classList.remove('active');
    document.getElementById('clusters-page').classList.remove('active');
    
    // Hide navigation links
    document.getElementById('nav-dashboard').style.display = 'none';
    document.getElementById('nav-deploy').style.display = 'none';
    document.getElementById('nav-clusters').style.display = 'none';
    document.getElementById('logout-btn').style.display = 'none';
    document.getElementById('user-info').textContent = '';
    
    // Clear form
    document.getElementById('login-form').reset();
    document.getElementById('login-form').style.display = 'none';
    document.querySelectorAll('.mode-card').forEach(card => {
        card.style.borderColor = '';
    });
}

function showAuthenticatedUI() {
    document.getElementById('login-page').classList.remove('active');
    
    if (currentUser) {
        const userDisplay = currentUser.aws_account_id 
            ? `${currentUser.user_id}:${currentUser.aws_account_id}`
            : currentUser.user_id;
        document.getElementById('user-info').textContent = `User: ${userDisplay}`;
    }
    
    // Show navigation links
    document.getElementById('nav-dashboard').style.display = 'inline-block';
    document.getElementById('nav-deploy').style.display = 'inline-block';
    document.getElementById('nav-clusters').style.display = 'inline-block';
    document.getElementById('logout-btn').style.display = 'inline-block';
    
    // Show dashboard by default if no page is active
    const activePage = document.querySelector('.page.active');
    if (!activePage || activePage.id === 'login-page') {
        showPage('dashboard');
    }
}

function selectMode(mode) {
    currentMode = mode;
    document.getElementById('login-form').style.display = 'block';
    document.querySelectorAll('.mode-card').forEach(card => {
        card.style.borderColor = '';
    });
    event.currentTarget.style.borderColor = 'var(--primary-color)';
}

// Navigation
function showPage(pageName) {
    // Check session before showing page
    if (pageName !== 'login' && (!currentUser || !sessionId)) {
        checkSession().then(() => {
            if (currentUser && sessionId) {
                showPageInternal(pageName);
            } else {
                showLoginPage();
            }
        });
        return;
    }
    
    showPageInternal(pageName);
}

function showPageInternal(pageName) {
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    
    // Update active nav link
    document.querySelectorAll('.nav-links a').forEach(link => {
        link.classList.remove('active');
    });
    const navLink = document.getElementById(`nav-${pageName}`);
    if (navLink) {
        navLink.classList.add('active');
    }
    
    const targetPage = document.getElementById(`${pageName}-page`);
    if (targetPage) {
        targetPage.classList.add('active');
    }
    
    if (pageName === 'dashboard') {
        loadDashboard();
    } else if (pageName === 'clusters') {
        loadClusters();
    } else if (pageName === 'deploy') {
        loadDeployPage();
    }
}

// Login
document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const accessKey = document.getElementById('access-key').value;
    const secretKey = document.getElementById('secret-key').value;
    const sessionToken = document.getElementById('session-token').value;
    
    try {
        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                access_key_id: accessKey,
                secret_access_key: secretKey,
                session_token: sessionToken || null,
                user_mode: currentMode
            }),
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            sessionId = data.session_id;
            currentUser = data;
            currentMode = data.user_mode || currentMode || 'beginner';
            
            // Store in localStorage
            localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify({
                session_id: data.session_id,
                user_id: data.user_id,
                user_mode: currentMode,
                expires_at: data.expires_at,
                aws_account_id: data.aws_account_id
            }));
            
            // Clear form
            document.getElementById('login-form').reset();
            document.getElementById('login-form').style.display = 'none';
            
            showAuthenticatedUI();
        } else {
            const error = await response.json();
            showError('login-error', error.detail || 'Login failed');
        }
    } catch (error) {
        showError('login-error', 'Network error: ' + error.message);
    }
});

async function logout() {
    try {
        await fetch(`${API_BASE}/auth/logout`, {
            method: 'POST',
            credentials: 'include'
        });
    } catch (error) {
        console.error('Logout error:', error);
    }
    
    // Clear all session data
    sessionId = null;
    currentUser = null;
    currentMode = null;
    localStorage.removeItem(SESSION_STORAGE_KEY);
    
    showLoginPage();
}

// Dashboard
async function loadDashboard() {
    // Show loading state
    document.getElementById('clusters-count').textContent = '...';
    document.getElementById('blueprints-count').textContent = '...';
    document.getElementById('deployments-count').textContent = '...';
    
    try {
        const [clustersRes, blueprintsRes, deploymentsRes] = await Promise.all([
            fetch(`${API_BASE}/clusters/`, { credentials: 'include' }).catch(e => ({ ok: false, error: e })),
            fetch(`${API_BASE}/blueprints/`, { credentials: 'include' }).catch(e => ({ ok: false, error: e })),
            fetch(`${API_BASE}/deployments/`, { credentials: 'include' }).catch(e => ({ ok: false, error: e }))
        ]);
        
        if (clustersRes.ok) {
            try {
                const clusters = await clustersRes.json();
                document.getElementById('clusters-count').textContent = clusters.clusters?.length || 0;
            } catch (e) {
                console.error('Error parsing clusters:', e);
                document.getElementById('clusters-count').textContent = '0';
            }
        } else {
            console.error('Clusters API error:', clustersRes.error || 'Unknown error');
            document.getElementById('clusters-count').textContent = '0';
        }
        
        if (blueprintsRes.ok) {
            try {
                const blueprints = await blueprintsRes.json();
                document.getElementById('blueprints-count').textContent = blueprints.length || 0;
            } catch (e) {
                console.error('Error parsing blueprints:', e);
                document.getElementById('blueprints-count').textContent = '0';
            }
        } else {
            console.error('Blueprints API error:', blueprintsRes.error || 'Unknown error');
            document.getElementById('blueprints-count').textContent = '0';
        }
        
        if (deploymentsRes.ok) {
            try {
                const deployments = await deploymentsRes.json();
                document.getElementById('deployments-count').textContent = deployments.length || 0;
            } catch (e) {
                console.error('Error parsing deployments:', e);
                document.getElementById('deployments-count').textContent = '0';
            }
        } else {
            console.error('Deployments API error:', deploymentsRes.error || 'Unknown error');
            document.getElementById('deployments-count').textContent = '0';
        }
    } catch (error) {
        console.error('Dashboard load error:', error);
        // Set defaults on error
        document.getElementById('clusters-count').textContent = '0';
        document.getElementById('blueprints-count').textContent = '0';
        document.getElementById('deployments-count').textContent = '0';
    }
}

// Wizard Functions
// Tag Manager State
let tags = {}; // { key: value }

// Required tags for SCP
const REQUIRED_TAGS = ['project', 'owner'];

function setupWizardHandlers() {
    // Handle form changes to update navigation status
    document.querySelectorAll('#config-view input, #config-view select').forEach(input => {
        input.addEventListener('change', () => {
            updateWizardStatus();
        });
    });
    
    // Tag input keyboard handlers
    const tagKeyInput = document.getElementById('tag-key-input');
    const tagValueInput = document.getElementById('tag-value-input');
    
    if (tagKeyInput && tagValueInput) {
        tagKeyInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                tagValueInput.focus();
            }
        });
        
        tagValueInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                addTag();
            }
        });
    }
}

// Tag Manager Functions
function renderTags() {
    const tagList = document.getElementById('tag-list');
    if (!tagList) return;
    
    tagList.innerHTML = '';
    
    Object.entries(tags).forEach(([key, value]) => {
        const isRequired = REQUIRED_TAGS.includes(key.toLowerCase());
        const tagItem = document.createElement('div');
        tagItem.className = `tag-item ${isRequired ? 'required' : ''}`;
        tagItem.dataset.tagKey = key;
        
        tagItem.innerHTML = `
            <span class="tag-key">${escapeHtml(key)}</span>
            <span class="tag-separator">=</span>
            <span class="tag-value" title="${escapeHtml(value)}">${escapeHtml(value)}</span>
            <button type="button" class="tag-edit-btn" onclick="editTag('${escapeHtml(key)}')" title="Edit tag">✏️</button>
            ${!isRequired ? `<button type="button" class="tag-remove-btn" onclick="removeTag('${escapeHtml(key)}')" title="Remove tag">×</button>` : ''}
        `;
        
        tagList.appendChild(tagItem);
    });
}

function addTag() {
    const keyInput = document.getElementById('tag-key-input');
    const valueInput = document.getElementById('tag-value-input');
    
    if (!keyInput || !valueInput) return;
    
    const key = keyInput.value.trim();
    const value = valueInput.value.trim();
    
    if (!key) {
        alert('Please enter a tag key');
        keyInput.focus();
        return;
    }
    
    if (!value) {
        alert('Please enter a tag value');
        valueInput.focus();
        return;
    }
    
    // Validate key format (AWS tag key requirements)
    if (key.length > 128) {
        alert('Tag key must be 128 characters or less');
        return;
    }
    
    // Validate value format (AWS tag value requirements)
    if (value.length > 256) {
        alert('Tag value must be 256 characters or less');
        return;
    }
    
    // Check if key already exists
    if (tags[key]) {
        if (confirm(`Tag "${key}" already exists. Do you want to update it?`)) {
            tags[key] = value;
        } else {
            return;
        }
    } else {
        tags[key] = value;
    }
    
    // Clear inputs
    keyInput.value = '';
    valueInput.value = '';
    keyInput.focus();
    
    renderTags();
    updateWizardStatus();
}

function addPresetTag(key, value = '') {
    const keyInput = document.getElementById('tag-key-input');
    const valueInput = document.getElementById('tag-value-input');
    
    if (!keyInput || !valueInput) return;
    
    keyInput.value = key;
    valueInput.value = value;
    valueInput.focus();
    
    // If value is empty, prompt user to enter it
    if (!value) {
        valueInput.placeholder = `Enter ${key} value`;
    } else {
        addTag();
    }
}

function removeTag(key) {
    if (REQUIRED_TAGS.includes(key.toLowerCase())) {
        alert(`Cannot remove required tag "${key}". This tag is required by AWS SCP.`);
        return;
    }
    
    if (confirm(`Remove tag "${key}"?`)) {
        delete tags[key];
        renderTags();
        updateWizardStatus();
    }
}

function editTag(key) {
    const currentValue = tags[key];
    if (!currentValue) return;
    
    const tagItem = document.querySelector(`.tag-item[data-tag-key="${escapeHtml(key)}"]`);
    if (!tagItem) return;
    
    const isRequired = REQUIRED_TAGS.includes(key.toLowerCase());
    
    tagItem.innerHTML = `
        <span class="tag-key">${escapeHtml(key)}</span>
        <span class="tag-separator">=</span>
        <input type="text" class="tag-edit-value" value="${escapeHtml(currentValue)}" onkeypress="if(event.key==='Enter') saveTagEdit('${escapeHtml(key)}', this.value)">
        <button type="button" class="tag-edit-btn" onclick="saveTagEdit('${escapeHtml(key)}', this.previousElementSibling.value)">✓</button>
        <button type="button" class="tag-remove-btn" onclick="cancelTagEdit('${escapeHtml(key)}')">×</button>
    `;
    
    const input = tagItem.querySelector('.tag-edit-value');
    if (input) {
        input.focus();
        input.select();
    }
}

function saveTagEdit(key, newValue) {
    newValue = newValue.trim();
    if (!newValue) {
        alert('Tag value cannot be empty');
        cancelTagEdit(key);
        return;
    }
    
    if (newValue.length > 256) {
        alert('Tag value must be 256 characters or less');
        cancelTagEdit(key);
        return;
    }
    
    tags[key] = newValue;
    renderTags();
    updateWizardStatus();
}

function cancelTagEdit(key) {
    renderTags();
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Initialize tags when showing security step
function showWizardStep(step) {
    currentStep = step;
    
    // Update navigation
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.remove('active');
        if (item.dataset.step === step) {
            item.classList.add('active');
        }
    });
    
    // Update step title
    const stepTitles = {
        'basic': 'Basic Configuration',
        'network': 'Network Configuration',
        'security': 'Security Configuration',
        'infrastructure': 'Infrastructure Components',
        'ml-workloads': 'ML Workloads',
        'advanced': 'Advanced Configuration',
        'review': 'Review & Deploy'
    };
    document.getElementById('step-title').textContent = stepTitles[step] || step;
    
    // Show/hide steps
    document.querySelectorAll('.wizard-step').forEach(stepEl => {
        stepEl.style.display = 'none';
    });
    
    if (step === 'review') {
        showReviewStep();
    } else if (document.getElementById(`step-${step}`)) {
        document.getElementById(`step-${step}`).style.display = 'block';
        updateGuidance(step);
        
        // Initialize tag manager when showing security step
        if (step === 'security') {
            renderTags();
        }
    }
}

function loadDeployPage() {
    document.getElementById('mode-indicator').textContent = `Mode: ${currentMode === 'beginner' ? 'Beginner' : 'Expert'}`;
    document.getElementById('sidebar-cluster-name').textContent = 'CLUSTER NAME:';
    
    // Show selection view first
    document.getElementById('selection-view').classList.add('active');
    document.getElementById('config-view').classList.remove('active');
    
    if (currentMode === 'beginner') {
        document.getElementById('beginner-selection').style.display = 'block';
        document.getElementById('expert-selection').style.display = 'none';
        loadTemplates();
    } else {
        document.getElementById('beginner-selection').style.display = 'none';
        document.getElementById('expert-selection').style.display = 'block';
        loadBlueprints();
    }
    
    // Reset wizard
    currentStep = 'basic';
    wizardConfig = {};
    showWizardStep('basic');
}

function updateGuidance(step) {
    const guidance = {
        'basic': {
            title: 'Cluster Name',
            text: 'Specify the cluster naming convention. The cluster name will be used to identify your EKS cluster and associated resources. It should be unique within your AWS account.',
            details: '<ul><li>Use lowercase letters, numbers, and hyphens</li><li>Must be at least 3 characters long</li><li>Will be used for resource naming</li></ul>'
        },
        'network': {
            title: 'Network Configuration',
            text: 'Configure VPC, subnets, and availability zones for your cluster. For production, use multiple AZs for high availability.',
            details: '<ul><li>VPC CIDR should match AZ count</li><li>Multiple AZs provide better availability</li><li>Single NAT Gateway reduces costs for dev/test</li></ul>'
        },
        'security': {
            title: 'Security Configuration & Tags',
            text: 'Configure required tags for SCP compliance and security settings. The "project" and "owner" tags are mandatory for all resources in your AWS account.',
            details: '<ul><li><strong>Required Tags:</strong> project and owner tags are mandatory (enforced by AWS SCP)</li><li>Additional tags can be added for cost tracking and organization</li><li>All tags will be applied to all resources created</li><li>Security groups control network access to your cluster</li></ul>'
        },
        'infrastructure': {
            title: 'Infrastructure Components',
            text: 'Select which infrastructure components to deploy. JupyterHub provides notebook environments, MLflow tracks models, and Ray enables distributed computing.',
            details: '<ul><li>JupyterHub: Interactive notebook environment</li><li>MLflow: Model registry and experiment tracking</li><li>KubeRay: Distributed computing framework</li><li>Argo Workflows: Workflow orchestration</li></ul>'
        },
        'ml-workloads': {
            title: 'ML Workloads',
            text: 'Configure machine learning workloads. Choose between inference, training, or both based on your needs.',
            details: '<ul><li>Inference: Deploy models for serving predictions</li><li>Training: Train and fine-tune models</li><li>Both: Complete ML lifecycle support</li></ul>'
        },
        'advanced': {
            title: 'Advanced Configuration',
            text: 'Advanced settings for cluster management, monitoring, and storage. These are optional but recommended for production.',
            details: '<ul><li>Karpenter: Automatic node scaling</li><li>Prometheus: Metrics and monitoring</li><li>S3 Storage: Model artifact storage</li></ul>'
        },
        'review': {
            title: 'Review & Deploy',
            text: 'Review your configuration before deploying. Once deployed, resources will be created in your AWS account.',
            details: '<ul><li>Verify all settings are correct</li><li>Check estimated costs</li><li>Deployment takes 15-20 minutes</li></ul>'
        }
    };
    
    const info = guidance[step] || guidance['basic'];
    document.getElementById('guidance-title').textContent = info.title;
    document.getElementById('guidance-text').textContent = info.text;
    document.getElementById('guidance-details').innerHTML = info.details;
}

function showGuidanceTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.guidance-tab').forEach(t => {
        t.classList.remove('active');
        t.style.display = 'none';
    });
    
    if (tab === 'guidance') {
        const guidanceBtn = document.querySelector('.tab-btn:first-child');
        const guidanceTab = document.getElementById('guidance-tab');
        if (guidanceBtn) guidanceBtn.classList.add('active');
        if (guidanceTab) {
            guidanceTab.classList.add('active');
            guidanceTab.style.display = 'block';
        }
    } else {
        const previewBtn = document.querySelector('.tab-btn:last-child');
        const previewTab = document.getElementById('preview-tab');
        if (previewBtn) previewBtn.classList.add('active');
        if (previewTab) {
            previewTab.classList.add('active');
            previewTab.style.display = 'block';
        }
        
        // Always load preview when tab is clicked (refresh it)
        // Use setTimeout to ensure tab is visible first
        setTimeout(() => {
            showTerraformPreview();
        }, 50);
    }
}

function updateWizardStatus() {
    // Update navigation status indicators based on form completion
    const steps = ['basic', 'network', 'security', 'infrastructure', 'ml-workloads', 'advanced'];
    steps.forEach(step => {
        const statusEl = document.getElementById(`status-${step}`);
        if (statusEl) {
            const form = document.getElementById(`form-${step}`);
            if (form) {
                const requiredFields = form.querySelectorAll('[required]');
                const filledFields = Array.from(requiredFields).filter(f => f.value);
                if (filledFields.length === requiredFields.length && requiredFields.length > 0) {
                    statusEl.className = 'nav-status completed';
                } else if (filledFields.length > 0) {
                    statusEl.className = 'nav-status pending';
                    statusEl.setAttribute('data-count', requiredFields.length - filledFields.length);
                }
            }
        }
    });
}

async function loadTemplates() {
    try {
        const response = await fetch(`${API_BASE}/blueprints/templates/one-click`, {
            credentials: 'include'
        });
        if (response.ok) {
            const templates = await response.json();
            const gallery = document.getElementById('template-gallery');
            gallery.innerHTML = templates.map(template => `
                <div class="template-card" onclick="selectTemplate('${template.metadata.id}')">
                    <h4>${template.metadata.name}</h4>
                    <p>${template.metadata.description}</p>
                    <span class="badge">One-Click</span>
                </div>
            `).join('');
        }
    } catch (error) {
        console.error('Templates load error:', error);
    }
}

async function loadBlueprints() {
    try {
        const response = await fetch(`${API_BASE}/blueprints/`, {
            credentials: 'include'
        });
        if (response.ok) {
            const blueprints = await response.json();
            const list = document.getElementById('blueprint-list');
            if (list) {
                list.innerHTML = blueprints.map(bp => `
                    <div class="blueprint-item" onclick="selectBlueprint('${bp.metadata.id}')">
                        <h4>${bp.metadata.name}</h4>
                        <p>${bp.metadata.description}</p>
                        <small>Type: ${bp.metadata.type}</small>
                    </div>
                `).join('');
            }
            return blueprints;
        }
    } catch (error) {
        console.error('Blueprints load error:', error);
    }
    return [];
}

async function showBlueprintsModal() {
    const modal = document.getElementById('blueprints-modal');
    const modalList = document.getElementById('blueprints-modal-list');
    
    if (!modal || !modalList) {
        // Fallback: navigate to deploy page
        showPage('deploy');
        return;
    }
    
    // Show modal
    modal.style.display = 'flex';
    modal.classList.add('active');
    modalList.innerHTML = '<p>Loading blueprints...</p>';
    
    try {
        const response = await fetch(`${API_BASE}/blueprints/`, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const blueprints = await response.json();
            
            if (blueprints.length === 0) {
                modalList.innerHTML = '<p>No blueprints available.</p>';
                return;
            }
            
            // Group blueprints by type
            const grouped = {};
            blueprints.forEach(bp => {
                const type = bp.metadata?.type || 'other';
                if (!grouped[type]) {
                    grouped[type] = [];
                }
                grouped[type].push(bp);
            });
            
            // Render blueprints
            let html = '';
            for (const [type, bpList] of Object.entries(grouped)) {
                html += `<div class="blueprint-group">
                    <h4 class="blueprint-group-title">${type.charAt(0).toUpperCase() + type.slice(1)} Blueprints</h4>
                    <div class="blueprint-grid">`;
                
                bpList.forEach(bp => {
                    const id = bp.metadata?.id || bp.id || '';
                    const name = bp.metadata?.name || bp.name || 'Unnamed Blueprint';
                    const desc = bp.metadata?.description || bp.description || 'No description available';
                    const bpType = bp.metadata?.type || type;
                    
                    html += `
                        <div class="blueprint-card" onclick="selectBlueprintFromModal('${id}')">
                            <h5>${name}</h5>
                            <p>${desc}</p>
                            <div class="blueprint-card-footer">
                                <span class="blueprint-badge">${bpType}</span>
                                <button class="btn-primary btn-sm">Select</button>
                            </div>
                        </div>
                    `;
                });
                
                html += `</div></div>`;
            }
            
            modalList.innerHTML = html;
        } else {
            modalList.innerHTML = '<p class="error-message">Error loading blueprints. Please try again.</p>';
        }
    } catch (error) {
        console.error('Error loading blueprints:', error);
        modalList.innerHTML = '<p class="error-message">Failed to load blueprints. Please check your connection.</p>';
    }
}

function closeBlueprintsModal() {
    const modal = document.getElementById('blueprints-modal');
    if (modal) {
        modal.style.display = 'none';
        modal.classList.remove('active');
    }
}

function selectBlueprintFromModal(blueprintId) {
    closeBlueprintsModal();
    selectedBlueprint = blueprintId;
    showPage('deploy');
    // Wait a bit for the page to render, then select the blueprint
    setTimeout(() => {
        selectBlueprint(blueprintId);
    }, 100);
}

function selectTemplate(templateId) {
    selectBlueprint(templateId);
}

function selectBlueprint(blueprintId) {
    selectedBlueprint = blueprintId;
    document.getElementById('selection-view').classList.remove('active');
    document.getElementById('config-view').classList.add('active');
    document.getElementById('sidebar-cluster-name').textContent = `CLUSTER NAME: ${blueprintId}`;
    showWizardStep('basic');
    loadBlueprintParameters(blueprintId);
}

async function loadBlueprintParameters(blueprintId) {
    try {
        const response = await fetch(`${API_BASE}/config/${blueprintId}/parameters?user_mode=${currentMode}`, {
            credentials: 'include'
        });
        if (response.ok) {
            const params = await response.json();
            // Populate forms with parameters
            populateWizardForms(params);
        }
    } catch (error) {
        console.error('Parameters load error:', error);
    }
}

function populateWizardForms(params) {
    // This would populate the wizard forms based on blueprint parameters
    // For now, we use the static forms in HTML
}

function showReviewStep() {
    document.getElementById('step-review').style.display = 'block';
    
    // Collect all form values
    const summary = {
        'Cluster Name': document.getElementById('config-cluster_name')?.value?.trim() || 'Not set',
        'Region': document.getElementById('config-region')?.value || 'Not set',
        'EKS Version': document.getElementById('config-eks_cluster_version')?.value || 'Not set',
        'Blueprint': selectedBlueprint || 'Not selected'
    };
    
    // Check required tags
    const hasProject = tags.project || tags.Project || Object.keys(tags).some(k => k.toLowerCase() === 'project');
    const hasOwner = tags.owner || tags.Owner || Object.keys(tags).some(k => k.toLowerCase() === 'owner');
    
    summary['Project Tag'] = hasProject ? (tags.project || tags.Project || Object.entries(tags).find(([k]) => k.toLowerCase() === 'project')?.[1] || 'Set') : 'Not set ⚠️';
    summary['Owner Tag'] = hasOwner ? (tags.owner || tags.Owner || Object.entries(tags).find(([k]) => k.toLowerCase() === 'owner')?.[1] || 'Set') : 'Not set ⚠️';
    
    // Add other tags
    const otherTags = Object.entries(tags).filter(([k]) => 
        k.toLowerCase() !== 'project' && k.toLowerCase() !== 'owner'
    );
    if (otherTags.length > 0) {
        summary['Additional Tags'] = `${otherTags.length} tag(s)`;
    }
    
    const summaryHtml = Object.entries(summary).map(([key, value]) => {
        const isTag = key.includes('Tag');
        const isMissing = value.includes('Not set');
        return `
        <div class="review-item ${isMissing ? 'review-item-warning' : ''}">
            <span class="review-item-label">${key}:</span>
            <span class="review-item-value">${value}</span>
        </div>
    `;
    }).join('');
    
    // Add tags list
    const tagsListHtml = Object.keys(tags).length > 0 ? `
        <div class="review-item">
            <span class="review-item-label">All Tags:</span>
            <div style="margin-top: 0.5rem; display: flex; flex-wrap: wrap; gap: 0.5rem;">
                ${Object.entries(tags).map(([k, v]) => {
                    const isRequired = REQUIRED_TAGS.includes(k.toLowerCase());
                    return `<span class="tag-item ${isRequired ? 'required' : ''}" style="font-size: 0.75rem;">${escapeHtml(k)}=${escapeHtml(v)}</span>`;
                }).join('')}
            </div>
        </div>
    ` : '';
    
    document.getElementById('review-summary').innerHTML = summaryHtml + tagsListHtml;
    updateGuidance('review');
    
    // Auto-load Terraform preview when review step is shown (if preview tab is active)
    setTimeout(() => {
        const previewTab = document.getElementById('preview-tab');
        if (previewTab && previewTab.classList.contains('active')) {
            showTerraformPreview();
        }
    }, 100);
}

function showTerraformPreviewAndTab() {
    // Switch to preview tab first - it will auto-load the preview
    showGuidanceTab('preview');
}

async function showTerraformPreview() {
    const previewElement = document.getElementById('terraform-preview-content');
    
    if (!previewElement) {
        console.error('Terraform preview element not found');
        alert('Error: Preview element not found. Please refresh the page.');
        return;
    }
    
    // Ensure preview tab is visible
    const previewTab = document.getElementById('preview-tab');
    if (previewTab) {
        previewTab.style.display = 'block';
    }
    
    // Show loading state
    previewElement.textContent = 'Loading Terraform preview...';
    
    // Collect configuration
    const config = collectWizardConfig();
    
    console.log('Generating preview with config:', {
        blueprint_id: selectedBlueprint,
        cluster_name: config.cluster_name,
        tags: config.tags
    });
    
    // Validate we have a blueprint selected
    if (!selectedBlueprint) {
        previewElement.textContent = 'Error: No blueprint selected. Please select a blueprint first.';
        return;
    }
    
    // Validate required tags
    const hasProject = tags.project || tags.Project || Object.keys(tags).some(k => k.toLowerCase() === 'project');
    const hasOwner = tags.owner || tags.Owner || Object.keys(tags).some(k => k.toLowerCase() === 'owner');
    
    if (!hasProject || !hasOwner) {
        previewElement.textContent = 'Error: Required tags are missing!\n\nPlease add both "project" and "owner" tags in the Security Configuration step.\n\nThese tags are required by AWS SCP to create resources.';
        return;
    }
    
    try {
        const requestBody = {
            blueprint_id: selectedBlueprint,
            user_input: config,
            user_mode: currentMode
        };
        
        console.log('Sending preview request:', requestBody);
        
        const response = await fetch(`${API_BASE}/config/build`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestBody),
            credentials: 'include'
        });
        
        console.log('Preview response status:', response.status);
        
        if (response.ok) {
            const result = await response.json();
            console.log('Preview result:', result);
            
            if (result.terraform_preview) {
                previewElement.textContent = result.terraform_preview;
                console.log('Preview loaded successfully, length:', result.terraform_preview.length);
            } else {
                previewElement.textContent = 'Error: No preview data returned from server.\n\nResponse keys: ' + Object.keys(result).join(', ');
                console.error('No terraform_preview in result:', result);
            }
        } else {
            const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
            const errorMsg = error.detail || 'Unknown error';
            previewElement.textContent = `Error generating preview: ${errorMsg}\n\nPlease check your configuration and try again.\n\nStatus: ${response.status} ${response.statusText}`;
            console.error('Preview API error:', error, 'Status:', response.status);
        }
    } catch (error) {
        console.error('Preview error:', error);
        previewElement.textContent = `Error: Failed to generate preview.\n\n${error.message}\n\nPlease check your network connection and try again.\n\nCheck browser console for details.`;
    }
}

function collectWizardConfig() {
    // Tags are collected from the tag manager (global tags object)
    const clusterNameInput = document.getElementById('config-cluster_name')?.value?.trim();
    const clusterName = clusterNameInput || `${selectedBlueprint}-cluster`;
    
    const config = {
        blueprint_id: selectedBlueprint,
        cluster_name: clusterName,
        region: document.getElementById('config-region')?.value || 'us-west-2',
        eks_cluster_version: document.getElementById('config-eks_cluster_version')?.value || '1.33',
        vpc_cidr: document.getElementById('config-vpc_cidr')?.value || '10.1.0.0',
        availability_zones_count: parseInt(document.getElementById('config-availability_zones_count')?.value || '2'),
        single_nat_gateway: document.getElementById('config-single_nat_gateway')?.value === 'true',
        enable_jupyterhub: document.getElementById('config-enable_jupyterhub')?.checked || false,
        enable_mlflow_tracking: document.getElementById('config-enable_mlflow_tracking')?.checked || false,
        enable_kuberay_operator: document.getElementById('config-enable_kuberay_operator')?.checked || false,
        enable_argo_workflows: document.getElementById('config-enable_argo_workflows')?.checked || false,
        enable_ai_ml_observability_stack: document.getElementById('config-enable_ai_ml_observability_stack')?.checked || false,
        tags: { ...tags } // Copy tags object
    };
    
    return config;
}

async function deployCluster() {
    // Validate required tags before deployment
    const hasProject = tags.project || tags.Project || Object.keys(tags).some(k => k.toLowerCase() === 'project');
    const hasOwner = tags.owner || tags.Owner || Object.keys(tags).some(k => k.toLowerCase() === 'owner');
    
    if (!hasProject || !hasOwner) {
        alert('Error: Required tags are missing!\n\nPlease add both "project" and "owner" tags in the Security Configuration step.\n\nThese tags are required by AWS SCP to create resources.');
        showWizardStep('security');
        return;
    }
    
    const config = collectWizardConfig();
    
    try {
        const response = await fetch(`${API_BASE}/config/build`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                blueprint_id: selectedBlueprint,
                user_input: config,
                user_mode: currentMode
            }),
            credentials: 'include'
        });
        
        if (response.ok) {
            const result = await response.json();
            // Create deployment
            await createDeployment(result.configuration);
        } else {
            const error = await response.json();
            const errorMsg = error.detail || 'Unknown error';
            
            // Check if it's a tag validation error
            if (errorMsg.includes('tag') || errorMsg.includes('SCP')) {
                alert(`Configuration Error: ${errorMsg}\n\nPlease ensure both "project" and "owner" tags are provided.`);
                showWizardStep('security');
            } else {
                alert('Configuration error: ' + errorMsg);
            }
        }
    } catch (error) {
        alert('Error: ' + error.message);
    }
}

async function createDeployment(config) {
    try {
        const response = await fetch(`${API_BASE}/deployments/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(config),
            credentials: 'include'
        });
        
        if (response.ok) {
            alert('Deployment started! Check the Clusters page for status.');
            showPage('clusters');
            loadClusters();
        } else {
            const error = await response.json();
            alert('Deployment error: ' + (error.detail || 'Unknown error'));
        }
    } catch (error) {
        alert('Error: ' + error.message);
    }
}

// Clusters
async function loadClusters() {
    try {
        const response = await fetch(`${API_BASE}/clusters/`, {
            credentials: 'include'
        });
        if (response.ok) {
            const data = await response.json();
            const list = document.getElementById('clusters-list');
            if (data.clusters && data.clusters.length > 0) {
                list.innerHTML = data.clusters.map(cluster => `
                    <div class="cluster-card">
                        <div class="cluster-card-header">
                            <h4>${cluster.name}</h4>
                            <span class="cluster-status status-${cluster.status}">${cluster.status}</span>
                        </div>
                        <div class="cluster-info">
                            <div class="cluster-info-item">
                                <span class="cluster-info-label">Blueprint</span>
                                <span class="cluster-info-value">${cluster.blueprint_id}</span>
                            </div>
                            <div class="cluster-info-item">
                                <span class="cluster-info-label">Created</span>
                                <span class="cluster-info-value">${new Date(cluster.created_at).toLocaleString()}</span>
                            </div>
                            <div class="cluster-info-item">
                                <span class="cluster-info-label">Updated</span>
                                <span class="cluster-info-value">${new Date(cluster.updated_at).toLocaleString()}</span>
                            </div>
                        </div>
                        <div class="cluster-actions">
                            <button onclick="viewCluster('${cluster.id}')" class="btn-secondary btn-sm">View Details</button>
                            ${cluster.status === 'active' || cluster.status === 'failed' ? 
                                `<button onclick="showCleanupModal('${cluster.id}', '${cluster.name}')" class="btn-danger btn-sm">Cleanup Resources</button>` : 
                                ''}
                        </div>
                    </div>
                `).join('');
            } else {
                list.innerHTML = '<p>No clusters deployed yet. <a href="#" onclick="showPage(\'deploy\')">Deploy your first cluster</a></p>';
            }
        }
    } catch (error) {
        console.error('Clusters load error:', error);
    }
}

async function viewCluster(clusterId) {
    try {
        const response = await fetch(`${API_BASE}/clusters/${clusterId}`, {
            credentials: 'include'
        });
        if (response.ok) {
            const cluster = await response.json();
            alert(`Cluster: ${cluster.name}\nStatus: ${cluster.status}\nBlueprint: ${cluster.blueprint_id}`);
        }
    } catch (error) {
        console.error('Cluster view error:', error);
    }
}

async function showCleanupModal(clusterId, clusterName) {
    // Get cleanup preview
    try {
        const response = await fetch(`${API_BASE}/deployments/${clusterId}/cleanup-preview`, {
            credentials: 'include'
        });
        
        let previewHtml = '';
        if (response.ok) {
            const preview = await response.json();
            previewHtml = `
                <div class="cleanup-warning">
                    <strong>Warning:</strong> ${preview.warning || 'This action cannot be undone. All resources will be permanently deleted.'}
                </div>
                <div class="cleanup-resources">
                    <h4>Resources to be cleaned up:</h4>
                    <ul>
                        ${preview.resources_to_cleanup && preview.resources_to_cleanup.length > 0 ? 
                            preview.resources_to_cleanup.map(r => `<li>${r.name || r.type || 'Resource'}</li>`).join('') : 
                            '<li>EKS Cluster</li><li>VPC and Networking</li><li>EC2 Instances</li><li>Load Balancers</li><li>All associated resources</li>'}
                    </ul>
                    <p><small>Estimated time: ${preview.estimated_time || '5-15 minutes'}</small></p>
                </div>
            `;
        } else {
            previewHtml = `
                <div class="cleanup-warning">
                    <strong>Warning:</strong> This action cannot be undone. All resources will be permanently deleted.
                </div>
                <div class="cleanup-resources">
                    <h4>Resources to be cleaned up:</h4>
                    <ul>
                        <li>EKS Cluster</li>
                        <li>VPC and Networking</li>
                        <li>EC2 Instances</li>
                        <li>Load Balancers</li>
                        <li>All Terraform-managed resources</li>
                    </ul>
                    <p><small>Estimated time: 5-15 minutes</small></p>
                </div>
            `;
        }
        
        const modal = document.createElement('div');
        modal.className = 'cleanup-modal active';
        modal.innerHTML = `
            <div class="cleanup-modal-content">
                <h3>Cleanup Resources</h3>
                <p>Are you sure you want to delete all resources for cluster <strong>${clusterName}</strong>?</p>
                ${previewHtml}
                <div class="cleanup-modal-actions">
                    <button onclick="this.closest('.cleanup-modal').remove()" class="btn-secondary">Cancel</button>
                    <button onclick="confirmCleanup('${clusterId}')" class="btn-danger">Yes, Cleanup Resources</button>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    } catch (error) {
        console.error('Cleanup preview error:', error);
        // Show modal anyway
        const modal = document.createElement('div');
        modal.className = 'cleanup-modal active';
        modal.innerHTML = `
            <div class="cleanup-modal-content">
                <h3>Cleanup Resources</h3>
                <p>Are you sure you want to delete all resources for cluster <strong>${clusterName}</strong>?</p>
                <div class="cleanup-warning">
                    <strong>Warning:</strong> This action cannot be undone. All resources will be permanently deleted.
                </div>
                <div class="cleanup-modal-actions">
                    <button onclick="this.closest('.cleanup-modal').remove()" class="btn-secondary">Cancel</button>
                    <button onclick="confirmCleanup('${clusterId}')" class="btn-danger">Yes, Cleanup Resources</button>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    }
}

async function confirmCleanup(clusterId) {
    try {
        const response = await fetch(`${API_BASE}/deployments/${clusterId}`, {
            method: 'DELETE',
            credentials: 'include'
        });
        
        if (response.ok) {
            alert('Cleanup started! This may take several minutes.');
            document.querySelector('.cleanup-modal').remove();
            loadClusters();
        } else {
            const error = await response.json();
            alert('Cleanup error: ' + (error.detail || 'Unknown error'));
        }
    } catch (error) {
        alert('Error: ' + error.message);
    }
}

function showError(elementId, message) {
    const errorEl = document.getElementById(elementId);
    errorEl.textContent = message;
    errorEl.classList.add('show');
    setTimeout(() => errorEl.classList.remove('show'), 5000);
}

