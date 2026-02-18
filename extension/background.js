// background.js - TpT Auto-Generator Background Worker
// Handles side panel and extension events

// Open side panel when extension icon clicked
chrome.sidePanel
  .setPanelBehavior({ openPanelOnActionClick: true })
  .catch((error) => console.error(error));

// Handle extension icon click
chrome.action.onClicked.addListener((tab) => {
  // Open side panel
  chrome.sidePanel.open({ tabId: tab.id });
});

// Message handler for popup/panel communication
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'startAutomation') {
    startBackgroundAutomation(message.settings);
  } else if (message.action === 'stopAutomation') {
    stopBackgroundAutomation();
  }
  return true;
});

let backgroundInterval = null;
let isRunning = false;

async function startBackgroundAutomation(settings) {
  if (isRunning) return;
  
  isRunning = true;
  console.log('[Background] Automation started');
  
  // Send message to all extension contexts
  chrome.runtime.sendMessage({ action: 'automationStarted', settings });
  
  // Schedule periodic checks
  backgroundInterval = setInterval(async () => {
    const status = await checkServerStatus();
    if (!status.running) {
      console.log('[Background] Server not responding');
    }
  }, 30000); // Check every 30 seconds
}

function stopBackgroundAutomation() {
  isRunning = false;
  if (backgroundInterval) {
    clearInterval(backgroundInterval);
    backgroundInterval = null;
  }
  console.log('[Background] Automation stopped');
  chrome.runtime.sendMessage({ action: 'automationStopped' });
}

async function checkServerStatus() {
  try {
    const res = await fetch('http://localhost:8765/api/status');
    return await res.json();
  } catch (e) {
    return { running: false };
  }
}
