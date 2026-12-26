const messagesEl = document.getElementById("messages");
const messagesInner = document.getElementById("messagesInner") || messagesEl;
const quickGrid = document.getElementById("quickGrid");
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
const projectSelect = document.getElementById("projectSelect");
const projectPathHint = document.getElementById("projectPathHint");
const newProjectBtn = document.getElementById("newProjectBtn");
const resumeModal = document.getElementById("resumeModal");
const resumeSummary = document.getElementById("resumeSummary");
const resumeContinueBtn = document.getElementById("resumeContinueBtn");
const resumeNewProjectBtn = document.getElementById("resumeNewProjectBtn");
const resumeFreshBtn = document.getElementById("resumeFreshBtn");
const newProjectModal = document.getElementById("newProjectModal");
const newProjectForm = document.getElementById("newProjectForm");
const newProjectNameInput = document.getElementById("newProjectNameInput");
const newProjectParentInput = document.getElementById("newProjectParentInput");
const browseProjectParentBtn = document.getElementById("browseProjectParentBtn");
const openExistingFolderBtn = document.getElementById("openExistingFolderBtn");
const cancelNewProjectBtn = document.getElementById("cancelNewProjectBtn");
const topbarTitle = document.querySelector(".topbar-title");
const specialistCountPill = document.getElementById("specialistCountPill");
const micBtn = document.getElementById("micBtn");
const micLabel = document.getElementById("micLabel");
const connectDesktopBtn = document.getElementById("connectDesktopBtn");
const connectDesktopLabel = document.getElementById("connectDesktopLabel");
const computerToggleBtn = document.getElementById("computerToggleBtn");
const closeComputerBtn = document.getElementById("closeComputerBtn");
const computerPane = document.getElementById("computerPane");
const computerImg = document.getElementById("computerImg");
const computerPlaceholder = document.getElementById("computerPlaceholder");
const computerUrl = document.getElementById("computerUrl");
const computerAction = document.getElementById("computerAction");
const computerCursor = document.getElementById("computerCursor");
const toggleTermBtn = document.getElementById("toggleTermBtn");
const computerTermCard = document.getElementById("computerTermCard");
const computerTerminal = document.getElementById("computerTerminal");
const userTermForm = document.getElementById("userTermForm");
const userTermInput = document.getElementById("userTermInput");
const attachBtn = document.getElementById("attachBtn");
const sidebarUploadBtn = document.getElementById("sidebarUploadBtn");
const uploadsList = document.getElementById("uploadsList");
const attachmentBar = document.getElementById("attachmentBar");

let activeAudio = null;
let termStarted = false;
let pendingAttachments = [];
let currentProject = null;
let startupResumeData = null;
let hasPromptedResume = false;
let lastSentPrompt = null;

function clearChatMessages() {
  if (!messagesInner) return;
  messagesInner.querySelectorAll(".msg-row").forEach((el) => el.remove());
}

function updateProjectUI(state) {
  if (!state) return;
  const active = state.active_project || null;
  currentProject = active;
  const list = Array.isArray(state.projects) ? state.projects : [];

  if (projectSelect) {
    projectSelect.innerHTML = "";
    const defaultOpt = document.createElement("option");
    defaultOpt.value = "";
    defaultOpt.textContent = "Default Workspace";
    projectSelect.appendChild(defaultOpt);

    for (const proj of list) {
      const opt = document.createElement("option");
      opt.value = proj.id;
      opt.textContent = proj.name || proj.folder_path;
      projectSelect.appendChild(opt);
    }
    projectSelect.value = active && active.id ? active.id : "";
  }

  if (projectPathHint) {
    if (active && active.folder_path) {
      projectPathHint.textContent = active.folder_path;
      projectPathHint.title = active.folder_path;
    } else {
      projectPathHint.textContent = "No project folder selected";
      projectPathHint.title = "";
    }
  }
}

function renderRestoredSession(state) {
  if (welcomeCard) welcomeCard.classList.add("hidden");
  if (quickGrid) quickGrid.classList.add("hidden");
  clearChatMessages();

  const lastSess = state.last_session || null;
  if (lastSess && lastSess.agent_id && agentSelect && agentMetaMap.has(lastSess.agent_id)) {
    agentSelect.value = lastSess.agent_id;
    updateAgentDisplay();
  }

  const msgs = Array.isArray(state.messages) ? state.messages : [];
  for (const m of msgs) {
    if (m && (m.role === "user" || m.role === "assistant") && m.content) {
      addBubble(m.role, m.content);
    }
  }

  if (lastSess && lastSess.id) {
    sessionId = lastSess.id;
  }
}

function openResumePrompt(state) {
  if (!resumeModal || !resumeSummary) return;
  startupResumeData = state;
  resumeSummary.innerHTML = "";

  const active = state.active_project;
  const lastSess = state.last_session;

  const titleEl = document.createElement("div");
  titleEl.className = "resume-summary-title";
  titleEl.textContent = active ? `Project: ${active.name}` : `Last Session: ${(lastSess && lastSess.title) || "Previous Chat"}`;
  resumeSummary.appendChild(titleEl);

  if (active && active.folder_path) {
    const pathEl = document.createElement("div");
    pathEl.className = "resume-summary-path";
    pathEl.textContent = active.folder_path;
    resumeSummary.appendChild(pathEl);
  }

  if (lastSess && lastSess.title && active) {
    const sessEl = document.createElement("div");
    sessEl.textContent = `Session: ${lastSess.title}`;
    resumeSummary.appendChild(sessEl);
  }

  if (lastSess && lastSess.last_message_preview) {
    const prevEl = document.createElement("div");
    prevEl.textContent = `Last message: "${lastSess.last_message_preview}"`;
    resumeSummary.appendChild(prevEl);
  }

  resumeModal.classList.remove("hidden");
  if (resumeContinueBtn) resumeContinueBtn.focus();
}

async function openNewProjectModal() {
  if (resumeModal) resumeModal.classList.add("hidden");
  if (!newProjectModal) return;
  if (newProjectParentInput && !newProjectParentInput.value && window.myagent.getDefaultProjectsRoot) {
    const rootRes = await window.myagent.getDefaultProjectsRoot();
    if (rootRes && rootRes.path) newProjectParentInput.value = rootRes.path;
  }
  newProjectModal.classList.remove("hidden");
  if (newProjectNameInput) newProjectNameInput.focus();
}

if (newProjectBtn) {
  newProjectBtn.addEventListener("click", () => {
    openNewProjectModal();
  });
}
if (resumeNewProjectBtn) {
  resumeNewProjectBtn.addEventListener("click", () => {
    openNewProjectModal();
  });
}
if (cancelNewProjectBtn && newProjectModal) {
  cancelNewProjectBtn.addEventListener("click", () => {
    newProjectModal.classList.add("hidden");
  });
}
if (browseProjectParentBtn && newProjectParentInput) {
  browseProjectParentBtn.addEventListener("click", async () => {
    if (!window.myagent.pickFolder) return;
    const res = await window.myagent.pickFolder();
    if (res && !res.canceled && res.folder_path) {
      newProjectParentInput.value = res.folder_path;
    }
  });
}
if (openExistingFolderBtn && newProjectModal) {
  openExistingFolderBtn.addEventListener("click", async () => {
    if (!window.myagent.pickFolder || !window.myagent.openProject) return;
    const res = await window.myagent.pickFolder();
    if (res && !res.canceled && res.folder_path) {
      await window.myagent.openProject({ folder_path: res.folder_path, resume_session: true });
      newProjectModal.classList.add("hidden");
    }
  });
}
if (newProjectForm && newProjectNameInput) {
  newProjectForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const folderName = newProjectNameInput.value.trim();
    const parentDir = newProjectParentInput ? newProjectParentInput.value.trim() : "";
    if (!folderName || !window.myagent.createProjectFolder || !window.myagent.createProject) return;
    const created = await window.myagent.createProjectFolder({ parent_dir: parentDir, folder_name: folderName });
    if (!created || !created.ok) {
      addBubble("tool", `[error] ${(created && created.error) || "Could not create folder"}`);
      return;
    }
    await window.myagent.createProject({ name: created.name, folder_path: created.folder_path });
    newProjectNameInput.value = "";
    if (newProjectModal) newProjectModal.classList.add("hidden");
  });
}
if (resumeContinueBtn) {
  resumeContinueBtn.addEventListener("click", async () => {
    if (resumeModal) resumeModal.classList.add("hidden");
    if (!startupResumeData) return;
    if (startupResumeData.active_project && startupResumeData.active_project.id && window.myagent.openProject) {
      await window.myagent.openProject({
        project_id: startupResumeData.active_project.id,
        resume_session: true,
      });
    } else {
      renderRestoredSession(startupResumeData);
    }
  });
}
if (resumeFreshBtn) {
  resumeFreshBtn.addEventListener("click", async () => {
    if (resumeModal) resumeModal.classList.add("hidden");
    if (startupResumeData && startupResumeData.active_project && startupResumeData.active_project.id && window.myagent.openProject) {
      await window.myagent.openProject({
        project_id: startupResumeData.active_project.id,
        resume_session: false,
      });
    } else {
      sessionId = "";
      clearChatMessages();
    }
  });
}
if (projectSelect) {
  projectSelect.addEventListener("change", async () => {
    const selectedId = projectSelect.value;
    if (!selectedId) {
      sessionId = "";
      currentProject = null;
      if (projectPathHint) {
        projectPathHint.textContent = "Default Workspace";
        projectPathHint.title = "";
      }
      return;
    }
    if (window.myagent.openProject) {
      await window.myagent.openProject({ project_id: selectedId, resume_session: true });
    }
  });
}

function formatBytes(bytes) {
  const n = Number(bytes) || 0;
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

function addPendingAttachment(file) {
  if (!file || !file.path) return;
  if (!pendingAttachments.some((a) => a.path === file.path)) {
    pendingAttachments.push({ name: file.name, path: file.path, size: file.size || 0 });
    renderAttachmentBar();
  }
}

function renderAttachmentBar() {
  if (!attachmentBar) return;
  attachmentBar.innerHTML = "";
  if (pendingAttachments.length === 0) {
    attachmentBar.classList.add("hidden");
    return;
  }
  attachmentBar.classList.remove("hidden");
  pendingAttachments.forEach((file, idx) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.title = file.path;
    const label = document.createElement("span");
    label.textContent = `${file.name} (${formatBytes(file.size)})`;
    const rm = document.createElement("button");
    rm.type = "button";
    rm.className = "chip-remove";
    rm.textContent = "×";
    rm.title = "Remove attachment";
    rm.addEventListener("click", () => {
      pendingAttachments.splice(idx, 1);
      renderAttachmentBar();
    });
    chip.appendChild(label);
    chip.appendChild(rm);
    attachmentBar.appendChild(chip);
  });
}

async function refreshUploadsList() {
  if (!uploadsList || !window.myagent.listUploads) return;
  const files = await window.myagent.listUploads();
  uploadsList.innerHTML = "";
  if (!Array.isArray(files) || files.length === 0) {
    const empty = document.createElement("div");
    empty.className = "hint";
    empty.textContent = "No files uploaded yet";
    uploadsList.appendChild(empty);
    return;
  }
  for (const file of files) {
    const row = document.createElement("div");
    row.className = "upload-row";
    const nameBtn = document.createElement("button");
    nameBtn.type = "button";
    nameBtn.className = "upload-name";
    nameBtn.textContent = file.name;
    nameBtn.title = `Click to attach ${file.name} (${formatBytes(file.size)})`;
    nameBtn.addEventListener("click", () => addPendingAttachment(file));
    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "upload-del";
    delBtn.textContent = "×";
    delBtn.title = `Delete ${file.name}`;
    delBtn.addEventListener("click", async () => {
      await window.myagent.deleteUpload(file.name);
      pendingAttachments = pendingAttachments.filter((a) => a.path !== file.path);
      renderAttachmentBar();
      refreshUploadsList();
    });
    row.appendChild(nameBtn);
    row.appendChild(delBtn);
    uploadsList.appendChild(row);
  }
}

async function handlePickFiles() {
  if (!window.myagent.pickFiles) return;
  const res = await window.myagent.pickFiles();
  if (res && !res.canceled && Array.isArray(res.files)) {
    for (const f of res.files) addPendingAttachment(f);
    refreshUploadsList();
  }
}

if (attachBtn) attachBtn.addEventListener("click", handlePickFiles);
if (sidebarUploadBtn) sidebarUploadBtn.addEventListener("click", handlePickFiles);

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
if (connectDesktopBtn) {
  connectDesktopBtn.addEventListener("click", async () => {
    if (!window.myagent.connectLiveDesktop) return;
    setLiveStatus("Approve 'Allow Remote Interaction' + Share in the GNOME popup...");
    if (connectDesktopLabel) connectDesktopLabel.textContent = "Connecting...";
    await window.myagent.connectLiveDesktop();
  });
}
if (toggleTermBtn && computerTermCard) {
  toggleTermBtn.addEventListener("click", () => {
    const isHidden = computerTermCard.classList.toggle("hidden");
    if (!isHidden && userTermInput) userTermInput.focus();
  });
}
if (userTermForm && userTermInput) {
  userTermForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const cmd = userTermInput.value.trim();
    if (!cmd) return;
    userTermInput.value = "";
    if (window.myagent.runUserCommand) {
      await window.myagent.runUserCommand(cmd);
    }
  });
}

if (micBtn) {
  let mediaRecorder = null;
  let mediaStream = null;
  let recordedChunks = [];
  let recordingTimer = null;
  let recording = false;

  const setMicLabel = (text) => {
    if (micLabel) micLabel.textContent = text;
    else micBtn.textContent = text;
  };

  const cleanupStream = () => {
    if (recordingTimer) {
      clearTimeout(recordingTimer);
      recordingTimer = null;
    }
    if (mediaStream) {
      mediaStream.getTracks().forEach((t) => {
        try { t.stop(); } catch {}
      });
      mediaStream = null;
    }
    mediaRecorder = null;
    recording = false;
    micBtn.classList.remove("listening");
    setMicLabel("Mic");
  };

  const pickMimeType = () => {
    if (typeof MediaRecorder === "undefined" || !MediaRecorder.isTypeSupported) return "";
    const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/ogg"];
    return candidates.find((c) => MediaRecorder.isTypeSupported(c)) || "";
  };

  micBtn.addEventListener("click", async () => {
    stopVoice();
    if (recording && mediaRecorder && mediaRecorder.state === "recording") {
      mediaRecorder.stop();
      return;
    }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || typeof MediaRecorder === "undefined") {
      addBubble("tool", "[mic] Microphone capture is unavailable in this environment.");
      return;
    }
    try {
      mediaStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chosenMime = pickMimeType();
      recordedChunks = [];
      mediaRecorder = chosenMime
        ? new MediaRecorder(mediaStream, { mimeType: chosenMime })
        : new MediaRecorder(mediaStream);

      mediaRecorder.ondataavailable = (ev) => {
        if (ev.data && ev.data.size > 0) recordedChunks.push(ev.data);
      };

      mediaRecorder.onstop = () => {
        const finalMime = (mediaRecorder && mediaRecorder.mimeType) || chosenMime || "audio/webm";
        const blob = new Blob(recordedChunks, { type: finalMime });
        recordedChunks = [];
        cleanupStream();
        if (!blob.size) {
          setLiveStatus("");
          addBubble("tool", "[mic] No audio was recorded — please check your microphone.");
          return;
        }
        setLiveStatus("Transcribing your voice...");
        const reader = new FileReader();
        reader.onloadend = async () => {
          const dataUrl = String(reader.result || "");
          const base64 = dataUrl.includes(",") ? dataUrl.split(",", 2)[1] : dataUrl;
          if (!base64 || !window.myagent.transcribeAudio) {
            setLiveStatus("");
            addBubble("tool", "[mic] Could not send recorded audio to engine.");
            return;
          }
          await window.myagent.transcribeAudio({ audio_b64: base64, mime_type: finalMime });
        };
        reader.onerror = () => {
          setLiveStatus("");
          addBubble("tool", "[mic] Failed to read recorded audio.");
        };
        reader.readAsDataURL(blob);
      };

      mediaRecorder.start();
      recording = true;
      micBtn.classList.add("listening");
      setMicLabel("Stop");
      setLiveStatus("Listening... click Stop when finished");
      recordingTimer = setTimeout(() => {
        if (recording && mediaRecorder && mediaRecorder.state === "recording") {
          mediaRecorder.stop();
        }
      }, 30000);
    } catch (err) {
      cleanupStream();
      setLiveStatus("");
      addBubble("tool", `[mic] Could not access microphone: ${(err && err.message) || err}`);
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
  if (specialistCountPill) {
    specialistCountPill.textContent = `${agentMetaMap.size} Specialists Ready`;
  }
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
const approvalDetails = document.getElementById("approvalDetails");
const approvalTarget = document.getElementById("approvalTarget");
const approvalCountdown = document.getElementById("approvalCountdown");
const denyBtn = document.getElementById("denyBtn");
const allowBtn = document.getElementById("allowBtn");

let sessionId = "";
let activeApprovalId = null;
let countdownTimer = null;

function appendSafeRichText(container, text) {
  const str = String(text || "");
  const tokenRe = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  const parts = str.split(tokenRe);
  for (const part of parts) {
    if (!part) continue;
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      const strong = document.createElement("strong");
      strong.textContent = part.slice(2, -2);
      container.appendChild(strong);
    } else if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      const code = document.createElement("code");
      code.className = "inline-code";
      code.textContent = part.slice(1, -1);
      container.appendChild(code);
    } else {
      container.appendChild(document.createTextNode(part));
    }
  }
}

function addBubble(kind, text, opts = {}) {
  const row = document.createElement("div");
  row.className = `msg-row ${kind}`;

  if (kind === "user" || kind === "assistant") {
    const sender = document.createElement("div");
    sender.className = "msg-sender";
    if (kind === "user") {
      sender.textContent = "You";
    } else {
      const activeId = agentSelect ? agentSelect.value : "default";
      const meta = agentMetaMap.get(activeId);
      sender.textContent = activeId === "default" ? "Openskill Agent" : (meta ? meta.name : activeId);
    }
    row.appendChild(sender);
  }

  const div = document.createElement("div");
  div.className = `msg ${kind}`;
  if (kind === "assistant") {
    appendSafeRichText(div, text);
  } else {
    div.textContent = text;
  }
  row.appendChild(div);

  if (kind === "user") {
    const actions = document.createElement("div");
    actions.className = "msg-actions";
    const resendBtn = document.createElement("button");
    resendBtn.type = "button";
    resendBtn.className = "msg-action-btn";
    resendBtn.title = "Resend this message";
    resendBtn.textContent = "Resend";
    const resendText = opts.resendText || text;
    const resendAttachments = Array.isArray(opts.resendAttachments) ? [...opts.resendAttachments] : [];
    resendBtn.addEventListener("click", () => {
      submitPrompt(resendText, resendAttachments);
    });
    actions.appendChild(resendBtn);
    row.appendChild(actions);
  } else if (opts.retryLast && lastSentPrompt) {
    const actions = document.createElement("div");
    actions.className = "msg-actions";
    const retryBtn = document.createElement("button");
    retryBtn.type = "button";
    retryBtn.className = "msg-action-btn";
    retryBtn.title = "Retry sending your last message";
    retryBtn.textContent = "Retry last message";
    retryBtn.addEventListener("click", () => {
      if (lastSentPrompt) {
        submitPrompt(lastSentPrompt.text, lastSentPrompt.attachments);
      }
    });
    actions.appendChild(retryBtn);
    row.appendChild(actions);
  }

  messagesInner.appendChild(row);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

async function submitPrompt(text, attachments = []) {
  const cleanText = String(text || "").trim();
  const attached = Array.isArray(attachments) ? [...attachments] : [];
  if (!cleanText && attached.length === 0) return;

  stopVoice();
  if (quickGrid) quickGrid.classList.add("hidden");
  lastSentPrompt = { text: cleanText, attachments: attached };

  const bubbleText = attached.length
    ? `${cleanText}\n[Attached: ${attached.map((a) => a.name).join(", ")}]`
    : cleanText;
  addBubble("user", bubbleText, { resendText: cleanText, resendAttachments: attached });
  brainStatus.textContent = "Brain: Thinking...";
  setLiveStatus("Thinking and planning...");
  await window.myagent.sendChat({
    session_id: sessionId,
    text: cleanText,
    prefer_local: offlineToggle.checked,
    agent_id: agentSelect ? agentSelect.value : "default",
    voice_mode: voiceToggle ? voiceToggle.checked : false,
    attachments: attached,
  });
}

document.querySelectorAll(".quick-card").forEach((card) => {
  card.addEventListener("click", () => {
    const targetAgent = card.dataset.agent;
    const promptText = card.dataset.prompt || "";
    if (targetAgent && agentSelect && agentMetaMap.has(targetAgent)) {
      agentSelect.value = targetAgent;
      sessionId = "";
      updateAgentDisplay();
    }
    if (quickGrid) quickGrid.classList.add("hidden");
    if (welcomeCard) welcomeCard.classList.add("hidden");
    promptInput.value = promptText;
    chatForm.requestSubmit();
  });
});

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
  approvalTool.textContent = payload.human_title || payload.tool || "Permission Request";
  approvalReason.textContent =
    payload.human_message || payload.reason || "Openskill Agent needs your permission to continue.";
  approvalTarget.textContent = payload.target || "";
  if (approvalDetails) approvalDetails.open = false;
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
  const rawText = promptInput.value.trim();
  if (!rawText && pendingAttachments.length === 0) return;
  const attached = [...pendingAttachments];
  pendingAttachments = [];
  renderAttachmentBar();

  const text = rawText || "Please inspect the attached file(s).";
  promptInput.value = "";
  await submitPrompt(text, attached);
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
    const isTermTool = p.tool === "computer.run_terminal" || p.tool === "shell.run";
    const showRaw = Boolean(debugToolsToggle && debugToolsToggle.checked);
    let label = `Running ${p.tool || "action"}...`;
    if (!showRaw) {
      if (p.tool === "places.find_contacts") label = "Searching real public directory listings...";
      else if (p.tool === "web.fetch") label = "Reading web page...";
      else if (p.tool === "web.search_wiki") label = "Searching public knowledge base...";
      else if (p.tool === "computer.preview_file") label = "Opening live file preview on Agent Computer...";
      else if (p.tool === "desktop.list_apps") label = "Checking apps installed on your laptop...";
      else if (p.tool === "desktop.open_app") {
        const targetName = (p.args && p.args.app_name) || "app";
        label = `Opening ${targetName} on your laptop...`;
      }
      else if (p.tool === "desktop.see_screen") label = "Looking at your live screen...";
      else if (p.tool === "desktop.click") label = (p.args && p.args.caption) || "Clicking on your desktop...";
      else if (p.tool === "desktop.drag") label = (p.args && p.args.caption) || "Dragging control on your desktop...";
      else if (p.tool === "desktop.type") label = "Typing in your active app...";
      else if (p.tool === "desktop.press_keys") label = "Pressing keyboard shortcut...";
      else if (p.tool === "desktop.scroll") label = "Scrolling on your desktop...";
      else if (p.tool === "desktop.wait") label = (p.args && p.args.reason) || "Waiting for app to load...";
      else if (p.tool === "music.create_midi") label = "Creating real multi-track MIDI file...";
      else if (p.tool === "music.open_in_daw") label = "Opening your music DAW with MIDI...";
      else if (p.tool === "app.get_guide") label = "Loading app guide & shortcuts...";
      else if (p.tool === "app.research_app") label = "Learning how this app works...";
      else if (p.tool === "app.save_guide") label = "Saving learned app guide to memory...";
      else if (p.tool === "data.profile") label = "Profiling dataset statistics...";
      else if (p.tool === "data.analyze") label = "Running data aggregation and analysis...";
      else if (p.tool === "data.clean_export") label = "Cleaning and exporting spreadsheet...";
      else if (p.tool === "data.dashboard") label = "Building live visual data dashboard...";
      else if (isTermTool) label = "Working on task...";
    }
    brainStatus.textContent = label;
    setLiveStatus(label);
    if (showRaw) {
      addBubble("tool", `Calling ${p.tool} ${JSON.stringify(p.args || {})}`);
    }
  } else if (ev.type === "tool.result") {
    setLiveStatus("Reviewing result and preparing answer...");
    if (debugToolsToggle && debugToolsToggle.checked) {
      addBubble("tool", `[${p.ok ? "ok" : "denied/err"}] ${p.summary || ""}`);
    }
  } else if (ev.type === "approval.request") {
    setLiveStatus(`Waiting for your approval: ${p.human_title || p.tool || "action"}...`);
    openApproval(p);
  } else if (ev.type === "token") {
    setLiveStatus("");
    addBubble("assistant", p.delta || "");
  } else if (ev.type === "desktop.status") {
    setLiveStatus("");
    if (p.connected) {
      if (connectDesktopBtn) connectDesktopBtn.classList.add("desktop-connected");
      if (connectDesktopLabel) connectDesktopLabel.textContent = "Desktop Live ✓";
      const mon = p.monitor || {};
      addBubble("tool", `Live Desktop connected (${mon.width || "?"}x${mon.height || "?"}). Openskill Agent can now see and operate your real apps!`);
    } else {
      if (connectDesktopBtn) connectDesktopBtn.classList.remove("desktop-connected");
      if (connectDesktopLabel) connectDesktopLabel.textContent = "Live Desktop";
      addBubble("tool", `[desktop] ${p.error || "Could not connect Live Desktop."}`);
    }
  } else if (ev.type === "voice.audio") {
    playHumanVoice(p);
  } else if (ev.type === "voice.transcript") {
    setLiveStatus("");
    if (p.ok && p.text) {
      promptInput.value = p.text;
      chatForm.requestSubmit();
    } else if (p.ok && p.silent) {
      addBubble("tool", "[mic] Didn't catch any speech — click Mic, speak clearly, then click Stop.");
    } else {
      addBubble("tool", `[mic] ${p.error || "Voice transcription failed."}`);
    }
  } else if (ev.type === "computer.frame") {
    if (computerPane) computerPane.classList.remove("hidden");
    if (p.image && computerImg) {
      computerImg.src = p.image;
      computerImg.classList.remove("hidden");
      if (computerPlaceholder) computerPlaceholder.classList.add("hidden");
    }
    if (computerUrl && p.url) {
      computerUrl.textContent = String(p.url).startsWith("chrome-error://")
        ? "Page could not be loaded"
        : p.url;
    }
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
    if (computerTerminal) {
      if (!termStarted) {
        computerTerminal.textContent = "";
        termStarted = true;
      }
      const line = `$ ${p.command || ""}\n${p.output || ""}\n`;
      computerTerminal.textContent += line;
      computerTerminal.scrollTop = computerTerminal.scrollHeight;
    }
  } else if (ev.type === "project.state") {
    updateProjectUI(p);
    if (p.mode === "startup" && p.prompt_resume && !hasPromptedResume) {
      hasPromptedResume = true;
      openResumePrompt(p);
    } else if (p.mode === "resumed") {
      renderRestoredSession(p);
      if (p.active_project && p.active_project.name) {
        addBubble("tool", `Resumed project: ${p.active_project.name}`);
      }
    } else if (p.mode === "switched") {
      clearChatMessages();
      if (welcomeCard) welcomeCard.classList.add("hidden");
      if (quickGrid) quickGrid.classList.remove("hidden");
      sessionId = ev.session_id || "";
      if (p.active_project && p.active_project.name) {
        addBubble("tool", `Active project: ${p.active_project.name} (${p.active_project.folder_path || ""})`);
      }
    }
  } else if (ev.type === "done") {
    setLiveStatus("");
  } else if (ev.type === "error") {
    setLiveStatus("");
    brainStatus.textContent = "Brain: Error (see chat)";
    addBubble("tool", `[error] ${p.reason || "Unknown error"}`, { retryLast: Boolean(lastSentPrompt) });
  }
});

// Load specialist agents, uploaded files, and last project state on startup
window.myagent.reloadAgents();
refreshUploadsList();
if (window.myagent.getProjectState) {
  window.myagent.getProjectState();
}
