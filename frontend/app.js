// Application State Management
const state = {
    activeTab: 'chat',
    chatHistory: [],
    settings: {},
    quiz: {
        questions: [],
        currentIndex: 0,
        score: 0,
        answered: false
    },
    flashcards: {
        deck: [],
        currentIndex: 0,
        masteredCount: 0
    }
};

const API_BASE = 'http://localhost:8000/api';

// Initialize App
document.addEventListener('DOMContentLoaded', async () => {
    setupNavigation();
    setupSettingsPanel();
    setupLibrary();
    setupChatTutor();
    setupConceptExplorer();
    setupQuizHub();
    setupFlashcardsHub();
    
    // Load app configuration from backend
    await fetchConfig();
    await refreshLibrary();
    
    showToast('Digital Image Processing Study Buddy initialized!', 'success');
});

// Toast Notification System
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerText = message;
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(20px)';
        setTimeout(() => toast.remove(), 300);
    }, 4500);
}

// Render LaTeX Math with KaTeX
function renderMath(element) {
    if (typeof renderMathInElement === 'function') {
        try {
            renderMathInElement(element, {
                delimiters: [
                    { left: '$$', right: '$$', display: true },
                    { left: '$', right: '$', display: false },
                    { left: '\\(', right: '\\)', display: false },
                    { left: '\\[', right: '\\]', display: true }
                ],
                throwOnError: false
            });
        } catch (e) {
            console.error('Error rendering math formulas:', e);
        }
    }
}

// Parse Markdown and Math, Highlight Code
function formatAgentResponse(text, targetElement) {
    if (!text) {
        targetElement.innerHTML = '';
        return;
    }
    
    const mathBlocks = [];
    
    // 1. Temporarily replace $$ block math $$ with placeholders
    let processedText = text.replace(/\$\$([\s\S]+?)\$\$/g, (match, math) => {
        const placeholder = `__MATH_BLOCK_PLACEHOLDER_${mathBlocks.length}__`;
        mathBlocks.push({ placeholder, math, display: true });
        return placeholder;
    });
    
    // 2. Temporarily replace $ inline math $ with placeholders
    processedText = processedText.replace(/\$([^\$\n]+?)\$/g, (match, math) => {
        const placeholder = `__MATH_INLINE_PLACEHOLDER_${mathBlocks.length}__`;
        mathBlocks.push({ placeholder, math, display: false });
        return placeholder;
    });
    
    // 3. Convert Markdown to HTML
    let parsedHTML = marked.parse(processedText);
    
    // 4. Restore math formulas as raw LaTeX delimiters
    mathBlocks.forEach(item => {
        const delimiter = item.display ? '$$' : '$';
        const rawMath = delimiter + item.math + delimiter;
        parsedHTML = parsedHTML.replace(item.placeholder, rawMath);
    });
    
    targetElement.innerHTML = parsedHTML;
    
    // 5. Render LaTeX Math using KaTeX
    renderMath(targetElement);
    
    // 6. Highlight code snippets
    if (window.Prism) {
        Prism.highlightAllUnder(targetElement);
    }
}

// 1. Navigation Panel Controls
function setupNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    const tabPanels = document.querySelectorAll('.tab-panel');

    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const selectedTab = item.getAttribute('data-tab');
            state.activeTab = selectedTab;

            // Update sidebar buttons active class
            navItems.forEach(btn => btn.classList.remove('active'));
            item.classList.add('active');

            // Toggle active panel view
            tabPanels.forEach(panel => {
                panel.classList.remove('active');
                if (panel.id === `${selectedTab}-panel`) {
                    panel.classList.add('active');
                }
            });

            // Tab-specific refreshes
            if (selectedTab === 'library') {
                refreshLibrary();
            } else if (selectedTab === 'settings') {
                updateSettingsUI();
            }
        });
    });
}

// 2. Settings Configuration Controller
async function fetchConfig() {
    try {
        const response = await fetch(`${API_BASE}/settings`);
        if (response.ok) {
            state.settings = await response.json();
            updateSettingsUI();
            updateSystemStatus();
        }
    } catch (e) {
        console.error('Failed to load settings from API:', e);
        showToast('Error loading credentials from config file.', 'error');
    }
}

function updateSettingsUI() {
    const cfg = state.settings;
    if (!cfg || Object.keys(cfg).length === 0) return;
    
    document.getElementById('settings-groq-key').value = cfg.groq_api_key || '';
    document.getElementById('settings-groq-model').value = cfg.groq_model || 'llama-3.3-70b-versatile';
    
    document.getElementById('settings-nomic-key').value = cfg.nomic_api_key || '';
    
    document.getElementById('settings-pinecone-key').value = cfg.pinecone_api_key || '';
    document.getElementById('settings-pinecone-index').value = cfg.pinecone_index || 'dip-rag-index';
    document.getElementById('settings-pinecone-env').value = cfg.pinecone_environment || 'us-east-1';
    
    document.getElementById('settings-temp').value = cfg.temperature || 0.3;
    document.getElementById('temp-val').innerText = cfg.temperature || 0.3;
    
    document.getElementById('settings-chunk-size').value = cfg.chunk_size || 800;
    document.getElementById('chunk-size-val').innerText = cfg.chunk_size || 800;
    
    document.getElementById('settings-chunk-overlap').value = cfg.chunk_overlap || 150;
    document.getElementById('chunk-overlap-val').innerText = cfg.chunk_overlap || 150;
    
    document.getElementById('chat-tutor-mode').value = cfg.system_prompt_mode || 'exam_prep';
}

function updateSystemStatus() {
    const pineconeStatus = document.getElementById('pinecone-status');
    const nomicStatus = document.getElementById('nomic-status');
    const groqStatus = document.getElementById('groq-status');
    
    const cfg = state.settings;
    
    // Pinecone Status
    if (cfg.pinecone_api_key && cfg.pinecone_index) {
        pineconeStatus.querySelector('.status-indicator').className = 'status-indicator online';
        pineconeStatus.querySelector('span:not(.status-indicator)').innerText = `Pinecone: Ready (${cfg.pinecone_index})`;
    } else {
        pineconeStatus.querySelector('.status-indicator').className = 'status-indicator offline';
        pineconeStatus.querySelector('span:not(.status-indicator)').innerText = 'Pinecone: Not Configured';
    }
    
    // Nomic Status
    if (cfg.nomic_api_key) {
        nomicStatus.querySelector('.status-indicator').className = 'status-indicator online';
        nomicStatus.querySelector('span:not(.status-indicator)').innerText = 'Nomic API: Connected';
    } else {
        nomicStatus.querySelector('.status-indicator').className = 'status-indicator offline';
        nomicStatus.querySelector('span:not(.status-indicator)').innerText = 'Nomic API: Key Required';
    }
    
    // Groq Status
    if (cfg.groq_api_key) {
        groqStatus.querySelector('.status-indicator').className = 'status-indicator online';
        groqStatus.querySelector('span:not(.status-indicator)').innerText = `Groq LLM: Active (${cfg.groq_model.split('-')[1] || 'Llama'})`;
    } else {
        groqStatus.querySelector('.status-indicator').className = 'status-indicator offline';
        groqStatus.querySelector('span:not(.status-indicator)').innerText = 'Groq LLM: Key Required';
    }
}

function setupSettingsPanel() {
    // Slider label updates
    const sliders = ['temp', 'chunk-size', 'chunk-overlap'];
    sliders.forEach(s => {
        const slider = document.getElementById(`settings-${s}`);
        const display = document.getElementById(`${s}-val`);
        slider.addEventListener('input', (e) => {
            display.innerText = e.target.value;
        });
    });

    // Save Settings Button
    document.getElementById('save-settings-btn').addEventListener('click', async () => {
        const configPayload = {
            groq_api_key: document.getElementById('settings-groq-key').value.trim(),
            groq_model: document.getElementById('settings-groq-model').value,
            
            nomic_api_key: document.getElementById('settings-nomic-key').value.trim(),
            
            pinecone_api_key: document.getElementById('settings-pinecone-key').value.trim(),
            pinecone_index: document.getElementById('settings-pinecone-index').value.trim(),
            pinecone_environment: document.getElementById('settings-pinecone-env').value.trim(),
            
            temperature: parseFloat(document.getElementById('settings-temp').value),
            chunk_size: parseInt(document.getElementById('settings-chunk-size').value),
            chunk_overlap: parseInt(document.getElementById('settings-chunk-overlap').value),
            system_prompt_mode: document.getElementById('chat-tutor-mode').value
        };

        try {
            const response = await fetch(`${API_BASE}/settings`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(configPayload)
            });

            if (response.ok) {
                state.settings = configPayload;
                updateSystemStatus();
                showToast('API credentials and configurations saved!', 'success');
            } else {
                showToast('Failed to save settings to server.', 'error');
            }
        } catch (e) {
            console.error('Error saving config:', e);
            showToast('Connection error. Failed to update settings.', 'error');
        }
    });
}

// 3. Document Library Controller
async function refreshLibrary() {
    try {
        const response = await fetch(`${API_BASE}/documents`);
        if (response.ok) {
            const docs = await response.json();
            renderLibraryTable(docs);
        }
    } catch (e) {
        console.error('Error loading library docs:', e);
    }
}

function renderLibraryTable(docs) {
    const tbody = document.getElementById('library-tbody');
    const statsEl = document.getElementById('library-stats');
    tbody.innerHTML = '';

    if (!docs || docs.length === 0) {
        tbody.innerHTML = `
            <tr class="empty-row">
                <td colspan="4">No lectures uploaded yet. Drag and drop slides to populate your database.</td>
            </tr>
        `;
        statsEl.innerText = '0 lecture documents indexed in Pinecone.';
        populateSourcesDropdown([]);
        return;
    }

    statsEl.innerText = `${docs.length} lecture document(s) indexed in Pinecone.`;
    populateSourcesDropdown(docs);

    docs.forEach(doc => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td style="font-weight: 500;">${doc.name}</td>
            <td><span class="badge" style="background:rgba(255,255,255,0.05); color:#ffffff; border-color:var(--card-border);">${doc.chunks_count} chunks</span></td>
            <td>${doc.pages_count}</td>
            <td>
                <button class="btn-delete" data-doc="${doc.name}" title="Delete document">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/></svg>
                </button>
            </td>
        `;
        
        tr.querySelector('.btn-delete').addEventListener('click', async (e) => {
            const docName = e.currentTarget.getAttribute('data-doc');
            if (confirm(`Are you sure you want to delete '${docName}' from the Pinecone vector index?`)) {
                try {
                    const response = await fetch(`${API_BASE}/documents/${encodeURIComponent(docName)}`, {
                        method: 'DELETE'
                    });
                    if (response.ok) {
                        showToast(`Deleted document '${docName}' from Pinecone database.`, 'success');
                        refreshLibrary();
                    } else {
                        showToast('Failed to delete document.', 'error');
                    }
                } catch (e) {
                    showToast('Connection error. Failed to delete document.', 'error');
                }
            }
        });

        tbody.appendChild(tr);
    });
}

function populateSourcesDropdown(docs) {
    const quizSrc = document.getElementById('quiz-source');
    const cardTheme = document.getElementById('card-theme');

    const quizDefaults = `
        <option value="2D Fourier Transform and Frequency Domain Filtering">Fourier Transform & FFT Properties</option>
        <option value="Spatial Filtering, kernels, and Histogram Equalization math">Spatial Convolution & Histograms</option>
        <option value="Image Restoration, degradation models, Wiener filter formula">Image Restoration & Wiener Filtering</option>
        <option value="Image Compression redundancies and JPEG pipeline">Image Compression (JPEG, DCT, Huffman)</option>
        <option value="Otsu's Thresholding, Edge Detection (Sobel, Canny), Image Segmentation">Image Segmentation & Edge Detection</option>
        <option value="everything">All Uploaded Lecture Materials (Global Search)</option>
    `;
    const cardDefaults = `
        <option value="Spatial filters, smoothing, sharpening, and histograms">Spatial Domain & Filtering</option>
        <option value="Discrete Fourier Transform, frequency domain, and highpass/lowpass transfer functions">Fourier & Frequency Domain</option>
        <option value="Image Degradation, noise probability density functions, and restoration filtering">Restoration & Noise Models</option>
        <option value="Morphological operations, dilation, erosion, opening, closing, hit-or-miss">Morphological Operations</option>
        <option value="Image Compression redundancies, coder models, JPEG pipeline">Image Compression Standards</option>
        <option value="everything">Global Search (All Uploaded Lectures)</option>
    `;

    let docOptions = '';
    docs.forEach(doc => {
        docOptions += `<option value="${doc.name}">Uploaded File: ${doc.name}</option>`;
    });

    quizSrc.innerHTML = quizDefaults + docOptions;
    cardTheme.innerHTML = cardDefaults + docOptions;
}

function setupLibrary() {
    const dropzone = document.getElementById('dropzone');
    const fileInput = document.getElementById('file-input');
    const progressContainer = document.getElementById('upload-progress-container');
    const progressBar = document.getElementById('upload-progress-fill');
    const progressFilename = document.getElementById('upload-filename');
    const progressPct = document.getElementById('upload-pct');
    const progressStatus = document.getElementById('upload-status-text');

    dropzone.addEventListener('click', () => fileInput.click());

    dropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropzone.style.borderColor = 'var(--accent-teal)';
        dropzone.style.background = 'rgba(100, 255, 218, 0.05)';
    });

    dropzone.addEventListener('dragleave', () => {
        dropzone.style.borderColor = 'rgba(255,255,255,0.15)';
        dropzone.style.background = 'rgba(255,255,255,0.01)';
    });

    dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropzone.style.borderColor = 'rgba(255,255,255,0.15)';
        dropzone.style.background = 'rgba(255,255,255,0.01)';
        
        if (e.dataTransfer.files.length > 0) {
            handleFileUpload(e.dataTransfer.files[0]);
        }
    });

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            handleFileUpload(fileInput.files[0]);
        }
    });

    async function handleFileUpload(file) {
        progressContainer.classList.remove('hidden');
        progressFilename.innerText = file.name;
        progressBar.style.width = '10%';
        progressPct.innerText = '10%';
        progressStatus.innerText = 'Reading file...';

        const formData = new FormData();
        formData.append('file', file);

        try {
            progressBar.style.width = '40%';
            progressPct.innerText = '40%';
            progressStatus.innerText = 'Extracting and segmenting slides...';

            const response = await fetch(`${API_BASE}/documents`, {
                method: 'POST',
                body: formData
            });

            progressBar.style.width = '85%';
            progressPct.innerText = '85%';
            progressStatus.innerText = 'Generating embeddings and saving in Pinecone...';

            if (response.ok) {
                const res = await response.json();
                progressBar.style.width = '100%';
                progressPct.innerText = '100%';
                progressStatus.innerText = 'Ingested successfully!';
                
                showToast(`Success! Ingested ${file.name} into ${res.chunks_created} database vectors.`, 'success');
                
                setTimeout(() => {
                    progressContainer.classList.add('hidden');
                    refreshLibrary();
                }, 1500);
            } else {
                const err = await response.json();
                showToast(`Upload failed: ${err.detail || 'Server error'}`, 'error');
                progressContainer.classList.add('hidden');
            }
        } catch (e) {
            console.error('Upload connection error:', e);
            showToast('Connection error. Is the local app server running?', 'error');
            progressContainer.classList.add('hidden');
        }
    }
}

// 4. Chat Tutor Agent Controller
function setupChatTutor() {
    const chatInput = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');
    const clearBtn = document.getElementById('clear-chat-btn');
    const tutorModeSelect = document.getElementById('chat-tutor-mode');

    chatInput.addEventListener('input', () => {
        chatInput.style.height = 'auto';
        chatInput.style.height = `${Math.min(chatInput.scrollHeight, 120)}px`;
    });

    chatInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendChatMessage();
        }
    });

    sendBtn.addEventListener('click', sendChatMessage);

    clearBtn.addEventListener('click', () => {
        state.chatHistory = [];
        const messagesList = document.getElementById('chat-messages');
        messagesList.innerHTML = `
            <div class="message system-message">
                <div class="message-content">
                    <h3>Chat history cleared. 🧠</h3>
                    <p>Ask a new question. Make sure your preferred LLM model and API keys are active in configurations.</p>
                </div>
            </div>
        `;
        document.getElementById('sources-list').innerHTML = `
            <div class="no-sources">No sources retrieved yet. Submit a query to see matching database chunks.</div>
        `;
        document.getElementById('sources-count').innerText = '0 chunks';
    });

    tutorModeSelect.addEventListener('change', async (e) => {
        state.settings.system_prompt_mode = e.target.value;
        try {
            await fetch(`${API_BASE}/settings`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(state.settings)
            });
            showToast(`Switched study mode to: ${e.target.options[e.target.selectedIndex].text}`, 'info');
        } catch (err) {
            console.error('Error saving prompt mode setting:', err);
        }
    });
}

async function sendChatMessage() {
    const chatInput = document.getElementById('chat-input');
    const query = chatInput.value.trim();
    if (!query) return;

    chatInput.value = '';
    chatInput.style.height = 'auto';

    // 1. Append User message in UI
    appendMessage('user', query);

    // 2. Add loading typing indicator message
    const loadingMessageId = appendMessage('assistant', '<div class="typing-indicator"><span></span><span></span><span></span></div>', true);

    try {
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                query: query,
                history: state.chatHistory
            })
        });

        if (response.ok) {
            const data = await response.json();
            
            removeMessage(loadingMessageId);
            appendFormattedMessage('assistant', data.response, data.sources);
            
            state.chatHistory.push({ role: 'user', content: query });
            state.chatHistory.push({ role: 'assistant', content: data.response });
        } else {
            const err = await response.json();
            removeMessage(loadingMessageId);
            appendMessage('assistant', `⚠️ **Error from Agent server**: ${err.detail || 'Could not process response.'}`);
        }
    } catch (e) {
        console.error('Chat API connection error:', e);
        removeMessage(loadingMessageId);
        appendMessage('assistant', '⚠️ **Connection Error**: Failed to communicate with the local backend. Check if the server is running.');
    }
}

let msgIdCounter = 0;
function appendMessage(role, text, isHTML = false) {
    msgIdCounter++;
    const id = `msg-${msgIdCounter}`;
    const list = document.getElementById('chat-messages');
    const container = document.createElement('div');
    container.className = `message ${role}`;
    container.id = id;

    const content = document.createElement('div');
    content.className = 'message-content';
    if (isHTML) {
        content.innerHTML = text;
    } else {
        content.innerText = text;
    }

    const meta = document.createElement('div');
    meta.className = 'message-meta';
    meta.innerText = role === 'user' ? 'You' : 'DIP Tutor';

    container.appendChild(content);
    container.appendChild(meta);
    list.appendChild(container);
    
    list.scrollTop = list.scrollHeight;
    return id;
}

// Fast regex parsing fallback if marked fails or math tags need pre-escaping
function removeMessage(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function appendFormattedMessage(role, rawContent, sources) {
    msgIdCounter++;
    const id = `msg-${msgIdCounter}`;
    const list = document.getElementById('chat-messages');
    
    const container = document.createElement('div');
    container.className = `message ${role}`;
    container.id = id;

    const content = document.createElement('div');
    content.className = 'message-content markdown-content';
    
    formatAgentResponse(rawContent, content);
    
    const meta = document.createElement('div');
    meta.className = 'message-meta';
    meta.innerText = 'DIP Tutor';

    container.appendChild(content);
    container.appendChild(meta);
    list.appendChild(container);
    
    renderSources(sources);
    
    list.scrollTop = list.scrollHeight;
}

function renderSources(sources) {
    const list = document.getElementById('sources-list');
    list.innerHTML = '';
    const countEl = document.getElementById('sources-count');

    if (!sources || sources.length === 0) {
        list.innerHTML = `
            <div class="no-sources">No matching slides found for this query.</div>
        `;
        countEl.innerText = '0 chunks';
        return;
    }

    countEl.innerText = `${sources.length} chunks`;

    sources.forEach(src => {
        const card = document.createElement('div');
        card.className = 'source-card';
        
        const similarity = Math.round(src.score * 100);
        
        card.innerHTML = `
            <div class="source-title" title="${src.document_name}">${src.document_name}</div>
            <div class="source-meta">
                <span>Page ${src.page || 1} • Chunk ${src.chunk_index || 1}</span>
                <span class="match-score">${similarity}% match</span>
            </div>
            <div class="source-snippet" title="Double click card to insert snippet context into prompt input">${src.text || src.snippet}</div>
        `;
        
        // Double-clicking copy-pastes snippet context in chat input
        card.addEventListener('dblclick', () => {
            const chatInput = document.getElementById('chat-input');
            const textToInsert = src.text || src.snippet;
            chatInput.value = `[Ref Context: "${textToInsert}"]\n` + chatInput.value;
            chatInput.style.height = 'auto';
            chatInput.style.height = `${chatInput.scrollHeight}px`;
            chatInput.focus();
        });
        
        list.appendChild(card);
    });
}

// 5. Concept Explorer Controller
function setupConceptExplorer() {
    const grid = document.querySelector('.concepts-grid');
    const viewer = document.getElementById('concept-viewer');
    const closeBtn = document.getElementById('close-viewer-btn');
    const viewerTitle = document.getElementById('concept-viewer-title');
    const viewerContent = document.getElementById('concept-viewer-content');

    document.querySelectorAll('.concept-card').forEach(card => {
        card.addEventListener('click', async () => {
            const topic = card.getAttribute('data-topic');
            viewerTitle.innerText = card.querySelector('h3').innerText;
            
            grid.classList.add('hidden');
            viewer.classList.remove('hidden');
            
            viewerContent.innerHTML = `
                <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding: 40px; color:var(--text-secondary);">
                    <div class="typing-indicator" style="margin-bottom:16px;"><span></span><span></span><span></span></div>
                    <span>Searching vectors and synthesizing a comprehensive mathematical study guide for: <strong>${topic}</strong>...</span>
                </div>
            `;
            
            try {
                const response = await fetch(`${API_BASE}/chat`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        query: `Provide a detailed graduate study guide for: "${topic}". Include exact mathematical equations, filter transfer functions, step-by-step proofs, and practical design tradeoffs. Format math expressions using LaTeX.`,
                        history: []
                    })
                });
                
                if (response.ok) {
                    const data = await response.json();
                    formatAgentResponse(data.response, viewerContent);
                } else {
                    viewerContent.innerHTML = `<p class="color-danger">⚠️ Failed to generate guide from local API server. Make sure API keys are loaded.</p>`;
                }
            } catch (e) {
                viewerContent.innerHTML = `<p class="color-danger">⚠️ Connection error. Backend is unreachable.</p>`;
            }
        });
    });

    closeBtn.addEventListener('click', () => {
        viewer.classList.add('hidden');
        grid.classList.remove('hidden');
    });
}

// 6. Practice Quiz Hub Controller
function setupQuizHub() {
    const generateBtn = document.getElementById('generate-quiz-btn');
    const exitBtn = document.getElementById('exit-quiz-btn');
    const nextBtn = document.getElementById('next-question-btn');
    const retryBtn = document.getElementById('retry-quiz-btn');
    const chatRedirectBtn = document.getElementById('go-to-chat-btn');
    
    const setupPanel = document.getElementById('quiz-setup');
    const workspace = document.getElementById('quiz-workspace');
    const resultsPanel = document.getElementById('quiz-results');

    generateBtn.addEventListener('click', async () => {
        let topic = document.getElementById('quiz-source').value;
        const customTopic = document.getElementById('quiz-custom-topic').value.trim();
        
        if (customTopic) {
            topic = customTopic;
        }

        // Show Loading state
        setupPanel.innerHTML = `
            <div class="card-glass text-center" style="padding: 40px;">
                <div class="typing-indicator" style="margin-bottom:16px; justify-content:center;"><span></span><span></span><span></span></div>
                <h3>Formulating Digital Image Processing Quiz...</h3>
                <p class="small-text text-muted" style="margin-top:8px;">Reading lecture vectors and constructing questions. This will take a few seconds.</p>
            </div>
        `;

        try {
            const response = await fetch(`${API_BASE}/quiz`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ topic: topic })
            });

            if (response.ok) {
                const data = await response.json();
                
                state.quiz.questions = data.questions || [];
                state.quiz.currentIndex = 0;
                state.quiz.score = 0;
                
                if (state.quiz.questions.length > 0) {
                    restoreQuizSetupHTML();
                    setupPanel.classList.add('hidden');
                    workspace.classList.remove('hidden');
                    renderQuizQuestion();
                } else {
                    showToast('The engine generated no questions. Please try another theme.', 'warning');
                    restoreQuizSetupHTML();
                }
            } else {
                showToast('Failed to compile quiz from server.', 'error');
                restoreQuizSetupHTML();
            }
        } catch (e) {
            console.error('Quiz API error:', e);
            showToast('Connection error. Make sure backend is running.', 'error');
            restoreQuizSetupHTML();
        }
    });

    function restoreQuizSetupHTML() {
        setupPanel.innerHTML = `
            <div class="card-glass">
                <h2>Configure Your Practice Quiz</h2>
                <p>Select a subject topic or choose one of your uploaded lecture files. The agent will read Pinecone vectors and compile a customized 5-question test with answers and math derivations.</p>
                
                <div class="form-group">
                    <label for="quiz-source">Select Study Topic or Document Source:</label>
                    <select id="quiz-source" class="input-styled"></select>
                </div>
                
                <div class="form-group custom-quiz-topic">
                    <label for="quiz-custom-topic">Or enter a custom subtopic / equation to test on:</label>
                    <input type="text" id="quiz-custom-topic" class="input-styled" placeholder="e.g., Butterworth transfer function, Otsu's variance, Homomorphic filtering">
                </div>
                
                <button id="generate-quiz-btn" class="btn-primary btn-large">Start Custom Exam</button>
            </div>
        `;
        // Refresh options lists
        refreshLibrary();
    }

    exitBtn.addEventListener('click', () => {
        workspace.classList.add('hidden');
        setupPanel.classList.remove('hidden');
    });

    nextBtn.addEventListener('click', () => {
        state.quiz.currentIndex++;
        if (state.quiz.currentIndex < state.quiz.questions.length) {
            renderQuizQuestion();
        } else {
            // Show quiz results
            workspace.classList.add('hidden');
            resultsPanel.classList.remove('hidden');
            
            document.getElementById('final-score-summary').innerText = `You scored ${state.quiz.score} out of ${state.quiz.questions.length}`;
            
            const pct = (state.quiz.score / state.quiz.questions.length) * 100;
            let comment = '';
            if (pct === 100) comment = 'Perfect score! Outstanding prep, you are 100% exam ready!';
            else if (pct >= 80) comment = 'Excellent job! You have a solid command of these image processing calculations.';
            else if (pct >= 60) comment = 'Good progress, but review your math equations and filter shapes to tighten your prep.';
            else comment = 'Use the Socratic Tutor Chat to review these concepts before taking the final exam!';
            
            document.getElementById('quiz-grade-comment').innerText = comment;
        }
    });

    retryBtn.addEventListener('click', () => {
        resultsPanel.classList.add('hidden');
        setupPanel.classList.remove('hidden');
    });

    chatRedirectBtn.addEventListener('click', () => {
        resultsPanel.classList.add('hidden');
        document.querySelector('.nav-item[data-tab="chat"]').click();
    });
}

function renderQuizQuestion() {
    const q = state.quiz.questions[state.quiz.currentIndex];
    state.quiz.answered = false;
    
    document.getElementById('question-number').innerText = `Question ${state.quiz.currentIndex + 1} of ${state.quiz.questions.length}`;
    document.getElementById('live-score').innerText = `Score: ${state.quiz.score}/${state.quiz.currentIndex}`;
    
    const qTextEl = document.getElementById('question-text');
    formatAgentResponse(q.question, qTextEl);
    
    const optionsContainer = document.getElementById('options-list');
    optionsContainer.innerHTML = '';
    
    const nextBtn = document.getElementById('next-question-btn');
    const explanationBox = document.getElementById('explanation-box');
    
    nextBtn.classList.add('hidden');
    explanationBox.classList.add('hidden');

    q.options.forEach((opt, idx) => {
        const btn = document.createElement('button');
        btn.className = 'option-btn';
        btn.innerText = opt;
        
        btn.addEventListener('click', () => {
            if (state.quiz.answered) return;
            state.quiz.answered = true;
            
            // Mark option button selection styling
            const correctIdx = q.correct_index;
            if (idx === correctIdx) {
                btn.classList.add('correct');
                state.quiz.score++;
                showQuizExplanation(true, q.explanation);
            } else {
                btn.classList.add('wrong');
                // Highlight the correct one
                const correctBtn = optionsContainer.children[correctIdx];
                if (correctBtn) correctBtn.classList.add('correct');
                showQuizExplanation(false, q.explanation);
            }
            
            // Show navigation buttons
            nextBtn.classList.remove('hidden');
            document.getElementById('live-score').innerText = `Score: ${state.quiz.score}/${state.quiz.currentIndex + 1}`;
        });
        optionsContainer.appendChild(btn);
    });
}

function showQuizExplanation(isCorrect, text) {
    const box = document.getElementById('explanation-box');
    const status = document.getElementById('explanation-status');
    const textEl = document.getElementById('explanation-text');
    
    box.classList.remove('hidden');
    if (isCorrect) {
        status.innerText = 'Correct Answer! 🎉';
        status.className = 'status-correct';
    } else {
        status.innerText = 'Incorrect Answer ⚠️';
        status.className = 'status-wrong';
    }
    
    formatAgentResponse(text, textEl);
}

// 7. Interactive Flashcards Hub Controller
function setupFlashcardsHub() {
    const generateBtn = document.getElementById('generate-cards-btn');
    const exitBtn = document.getElementById('exit-deck-btn');
    const prevBtn = document.getElementById('prev-card-btn');
    const nextBtn = document.getElementById('next-card-btn');
    const laterBtn = document.getElementById('review-later-btn');
    const masterBtn = document.getElementById('mastered-btn');
    
    const setupPanel = document.getElementById('flashcards-setup');
    const workspace = document.getElementById('flashcards-workspace');
    const flipCard = document.getElementById('flashcard');

    generateBtn.addEventListener('click', async () => {
        let topic = document.getElementById('card-theme').value;
        const customTopic = document.getElementById('card-custom-theme').value.trim();
        
        if (customTopic) {
            topic = customTopic;
        }

        // Show Loading state
        setupPanel.innerHTML = `
            <div class="card-glass text-center" style="padding: 40px;">
                <div class="typing-indicator" style="margin-bottom:16px; justify-content:center;"><span></span><span></span><span></span></div>
                <h3>Drafting DIP Flashcards...</h3>
                <p class="small-text text-muted" style="margin-top:8px;">Running syllabus semantic searches and writing study deck. Please wait.</p>
            </div>
        `;

        try {
            const response = await fetch(`${API_BASE}/flashcards`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ topic: topic })
            });

            if (response.ok) {
                const data = await response.json();
                state.flashcards.deck = data.flashcards || [];
                state.flashcards.currentIndex = 0;
                state.flashcards.masteredCount = 0;
                
                if (state.flashcards.deck.length > 0) {
                    restoreFlashcardSetupHTML();
                    setupPanel.classList.add('hidden');
                    workspace.classList.remove('hidden');
                    renderFlashcard();
                } else {
                    showToast('The engine generated no cards. Try another vocabulary theme.', 'warning');
                    restoreFlashcardSetupHTML();
                }
            } else {
                showToast('Failed to compile flashcards from server.', 'error');
                restoreFlashcardSetupHTML();
            }
        } catch (e) {
            console.error('Flashcards API error:', e);
            showToast('Connection error. Server is unreachable.', 'error');
            restoreFlashcardSetupHTML();
        }
    });

    function restoreFlashcardSetupHTML() {
        setupPanel.innerHTML = `
            <div class="card-glass">
                <h2>Select Vocabulary Theme</h2>
                <p>Generate vocabulary flashcards to memorize equations and terms for the final exam. Flipping cards helps retain Fourier rules, color transforms, and filtering derivations.</p>
                
                <div class="form-group">
                    <label for="card-theme">Choose Study Theme:</label>
                    <select id="card-theme" class="input-styled"></select>
                </div>
                
                <div class="form-group">
                    <label for="card-custom-theme">Or enter a custom term/topic:</label>
                    <input type="text" id="card-custom-theme" class="input-styled" placeholder="e.g. Otsu thresholds, HSI color coordinates, Wiener equations">
                </div>
                
                <button id="generate-cards-btn" class="btn-primary btn-large">Generate Flashcards</button>
            </div>
        `;
        refreshLibrary();
    }

    // Toggle 3D Flip Action
    flipCard.addEventListener('click', () => {
        flipCard.classList.toggle('flipped');
    });

    exitBtn.addEventListener('click', () => {
        workspace.classList.add('hidden');
        setupPanel.classList.remove('hidden');
        flipCard.classList.remove('flipped');
    });

    prevBtn.addEventListener('click', () => {
        if (state.flashcards.currentIndex > 0) {
            state.flashcards.currentIndex--;
            flipCard.classList.remove('flipped');
            setTimeout(renderFlashcard, 150);
        }
    });

    nextBtn.addEventListener('click', () => {
        if (state.flashcards.currentIndex < state.flashcards.deck.length - 1) {
            state.flashcards.currentIndex++;
            flipCard.classList.remove('flipped');
            setTimeout(renderFlashcard, 150);
        }
    });

    laterBtn.addEventListener('click', (e) => {
        e.stopPropagation(); // Avoid card flips on buttons clicks
        showToast('Card scheduled for later review in this session.', 'info');
        // Push card to end of deck
        const currentCard = state.flashcards.deck[state.flashcards.currentIndex];
        state.flashcards.deck.push(currentCard);
        
        // Go next
        state.flashcards.currentIndex++;
        flipCard.classList.remove('flipped');
        setTimeout(renderFlashcard, 150);
    });

    masterBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        state.flashcards.masteredCount++;
        showToast('Concept mastered! Removing from deck.', 'success');
        
        // Remove current card and keep index aligned
        state.flashcards.deck.splice(state.flashcards.currentIndex, 1);
        
        if (state.flashcards.deck.length === 0 || state.flashcards.currentIndex >= state.flashcards.deck.length) {
            state.flashcards.currentIndex = 0;
        }
        
        flipCard.classList.remove('flipped');
        setTimeout(renderFlashcard, 150);
    });
}

function renderFlashcard() {
    const deck = state.flashcards.deck;
    const progressText = document.getElementById('deck-progress');
    const termEl = document.getElementById('card-term');
    const definitionEl = document.getElementById('card-definition');
    
    if (!deck || deck.length === 0) {
        progressText.innerText = 'Deck completed!';
        termEl.innerText = '🏆 Deck Cleared!';
        definitionEl.innerHTML = '<p>You have mastered all terms in this deck! Select another study theme to continue preparing.</p>';
        document.querySelector('.rating-buttons').style.display = 'none';
        document.querySelector('.nav-buttons').style.display = 'none';
        return;
    }
    
    document.querySelector('.rating-buttons').style.display = 'flex';
    document.querySelector('.nav-buttons').style.display = 'flex';
    
    progressText.innerText = `Card ${state.flashcards.currentIndex + 1} of ${deck.length}`;
    
    const card = deck[state.flashcards.currentIndex];
    termEl.innerText = card.term;
    
    formatAgentResponse(card.definition, definitionEl);
}
