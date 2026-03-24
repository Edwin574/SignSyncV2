// Content script for SignSync extension
// Runs on Google Meet pages

let settings = {
    apiUrl: 'http://localhost:8000',
    captionsEnabled: false,
    avatarEnabled: false,
    videoProcessingEnabled: false,
    captionPosition: 'bottom',
    captionSize: 'medium'
};

let captionContainer = null;
let avatarContainer = null;
let videoStream = null;
let predictionInterval = null;
let lastPrediction = null;
let sentence = [];

// Load settings on startup
chrome.storage.sync.get(null, (loadedSettings) => {
    Object.assign(settings, loadedSettings);
    initialize();
});

// Listen for settings updates
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === 'updateSettings') {
        Object.assign(settings, message.settings);
        updateUI();
    }
});

function initialize() {
    // Wait for page to load
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', setup);
    } else {
        setup();
    }
}

function setup() {
    // Create caption container
    createCaptionContainer();
    
    // Create avatar container if enabled
    if (settings.avatarEnabled) {
        createAvatarContainer();
    }
    
    // Start video processing if enabled
    if (settings.videoProcessingEnabled) {
        startVideoProcessing();
    }
    
    updateUI();
}

function createCaptionContainer() {
    if (captionContainer) {
        captionContainer.remove();
    }
    
    captionContainer = document.createElement('div');
    captionContainer.id = 'signsync-captions';
    captionContainer.className = `signsync-caption-${settings.captionPosition} signsync-size-${settings.captionSize}`;
    document.body.appendChild(captionContainer);
}

function createAvatarContainer() {
    if (avatarContainer) {
        avatarContainer.remove();
    }
    
    avatarContainer = document.createElement('div');
    avatarContainer.id = 'signsync-avatar';
    avatarContainer.innerHTML = `
        <iframe src="${chrome.runtime.getURL('avatar.html')}" 
                style="width: 300px; height: 450px; border: none; border-radius: 8px; background: white;">
        </iframe>
    `;
    document.body.appendChild(avatarContainer);
}

function updateUI() {
    // Update caption visibility
    if (captionContainer) {
        captionContainer.style.display = settings.captionsEnabled ? 'block' : 'none';
    }
    
    // Update avatar visibility
    if (avatarContainer) {
        avatarContainer.style.display = settings.avatarEnabled ? 'block' : 'none';
    }
    
    // Update video processing
    if (settings.videoProcessingEnabled) {
        if (!predictionInterval) {
            startVideoProcessing();
        }
    } else {
        stopVideoProcessing();
    }
}

async function startVideoProcessing() {
    try {
        // Try to get video stream from the page
        const videoElement = document.querySelector('video');
        if (!videoElement) {
            console.log('SignSync: No video element found');
            return;
        }
        
        // Create canvas to capture frames
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        canvas.width = videoElement.videoWidth || 640;
        canvas.height = videoElement.videoHeight || 480;
        
        // Process frames periodically
        predictionInterval = setInterval(async () => {
            if (videoElement.readyState >= 2) { // HAVE_CURRENT_DATA
                try {
                    ctx.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
                    const imageData = canvas.toDataURL('image/jpeg', 0.8);
                    await predictSign(imageData);
                } catch (err) {
                    console.error('SignSync: Prediction error:', err);
                }
            }
        }, 500); // Every 500ms
        
    } catch (err) {
        console.error('SignSync: Failed to start video processing:', err);
    }
}

function stopVideoProcessing() {
    if (predictionInterval) {
        clearInterval(predictionInterval);
        predictionInterval = null;
    }
}

async function predictSign(imageData) {
    try {
        const response = await fetch(`${settings.apiUrl}/predict`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                image_base64: imageData.split(',')[1],
                hand_mode: 'single'
            })
        });
        
        if (!response.ok) {
            if (response.status === 400) {
                // No hands detected - not an error
                return;
            }
            throw new Error(`API error: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.prediction && data.confidence > 0.7) {
            updateCaption(data.prediction, data.confidence);
            
            // Add to sentence if different from last prediction
            if (data.prediction !== lastPrediction) {
                sentence.push(data.prediction);
                sentence = sentence.slice(-10); // Keep last 10 words
                lastPrediction = data.prediction;
            }
        }
        
    } catch (err) {
        // Silently handle errors (network issues, etc.)
        console.error('SignSync: Prediction failed:', err);
    }
}

function updateCaption(text, confidence) {
    if (!captionContainer || !settings.captionsEnabled) {
        return;
    }
    
    // Update caption text
    captionContainer.textContent = text;
    
    // Update sentence display
    const sentenceText = sentence.join(' ');
    if (sentenceText) {
        captionContainer.innerHTML = `
            <div class="signsync-current">${text}</div>
            <div class="signsync-sentence">${sentenceText}</div>
        `;
    }
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    stopVideoProcessing();
});







