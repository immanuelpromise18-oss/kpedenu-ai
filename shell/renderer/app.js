const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chatForm");
const promptInput = document.getElementById("promptInput");
const offlineToggle = document.getElementById("offlineToggle");
const voiceToggle = document.getElementById("voiceToggle");
const debugToolsToggle = document.getElementById("debugToolsToggle");
const brainStatus = document.getElementById("brainStatus");
const liveBar = document.getElementById("liveBar");
const liveText = document.getElementById("liveText");
const agentSelect = document.getElementById("agentSelect");
const agentDesc = document.getElementById("agentDesc");
const topbarTitle = document.querySelector(".topbar-title");
const micBtn = document.getElementById("micBtn");
const computerToggleBtn = document.getElementById("computerToggleBtn");
const closeComputerBtn = document.getElementById("closeComputerBtn");
const computerPane = document.getElementById("computerPane");
const computerImg = document.getElementById("computerImg");
const computerPlaceholder = document.getElementById("computerPlaceholder");
const computerUrl = document.getElementById("computerUrl");
const computerAction = document.getElementById("computerAction");
const computerCursor = document.getElementById("computerCursor");
const computerTerminal = document.getElementById("computerTerminal");

let activeAudio = null;
let termStarted = false;

function stopVoice() {
  if (activeAudio) {
    try {
      activeAudio.pause();
      activeAudio.currentTime = 0;
    } catch {}
    activeAudio = null;
  }
  if ("speechSynthesis" in window) {
    try {
      window.speechSynthesis.cancel();
    } catch {}
  }
}

function playHumanVoice(payload) {
  if (!voiceToggle || !voiceToggle.checked) return;
  stopVoice();
  if (payload.audio) {
    activeAudio = new Audio(payload.audio);
    activeAudio.play().catch(() => {});
    return;
  }
  if (payload.text && "speechSynthesis" in window) {
    const utter = new SpeechSynthesisUtterance(payload.text);
    const voices = window.speechSynthesis.getVoices();
    const eng = voices.find((v) => /en/i.test(v.lang) && /natural|google|samantha|aria/i.test(v.name))
      || voices.find((v) => /en/i.test(v.lang));
    if (eng) utter.voice = eng;
    utter.rate = 1.0;
    window.speechSynthesis.speak(utter);
  }
}

if (computerToggleBtn && computerPane) {
  computerToggleBtn.addEventListener("click", () => {
    computerPane.classList.toggle("hidden");
  });
}
if (closeComputerBtn && computerPane) {
  closeComputerBtn.addEventListener("click", () => {
    computerPane.classList.add("hidden");
  });
}

if (micBtn) {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recognition = null;
  let listening = false;
  micBtn.addEventListener("click", () => {
    stopVoice();
    if (!SpeechRec) {
      addBubble("tool", "Voice dictation is unavailable in this environment — type your message or enable system speech.");
      return;
    }
    if (listening && recognition) {
      recognition.stop();
      return;
    }
    recognition = new SpeechRec();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    listening = true;
    micBtn.classList.add("listening");
    micBtn.textContent = "...";
    setLiveStatus("Listening to you...");
    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript || "";
      if (transcript) {
        promptInput.value = transcript;
        chatForm.requestSubmit();
      }
    };
    recognition.onerror = () => {
      setLiveStatus("");
    };
    recognition.onend = () => {
      listening = false;
      micBtn.classList.remove("listening");
      micBtn.textContent = "Mic";
      setLiveStatus("");
    };
    try {
      recognition.start();
    } catch {
      listening = false;
      micBtn.classList.remove("listening");
      micBtn.textContent = "Mic";
      setLiveStatus("");
    }
  });
}

const agentMetaMap = new Map([
  ["default", { name: "Openskill Agent (All-in-One)", description: "General AI partner with all skills" }],
]);
let initialLoadPending = true;

function populateAgents(agents) {
  if (!agentSelect || !Array.isArray(agents)) return;
  const current = agentSelect.value || "default";
  agentMetaMap.clear();
  agentMetaMap.set("default", {
    name: "Openskill Agent (All-in-One)",
    description: "General AI partner with all skills",
  });

  const sorted = [...agents]
    .filter((a) => a && a.id && a.id !== "default")
    .sort((a, b) => String(a.name || a.id).localeCompare(String(b.name || b.id)));

  for (const a of sorted) {
    agentMetaMap.set(a.id, {
      name: a.name || a.id,
      description: a.description || "Specialist agent",
    });
  }

  agentSelect.innerHTML = "";
  const defaultOpt = document.createElement("option");
  defaultOpt.value = "default";
  defaultOpt.textContent = "Openskill Agent (All-in-One)";
  agentSelect.appendChild(defaultOpt);

  for (const a of sorted) {
    const opt = document.createElement("option");
    opt.value = a.id;
    opt.textContent = a.name || a.id;
    agentSelect.appendChild(opt);
  }

  agentSelect.value = agentMetaMap.has(current) ? current : "default";
  updateAgentDisplay();
}

function updateAgentDisplay() {
  const activeId = agentSelect ? agentSelect.value : "default";
  const meta = agentMetaMap.get(activeId) || agentMetaMap.get("default");
  if (agentDesc && meta) agentDesc.textContent = meta.description;
  if (topbarTitle && meta) {
    topbarTitle.textContent = activeId === "default" ? "Workspace Session" : meta.name;
  }
}

if (agentSelect) {
  agentSelect.addEventListener("change", () => {
    sessionId = "";
    updateAgentDisplay();
    const meta = agentMetaMap.get(agentSelect.value);
    if (meta) addBubble("tool", `Switched to specialist: ${meta.name}`);
  });
}

function setLiveStatus(text) {
  if (!liveBar || !liveText) return;
  if (text) {
    liveText.textContent = text;
    liveBar.classList.remove("hidden");
  } else {
    liveBar.classList.add("hidden");
  }
}
const stopBtn = document.getElementById("stopBtn");
const reloadBtn = document.getElementById("reloadBtn");
const welcomeCard = document.getElementById("welcomeCard");
const pickBuiltinBtn = document.getElementById("pickBuiltinBtn");
const pickOllamaBtn = document.getElementById("pickOllamaBtn");
const pickCloudBtn = document.getElementById("pickCloudBtn");

function applyBrainChoice(choice) {
  localStorage.setItem("openskill_brain_choice", choice);
  if (welcomeCard) welcomeCard.classList.add("hidden");
  if (choice === "builtin") {
    offlineToggle.checked = true;
    brainStatus.textContent = "Brain: Built-In Free Model (Offline-Ready)";
    addBubble("assistant", "Built-In Brain selected! I'm ready to work offline with no Ollama or API key required. You can switch to Ollama or Cloud API anytime.");
  } else if (choice === "ollama") {
    offlineToggle.checked = true;
    brainStatus.textContent = "Brain: Local Ollama (qwen3:1.7b)";
    addBubble("assistant", "Local Ollama mode selected! Ready for offline tasks.");
  } else {
    offlineToggle.checked = false;
    brainStatus.textContent = "Brain: Cloud API / OmniRoute → Built-In Fallback";
    addBubble("assistant", "Cloud API / OmniRoute mode selected! I'll use your fast cloud model when online and automatically fail over to local models when offline.");
  }
}

if (localStorage.getItem("openskill_brain_choice") && welcomeCard) {
  welcomeCard.classList.add("hidden");
}
if (pickBuiltinBtn) pickBuiltinBtn.addEventListener("click", () => applyBrainChoice("builtin"));
if (pickOllamaBtn) pickOllamaBtn.addEventListener("click", () => applyBrainChoice("ollama"));
if (pickCloudBtn) pickCloudBtn.addEventListener("click", () => applyBrainChoice("cloud"));

const approvalModal = document.getElementById("approvalModal");
const approvalRisk = document.getElementById("approvalRisk");
const approvalTool = document.getElementById("approvalTool");
const approvalReason = document.getElementById("approvalReason");
const approvalTarget = document.getElementById("approvalTarget");
const approvalCountdown = document.getElementById("approvalCountdown");
const denyBtn = document.getElementById("denyBtn");
const allowBtn = document.getElementById("allowBtn");

let sessionId = "";
let activeApprovalId = null;
let countdownTimer = null;

function addBubble(kind, text) {
  const div = document.createElement("div");
  div.className = `msg ${kind}`;
  div.textContent = text;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function closeApproval(decision) {
  if (!activeApprovalId) return;
  const reqId = activeApprovalId;
  activeApprovalId = null;
  if (countdownTimer) clearInterval(countdownTimer);
  approvalModal.classList.add("hidden");
  window.myagent.resolveApproval({ request_id: reqId, decision });
}

function openApproval(payload) {
  activeApprovalId = payload.request_id;
  approvalRisk.textContent = `RISK: ${String(payload.risk || "medium").toUpperCase()}`;
  approvalTool.textContent = payload.tool || "Tool Action";
  approvalReason.textContent = payload.reason || "";
  approvalTarget.textContent = payload.target || "";
  approvalModal.classList.remove("hidden");
  // Safety rule from OpenSky DESIGN.md: default focus always on Deny
  denyBtn.focus();

  let left = 24;
  approvalCountdown.textContent = `${left}s`;
  if (countdownTimer) clearInterval(countdownTimer);
  countdownTimer = setInterval(() => {
    left -= 1;
    approvalCountdown.textContent = `${left}s`;
    if (left <= 0) closeApproval("deny");
  }, 1000);
}

denyBtn.addEventListener("click", () => closeApproval("deny"));
allowBtn.addEventListener("click", () => closeApproval("allow"));

stopBtn.addEventListener("click", () => {
  stopVoice();
  window.myagent.cancel(sessionId);
  addBubble("tool", "[Emergency Stop requested]");
});

reloadBtn.addEventListener("click", () => {
  initialLoadPending = false;
  window.myagent.reloadAgents();
});

promptInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    chatForm.requestSubmit();
  }
});

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  stopVoice();
  const text = promptInput.value.trim();
  if (!text) return;
  promptInput.value = "";
  addBubble("user", text);
  brainStatus.textContent = "Brain: Thinking...";
  setLiveStatus("Thinking and planning...");
  await window.myagent.sendChat({
    session_id: sessionId,
    text,
    prefer_local: offlineToggle.checked,
    agent_id: agentSelect ? agentSelect.value : "default",
    voice_mode: voiceToggle ? voiceToggle.checked : false,
  });
});

window.myagent.onEvent((ev) => {
  if (ev.session_id) sessionId = ev.session_id;
  const p = ev.payload || {};
  if (ev.type === "status") {
    if (Array.isArray(p.agents)) populateAgents(p.agents);
    if (p.thinking === true) {
      brainStatus.textContent = "Brain: Thinking...";
      setLiveStatus("Thinking...");
    } else if (p.thinking === false) {
      setLiveStatus("");
    }
    if (p.provider) brainStatus.textContent = `Brain: ${p.provider} (${p.model || ""})`;
    if (p.emergency_stop) {
      setLiveStatus("");
      addBubble("tool", "[Emergency Stop triggered via hotkey]");
    }
    if (p.reloaded) {
      if (initialLoadPending) {
        initialLoadPending = false;
      } else {
        addBubble("tool", "[Skills & Agents reloaded]");
      }
    }
  } else if (ev.type === "tool.call") {
    const label = `Running ${p.tool || "action"}...`;
    brainStatus.textContent = label;
    setLiveStatus(label);
    if (debugToolsToggle && debugToolsToggle.checked) {
      addBubble("tool", `Calling ${p.tool} ${JSON.stringify(p.args || {})}`);
    }
  } else if (ev.type === "tool.result") {
    setLiveStatus("Reviewing result and preparing answer...");
    if (debugToolsToggle && debugToolsToggle.checked) {
      addBubble("tool", `[${p.ok ? "ok" : "denied/err"}] ${p.summary || ""}`);
    }
  } else if (ev.type === "approval.request") {
    setLiveStatus(`Waiting for your approval on ${p.tool || "action"}...`);
    openApproval(p);
  } else if (ev.type === "token") {
    setLiveStatus("");
    addBubble("assistant", p.delta || "");
  } else if (ev.type === "voice.audio") {
    playHumanVoice(p);
  } else if (ev.type === "computer.frame") {
    if (computerPane) computerPane.classList.remove("hidden");
    if (p.image && computerImg) {
      computerImg.src = p.image;
      computerImg.classList.remove("hidden");
      if (computerPlaceholder) computerPlaceholder.classList.add("hidden");
    }
    if (computerUrl && p.url) computerUrl.textContent = p.url;
    if (computerAction && p.action) {
      computerAction.textContent = p.action;
      setLiveStatus(`Agent Computer: ${p.action}`);
    }
    if (computerCursor) {
      if (p.cursor && typeof p.cursor.x === "number" && typeof p.cursor.y === "number") {
        const w = p.width || 1280;
        const h = p.height || 720;
        computerCursor.style.left = `${(p.cursor.x / w) * 100}%`;
        computerCursor.style.top = `${(p.cursor.y / h) * 100}%`;
        computerCursor.classList.remove("hidden");
      } else {
        computerCursor.classList.add("hidden");
      }
    }
  } else if (ev.type === "computer.terminal") {
    if (computerPane) computerPane.classList.remove("hidden");
    if (computerTerminal) {
      if (!termStarted) {
        computerTerminal.textContent = "";
        termStarted = true;
      }
      const line = `$ ${p.command || ""}\n${p.output || ""}\n`;
      computerTerminal.textContent += line;
      computerTerminal.scrollTop = computerTerminal.scrollHeight;
    }
  } else if (ev.type === "done") {
    setLiveStatus("");
  } else if (ev.type === "error") {
    setLiveStatus("");
    brainStatus.textContent = "Brain: Error (see chat)";
    addBubble("tool", `[error] ${p.reason || "Unknown error"}`);
  }
});

// Load specialist agents immediately on startup (silent)
window.myagent.reloadAgents();
