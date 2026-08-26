// =============================================
//   MindCare - Mental Health Companion
//   script.js
// =============================================


// --- DOM References ---
const chatBox        = document.getElementById("chat-box");
const messageInput   = document.getElementById("message-input");
const sendButton     = document.getElementById("send-btn");
const historyContent = document.getElementById("history-content");


// =============================================
//   VIEW SWITCHING
// =============================================

const VIEWS = ["chat", "dashboard", "history", "relax"];

function showView(name) {
    // Hide all panels
    VIEWS.forEach(v => {
        const el = document.getElementById("view-" + v);
        if (el) el.classList.add("hidden");
        const btn = document.getElementById("nav-" + v);
        if (btn) btn.classList.remove("active");
    });

    // Show requested panel
    const panel = document.getElementById("view-" + name);
    if (panel) panel.classList.remove("hidden");
    const navBtn = document.getElementById("nav-" + name);
    if (navBtn) navBtn.classList.add("active");

    // Side effects per view
    if (name === "history")   loadHistory();
    if (name === "dashboard") loadDashboard();
    if (name === "chat")      { resetBreathing(); if (messageInput) messageInput.focus(); }

    // Close mobile sidebar if open
    closeSidebar();
}

// Mobile sidebar toggle
function toggleSidebar() {
    const sidebar  = document.getElementById("sidebar");
    const overlay  = document.getElementById("sidebarOverlay");
    if (sidebar)  sidebar.classList.toggle("open");
    if (overlay)  overlay.classList.toggle("open");
}

function closeSidebar() {
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    if (sidebar)  sidebar.classList.remove("open");
    if (overlay)  overlay.classList.remove("open");
}

// Set greeting date on load
(function setGreetingDate() {
    const el = document.getElementById("greeting-date");
    if (!el) return;
    const now = new Date();
    el.textContent = now.toLocaleDateString("en-GB", {
        weekday: "long", year: "numeric", month: "long", day: "numeric"
    });
})();


// =============================================
//   HISTORY — Load, Filter & Render
// =============================================

let _allHistory = [];

async function loadHistory() {
    historyContent.innerHTML = `
        <div class="history-status">
            <span class="status-icon">⏳</span>
            Loading your chat history...
        </div>`;

    try {
        const response = await fetch("/api/history");
        if (!response.ok) throw new Error(`Server returned ${response.status}`);
        const data = await response.json();

        if (!data.history || data.history.length === 0) {
            historyContent.innerHTML = `
                <div class="history-status">
                    <span class="status-icon">💬</span>
                    No conversations yet.<br>Start chatting and your history will appear here.
                </div>`;
            return;
        }

        _allHistory = data.history;
        renderHistory(_allHistory);

    } catch (err) {
        historyContent.innerHTML = `
            <div class="history-status error">
                <span class="status-icon">⚠️</span>
                Could not load chat history.<br>Please check your connection and try again.
            </div>`;
    }
}

function filterHistory() {
    const query = (document.getElementById("history-search").value || "").toLowerCase();
    if (!query) { renderHistory(_allHistory); return; }
    const filtered = _allHistory.filter(r =>
        (r.user_message || "").toLowerCase().includes(query) ||
        (r.bot_response || "").toLowerCase().includes(query) ||
        (r.mood || "").toLowerCase().includes(query)
    );
    renderHistory(filtered);
}

function renderHistory(records) {
    historyContent.innerHTML = "";

    if (!records.length) {
        historyContent.innerHTML = `
            <div class="history-status">
                <span class="status-icon">🔍</span>
                No results found.
            </div>`;
        return;
    }

    records.forEach(record => {
        const card = document.createElement("div");
        card.classList.add("history-card");

        const sentimentClass = {
            "Positive": "sentiment-positive",
            "Negative": "sentiment-negative",
            "Neutral":  "sentiment-neutral"
        }[record.sentiment] || "sentiment-neutral";

        const confidencePct = Math.round((record.confidence || 0) * 100);

        card.innerHTML = `
            <div class="card-timestamp">🕐 ${escapeHtml(record.timestamp)}</div>
            <div class="card-body">
                <div class="card-row">
                    <span class="card-row-label user-label">You</span>
                    <div class="card-row-text user-text">${escapeHtml(record.user_message)}</div>
                </div>
                <div class="card-row">
                    <span class="card-row-label bot-label">MindCare</span>
                    <div class="card-row-text bot-text">${escapeHtml(record.bot_response)}</div>
                </div>
                <div class="card-meta">
                    <span class="chip mood">
                        <span class="chip-label">Mood</span> ${escapeHtml(record.mood)}
                    </span>
                    <span class="chip ${sentimentClass}">
                        <span class="chip-label">Sentiment</span> ${escapeHtml(record.sentiment)}
                    </span>
                    <span class="chip confidence">
                        <span class="chip-label">Confidence</span> ${confidencePct}%
                    </span>
                </div>
            </div>`;

        historyContent.appendChild(card);
    });
}


// =============================================
//   DASHBOARD — Load, Compute & Render
// =============================================

async function loadDashboard() {
    const statsEl = document.getElementById("dashboard-stats");
    const chartEl = document.getElementById("sentiment-chart");
    const moodsEl = document.getElementById("recent-moods");
    const subEl   = document.getElementById("greeting-sub");

    const loadingHtml = `
        <div class="dashboard-empty">
            <span class="status-icon">⏳</span>
            Loading wellness overview...
        </div>`;
    if (statsEl) statsEl.innerHTML = loadingHtml;
    if (chartEl) chartEl.innerHTML = "";
    if (moodsEl) moodsEl.innerHTML = "";

    try {
        const response = await fetch("/api/history");
        if (!response.ok) throw new Error(`Server returned ${response.status}`);
        const data = await response.json();

        if (!data.history || data.history.length === 0) {
            const emptyHtml = `
                <div class="dashboard-empty">
                    <span class="status-icon">💬</span>
                    No conversation data yet.<br>
                    Start chatting and your wellness overview will appear here.
                </div>`;
            if (statsEl) statsEl.innerHTML = emptyHtml;
            if (subEl)   subEl.textContent = "No conversations yet — start chatting!";
            return;
        }

        const stats = computeStats(data.history);

        if (subEl) subEl.textContent =
            `${stats.total} conversation${stats.total !== 1 ? "s" : ""} · Top mood: ${stats.topMood}`;

        renderStatCards(stats, statsEl);
        renderMoodRing(stats);
        renderSentimentChart(stats, chartEl);
        renderWeekChart(data.history);
        renderRecentMoods(data.history, moodsEl);

    } catch (err) {
        const errorHtml = `
            <div class="dashboard-empty" style="color:#c0392b;">
                <span class="status-icon">⚠️</span>
                Could not load wellness data.<br>Please check your connection and try again.
            </div>`;
        if (statsEl) statsEl.innerHTML = errorHtml;
    }
}


// --- Compute statistics ---
function computeStats(records) {
    const total = records.length;
    const moodCount = {};
    let positive = 0, negative = 0, neutral = 0;

    records.forEach(r => {
        const s = (r.sentiment || "").toLowerCase();
        if      (s === "positive") positive++;
        else if (s === "negative") negative++;
        else                       neutral++;

        const m = r.mood || "Unknown";
        moodCount[m] = (moodCount[m] || 0) + 1;
    });

    const topMood = Object.keys(moodCount).reduce(
        (a, b) => moodCount[a] >= moodCount[b] ? a : b, "—"
    );

    return { total, positive, negative, neutral, topMood, moodCount };
}


// --- Stat cards ---
function renderStatCards(stats, container) {
    if (!container) return;
    container.innerHTML = "";

    const cards = [
        { cls: "total",     icon: "💬", value: stats.total,                    label: "Total Conversations" },
        { cls: "mood-card", icon: "🧠", value: escapeHtml(stats.topMood),       label: "Most Common Mood"    },
        { cls: "positive",  icon: "😊", value: stats.positive,                  label: "Positive"            },
        { cls: "negative",  icon: "😔", value: stats.negative,                  label: "Negative"            },
        { cls: "neutral",   icon: "😐", value: stats.neutral,                   label: "Neutral"             }
    ];

    cards.forEach(c => {
        const card = document.createElement("div");
        card.classList.add("stat-card", c.cls);
        card.innerHTML = `
            <span class="stat-icon">${c.icon}</span>
            <span class="stat-value">${c.value}</span>
            <span class="stat-label">${c.label}</span>`;
        container.appendChild(card);
    });
}


// --- Mood ring ---
const MOOD_EMOJIS = {
    Happy: "😊", Sad: "😢", Stressed: "😰", Anxious: "😟",
    Angry: "😠", Lonely: "😔", Motivated: "💪", Neutral: "😶"
};

function renderMoodRing(stats) {
    const emojiEl = document.getElementById("mood-ring-emoji");
    const labelEl = document.getElementById("mood-ring-label");
    const legendEl = document.getElementById("mood-ring-legend");
    const ringEl  = document.getElementById("mood-ring");

    if (emojiEl) emojiEl.textContent = MOOD_EMOJIS[stats.topMood] || "😶";
    if (labelEl) labelEl.textContent = stats.topMood;

    // Build legend chips
    if (legendEl) {
        legendEl.innerHTML = "";
        Object.entries(stats.moodCount)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 4)
            .forEach(([mood, count]) => {
                const chip = document.createElement("span");
                chip.className = "chip mood";
                chip.textContent = `${MOOD_EMOJIS[mood] || "•"} ${mood} (${count})`;
                legendEl.appendChild(chip);
            });
    }
}


// --- Sentiment bar chart ---
function renderSentimentChart(stats, container) {
    if (!container) return;
    container.innerHTML = "";

    const total = stats.total || 1;
    const rows = [
        { label: "Positive", count: stats.positive, cls: "positive" },
        { label: "Negative", count: stats.negative, cls: "negative" },
        { label: "Neutral",  count: stats.neutral,  cls: "neutral"  }
    ];

    rows.forEach(row => {
        const pct = Math.round((row.count / total) * 100);
        const rowEl = document.createElement("div");
        rowEl.classList.add("bar-row");
        rowEl.innerHTML = `
            <span class="bar-row-label">${row.label}</span>
            <div class="bar-track">
                <div class="bar-fill ${row.cls}" style="width:0%" data-target="${pct}%"></div>
            </div>
            <span class="bar-count">${row.count} <small style="font-weight:400;color:#95a5a6;">(${pct}%)</small></span>`;
        container.appendChild(rowEl);
    });

    requestAnimationFrame(() => {
        container.querySelectorAll(".bar-fill").forEach(bar => {
            bar.style.width = bar.dataset.target;
        });
    });
}


// --- Weekly activity chart ---
function renderWeekChart(records) {
    const container = document.getElementById("week-chart");
    if (!container) return;
    container.innerHTML = "";

    const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
    const counts = [0, 0, 0, 0, 0, 0, 0];

    const now = new Date();
    // Find Monday of current week
    const dayOfWeek = now.getDay(); // 0=Sun
    const monday = new Date(now);
    monday.setDate(now.getDate() - ((dayOfWeek + 6) % 7));
    monday.setHours(0, 0, 0, 0);

    records.forEach(r => {
        if (!r.timestamp) return;
        const d = new Date(r.timestamp.replace(" ", "T"));
        const diff = Math.floor((d - monday) / 86400000);
        if (diff >= 0 && diff < 7) counts[diff]++;
    });

    const maxCount = Math.max(...counts, 1);

    days.forEach((day, i) => {
        const heightPct = Math.round((counts[i] / maxCount) * 100);
        const wrap = document.createElement("div");
        wrap.className = "week-bar-wrap";
        wrap.innerHTML = `
            <span class="week-bar-count">${counts[i] || ""}</span>
            <div class="week-bar" style="height:${Math.max(heightPct, 4)}%"></div>
            <span class="week-bar-label">${day}</span>`;
        container.appendChild(wrap);
    });
}


// --- Recent mood estimates table ---
function renderRecentMoods(records, container) {
    if (!container) return;
    container.innerHTML = "";

    const recent = records.slice(0, 10);
    const table = document.createElement("table");
    table.classList.add("mood-table");
    table.innerHTML = `
        <thead>
            <tr>
                <th>Date &amp; Time</th>
                <th>Estimated Mood</th>
                <th>Sentiment</th>
            </tr>
        </thead>`;

    const tbody = document.createElement("tbody");
    recent.forEach(record => {
        const sentimentKey = (record.sentiment || "neutral").toLowerCase();
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td class="td-timestamp">🕐 ${escapeHtml(record.timestamp)}</td>
            <td><span class="mood-pill">${escapeHtml(record.mood || "Unknown")}</span></td>
            <td><span class="sentiment-dot ${sentimentKey}">${escapeHtml(record.sentiment || "Neutral")}</span></td>`;
        tbody.appendChild(tr);
    });

    table.appendChild(tbody);
    container.appendChild(table);
}


// =============================================
//   UTILITIES
// =============================================

function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}


// =============================================
//   CHAT
// =============================================

function addMessage(text, role) {
    const bubble = document.createElement("div");
    bubble.classList.add("message", role === "user" ? "user-message" : "bot-message");
    bubble.textContent = text;
    chatBox.appendChild(bubble);
    scrollToBottom();
}

function showTypingIndicator() {
    const indicator = document.createElement("div");
    indicator.classList.add("message", "bot-message");
    indicator.id = "typing-indicator";
    indicator.textContent = "MindCare is typing...";
    chatBox.appendChild(indicator);
    scrollToBottom();
}

function removeTypingIndicator() {
    const indicator = document.getElementById("typing-indicator");
    if (indicator) indicator.remove();
}

function scrollToBottom() {
    chatBox.scrollTop = chatBox.scrollHeight;
}

async function sendMessage() {
    const userText = messageInput.value.trim();
    if (!userText) return;

    addMessage(userText, "user");
    messageInput.value = "";

    sendButton.disabled = true;
    sendButton.textContent = "Sending...";

    showTypingIndicator();

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: userText })
        });

        removeTypingIndicator();

        if (response.ok) {
            const data = await response.json();
            const botReply = data.response || data.reply || `I received your message: "${data.message}"`;
            addMessage(botReply, "bot");
        } else {
            const errorData = await response.json();
            addMessage(`Sorry, something went wrong: ${errorData.error || "Unknown error."}`, "bot");
        }

    } catch (networkError) {
        removeTypingIndicator();
        addMessage("I'm having trouble connecting. Please check your connection and try again.", "bot");
    }

    sendButton.disabled = false;
    sendButton.textContent = "Send ➤";
    messageInput.focus();
}

messageInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") sendMessage();
});


// =============================================
//   RELAX & BREATHE
// =============================================

const BREATH_PHASES = [
    { name: "Breathe In",  seconds: 4, size: "200px", emoji: "🌬️" },
    { name: "Hold",        seconds: 4, size: "200px", emoji: "🤫" },
    { name: "Breathe Out", seconds: 6, size: "110px", emoji: "😮💨" }
];

const CIRCLE_REST_SIZE = "110px";

let _breathInterval    = null;
let _breathPhaseIdx    = 0;
let _breathSecondsLeft = 0;
let _breathCycles      = 0;
let _breathRunning     = false;

function _breathEl(id) { return document.getElementById(id); }

function _applyPhase(phase) {
    const circle  = _breathEl("breath-circle");
    const phaseEl = _breathEl("breath-phase");
    const emojiEl = _breathEl("breath-emoji");
    const countEl = _breathEl("breath-countdown");

    if (phaseEl) phaseEl.textContent = phase.name;
    if (emojiEl) emojiEl.textContent = phase.emoji;
    if (countEl) countEl.textContent = _breathSecondsLeft + "s";

    if (circle) {
        circle.style.width  = phase.size;
        circle.style.height = phase.size;
    }

    const ring = _breathEl("breath-ring");
    if (ring) {
        ring.classList.remove("ring-inhale", "ring-hold", "ring-exhale");
        if (phase.name === "Breathe In")  ring.classList.add("ring-inhale");
        if (phase.name === "Hold")        ring.classList.add("ring-hold");
        if (phase.name === "Breathe Out") ring.classList.add("ring-exhale");
    }
}

function _breathClear() {
    if (_breathInterval !== null) {
        clearInterval(_breathInterval);
        _breathInterval = null;
    }
}

function _breathUpdateButtons(running, started) {
    const btnStart = _breathEl("btn-start");
    const btnPause = _breathEl("btn-pause");
    const btnReset = _breathEl("btn-reset");

    if (btnStart) btnStart.disabled = running;
    if (btnPause) {
        btnPause.disabled    = !running;
        btnPause.textContent = running ? "⏸ Pause" : "▶ Resume";
    }
    if (btnReset) btnReset.disabled = !started;
}

function _breathTick() {
    _breathSecondsLeft--;
    const countEl = _breathEl("breath-countdown");
    if (countEl) countEl.textContent = _breathSecondsLeft + "s";

    if (_breathSecondsLeft <= 0) {
        _breathPhaseIdx++;
        if (_breathPhaseIdx >= BREATH_PHASES.length) {
            _breathPhaseIdx = 0;
            _breathCycles++;
            const cyclesEl = _breathEl("breath-cycles");
            if (cyclesEl) cyclesEl.textContent = "Completed cycles: " + _breathCycles;
        }
        const phase = BREATH_PHASES[_breathPhaseIdx];
        _breathSecondsLeft = phase.seconds;
        _applyPhase(phase);
    }
}

function startBreathing() {
    if (_breathRunning) return;
    _breathRunning = true;

    if (_breathSecondsLeft <= 0) {
        _breathPhaseIdx    = 0;
        _breathSecondsLeft = BREATH_PHASES[0].seconds;
        _applyPhase(BREATH_PHASES[0]);
    }

    _breathClear();
    _breathInterval = setInterval(_breathTick, 1000);
    _breathUpdateButtons(true, true);
}

function pauseBreathing() {
    if (!_breathRunning) return;
    _breathRunning = false;
    _breathClear();
    const phaseEl = _breathEl("breath-phase");
    if (phaseEl) phaseEl.textContent = "Paused — press Resume to continue";
    _breathUpdateButtons(false, true);
}

function resetBreathing() {
    _breathClear();
    _breathRunning     = false;
    _breathPhaseIdx    = 0;
    _breathSecondsLeft = 0;
    _breathCycles      = 0;

    const circle   = _breathEl("breath-circle");
    const phaseEl  = _breathEl("breath-phase");
    const emojiEl  = _breathEl("breath-emoji");
    const countEl  = _breathEl("breath-countdown");
    const cyclesEl = _breathEl("breath-cycles");
    const ring     = _breathEl("breath-ring");

    if (circle)   { circle.style.width = CIRCLE_REST_SIZE; circle.style.height = CIRCLE_REST_SIZE; }
    if (phaseEl)  phaseEl.textContent  = "Press Start to begin";
    if (emojiEl)  emojiEl.textContent  = "🌿";
    if (countEl)  countEl.textContent  = "\u00a0";
    if (cyclesEl) cyclesEl.textContent = "Completed cycles: 0";
    if (ring)     ring.classList.remove("ring-inhale", "ring-hold", "ring-exhale");

    _breathUpdateButtons(false, false);
}
