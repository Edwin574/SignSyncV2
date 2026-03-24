// Popup script for SignSync extension

document.addEventListener('DOMContentLoaded', async () => {
    // Load saved settings
    const settings = await chrome.storage.sync.get({
        apiUrl: 'http://localhost:8000',
        captionsEnabled: false,
        avatarEnabled: false,
        videoProcessingEnabled: false,
        captionPosition: 'bottom',
        captionSize: 'medium'
    });
    
    // Populate form
    document.getElementById('apiUrl').value = settings.apiUrl;
    document.getElementById('captionPosition').value = settings.captionPosition;
    document.getElementById('captionSize').value = settings.captionSize;
    
    // Set toggles
    setToggle('captionsToggle', settings.captionsEnabled);
    setToggle('avatarToggle', settings.avatarEnabled);
    setToggle('videoToggle', settings.videoProcessingEnabled);
    
    // Toggle handlers
    document.getElementById('captionsToggle').addEventListener('click', () => {
        toggle('captionsToggle');
    });
    
    document.getElementById('avatarToggle').addEventListener('click', () => {
        toggle('avatarToggle');
    });
    
    document.getElementById('videoToggle').addEventListener('click', () => {
        toggle('videoToggle');
    });
    
    // Save button
    document.getElementById('saveButton').addEventListener('click', async () => {
        const newSettings = {
            apiUrl: document.getElementById('apiUrl').value,
            captionsEnabled: isToggleActive('captionsToggle'),
            avatarEnabled: isToggleActive('avatarToggle'),
            videoProcessingEnabled: isToggleActive('videoToggle'),
            captionPosition: document.getElementById('captionPosition').value,
            captionSize: document.getElementById('captionSize').value
        };
        
        await chrome.storage.sync.set(newSettings);
        
        // Send message to content script to update
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        if (tab && tab.url && tab.url.includes('meet.google.com')) {
            chrome.tabs.sendMessage(tab.id, { action: 'updateSettings', settings: newSettings });
        }
        
        showStatus('Settings saved!', 'success');
        
        setTimeout(() => {
            document.getElementById('status').textContent = '';
        }, 2000);
    });
});

function toggle(id) {
    const element = document.getElementById(id);
    element.classList.toggle('active');
}

function setToggle(id, active) {
    const element = document.getElementById(id);
    if (active) {
        element.classList.add('active');
    } else {
        element.classList.remove('active');
    }
}

function isToggleActive(id) {
    return document.getElementById(id).classList.contains('active');
}

function showStatus(message, type) {
    const statusDiv = document.getElementById('status');
    statusDiv.textContent = message;
    statusDiv.className = `status ${type}`;
}







