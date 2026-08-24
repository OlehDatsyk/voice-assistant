/**
 * app.js
 * ======
 * Frontend application logic for the Voice Assistant dashboard.
 * No build step, no framework - plain modern JS talking to the FastAPI backend.
 */

const ICONS = [
  "logo",
  "mic",
  "send",
  "sun",
  "moon",
  "trash",
  "download",
  "settings",
  "history",
  "waveform",
  "plus",
];

const state = {
  conversationId: null,
  theme: localStorage.getItem("theme") || "dark",
  voices: [],
  currentVoice: "alloy",
  isRecording: false,
};

const els = {};

// --------------------------------------------------------------------------
// Bootstrapping
// --------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", async () => {
  cacheElements();
  await inlineIcons();
  applyTheme(state.theme);
  bindNav();
  bindThemeToggle();
  bindComposer();
  bindMicButton();
  bindNewConversation();
  bindMicTest();
  bindSettings();

  await checkHealth();
  await loadSettings();
  await loadHistory();
});

function cacheElements() {
  els.navButtons = document.querySelectorAll(".nav-item");
  els.views = document.querySelectorAll(".view");
  els.statusDot = document.getElementById("status-dot");
  els.statusText = document.getElementById("status-text");
  els.themeToggle = document.getElementById("theme-toggle");
  els.themeToggleLabel = document.getElementById("theme-toggle-label");

  els.chatMessages = document.getElementById("chat-messages");
  els.chatEmptyState = document.getElementById("chat-empty-state");
  els.composerForm = document.getElementById("composer-form");
  els.composerInput = document.getElementById("composer-input");
  els.micButton = document.getElementById("mic-button");
  els.newConversationBtn = document.getElementById("new-conversation-btn");
  els.chatSignalBars = document.getElementById("chat-signal-bars");
  els.chatTranscriptPreview = document.getElementById(
    "chat-transcript-preview",
  );
  els.chatVoiceSelect = document.getElementById("chat-voice-select");
  els.autoplayToggle = document.getElementById("autoplay-toggle");

  els.historyList = document.getElementById("history-list");

  els.settingsVoiceSelect = document.getElementById("settings-voice-select");
  els.settingsSystemPrompt = document.getElementById("settings-system-prompt");
  els.settingsSaveBtn = document.getElementById("settings-save-btn");
  els.settingsSaveConfirmation = document.getElementById(
    "settings-save-confirmation",
  );
  els.settingsModelName = document.getElementById("settings-model-name");

  els.mictestRecordBtn = document.getElementById("mictest-record-btn");
  els.mictestTranscribeBtn = document.getElementById("mictest-transcribe-btn");
  els.mictestPlayer = document.getElementById("mictest-player");
  els.mictestTranscript = document.getElementById("mictest-transcript");
  els.mictestSignalBars = document.getElementById("mictest-signal-bars");

  els.toast = document.getElementById("toast");
}

async function inlineIcons() {
  const cache = {};
  const nodes = document.querySelectorAll("[data-icon], #logo-icon");
  await Promise.all(
    ICONS.map(async (name) => {
      const response = await fetch(`/static/icons/${name}.svg`);
      cache[name] = await response.text();
    }),
  );
  nodes.forEach((node) => {
    const name = node.id === "logo-icon" ? "logo" : node.dataset.icon;
    if (cache[name]) {
      node.innerHTML = cache[name];
      node.querySelector("svg")?.classList.add("icon");
    }
  });
}

// --------------------------------------------------------------------------
// Navigation
// --------------------------------------------------------------------------
function bindNav() {
  els.navButtons.forEach((button) => {
    button.addEventListener("click", () => switchView(button.dataset.view));
  });
}

function switchView(view) {
  els.navButtons.forEach((button) => {
    button.classList.toggle("active", button.dataset.view === view);
  });
  els.views.forEach((section) => {
    section.classList.toggle("active", section.id === `view-${view}`);
  });
  if (view === "history") {
    loadHistory();
  }
}

// --------------------------------------------------------------------------
// Theme
// --------------------------------------------------------------------------
function bindThemeToggle() {
  els.themeToggle.addEventListener("click", () => {
    state.theme = state.theme === "dark" ? "light" : "dark";
    localStorage.setItem("theme", state.theme);
    applyTheme(state.theme);
  });
}

function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  const icon = theme === "dark" ? "moon" : "sun";
  const label = theme === "dark" ? "Dark mode" : "Light mode";
  els.themeToggleLabel.textContent = label;
  fetch(`/static/icons/${icon}.svg`)
    .then((r) => r.text())
    .then((svg) => {
      const holder = els.themeToggle.querySelector(".icon");
      holder.innerHTML = svg;
      holder.querySelector("svg")?.classList.add("icon");
    });
}

// --------------------------------------------------------------------------
// Health check
// --------------------------------------------------------------------------
async function checkHealth() {
  try {
    const response = await fetch("/api/health");
    const body = await response.json();
    const online = body.openai_configured;
    els.statusDot.classList.add(online ? "online" : "offline");
    els.statusText.textContent = online
      ? "OpenAI connected"
      : "API key missing";
    if (!online) {
      showToast(
        "Add your OPENAI_API_KEY to the .env file to enable voice & chat.",
        true,
      );
    }
  } catch (error) {
    els.statusDot.classList.add("offline");
    els.statusText.textContent = "Server unreachable";
  }
}

// --------------------------------------------------------------------------
// Chat - streaming via fetch + Server-Sent Events
// --------------------------------------------------------------------------
function bindComposer() {
  els.composerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = els.composerInput.value.trim();
    if (!text) return;
    els.composerInput.value = "";
    await sendMessage(text);
  });

  els.composerInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      els.composerForm.requestSubmit();
    }
  });
}

function bindNewConversation() {
  els.newConversationBtn.addEventListener("click", () => {
    state.conversationId = null;
    els.chatMessages.innerHTML = "";
    els.chatMessages.appendChild(els.chatEmptyState);
    els.chatEmptyState.style.display = "block";
  });
}

function appendMessage(role, text) {
  els.chatEmptyState.style.display = "none";
  const bubble = document.createElement("div");
  bubble.className = `msg ${role}`;
  bubble.textContent = text;
  els.chatMessages.appendChild(bubble);
  els.chatMessages.scrollTop = els.chatMessages.scrollHeight;
  return bubble;
}

async function sendMessage(text) {
  appendMessage("user", text);
  const assistantBubble = appendMessage("assistant", "");
  const visualizer = getChatVisualizer();
  visualizer.startAmbient("assistant");
  els.chatTranscriptPreview.textContent = "Nova is thinking...";

  let fullReply = "";
  try {
    const response = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        conversation_id: state.conversationId,
      }),
    });
    if (!response.ok || !response.body) {
      throw new Error(`Request failed (${response.status})`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split("\n\n");
      buffer = events.pop();

      for (const rawEvent of events) {
        const eventMatch = rawEvent.match(/^event: (.+)$/m);
        const dataMatch = rawEvent.match(/^data: (.+)$/m);
        if (!eventMatch || !dataMatch) continue;
        const type = eventMatch[1];
        const data = JSON.parse(dataMatch[1]);

        if (type === "conversation") {
          state.conversationId = data.conversation_id;
        } else if (type === "delta") {
          fullReply += data.text;
          assistantBubble.textContent = fullReply;
          els.chatMessages.scrollTop = els.chatMessages.scrollHeight;
        } else if (type === "error") {
          throw new Error(data.message);
        }
      }
    }
  } catch (error) {
    assistantBubble.textContent = fullReply || `⚠️ ${error.message}`;
    showToast(error.message, true);
  } finally {
    visualizer.stop();
    els.chatTranscriptPreview.textContent = "Idle";
  }

  if (fullReply && els.autoplayToggle.checked) {
    await speak(fullReply);
  }
}

function getChatVisualizer() {
  if (!state.chatVisualizer) {
    state.chatVisualizer = new SignalVisualizer(els.chatSignalBars, 24);
  }
  return state.chatVisualizer;
}

// --------------------------------------------------------------------------
// Microphone recording -> transcription -> auto-send
// --------------------------------------------------------------------------
function bindMicButton() {
  const recorder = new AudioRecorder();

  els.micButton.addEventListener("click", async () => {
    if (!state.isRecording) {
      try {
        const stream = await recorder.start();
        state.isRecording = true;
        els.micButton.classList.add("recording");
        els.chatTranscriptPreview.textContent = "Listening...";
        getChatVisualizer().attachStream(stream);
      } catch (error) {
        showToast(error.message, true);
      }
      return;
    }

    state.isRecording = false;
    els.micButton.classList.remove("recording");
    els.chatTranscriptPreview.textContent = "Transcribing...";
    getChatVisualizer().stop();

    try {
      const blob = await recorder.stop();
      const text = await transcribeBlob(blob);
      els.chatTranscriptPreview.textContent = "Idle";
      if (text) {
        await sendMessage(text);
      } else {
        showToast("No speech detected - try again.", true);
      }
    } catch (error) {
      showToast(error.message, true);
      els.chatTranscriptPreview.textContent = "Idle";
    }
  });
}

async function transcribeBlob(blob) {
  const formData = new FormData();
  formData.append("audio", blob, "recording.webm");
  const response = await fetch("/api/transcribe", {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    const body = await response
      .json()
      .catch(() => ({ detail: "Transcription failed." }));
    throw new Error(body.detail || "Transcription failed.");
  }
  const body = await response.json();
  return body.text;
}

// --------------------------------------------------------------------------
// Text-to-speech playback
// --------------------------------------------------------------------------
async function speak(text) {
  try {
    const response = await fetch("/api/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, voice: state.currentVoice }),
    });
    if (!response.ok) {
      const body = await response
        .json()
        .catch(() => ({ detail: "Speech synthesis failed." }));
      throw new Error(body.detail || "Speech synthesis failed.");
    }
    const audioBlob = await response.blob();
    const url = URL.createObjectURL(audioBlob);
    const audio = new Audio(url);
    audio.play().catch(() => {});
    audio.addEventListener("ended", () => URL.revokeObjectURL(url));
  } catch (error) {
    showToast(error.message, true);
  }
}

// --------------------------------------------------------------------------
// History
// --------------------------------------------------------------------------
async function loadHistory() {
  try {
    const response = await fetch("/api/conversations");
    const conversations = await response.json();
    renderHistory(conversations);
  } catch (error) {
    els.historyList.innerHTML = `<p class="view-subtitle">Could not load history.</p>`;
  }
}

function renderHistory(conversations) {
  if (!conversations.length) {
    els.historyList.innerHTML = `<p class="view-subtitle">No conversations yet - start one from Voice Chat.</p>`;
    return;
  }
  els.historyList.innerHTML = "";
  conversations.forEach((conversation) => {
    const item = document.createElement("div");
    item.className = "history-item";
    item.innerHTML = `
      <div>
        <div class="history-item-title">${escapeHtml(conversation.title)}</div>
        <div class="history-item-meta">${conversation.message_count} messages · updated ${formatDate(conversation.updated_at)}</div>
      </div>
      <div style="display:flex; gap:8px;">
        <button class="icon-button" data-action="export" title="Export"></button>
        <button class="icon-button danger" data-action="delete" title="Delete"></button>
      </div>
    `;
    item
      .querySelector("div")
      .addEventListener("click", () => openConversation(conversation.id));
    item
      .querySelector('[data-action="export"]')
      .addEventListener("click", (event) => {
        event.stopPropagation();
        window.open(`/api/conversations/${conversation.id}/export`, "_blank");
      });
    item
      .querySelector('[data-action="delete"]')
      .addEventListener("click", async (event) => {
        event.stopPropagation();
        await deleteConversation(conversation.id);
      });
    inlineIconInto(item.querySelector('[data-action="export"]'), "download");
    inlineIconInto(item.querySelector('[data-action="delete"]'), "trash");
    els.historyList.appendChild(item);
  });
}

async function inlineIconInto(el, name) {
  const response = await fetch(`/static/icons/${name}.svg`);
  el.innerHTML = await response.text();
  el.querySelector("svg")?.classList.add("icon");
}

async function openConversation(conversationId) {
  const response = await fetch(`/api/conversations/${conversationId}`);
  if (!response.ok) {
    showToast("Could not load that conversation.", true);
    return;
  }
  const conversation = await response.json();
  state.conversationId = conversation.id;
  els.chatMessages.innerHTML = "";
  if (conversation.messages.length === 0) {
    els.chatMessages.appendChild(els.chatEmptyState);
    els.chatEmptyState.style.display = "block";
  } else {
    conversation.messages.forEach((message) =>
      appendMessage(message.role, message.content),
    );
  }
  switchView("chat");
}

async function deleteConversation(conversationId) {
  await fetch(`/api/conversations/${conversationId}`, { method: "DELETE" });
  if (state.conversationId === conversationId) {
    state.conversationId = null;
  }
  await loadHistory();
}

// --------------------------------------------------------------------------
// Settings
// --------------------------------------------------------------------------
async function loadSettings() {
  try {
    const response = await fetch("/api/settings");
    const body = await response.json();
    state.voices = body.available_voices;
    state.currentVoice = body.current.voice;

    populateVoiceSelect(
      els.chatVoiceSelect,
      body.available_voices,
      body.current.voice,
    );
    populateVoiceSelect(
      els.settingsVoiceSelect,
      body.available_voices,
      body.current.voice,
    );
    els.settingsSystemPrompt.value = body.current.system_prompt;
    els.settingsModelName.textContent = body.current.chat_model;

    els.chatVoiceSelect.addEventListener("change", () => {
      state.currentVoice = els.chatVoiceSelect.value;
    });
  } catch (error) {
    showToast("Could not load settings from the server.", true);
  }
}

function populateVoiceSelect(select, voices, current) {
  select.innerHTML = "";
  voices.forEach((voice) => {
    const option = document.createElement("option");
    option.value = voice;
    option.textContent = voice.charAt(0).toUpperCase() + voice.slice(1);
    option.selected = voice === current;
    select.appendChild(option);
  });
}

function bindSettings() {
  els.settingsSaveBtn.addEventListener("click", async () => {
    try {
      const response = await fetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          voice: els.settingsVoiceSelect.value,
          system_prompt: els.settingsSystemPrompt.value,
        }),
      });
      if (!response.ok) throw new Error("Failed to save settings.");
      const body = await response.json();
      state.currentVoice = body.voice;
      populateVoiceSelect(els.chatVoiceSelect, state.voices, body.voice);
      els.settingsSaveConfirmation.textContent = "Saved ✓";
      setTimeout(() => (els.settingsSaveConfirmation.textContent = ""), 2500);
    } catch (error) {
      showToast(error.message, true);
    }
  });
}

// --------------------------------------------------------------------------
// Microphone Test
// --------------------------------------------------------------------------
function bindMicTest() {
  const recorder = new AudioRecorder();
  const visualizer = new SignalVisualizer(els.mictestSignalBars, 32);
  let lastBlob = null;

  els.mictestRecordBtn.addEventListener("click", async () => {
    if (els.mictestRecordBtn.textContent === "Start test recording") {
      try {
        const stream = await recorder.start();
        visualizer.attachStream(stream);
        els.mictestRecordBtn.textContent = "Stop recording";
        els.mictestTranscribeBtn.disabled = true;
        els.mictestPlayer.style.display = "none";
        els.mictestTranscript.textContent = "";
      } catch (error) {
        showToast(error.message, true);
      }
      return;
    }

    visualizer.stop();
    els.mictestRecordBtn.textContent = "Start test recording";
    lastBlob = await recorder.stop();
    const url = URL.createObjectURL(lastBlob);
    els.mictestPlayer.src = url;
    els.mictestPlayer.style.display = "block";
    els.mictestTranscribeBtn.disabled = false;
  });

  els.mictestTranscribeBtn.addEventListener("click", async () => {
    if (!lastBlob) return;
    els.mictestTranscript.textContent = "Transcribing...";
    try {
      const text = await transcribeBlob(lastBlob);
      els.mictestTranscript.textContent = text
        ? `“${text}”`
        : "No speech detected.";
    } catch (error) {
      els.mictestTranscript.textContent = "";
      showToast(error.message, true);
    }
  });
}

// --------------------------------------------------------------------------
// Utilities
// --------------------------------------------------------------------------
function showToast(message, isError = false) {
  els.toast.textContent = message;
  els.toast.classList.toggle("error", isError);
  els.toast.classList.add("visible");
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(
    () => els.toast.classList.remove("visible"),
    4000,
  );
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value;
  return div.innerHTML;
}

function formatDate(isoString) {
  try {
    return new Date(isoString).toLocaleString();
  } catch {
    return isoString;
  }
}
