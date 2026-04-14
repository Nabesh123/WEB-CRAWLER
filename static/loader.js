/**
 * loader.js - Website loader page functionality
 */

// DOM Elements
const urlInput = document.getElementById('urlInput');
const loadBtn = document.getElementById('loadUrlBtn');
const progressCard = document.getElementById('progressCard');
const successCard = document.getElementById('successCard');
const errorCard = document.getElementById('errorCard');
const progressBar = document.getElementById('progressBar');
const progressMessage = document.getElementById('progressMessage');
const progressTitle = document.getElementById('progressTitle');
const successUrl = document.getElementById('successUrl');
const successStats = document.getElementById('successStats');
const errorMessage = document.getElementById('errorMessage');
const goToChatBtn = document.getElementById('goToChatBtn');
const loadAnotherBtn = document.getElementById('loadAnotherBtn');
const tryAgainBtn = document.getElementById('tryAgainBtn');

// Step elements
const step1 = document.getElementById('step1');
const step2 = document.getElementById('step2');
const step3 = document.getElementById('step3');
const step1Status = document.getElementById('step1Status');
const step2Status = document.getElementById('step2Status');
const step3Status = document.getElementById('step3Status');

// Example chips
const exampleChips = document.querySelectorAll('.example-chip');

let statusCheckInterval = null;
let currentUrl = '';

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    console.log('Loader page loaded');
    
    // Check if elements exist
    console.log('Elements found:', {
        urlInput: !!urlInput,
        loadBtn: !!loadBtn,
        progressCard: !!progressCard,
        successCard: !!successCard,
        errorCard: !!errorCard,
        goToChatBtn: !!goToChatBtn
    });
    
    checkIfWebsiteLoaded();
    setupEventListeners();
});

// Setup all event listeners
function setupEventListeners() {
    // Load button click
    if (loadBtn) {
        loadBtn.addEventListener('click', () => {
            const url = urlInput.value.trim();
            console.log('Load button clicked with URL:', url);
            
            if (!url) {
                showTemporaryError('Please enter a URL');
                return;
            }
            
            // Validate URL
            try {
                new URL(url);
            } catch {
                showTemporaryError('Please enter a valid URL (include http:// or https://)');
                return;
            }
            
            loadWebsite(url);
        });
    }
    
    // Enter key in input
    if (urlInput) {
        urlInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                console.log('Enter pressed, loading URL');
                loadBtn.click();
            }
        });
    }
    
    // Go to chat button
    if (goToChatBtn) {
        goToChatBtn.addEventListener('click', (e) => {
            e.preventDefault();
            console.log('Go to chat button clicked - redirecting now!');
            window.location.href = '/chat';
        });
        console.log('Go to chat button listener attached');
    }
    
    // Load another button
    if (loadAnotherBtn) {
        loadAnotherBtn.addEventListener('click', () => {
            console.log('Load another clicked');
            successCard.style.display = 'none';
            urlInput.disabled = false;
            loadBtn.disabled = false;
            urlInput.value = '';
            urlInput.focus();
        });
    }
    
    // Try again button
    if (tryAgainBtn) {
        tryAgainBtn.addEventListener('click', () => {
            console.log('Try again clicked');
            errorCard.style.display = 'none';
            urlInput.disabled = false;
            loadBtn.disabled = false;
            urlInput.focus();
        });
    }
    
    // Example chips
    if (exampleChips) {
        exampleChips.forEach(chip => {
            chip.addEventListener('click', () => {
                const url = chip.dataset.url;
                console.log('Example chip clicked:', url);
                urlInput.value = url;
                urlInput.focus();
            });
        });
    }
}

// Check if a website is already loaded
async function checkIfWebsiteLoaded() {
    try {
        console.log('Checking if website already loaded...');
        const response = await fetch('/api/website-info');
        const data = await response.json();
        
        console.log('Website info response:', data);
        
        if (data.loaded) {
            console.log('Website already loaded:', data.url);
            // Website already loaded, show success card immediately
            showSuccessCard(data.url, data.chunks || 0);
        }
    } catch (error) {
        console.error('Failed to check website status:', error);
    }
}

// Load website function
async function loadWebsite(url) {
    console.log('Loading website:', url);
    currentUrl = url;
    
    // Disable input and button
    urlInput.disabled = true;
    loadBtn.disabled = true;
    
    // Hide other cards
    successCard.style.display = 'none';
    errorCard.style.display = 'none';
    
    // Show progress card
    progressCard.style.display = 'block';
    updateProgress(5, 'Starting...');
    
    // Reset steps
    resetSteps();
    
    try {
        console.log('Sending request to /api/upload-url');
        const response = await fetch('/api/upload-url', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });
        
        console.log('Upload response status:', response.status);
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to start processing');
        }
        
        const data = await response.json();
        console.log('Upload response data:', data);
        
        // Start checking status
        startStatusChecking();
        
    } catch (error) {
        console.error('Error loading website:', error);
        showError(error.message);
        resetInputs();
    }
}

// Start checking processing status
function startStatusChecking() {
    console.log('Starting status checking...');
    if (statusCheckInterval) {
        clearInterval(statusCheckInterval);
    }
    
    statusCheckInterval = setInterval(checkStatus, 1000);
}

// Check processing status
async function checkStatus() {
    try {
        const response = await fetch('/api/processing-status');
        const status = await response.json();
        
        console.log('Status update:', status);
        
        // Update progress
        updateProgress(status.progress, status.message);
        
        // Update steps based on progress
        updateSteps(status.progress);
        
        // If complete or error, stop checking
        if (status.status === 'complete' || status.status === 'error') {
            console.log('Processing finished with status:', status.status);
            clearInterval(statusCheckInterval);
            statusCheckInterval = null;
            
            if (status.status === 'complete') {
                // Wait a moment to ensure vector store is fully loaded
                setTimeout(() => {
                    handleLoadComplete(status.url);
                }, 500);
            } else if (status.status === 'error') {
                handleLoadError(status.message);
            }
        }
        
    } catch (error) {
        console.error('Error checking status:', error);
    }
}

// Update progress
function updateProgress(percent, message) {
    if (progressBar) {
        progressBar.style.width = percent + '%';
    }
    if (progressMessage) {
        progressMessage.textContent = message;
    }
    
    // Update title based on percent
    if (progressTitle) {
        if (percent < 30) {
            progressTitle.textContent = 'Crawling Website...';
        } else if (percent < 60) {
            progressTitle.textContent = 'Processing Content...';
        } else if (percent < 90) {
            progressTitle.textContent = 'Building Knowledge Base...';
        } else {
            progressTitle.textContent = 'Finalizing...';
        }
    }
}

// Update step status
function updateSteps(progress) {
    if (!step1 || !step2 || !step3) return;
    
    if (progress >= 10) {
        step1.classList.add('active');
        step1Status.textContent = '⚙️';
    }
    if (progress >= 50) {
        step1.classList.add('completed');
        step1.classList.remove('active');
        step1Status.textContent = '✅';
        
        step2.classList.add('active');
        step2Status.textContent = '⚙️';
    }
    if (progress >= 80) {
        step2.classList.add('completed');
        step2.classList.remove('active');
        step2Status.textContent = '✅';
        
        step3.classList.add('active');
        step3Status.textContent = '⚙️';
    }
    if (progress >= 100) {
        step3.classList.add('completed');
        step3.classList.remove('active');
        step3Status.textContent = '✅';
    }
}

// Reset steps
function resetSteps() {
    if (!step1 || !step2 || !step3) return;
    
    step1.classList.remove('active', 'completed');
    step2.classList.remove('active', 'completed');
    step3.classList.remove('active', 'completed');
    
    step1Status.textContent = '⏳';
    step2Status.textContent = '⏳';
    step3Status.textContent = '⏳';
}

// Handle successful load
async function handleLoadComplete(url) {
    console.log('Load complete for URL:', url);
    
    // Get website info
    try {
        const response = await fetch('/api/website-info');
        const data = await response.json();
        console.log('Website info after load:', data);
        
        showSuccessCard(url, data.chunks || 0);
    } catch (error) {
        console.error('Failed to get website info:', error);
        showSuccessCard(url, 'unknown');
    }
}

// Show success card
function showSuccessCard(url, chunks) {
    console.log('Showing success card for:', url);
    
    // Hide progress card, show success card
    if (progressCard) progressCard.style.display = 'none';
    if (successCard) {
        successCard.style.display = 'block';
        console.log('Success card display set to block');
    }
    
    if (successUrl) {
        successUrl.textContent = url;
        successUrl.href = url;
    }
    
    if (successStats) {
        if (chunks !== 'unknown') {
            successStats.textContent = `📊 ${chunks} knowledge chunks loaded`;
        } else {
            successStats.textContent = '✅ Website loaded successfully';
        }
    }
    
    // Enable the go to chat button
    if (goToChatBtn) {
        goToChatBtn.disabled = false;
        console.log('Go to chat button enabled');
    }
    
    // Double-check the button listener
    console.log('Success card shown, button ready to redirect');
}

// Handle load error
function handleLoadError(error) {
    console.error('Load error:', error);
    
    if (progressCard) progressCard.style.display = 'none';
    if (errorCard) {
        errorCard.style.display = 'block';
    }
    if (errorMessage) {
        errorMessage.textContent = error;
    }
    
    resetInputs();
}

// Show temporary error message
function showTemporaryError(message) {
    console.log('Temporary error:', message);
    
    // Create a temporary error element if it doesn't exist
    let tempError = document.getElementById('tempError');
    if (!tempError) {
        tempError = document.createElement('div');
        tempError.id = 'tempError';
        tempError.style.cssText = `
            position: fixed;
            top: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: #fee2e2;
            color: #dc2626;
            padding: 12px 24px;
            border-radius: 50px;
            font-size: 14px;
            z-index: 1000;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            border: 1px solid #fecaca;
            animation: slideDown 0.3s ease;
        `;
        document.body.appendChild(tempError);
    }
    
    tempError.textContent = message;
    tempError.style.display = 'block';
    
    setTimeout(() => {
        if (tempError) {
            tempError.style.display = 'none';
        }
    }, 3000);
}

// Reset inputs
function resetInputs() {
    if (urlInput) urlInput.disabled = false;
    if (loadBtn) loadBtn.disabled = false;
}

// Add this CSS to the page
const style = document.createElement('style');
style.textContent = `
    @keyframes slideDown {
        from { transform: translate(-50%, -100%); opacity: 0; }
        to { transform: translate(-50%, 0); opacity: 1; }
    }
`;
document.head.appendChild(style);

// Debug function to manually redirect
window.forceRedirect = function() {
    console.log('Force redirect called');
    window.location.href = '/chat';
};

// Check if success card is showing but button not working
setInterval(() => {
    if (successCard && successCard.style.display === 'block') {
        console.log('Success card is visible, goToChatBtn exists:', !!goToChatBtn);
        if (goToChatBtn) {
            console.log('Button attributes:', {
                disabled: goToChatBtn.disabled,
                innerHTML: goToChatBtn.innerHTML,
                onclick: goToChatBtn.onclick ? 'has handler' : 'no handler'
            });
        }
    }
}, 2000);
// Update the loadWebsite function to show deletion message
async function loadWebsite(url) {
    console.log('Loading website:', url);
    currentUrl = url;
    
    // Disable input and button
    urlInput.disabled = true;
    loadBtn.disabled = true;
    
    // Hide other cards
    successCard.style.display = 'none';
    errorCard.style.display = 'none';
    
    // Show progress card with deletion message
    progressCard.style.display = 'block';
    
    // First check if there's old data to delete
    try {
        const infoResponse = await fetch('/api/website-info');
        const infoData = await infoResponse.json();
        
        if (infoData.loaded) {
            // Show deletion message
            updateProgress(5, '🗑️ Deleting old website data...');
            await new Promise(resolve => setTimeout(resolve, 1000)); // Brief pause to show message
        }
    } catch (e) {
        // Ignore errors
    }
    
    updateProgress(10, 'Starting crawl...');
    
    // Reset steps
    resetSteps();
    
    try {
        console.log('Sending request to /api/upload-url');
        const response = await fetch('/api/upload-url', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });
        
        console.log('Upload response status:', response.status);
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Failed to start processing');
        }
        
        const data = await response.json();
        console.log('Upload response data:', data);
        
        // Show deletion confirmation if included in message
        if (data.message && data.message.includes('old data deleted')) {
            console.log('✅ Old data was deleted');
        }
        
        // Start checking status
        startStatusChecking();
        
    } catch (error) {
        console.error('Error loading website:', error);
        showError(error.message);
        resetInputs();
    }
}