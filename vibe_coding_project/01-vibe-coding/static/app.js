/**
 * 黑马程序员智能问答系统 — 前端交互逻辑
 *
 * 调用后端 API:
 *   POST   /api/session              — 创建会话
 *   GET    /api/subjects             — 学科列表
 *   POST   /api/chat/stream          — SSE 流式问答
 *   GET    /api/session/{id}/messages — 获取会话历史（分页）
 *   DELETE /api/session/{id}/messages — 清除历史
 *   GET    /api/health               — 健康检查
 */

// ============ State ============
let sessionId = null;
let selectedSubject = '';
let isStreaming = false;
let historyOffset = 0;
let historyHasMore = false;
let isLoadingHistory = false;
const HISTORY_PAGE_SIZE = 20;

// ============ DOM Elements ============
const $ = (sel) => document.querySelector(sel);
const messagesEl = $('#messages');
const questionInput = $('#questionInput');
const sendBtn = $('#sendBtn');
const subjectSelect = $('#subjectSelect');
const newSessionBtn = $('#newSessionBtn');
const clearHistoryBtn = $('#clearHistoryBtn');
const statusIndicator = $('#statusIndicator');
const statusDot = $('#statusDot');
const statusText = $('#statusText');
const sessionIdDisplay = $('#sessionIdDisplay');
const responseTimeDisplay = $('#responseTimeDisplay');
const welcomeMessage = $('#welcomeMessage');
const healthModal = $('#healthModal');
const healthModalBody = $('#healthModalBody');
const modalClose = $('#modalClose');

// ============ Initialization ============
async function init() {
    bindEvents();
    await loadSubjects();
    await createSession();
    // Initial health check
    checkHealth();
    // Periodic health check every 60s
    setInterval(checkHealth, 60000);
}

async function loadSubjects() {
    try {
        const res = await fetch('/api/subjects');
        const json = await res.json();
        if (json.code === 0) {
            json.data.subjects.forEach((s) => {
                const opt = document.createElement('option');
                opt.value = s.code;
                opt.textContent = s.name;
                subjectSelect.appendChild(opt);
            });
        }
    } catch (e) {
        console.error('加载学科失败:', e);
    }
}

async function createSession() {
    try {
        const res = await fetch('/api/session', { method: 'POST' });
        const json = await res.json();
        if (json.code === 0) {
            sessionId = json.data.session_id;
            sessionIdDisplay.textContent = sessionId.slice(0, 8) + '...';
            // Reset history state
            historyOffset = 0;
            historyHasMore = false;
        }
    } catch (e) {
        console.error('创建会话失败:', e);
        showToast('创建会话失败，请刷新页面重试');
    }
}

// ============ Event Binding ============
function bindEvents() {
    // Send message on button click
    sendBtn.addEventListener('click', sendMessage);

    // Send on Enter (Shift+Enter for newline)
    questionInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // Auto-resize textarea
    questionInput.addEventListener('input', () => {
        questionInput.style.height = 'auto';
        questionInput.style.height = Math.min(questionInput.scrollHeight, 120) + 'px';
    });

    // Subject change
    subjectSelect.addEventListener('change', (e) => {
        selectedSubject = e.target.value;
    });

    // New session
    newSessionBtn.addEventListener('click', async () => {
        await createSession();
        clearMessages();
        showWelcome();
        responseTimeDisplay.textContent = '--';
        showToast('已创建新会话');
    });

    // Clear history
    clearHistoryBtn.addEventListener('click', async () => {
        if (!sessionId) return;
        if (!confirm('确定清除当前会话的全部对话历史？')) return;
        try {
            await fetch(`/api/session/${sessionId}/messages`, { method: 'DELETE' });
            clearMessages();
            showWelcome();
            historyOffset = 0;
            historyHasMore = false;
            showToast('对话历史已清除');
        } catch (e) {
            console.error('清除历史失败:', e);
            showToast('清除失败，请重试');
        }
    });

    // Health check modal
    statusIndicator.addEventListener('click', showHealthModal);
    modalClose.addEventListener('click', () => healthModal.classList.remove('active'));
    healthModal.addEventListener('click', (e) => {
        if (e.target === healthModal) healthModal.classList.remove('active');
    });

    // Scroll-to-top: load older messages
    messagesEl.addEventListener('scroll', async () => {
        if (isLoadingHistory || !historyHasMore) return;
        if (messagesEl.scrollTop < 50) {
            await loadHistory(true);
        }
    });
}

// ============ History Loading ============
async function loadHistory(isScrollLoad = false) {
    if (!sessionId || isLoadingHistory || !historyHasMore && historyOffset > 0) return;
    if (!historyHasMore && historyOffset === 0) {
        // First load attempt
    }

    isLoadingHistory = true;
    const prevScrollHeight = messagesEl.scrollHeight;

    try {
        const res = await fetch(
            `/api/session/${sessionId}/messages?offset=${historyOffset}&limit=${HISTORY_PAGE_SIZE}`
        );
        const json = await res.json();

        if (json.code === 0 && json.data.messages.length > 0) {
            const messages = json.data.messages;
            historyHasMore = json.data.has_more;
            historyOffset += messages.length;

            if (isScrollLoad) {
                // Prepend older messages at the top (remove welcome first if visible)
                hideWelcome();
                const fragment = document.createDocumentFragment();
                // Messages come in chronological order, prepend them
                messages.forEach((msg) => {
                    const el = createMessageElement(msg.role, msg.content, msg.timestamp);
                    fragment.appendChild(el);
                });
                // Insert before the first message
                const firstMsg = messagesEl.querySelector('.message');
                if (firstMsg) {
                    messagesEl.insertBefore(fragment, firstMsg);
                } else {
                    messagesEl.appendChild(fragment);
                }
                // Maintain scroll position
                const newScrollHeight = messagesEl.scrollHeight;
                messagesEl.scrollTop = newScrollHeight - prevScrollHeight;
            } else {
                // Initial load: append messages at bottom
                hideWelcome();
                messages.forEach((msg) => {
                    appendMessage(msg.role, msg.content, false, msg.timestamp);
                });
            }

            if (messages.length > 0) {
                hideWelcome();
            }
        } else if (json.code === 0 && json.data.messages.length === 0 && historyOffset === 0) {
            // No history — show welcome
            showWelcome();
        }
    } catch (e) {
        console.error('加载历史失败:', e);
    } finally {
        isLoadingHistory = false;
    }
}

// ============ Send Message ============
async function sendMessage() {
    const question = questionInput.value.trim();
    if (!question || isStreaming || !sessionId) return;

    // Hide welcome message
    hideWelcome();

    // Add user message to UI
    appendMessage('user', question);

    // Clear input
    questionInput.value = '';
    questionInput.style.height = 'auto';

    // Disable input during streaming
    setInputEnabled(false);
    isStreaming = true;

    // Create placeholder for assistant response
    const assistantEl = appendMessage('assistant', '', true);

    try {
        const body = {
            session_id: sessionId,
            question: question,
        };
        if (selectedSubject) {
            body.subject = selectedSubject;
        }

        const res = await fetch('/api/chat/stream', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });

        if (!res.ok) {
            const errorJson = await res.json().catch(() => null);
            throw new Error(errorJson?.message || `HTTP ${res.status}`);
        }

        // Parse SSE stream
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let fullAnswer = '';
        let currentEvent = '';

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += decoder.decode(value, { stream: true });

            // Process complete SSE lines
            const lines = buffer.split('\n');
            buffer = lines.pop(); // Keep incomplete line in buffer

            for (const line of lines) {
                if (line.startsWith('event: ')) {
                    currentEvent = line.slice(7).trim();
                }

                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));

                        if (currentEvent === 'message' || data.token !== undefined) {
                            fullAnswer += data.token;
                            updateStreamingMessage(assistantEl, fullAnswer, true);
                        }

                        if (currentEvent === 'done' || data.session_id !== undefined) {
                            // Stream done
                            updateStreamingMessage(assistantEl, fullAnswer, false);
                            if (data.response_time_ms != null) {
                                responseTimeDisplay.textContent = data.response_time_ms + 'ms';
                            }
                        }

                        if (currentEvent === 'error' || data.error) {
                            updateStreamingMessage(assistantEl, '出错: ' + (data.error || '未知错误'), false);
                            assistantEl.querySelector('.message-bubble').style.color = '#ef4444';
                        }
                    } catch (parseErr) {
                        // Ignore malformed JSON lines
                    }
                }
            }
        }
    } catch (e) {
        updateStreamingMessage(assistantEl, '请求失败: ' + e.message, false);
        assistantEl.querySelector('.message-bubble').style.color = '#ef4444';
    } finally {
        isStreaming = false;
        setInputEnabled(true);
        questionInput.focus();
    }
}

// ============ Message Rendering ============
function createMessageElement(role, content, timestamp) {
    const msg = document.createElement('div');
    msg.className = `message ${role}`;

    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.textContent = content;
    msg.appendChild(bubble);

    const meta = document.createElement('div');
    meta.className = 'message-meta';
    meta.textContent = timestamp || formatTime(new Date());
    msg.appendChild(meta);

    return msg;
}

function appendMessage(role, content, isStream = false, timestamp = null) {
    const msg = createMessageElement(role, content, timestamp);
    if (isStream) {
        msg.classList.add('streaming');
    }
    messagesEl.appendChild(msg);
    scrollToBottom();
    return msg;
}

function updateStreamingMessage(el, text, streaming) {
    const bubble = el.querySelector('.message-bubble');
    bubble.textContent = text;
    if (streaming) {
        el.classList.add('streaming');
    } else {
        el.classList.remove('streaming');
    }
    scrollToBottom();
}

function showWelcome() {
    welcomeMessage.style.display = 'flex';
}

function hideWelcome() {
    welcomeMessage.style.display = 'none';
}

function clearMessages() {
    messagesEl.querySelectorAll('.message').forEach((el) => el.remove());
}

function scrollToBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function formatTime(date) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' });
}

function setInputEnabled(enabled) {
    sendBtn.disabled = !enabled;
    questionInput.disabled = !enabled;
}

// ============ Toast Notification ============
let toastEl = null;
let toastTimer = null;

function showToast(message, duration = 2500) {
    if (!toastEl) {
        toastEl = document.createElement('div');
        toastEl.className = 'toast';
        document.body.appendChild(toastEl);
    }
    toastEl.textContent = message;
    toastEl.classList.add('show');

    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
        toastEl.classList.remove('show');
    }, duration);
}

// ============ Health Check ============
async function checkHealth() {
    try {
        const res = await fetch('/api/health');
        const json = await res.json();
        if (json.code === 0) {
            const status = json.data.status;
            statusDot.className = 'status-dot ' + status;
            if (status === 'healthy') {
                statusText.textContent = '正常';
            } else if (status === 'degraded') {
                statusText.textContent = '部分异常';
            } else {
                statusText.textContent = '异常';
            }
        }
    } catch {
        statusDot.className = 'status-dot error';
        statusText.textContent = '离线';
    }
}

async function showHealthModal() {
    healthModal.classList.add('active');
    healthModalBody.innerHTML = '<div class="loading">检查中...</div>';

    try {
        const res = await fetch('/api/health');
        const json = await res.json();

        if (json.code === 0) {
            const { status, components } = json.data;
            const labels = { mysql: 'MySQL', redis: 'Redis', milvus: 'Milvus', llm: 'LLM' };
            const statusLabels = {
                healthy: '✅ 系统正常',
                degraded: '⚠️ 部分异常',
                unhealthy: '❌ 系统异常',
            };

            let html = `
                <div class="health-overall" style="text-align:center; padding:8px 0 16px; font-size:15px; font-weight:500; color:var(--gray-700);">
                    ${statusLabels[status] || status}
                </div>
            `;

            for (const [key, comp] of Object.entries(components)) {
                const isError = comp.status === 'error';
                const statusClass = isError ? 'error' : (comp.status || 'connected');
                const statusLabel = isError ? '异常' : '正常';
                const latency = comp.latency_ms != null ? comp.latency_ms + 'ms' : '--';
                html += `
                    <div class="health-item">
                        <span class="health-name">${labels[key] || key}</span>
                        <span class="health-status">
                            <span class="dot ${statusClass}"></span>
                            ${statusLabel}
                            <span class="health-latency">${latency}</span>
                        </span>
                    </div>
                `;
            }

            healthModalBody.innerHTML = html;
        } else {
            healthModalBody.innerHTML = '<div class="loading">获取健康数据失败</div>';
        }
    } catch {
        healthModalBody.innerHTML = '<div class="loading">无法连接服务器</div>';
    }
}

// ============ Start ============
document.addEventListener('DOMContentLoaded', init);
