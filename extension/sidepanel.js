// sidepanel.js - TpT Auto-Generator Side Panel
// Can be opened in side panel or as a separate tab

// State
let state = {
  isRunning: false,
  serverUrl: 'http://localhost:8765',
  products: [],
  selectedProduct: null,
  currentStep: 0,
  settings: {
    waitTime: 5,
    dailyLimit: 10,
    defaultPrice: 3.99,
    autoPublish: true,
    subjects: ['Math', 'Reading', 'Science'],
    grades: ['3rd Grade', '4th Grade', '5th Grade']
  },
  stats: {
    productsCreated: 0,
    startTime: null
  }
};

// API Helper
const api = {
  async get(endpoint) {
    try {
      const res = await fetch(`${state.serverUrl}${endpoint}`);
      return await res.json();
    } catch (e) {
      console.error('API Error:', e);
      return { error: e.message };
    }
  },
  
  async post(endpoint, data = {}) {
    try {
      const res = await fetch(`${state.serverUrl}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      });
      return await res.json();
    } catch (e) {
      console.error('API Error:', e);
      return { error: e.message };
    }
  }
};

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
  await loadSettings();
  updateUI();
  startStatusPolling();
  checkServer();
});

// Check if server is running
async function checkServer() {
  const status = await api.get('/api/status');
  if (status.error) {
    updateStatus('Server not running - start server.py!');
  } else {
    updateStatus('Server connected');
  }
}

// Event Listeners
document.getElementById('startBtn').addEventListener('click', startAutomation);
document.getElementById('stopBtn').addEventListener('click', stopAutomation);
document.getElementById('generateBtn').addEventListener('click', generateFromSelected);
document.getElementById('uploadBtn').addEventListener('click', uploadToTpT);

// Load/Save settings
async function loadSettings() {
  const stored = await chrome.storage.sync.get(['settings']);
  if (stored.settings) {
    state.settings = { ...state.settings, ...stored.settings };
  }
  updateFormValues();
}

async function saveSettings() {
  updateStateFromForm();
  await chrome.storage.sync.set({ settings: state.settings });
}

function updateStateFromForm() {
  state.settings.waitTime = parseInt(document.getElementById('waitTime').value) || 5;
  state.settings.dailyLimit = parseInt(document.getElementById('dailyLimit').value) || 10;
  state.settings.autoPublish = document.getElementById('autoPublish').checked;
}

function updateFormValues() {
  document.getElementById('subjectSelect').value = state.settings.subjects[0];
  document.getElementById('gradeSelect').value = state.settings.grades[0];
  document.getElementById('waitTime').value = state.settings.waitTime;
  document.getElementById('dailyLimit').value = state.settings.dailyLimit;
  document.getElementById('autoPublish').checked = state.settings.autoPublish;
}

// Toggle Settings
function toggleSettings() {
  const panel = document.getElementById('settingsPanel');
  const arrow = document.getElementById('settingsArrow');
  panel.classList.toggle('open');
  arrow.textContent = panel.classList.contains('open') ? '▲' : '▼';
}

// Detach to new tab
function detachToTab() {
  chrome.tabs.create({
    url: chrome.runtime.getURL('popup.html')
  });
}

// Start Automation
async function startAutomation() {
  updateStateFromForm();
  await saveSettings();
  
  if (state.stats.productsCreated >= state.settings.dailyLimit) {
    updateStatus('Daily limit reached!');
    return;
  }
  
  state.isRunning = true;
  state.stats.startTime = Date.now();
  
  updateUI();
  updateStatus('Searching for products...');
  updateStep(1);
  
  const result = await api.post('/api/start', {
    subject: document.getElementById('subjectSelect').value,
    grade: document.getElementById('gradeSelect').value
  });
  
  if (result.success) {
    state.products = result.products;
    renderProducts(result.products);
    updateStatus(`Found ${result.products.length} products!`);
    updateStep(2);
  } else {
    updateStatus('Error: ' + (result.error || 'Could not find products'));
    state.isRunning = false;
    updateUI();
  }
}

// Stop Automation
async function stopAutomation() {
  state.isRunning = false;
  await api.post('/api/stop');
  updateStatus('Stopped');
  updateUI();
}

// Render Products
function renderProducts(products) {
  const container = document.getElementById('productList');
  container.innerHTML = products.map((p, i) => `
    <div class="product-item" data-index="${i}" onclick="selectProduct(${i})">
      <div class="product-title">${p.title}</div>
      <div class="product-meta">
        ${p.subject} | ${p.grade} | ${p.price} | ${p.downloads} downloads
      </div>
      <div class="product-topic">Topic: ${p.topic}</div>
    </div>
  `).join('');
}

// Select Product
async function selectProduct(index) {
  const product = state.products[index];
  state.selectedProduct = product;
  
  // Update UI
  document.querySelectorAll('.product-item').forEach((el, i) => {
    el.classList.toggle('selected', i === index);
  });
  
  document.getElementById('currentProduct').textContent = product.title.substring(0, 30) + '...';
  updateStatus(`Selected: ${product.title.substring(0, 40)}...`);
  
  await api.post('/api/select', { url: product.url });
}

// Generate
async function generateFromSelected() {
  if (!state.selectedProduct) {
    updateStatus('Please select a product first!');
    return;
  }
  
  updateStatus('Generating with Gemini... (30-60s)');
  updateStep(3);
  
  const result = await api.post('/api/generate');
  
  if (result.success) {
    updateStatus(`Generated ${result.questions_count} questions!`);
    updateStep(4);
    document.getElementById('generateBtn').disabled = false;
    document.getElementById('uploadBtn').disabled = false;
  } else {
    updateStatus('Generation failed: ' + (result.error || 'Unknown error'));
  }
}

// Upload
async function uploadToTpT() {
  updateStatus('Uploading to TpT...');
  
  const result = await api.post('/api/upload', {
    auto_publish: state.settings.autoPublish
  });
  
  if (result.success) {
    updateStatus('Uploaded successfully!');
    state.stats.productsCreated++;
    updateUI();
    
    // Auto loop
    if (state.isRunning) {
      setTimeout(() => {
        if (state.isRunning) {
          updateStatus(`Waiting ${state.settings.waitTime} minutes...`);
          setTimeout(() => {
            if (state.isRunning) startAutomation();
          }, state.settings.waitTime * 60 * 1000);
        }
      }, 2000);
    }
  } else {
    updateStatus('Upload failed: ' + (result.error || 'Unknown error'));
  }
}

// Update UI
function updateUI() {
  document.getElementById('startBtn').disabled = state.isRunning;
  document.getElementById('stopBtn').disabled = !state.isRunning;
  document.getElementById('productsCount').textContent = state.stats.productsCreated;
  document.getElementById('generateBtn').disabled = !state.selectedProduct;
  document.getElementById('uploadBtn').disabled = !state.selectedProduct;
  
  // Timer
  if (state.isRunning && state.stats.startTime) {
    const elapsed = Math.floor((Date.now() - state.stats.startTime) / 1000);
    const minutes = Math.floor(elapsed / 60);
    const seconds = elapsed % 60;
    document.getElementById('elapsed').textContent = `${minutes}:${seconds.toString().padStart(2, '0')}`;
  }
  
  // Progress
  const progress = Math.min((state.stats.productsCreated / state.settings.dailyLimit) * 100, 100);
  document.getElementById('progressFill').style.width = `${progress}%`;
  
  // Revenue estimate
  const revenue = (state.stats.productsCreated * state.settings.defaultPrice).toFixed(2);
  document.getElementById('revenue').textContent = `$${revenue}`;
}

function updateStatus(text) {
  document.getElementById('status').textContent = text;
}

function updateStep(step) {
  state.currentStep = step;
  for (let i = 1; i <= 4; i++) {
    const el = document.getElementById(`step${i}`);
    el.classList.remove('active', 'completed');
    if (i < step) el.classList.add('completed');
    if (i === step) el.classList.add('active');
  }
}

// Poll status
function startStatusPolling() {
  setInterval(async () => {
    const status = await api.get('/api/status');
    if (status.stats) {
      state.stats = status.stats;
      updateUI();
    }
  }, 2000);
}
