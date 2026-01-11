/**
 * RAG-Anything Chat Interface JavaScript
 * Handles document management, file uploads, and chat functionality
 */

// API Configuration
const API_BASE = '';

// DOM Elements
const elements = {
    sidebar: document.getElementById('sidebar'),
    menuToggle: document.getElementById('menu-toggle'),
    uploadZone: document.getElementById('upload-zone'),
    fileInput: document.getElementById('file-input'),
    uploadProgress: document.getElementById('upload-progress'),
    progressFill: document.getElementById('progress-fill'),
    progressText: document.getElementById('progress-text'),
    documentList: document.getElementById('document-list'),
    refreshDocs: document.getElementById('refresh-docs'),
    chatMessages: document.getElementById('chat-messages'),
    chatForm: document.getElementById('chat-form'),
    chatInput: document.getElementById('chat-input'),
    sendBtn: document.getElementById('send-btn'),
    previewModal: document.getElementById('preview-modal'),
    modalBackdrop: document.getElementById('modal-backdrop'),
    modalClose: document.getElementById('modal-close'),
    modalTitle: document.getElementById('modal-title'),
    modalBody: document.getElementById('modal-body')
};

// State
let isLoading = false;
let documents = [];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeEventListeners();
    loadDocuments();
});

/**
 * Set up all event listeners
 */
function initializeEventListeners() {
    // Mobile menu toggle
    elements.menuToggle.addEventListener('click', () => {
        elements.sidebar.classList.toggle('open');
    });

    // File upload - click
    elements.uploadZone.addEventListener('click', () => {
        elements.fileInput.click();
    });

    // File upload - file selected
    elements.fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            uploadFile(e.target.files[0]);
        }
    });

    // File upload - drag and drop
    elements.uploadZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        elements.uploadZone.classList.add('drag-over');
    });

    elements.uploadZone.addEventListener('dragleave', () => {
        elements.uploadZone.classList.remove('drag-over');
    });

    elements.uploadZone.addEventListener('drop', (e) => {
        e.preventDefault();
        elements.uploadZone.classList.remove('drag-over');
        if (e.dataTransfer.files.length > 0) {
            uploadFile(e.dataTransfer.files[0]);
        }
    });

    // Refresh documents
    elements.refreshDocs.addEventListener('click', loadDocuments);

    // Chat form submission
    elements.chatForm.addEventListener('submit', (e) => {
        e.preventDefault();
        sendMessage();
    });

    // Chat input auto-resize and keyboard shortcuts
    elements.chatInput.addEventListener('input', autoResizeTextarea);
    elements.chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // Modal close
    elements.modalClose.addEventListener('click', closeModal);
    elements.modalBackdrop.addEventListener('click', closeModal);
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') closeModal();
    });
}

/**
 * Auto-resize the textarea based on content
 */
function autoResizeTextarea() {
    const textarea = elements.chatInput;
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 200) + 'px';
}

/**
 * Load documents from the API
 */
async function loadDocuments() {
    try {
        elements.documentList.innerHTML = `
            <div class="loading-placeholder">
                <span class="spinner"></span>
                Loading documents...
            </div>
        `;

        const response = await fetch(`${API_BASE}/api/documents`);
        const data = await response.json();
        documents = data.documents || [];
        renderDocuments();
    } catch (error) {
        console.error('Failed to load documents:', error);
        elements.documentList.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">⚠️</div>
                <p>Failed to load documents</p>
            </div>
        `;
    }
}

/**
 * Render the document list
 */
function renderDocuments() {
    if (documents.length === 0) {
        elements.documentList.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">📄</div>
                <p>No documents yet</p>
                <p style="font-size: 0.875rem;">Upload a document to get started</p>
            </div>
        `;
        return;
    }

    elements.documentList.innerHTML = documents.map(doc => `
        <div class="document-item" data-id="${doc.id}" onclick="showDocumentPreview('${doc.id}')">
            <span class="document-icon">${getFileIcon(doc.file_type)}</span>
            <div class="document-info">
                <div class="document-name" title="${doc.filename}">${doc.filename}</div>
                <div class="document-status ${doc.status}">${doc.status}</div>
            </div>
        </div>
    `).join('');
}

/**
 * Get appropriate icon for file type
 */
function getFileIcon(fileType) {
    const icons = {
        '.pdf': '📕',
        '.doc': '📘',
        '.docx': '📘',
        '.jpg': '🖼️',
        '.jpeg': '🖼️',
        '.png': '🖼️',
        '.gif': '🖼️',
        '.txt': '📝',
        '.md': '📝',
        '.ppt': '📊',
        '.pptx': '📊',
        '.xls': '📈',
        '.xlsx': '📈'
    };
    return icons[fileType?.toLowerCase()] || '📄';
}

/**
 * Upload a file to the server
 */
async function uploadFile(file) {
    // Show progress
    elements.uploadProgress.hidden = false;
    elements.progressFill.style.width = '0%';
    elements.progressText.textContent = `Uploading ${file.name}...`;

    try {
        // Simulate progress for UX
        let progress = 0;
        const progressInterval = setInterval(() => {
            progress = Math.min(progress + 10, 90);
            elements.progressFill.style.width = `${progress}%`;
        }, 500);

        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${API_BASE}/api/documents/upload`, {
            method: 'POST',
            body: formData
        });

        clearInterval(progressInterval);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Upload failed');
        }

        const result = await response.json();

        // Complete progress
        elements.progressFill.style.width = '100%';
        elements.progressText.textContent = 'Processing complete!';

        // Add new document to list
        if (result.document) {
            documents.unshift({
                id: result.document.id,
                filename: result.document.filename,
                file_type: file.name.substring(file.name.lastIndexOf('.')),
                status: 'indexed'
            });
            renderDocuments();
        }

        // Hide progress after delay
        setTimeout(() => {
            elements.uploadProgress.hidden = true;
            elements.fileInput.value = '';
        }, 2000);

        // Add system message
        addMessage('system', `✅ Document "${file.name}" uploaded and indexed successfully!`);

    } catch (error) {
        console.error('Upload failed:', error);
        elements.progressText.textContent = `❌ Error: ${error.message}`;
        elements.progressFill.style.width = '0%';

        setTimeout(() => {
            elements.uploadProgress.hidden = true;
            elements.fileInput.value = '';
        }, 3000);
    }
}

/**
 * Show document preview modal
 */
async function showDocumentPreview(docId) {
    try {
        const doc = documents.find(d => d.id === docId);
        elements.modalTitle.textContent = doc?.filename || 'Document Preview';
        elements.modalBody.innerHTML = `
            <div class="loading-placeholder">
                <span class="spinner"></span>
                Loading preview...
            </div>
        `;
        elements.previewModal.hidden = false;

        const response = await fetch(`${API_BASE}/api/documents/${docId}/preview`);

        if (!response.ok) {
            throw new Error('Failed to load preview');
        }

        const preview = await response.json();

        if (preview.type === 'markdown' || preview.type === 'text') {
            elements.modalBody.innerHTML = `<pre>${escapeHtml(preview.content)}</pre>`;
        } else if (preview.type === 'image') {
            elements.modalBody.innerHTML = `<img src="${preview.content}" alt="Document preview" style="max-width: 100%;">`;
        } else {
            elements.modalBody.innerHTML = `<p>No preview available for this document.</p>`;
        }

    } catch (error) {
        console.error('Preview failed:', error);
        elements.modalBody.innerHTML = `<p>❌ Failed to load document preview</p>`;
    }
}

/**
 * Close the preview modal
 */
function closeModal() {
    elements.previewModal.hidden = true;
}

/**
 * Send a chat message
 */
async function sendMessage() {
    const message = elements.chatInput.value.trim();
    if (!message || isLoading) return;

    // Clear welcome message if present
    const welcome = elements.chatMessages.querySelector('.welcome-message');
    if (welcome) welcome.remove();

    // Add user message
    addMessage('user', message);

    // Clear input
    elements.chatInput.value = '';
    autoResizeTextarea();

    // Show loading indicator
    isLoading = true;
    elements.sendBtn.disabled = true;
    const loadingId = addLoadingIndicator();

    try {
        const response = await fetch(`${API_BASE}/api/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message, mode: 'hybrid' })
        });

        // Remove loading indicator
        removeLoadingIndicator(loadingId);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Request failed');
        }

        const data = await response.json();
        addMessage('ai', data.response);

    } catch (error) {
        console.error('Chat error:', error);
        removeLoadingIndicator(loadingId);
        addMessage('ai', `❌ Error: ${error.message}`);
    } finally {
        isLoading = false;
        elements.sendBtn.disabled = false;
        elements.chatInput.focus();
    }
}

/**
 * Add a message to the chat
 */
function addMessage(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatar = role === 'user' ? '👤' : (role === 'system' ? 'ℹ️' : '🤖');

    messageDiv.innerHTML = `
        <div class="message-avatar">${avatar}</div>
        <div class="message-content">
            <p>${formatMessage(content)}</p>
        </div>
    `;

    elements.chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

/**
 * Format message content (basic markdown support)
 */
function formatMessage(content) {
    // Escape HTML first
    let formatted = escapeHtml(content);

    // Convert code blocks
    formatted = formatted.replace(/```(\w*)\n?([\s\S]*?)```/g, '<pre><code>$2</code></pre>');

    // Convert inline code
    formatted = formatted.replace(/`([^`]+)`/g, '<code>$1</code>');

    // Convert line breaks
    formatted = formatted.replace(/\n/g, '<br>');

    return formatted;
}

/**
 * Escape HTML characters
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Add loading indicator
 */
function addLoadingIndicator() {
    const id = 'loading-' + Date.now();
    const loadingDiv = document.createElement('div');
    loadingDiv.id = id;
    loadingDiv.className = 'message ai';
    loadingDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="typing-indicator">
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
        </div>
    `;
    elements.chatMessages.appendChild(loadingDiv);
    scrollToBottom();
    return id;
}

/**
 * Remove loading indicator
 */
function removeLoadingIndicator(id) {
    const element = document.getElementById(id);
    if (element) element.remove();
}

/**
 * Scroll chat to bottom
 */
function scrollToBottom() {
    elements.chatMessages.scrollTop = elements.chatMessages.scrollHeight;
}

// Make showDocumentPreview available globally for onclick handlers
window.showDocumentPreview = showDocumentPreview;
