/**
 * script.js - Chat interface functionality
 */

const msgsEl = document.getElementById('chatMessages');
const inputEl = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const clearBtn = document.getElementById('clearBtn');
const badge = document.getElementById('msgBadge');
const chips = document.getElementById('suggestions');
const currentWebsite = document.getElementById('currentWebsite');
const chunksCount = document.getElementById('chunksCount');

let msgCount = 1;

// Initialize
window.addEventListener('load', () => {
    console.log('Chat interface loaded');
    loadWebsiteInfo();
    addWelcomeMessage();
    if (inputEl) inputEl.focus();
});

// Load website info
async function loadWebsiteInfo() {
    try {
        const response = await fetch('/api/website-info');
        const data = await response.json();
        
        if (data.loaded && currentWebsite) {
            currentWebsite.textContent = data.url;
            currentWebsite.href = data.url;
        }
        
        if (chunksCount && data.chunks) {
            chunksCount.textContent = `${data.chunks} chunks`;
        }
    } catch (error) {
        console.error('Failed to load website info:', error);
    }
}

// Add welcome message
function addWelcomeMessage() {
    const welcomeMsg = document.querySelector('.welcome-message');
    if (!welcomeMsg) {
        addMessage('bot', '👋 Welcome! I\'m ready to answer questions about the loaded website. What would you like to know?', null, 100);
    }
}

// Auto-resize textarea
if (inputEl) {
    inputEl.addEventListener('input', () => {
        inputEl.style.height = 'auto';
        inputEl.style.height = Math.min(inputEl.scrollHeight, 120) + 'px';
    });
}

// Keyboard shortcuts
if (inputEl) {
    inputEl.addEventListener('keydown', e => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            handleSend();
        }
    });
}

// Send button
if (sendBtn) {
    sendBtn.addEventListener('click', (e) => {
        e.preventDefault();
        handleSend();
    });
}

// Clear button
if (clearBtn) {
    clearBtn.addEventListener('click', (e) => {
        e.preventDefault();
        clearChat();
    });
}

// Fill suggestion
window.fillQuestion = function(text) {
    if (!inputEl) return;
    inputEl.value = text;
    inputEl.style.height = 'auto';
    inputEl.style.height = inputEl.scrollHeight + 'px';
    inputEl.focus();
};

// Update badge
function updateBadge() {
    if (!badge) return;
    badge.innerHTML = `<span class="counter-number">${msgCount}</span><span class="counter-text">message${msgCount !== 1 ? 's' : ''}</span>`;
}

// Send message
async function handleSend() {
    if (!inputEl) return;
    
    const question = inputEl.value.trim();
    if (!question) {
        inputEl.classList.add('shake');
        setTimeout(() => inputEl.classList.remove('shake'), 300);
        return;
    }

    addMessage('user', question);
    
    inputEl.value = '';
    inputEl.style.height = 'auto';
    
    if (sendBtn) sendBtn.disabled = true;
    if (chips) chips.style.display = 'none';
    
    const typingId = showTyping();

    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question })
        });

        if (!res.ok) {
            throw new Error(`Server returned ${res.status}`);
        }

        const data = await res.json();
        
        removeTyping(typingId);
        addMessage('bot', data.answer, data.source, data.confidence);

    } catch (err) {
        console.error('Error:', err);
        removeTyping(typingId);
        addMessage('bot', `⚠️ Error: ${err.message}`, null, 0);
    } finally {
        if (sendBtn) sendBtn.disabled = false;
        if (inputEl) inputEl.focus();
    }
}

// Add message
function addMessage(role, text, source, confidence) {
    msgCount++;
    updateBadge();

    const row = document.createElement('div');
    row.className = `message ${role === 'user' ? 'user-message' : ''}`;

    // Avatar
    const avatarContainer = document.createElement('div');
    avatarContainer.className = 'avatar-container';
    
    const avatar = document.createElement('div');
    avatar.className = `avatar ${role === 'user' ? 'user-avatar' : 'bot-avatar'}`;
    avatar.textContent = role === 'user' ? 'You' : 'KB';
    
    const avatarRing = document.createElement('div');
    avatarRing.className = 'avatar-ring';
    
    avatarContainer.appendChild(avatar);
    avatarContainer.appendChild(avatarRing);

    // Content wrapper
    const wrapper = document.createElement('div');
    wrapper.className = 'message-content-wrapper';

    // Sender
    const sender = document.createElement('div');
    sender.className = 'message-sender';
    
    const name = document.createElement('span');
    name.textContent = role === 'user' ? 'You' : 'KnowledgeBot';
    sender.appendChild(name);

    // Confidence badge
    if (role === 'bot' && confidence) {
        const badge = document.createElement('span');
        badge.className = 'confidence-badge';
        
        let color = '#10b981';
        if (confidence < 50) color = '#ef4444';
        else if (confidence < 70) color = '#f59e0b';
        
        badge.style.backgroundColor = `${color}20`;
        badge.style.color = color;
        badge.style.borderColor = `${color}40`;
        badge.textContent = `${Math.round(confidence)}% confident`;
        sender.appendChild(badge);
    }

    // Bubble
    const bubble = document.createElement('div');
    bubble.className = `message-bubble ${role === 'user' ? 'user-bubble' : 'bot-bubble'}`;
    
    const bubbleContent = document.createElement('div');
    bubbleContent.className = 'bubble-content';
    bubbleContent.textContent = text;
    
    const bubbleTail = document.createElement('div');
    bubbleTail.className = 'bubble-tail';
    
    const bubbleGlow = document.createElement('div');
    bubbleGlow.className = 'bubble-glow';

    bubble.appendChild(bubbleContent);
    bubble.appendChild(bubbleTail);
    bubble.appendChild(bubbleGlow);

    wrapper.appendChild(sender);
    wrapper.appendChild(bubble);

    // Source link
    if (source) {
        const srcDiv = document.createElement('div');
        srcDiv.className = 'message-source';
        
        const link = document.createElement('a');
        link.className = 'source-link';
        link.href = source;
        link.target = '_blank';
        link.innerHTML = `🔗 ${source}`;
        
        srcDiv.appendChild(link);
        wrapper.appendChild(srcDiv);
    }

    row.appendChild(avatarContainer);
    row.appendChild(wrapper);
    
    if (msgsEl) {
        msgsEl.appendChild(row);
        scrollToBottom();
    }
}

// Typing indicator
function showTyping() {
    const id = 'typing-' + Date.now();
    
    const row = document.createElement('div');
    row.className = 'typing-row';
    row.id = id;

    const avatarContainer = document.createElement('div');
    avatarContainer.className = 'avatar-container';
    
    const avatar = document.createElement('div');
    avatar.className = 'avatar bot-avatar';
    avatar.textContent = 'KB';
    
    const avatarRing = document.createElement('div');
    avatarRing.className = 'avatar-ring';
    
    avatarContainer.appendChild(avatar);
    avatarContainer.appendChild(avatarRing);

    const bubble = document.createElement('div');
    bubble.className = 'typing-bubble';
    
    for (let i = 0; i < 3; i++) {
        const dot = document.createElement('div');
        dot.className = 'typing-dot';
        bubble.appendChild(dot);
    }

    row.appendChild(avatarContainer);
    row.appendChild(bubble);
    
    if (msgsEl) {
        msgsEl.appendChild(row);
        scrollToBottom();
    }
    
    return id;
}

function removeTyping(id) {
    const el = document.getElementById(id);
    if (el) {
        el.style.opacity = '0';
        setTimeout(() => {
            if (el.parentNode) {
                el.remove();
            }
        }, 200);
    }
}

function scrollToBottom() {
    if (msgsEl) {
        msgsEl.scrollTo({ 
            top: msgsEl.scrollHeight, 
            behavior: 'smooth' 
        });
    }
}

function clearChat() {
    if (!msgsEl) return;
    
    while (msgsEl.children.length > 1) {
        msgsEl.removeChild(msgsEl.lastChild);
    }
    
    msgCount = 1;
    updateBadge();
    
    if (chips) {
        chips.style.display = 'flex';
    }
    
    if (inputEl) inputEl.focus();
}