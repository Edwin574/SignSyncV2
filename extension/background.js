// Background service worker for SignSync extension

// Listen for extension installation
chrome.runtime.onInstalled.addListener((details) => {
    if (details.reason === 'install') {
        // Set default settings
        chrome.storage.sync.set({
            apiUrl: 'http://localhost:8000',
            captionsEnabled: false,
            avatarEnabled: false,
            videoProcessingEnabled: false,
            captionPosition: 'bottom',
            captionSize: 'medium'
        });
    }
});

// Listen for messages from content script or popup
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === 'checkAPI') {
        // Check if API is accessible
        fetch(message.apiUrl + '/health')
            .then(response => response.json())
            .then(data => {
                sendResponse({ success: true, data });
            })
            .catch(error => {
                sendResponse({ success: false, error: error.message });
            });
        return true; // Keep channel open for async response
    }
});







