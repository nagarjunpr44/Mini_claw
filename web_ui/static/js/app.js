// MiniClaw Web UI - Enhanced Client JavaScript

const API_URL = window.location.origin;
let sessionKey = localStorage.getItem('miniclaw_session') || generateSessionKey();

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    updateSessionDisplay();
    loadSkillCount();
    focusInput();
});

function focusInput() {
    const input = document.getElementById('messageInput');
    if (input) input.focus();
}

function generateSessionKey() {
    const key = 'web_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    localStorage.setItem('miniclaw_session', key);
    return key;
}

function updateSessionDisplay() {
    const sessionId = document.getElementById('sessionId');
    if (sessionId) {
        sessionId.textContent = sessionKey.split('_')[2] || sessionKey.substr(-8);
    }
}

async function loadSkillCount() {
    try {
        const response = await fetch(`${API_URL}/skills`);
        const skills = await response.json();
        const count = Array.isArray(skills) ? skills.length : skills.count || 0;
        document.getElementById('skillCount').textContent = `${count} Skills Active`;
    } catch (error) {
        console.error('Failed to load skills:', error);
        document.getElementById('skillCount').textContent = 'Skills Unavailable';
    }
}

async function sendMessage() {
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    // Add user message
    addMessage(message, 'user');
    input.value = '';
    input.style.height = 'auto';
    
    // Show typing indicator
    showTyping(true);
    
    try {
        const response = await fetch(`${API_URL}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                session_key: sessionKey,
                user_id: 'web_user'
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        
        // Update session key if changed
        if (data.session_key) {
            sessionKey = data.session_key;
            localStorage.setItem('miniclaw_session', sessionKey);
            updateSessionDisplay();
        }
        
        // Add assistant message
        addMessage(data.response, 'assistant');
        
    } catch (error) {
        console.error('Error:', error);
        addMessage('Sorry, I encountered an error: ' + error.message, 'error');
    } finally {
        showTyping(false);
    }
}

function sendQuickMessage(messageText) {
    const input = document.getElementById('messageInput');
    input.value = messageText;
    sendMessage();
}

function addMessage(content, role) {
    const messagesContainer = document.getElementById('messages');
    const welcomeMsg = document.getElementById('welcomeMessage');
    
    // Remove welcome message on first user message
    if (role === 'user' && welcomeMsg) {
        welcomeMsg.remove();
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message-enter max-w-3xl mx-auto';
    
    const isUser = role === 'user';
    const isError = role === 'error';
    
    const bgClass = isUser ? 'gradient-bg' : isError ? 'bg-red-900/50 border-red-700' : 'bg-gray-800 border-gray-700';
    
    messageDiv.innerHTML = `
        <div class="flex items-start space-x-3 ${isUser ? 'flex-row-reverse space-x-reverse' : ''}">
            <div class="w-8 h-8 rounded-full ${isUser ? 'bg-gradient-to-br from-blue-500 to-purple-500' : 'gradient-bg'} flex items-center justify-center flex-shrink-0 shadow-lg">
                <span class="text-sm">${isUser ? '👤' : isError ? '⚠️' : '🤖'}</span>
            </div>
            <div class="flex-1 ${isUser ? 'flex justify-end' : ''}">
                <div class="inline-block max-w-full px-4 py-3 rounded-2xl ${bgClass} ${!isUser && !isError ? 'border' : ''} shadow-lg">
                    <div class="prose prose-invert prose-sm max-w-none">
                        ${formatMessage(content)}
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Insert before typing indicator
    const typingIndicator = document.getElementById('typingIndicator');
    messagesContainer.insertBefore(messageDiv, typingIndicator);
    
    // Smooth scroll to bottom
    setTimeout(() => {
        messagesContainer.scrollTo({
            top: messagesContainer.scrollHeight,
            behavior: 'smooth'
        });
    }, 50);
}

function formatMessage(text) {
    // Escape HTML
    let formatted = text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
    
    // Code blocks with syntax highlighting hints
    formatted = formatted.replace(/```(\w+)?\n([\s\S]*?)```/g, (match, lang, code) => {
        return `<pre class="bg-black/50 rounded-lg p-4 overflow-x-auto my-3"><code class="text-sm font-mono text-green-400">${code.trim()}</code></pre>`;
    });
    
    // Inline code
    formatted = formatted.replace(/`([^`]+)`/g, '<code class="px-2 py-1 rounded bg-gray-700 text-purple-300 text-sm font-mono">$1</code>');
    
    // Bold
    formatted = formatted.replace(/\*\*([^*]+)\*\*/g, '<strong class="font-bold text-white">$1</strong>');
    
    // Italic
    formatted = formatted.replace(/\*([^*]+)\*/g, '<em class="italic text-gray-300">$1</em>');
    
    // Links
    formatted = formatted.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" class="text-blue-400 hover:text-blue-300 underline">$1</a>');
    
    // Line breaks
    formatted = formatted.replace(/\n/g, '<br>');
    
    return formatted;
}

function showTyping(show) {
    const indicator = document.getElementById('typingIndicator');
    if (show) {
        indicator.classList.remove('hidden');
        indicator.classList.add('flex');
    } else {
        indicator.classList.add('hidden');
        indicator.classList.remove('flex');
    }
    
    if (show) {
        const messagesContainer = document.getElementById('messages');
        messagesContainer.scrollTo({
            top: messagesContainer.scrollHeight,
            behavior: 'smooth'
        });
    }
}

function clearChat() {
    if (!confirm('Start a new chat session? Current conversation will be cleared.')) {
        return;
    }
    
    // Clear messages and restore welcome
    const messagesContainer = document.getElementById('messages');
    messagesContainer.innerHTML = `
        <div id="welcomeMessage" class="max-w-3xl mx-auto">
            <div class="text-center space-y-6 py-12">
                <div class="inline-block p-4 rounded-2xl gradient-bg">
                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" class="text-white">
                        <path d="M12 2L15 8H9L12 2Z" fill="currentColor" opacity="0.9"/>
                        <circle cx="12" cy="12" r="3" fill="currentColor"/>
                        <path d="M12 22L9 16H15L12 22Z" fill="currentColor" opacity="0.9"/>
                    </svg>
                </div>
                <div>
                    <h2 class="text-3xl font-bold mb-2 bg-gradient-to-r from-purple-400 via-pink-400 to-blue-400 bg-clip-text text-transparent">
                        Welcome to MiniClaw AI
                    </h2>
                    <p class="text-gray-400 text-lg">Your intelligent multi-agent assistant</p>
                </div>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-2xl mx-auto text-left">
                    <div class="p-4 rounded-xl bg-gray-800/50 border border-gray-700 hover:border-blue-500/50 transition-colors">
                        <div class="text-2xl mb-2">🔬</div>
                        <h3 class="font-semibold text-blue-400 mb-1">Research</h3>
                        <p class="text-sm text-gray-400">Web search, analysis & information gathering</p>
                    </div>
                    <div class="p-4 rounded-xl bg-gray-800/50 border border-gray-700 hover:border-green-500/50 transition-colors">
                        <div class="text-2xl mb-2">💻</div>
                        <h3 class="font-semibold text-green-400 mb-1">Code</h3>
                        <p class="text-sm text-gray-400">Programming, debugging & technical help</p>
                    </div>
                    <div class="p-4 rounded-xl bg-gray-800/50 border border-gray-700 hover:border-purple-500/50 transition-colors">
                        <div class="text-2xl mb-2">✍️</div>
                        <h3 class="font-semibold text-purple-400 mb-1">Writing</h3>
                        <p class="text-sm text-gray-400">Content creation & documentation</p>
                    </div>
                    <div class="p-4 rounded-xl bg-gray-800/50 border border-gray-700 hover:border-orange-500/50 transition-colors">
                        <div class="text-2xl mb-2">📊</div>
                        <h3 class="font-semibold text-orange-400 mb-1">Data</h3>
                        <p class="text-sm text-gray-400">CSV/JSON processing & analysis</p>
                    </div>
                    <div class="p-4 rounded-xl bg-gray-800/50 border border-gray-700 hover:border-teal-500/50 transition-colors col-span-1 sm:col-span-2">
                        <div class="text-2xl mb-2">✈️</div>
                        <h3 class="font-semibold text-teal-400 mb-1">Travel</h3>
                        <p class="text-sm text-gray-400">Flight search, hotel booking, weather & currency conversion</p>
                    </div>
                </div>
                <p class="text-gray-500 text-sm">Try a quick action from the sidebar or ask me anything!</p>
            </div>
        </div>
        <div id="typingIndicator" class="hidden max-w-3xl mx-auto">
            <div class="flex items-start space-x-3">
                <div class="w-8 h-8 rounded-full gradient-bg flex items-center justify-center flex-shrink-0">
                    <span class="text-sm">🤖</span>
                </div>
                <div class="flex-1">
                    <div class="inline-block px-4 py-3 rounded-2xl bg-gray-800 border border-gray-700">
                        <div class="flex space-x-1">
                            <div class="w-2 h-2 bg-gray-500 rounded-full typing-dot"></div>
                            <div class="w-2 h-2 bg-gray-500 rounded-full typing-dot"></div>
                            <div class="w-2 h-2 bg-gray-500 rounded-full typing-dot"></div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Generate new session
    sessionKey = generateSessionKey();
    updateSessionDisplay();
    focusInput();
}

function handleKeyDown(event) {
    // Send on Enter, new line on Shift+Enter
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function autoResizeTextarea(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 150) + 'px';
}
