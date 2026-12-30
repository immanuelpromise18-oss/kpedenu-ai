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
const duetHubBtn = document.getElementById("duetHubBtn");
const duetBadge = document.getElementById("duetBadge");
const duetModal = document.getElementById("duetModal");
const duetCloseBtn = document.getElementById("duetCloseBtn");
const duetRefreshBtn = document.getElementById("duetRefreshBtn");
const duetDraftsTabCount = document.getElementById("duetDraftsTabCount");
const duetUrgentSection = document.getElementById("duetUrgentSection");
const duetUrgentList = document.getElementById("duetUrgentList");
const duetQueueList = document.getElementById("duetQueueList");
const duetJobForm = document.getElementById("duetJobForm");
const duetJobName = document.getElementById("duetJobName");
const duetJobSchedule = document.getElementById("duetJobSchedule");
const duetJobPrompt = document.getElementById("duetJobPrompt");
const duetJobsList = document.getElementById("duetJobsList");
const duetRunsList = document.getElementById("duetRunsList");
const duetDraftsList = document.getElementById("duetDraftsList");
const duetConnectorsList = document.getElementById("duetConnectorsList");
const duetConnectorForm = document.getElementById("duetConnectorForm");
const mcpNameInput = document.getElementById("mcpNameInput");
const mcpCmdInput = document.getElementById("mcpCmdInput");
const mcpEnvInput = document.getElementById("mcpEnvInput");
const duetTrustList = document.getElementById("duetTrustList");
const duetChannelsDot = document.getElementById("duetChannelsDot");
const tgStatusChip = document.getElementById("tgStatusChip");
const tgConfigForm = document.getElementById("tgConfigForm");
const tgTokenInput = document.getElementById("tgTokenInput");
const tgNotifyCheck = document.getElementById("tgNotifyCheck");
const tgDisconnectBtn = document.getElementById("tgDisconnectBtn");
const tgPairingCode = document.getElementById("tgPairingCode");
const tgNewCodeBtn = document.getElementById("tgNewCodeBtn");
const tgPeersList = document.getElementById("tgPeersList");
const waStatusChip = document.getElementById("waStatusChip");
const waPortLabel = document.getElementById("waPortLabel");
const waConfigForm = document.getElementById("waConfigForm");
const waModeSelect = document.getElementById("waModeSelect");
const waPortInput = document.getElementById("waPortInput");
const waCloudFields = document.getElementById("waCloudFields");
const waBridgeFields = document.getElementById("waBridgeFields");
const waPhoneIdInput = document.getElementById("waPhoneIdInput");
const waAccessTokenInput = document.getElementById("waAccessTokenInput");
const waBridgeUrlInput = document.getElementById("waBridgeUrlInput");
const waVerifyTokenInput = document.getElementById("waVerifyTokenInput");
const waNotifyCheck = document.getElementById("waNotifyCheck");
const waDisconnectBtn = document.getElementById("waDisconnectBtn");
const waPairingCode = document.getElementById("waPairingCode");
const waNewCodeBtn = document.getElementById("waNewCodeBtn");
const waPeersList = document.getElementById("waPeersList");
const pendingPhonesBox = document.getElementById("pendingPhonesBox");
const pendingPhonesList = document.getElementById("pendingPhonesList");
const webRemoteStatusChip = document.getElementById("webRemoteStatusChip");
const webRemoteToggleBtn = document.getElementById("webRemoteToggleBtn");
const webRemoteNewTokenBtn = document.getElementById("webRemoteNewTokenBtn");
const webRemoteQrWrap = document.getElementById("webRemoteQrWrap");
const webRemoteQrImg = document.getElementById("webRemoteQrImg");
const webRemoteUrlText = document.getElementById("webRemoteUrlText");
const tgQrWrap = document.getElementById("tgQrWrap");
const tgQrImg = document.getElementById("tgQrImg");
const tgOpenBotBtn = document.getElementById("tgOpenBotBtn");
const tgBotFatherBtn = document.getElementById("tgBotFatherBtn");
let lastTgDeepLink = "";
let lastWebRemoteEnabled = false;
const proactiveBanner = document.getElementById("proactiveBanner");
const proactiveBannerTitle = document.getElementById("proactiveBannerTitle");
const proactiveBannerMsg = document.getElementById("proactiveBannerMsg");
const proactiveOpenBtn = document.getElementById("proactiveOpenBtn");
const proactiveDismissBtn = document.getElementById("proactiveDismissBtn");
const planChecklist = document.getElementById("planChecklist");
const planTitle = document.getElementById("planTitle");
const planSteps = document.getElementById("planSteps");
const planDismissBtn = document.getElementById("planDismissBtn");

let duetState = null;
let activeDuetTab = "briefing";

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
  ["default", { name: "Kpedenu AI (All-in-One)", description: "General AI partner with all skills" }],
]);
let initialLoadPending = true;

function populateAgents(agents) {
  if (!agentSelect || !Array.isArray(agents)) return;
  const current = agentSelect.value || "default";
  agentMetaMap.clear();
  agentMetaMap.set("default", {
    name: "Kpedenu AI (All-in-One)",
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
  defaultOpt.textContent = "Kpedenu AI (All-in-One)";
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
  localStorage.setItem("kpedenu_brain_choice", choice);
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

if ((localStorage.getItem("kpedenu_brain_choice") || localStorage.getItem("openskill_brain_choice")) && welcomeCard) {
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
      sender.textContent = activeId === "default" ? "Kpedenu AI" : (meta ? meta.name : activeId);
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
    payload.human_message || payload.reason || "Kpedenu AI needs your permission to continue.";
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
      else if (p.tool === "draft.create") label = "Saving draft to your Duet Inbox...";
      else if (p.tool === "draft.list") label = "Checking your Duet Drafts Inbox...";
      else if (p.tool === "plan.update") label = "Updating goal checklist...";
      else if (p.tool === "job.create") label = "Scheduling proactive briefing...";
      else if (p.tool === "briefing.generate") label = "Preparing your daily briefing...";
      else if (p.tool && p.tool.startsWith("mcp.")) {
        const mcpParts = p.tool.split(".");
        label = `Using connected ${mcpParts[1] || "MCP"} tool...`;
      }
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
      addBubble("tool", `Live Desktop connected (${mon.width || "?"}x${mon.height || "?"}). Kpedenu AI can now see and operate your real apps!`);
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
  } else if (ev.type === "duet.state") {
    duetState = p;
    renderDuetHub(p);
  } else if (ev.type === "duet.drafts") {
    if (!duetState) duetState = {};
    duetState.drafts = Array.isArray(p.drafts) ? p.drafts : [];
    duetState.pending_drafts = Number(p.pending_count || 0);
    renderDuetHub(duetState);
    if (p.new_draft) {
      showProactiveBanner(
        "New Draft Ready for Review",
        `${p.new_draft.subject || p.new_draft.channel || "Message"} saved in Drafts Inbox (not sent yet).`,
        "drafts"
      );
    }
  } else if (ev.type === "duet.proactive") {
    if (p.briefing) {
      if (!duetState) duetState = {};
      duetState.briefing = p.briefing;
      duetState.online_queue = p.briefing.online_queue || [];
      duetState.jobs = p.briefing.active_jobs || [];
      duetState.pending_drafts = (p.briefing.pending_drafts || []).length;
      renderDuetHub(duetState);
    }
    showProactiveBanner(
      p.title || "Proactive Update",
      p.message || "A new briefing is ready.",
      p.kind === "pairing_request" ? "channels" : "briefing"
    );
  } else if (ev.type === "duet.open_hub") {
    openDuetHub(p.tab || "briefing");
  } else if (ev.type === "plan.update") {
    renderPlanChecklist(p);
  } else if (ev.type === "done") {
    setLiveStatus("");
  } else if (ev.type === "error") {
    setLiveStatus("");
    brainStatus.textContent = "Brain: Error (see chat)";
    addBubble("tool", `[error] ${p.reason || "Unknown error"}`, { retryLast: Boolean(lastSentPrompt) });
  }
});

// --- Claude Duet Proactive Hub & Live Goal Checklist ---

const _TRUST_META = [
  { key: "files", label: "Workspace Files", desc: "Saving or editing files inside your active project folder" },
  { key: "shell", label: "Terminal Commands", desc: "Non-destructive commands run directly on your laptop" },
  { key: "web", label: "Web Research", desc: "Opening public websites and fetching pages" },
  { key: "desktop", label: "Live Desktop Apps", desc: "Opening apps and clicking/typing on your real screen" },
  { key: "external", label: "External Messages & MCP", desc: "Sending emails, posts, or writes via connected accounts" },
];

function _makeEmptyHint(text) {
  const div = document.createElement("div");
  div.className = "duet-hint";
  div.textContent = text;
  return div;
}

function showProactiveBanner(title, message, targetTab = "briefing") {
  if (!proactiveBanner) return;
  proactiveBannerTitle.textContent = title || "Proactive Update";
  proactiveBannerMsg.textContent = message || "";
  proactiveBanner.dataset.tab = targetTab;
  proactiveBanner.classList.remove("hidden");
}

function openDuetHub(tab = "briefing") {
  if (!duetModal) return;
  setActiveDuetTab(tab);
  duetModal.classList.remove("hidden");
  if (window.myagent.duetGetState) window.myagent.duetGetState();
}

function closeDuetHub() {
  if (duetModal) duetModal.classList.add("hidden");
}

function setActiveDuetTab(tab) {
  activeDuetTab = tab;
  document.querySelectorAll(".duet-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tab);
  });
  const panels = {
    briefing: document.getElementById("duetPanelBriefing"),
    drafts: document.getElementById("duetPanelDrafts"),
    connectors: document.getElementById("duetPanelConnectors"),
    channels: document.getElementById("duetPanelChannels"),
    trust: document.getElementById("duetPanelTrust"),
  };
  for (const [key, el] of Object.entries(panels)) {
    if (el) el.classList.toggle("hidden", key !== tab);
  }
}

function renderPlanChecklist(data) {
  if (!planChecklist || !planSteps || !planTitle) return;
  const steps = Array.isArray(data && data.steps) ? data.steps : [];
  if (!steps.length) {
    planChecklist.classList.add("hidden");
    return;
  }
  planTitle.textContent = (data && data.title) || "Goal Progress";
  planSteps.innerHTML = "";
  for (const step of steps) {
    const li = document.createElement("li");
    const status = String(step.status || "pending").toLowerCase();
    li.className = `plan-step ${status}`;
    const icon = document.createElement("span");
    icon.className = "plan-icon";
    icon.textContent = status === "done" ? "✓" : status === "in_progress" ? "▸" : status === "blocked" ? "!" : "○";
    const text = document.createElement("span");
    text.textContent = step.title || "Step";
    li.appendChild(icon);
    li.appendChild(text);
    planSteps.appendChild(li);
  }
  planChecklist.classList.remove("hidden");
}

function renderDuetHub(state) {
  if (!state) return;
  const briefing = state.briefing || {};
  const urgentItems = Array.isArray(briefing.urgent_items) ? briefing.urgent_items : [];
  const onlineQueue = Array.isArray(state.online_queue) ? state.online_queue : (briefing.online_queue || []);
  const jobs = Array.isArray(state.jobs) ? state.jobs : (briefing.active_jobs || []);
  const runs = Array.isArray(briefing.recent_runs) ? briefing.recent_runs : [];
  const drafts = Array.isArray(state.drafts) ? state.drafts : [];
  const pendingDraftsCount = Number(state.pending_drafts ?? drafts.filter((d) => d.status === "pending").length);
  const connectors = Array.isArray(state.connectors) ? state.connectors : [];
  const trustLevels = state.trust_levels || {};

  const badgeCount = pendingDraftsCount + onlineQueue.length + urgentItems.length;
  if (duetBadge) {
    duetBadge.textContent = String(badgeCount);
    duetBadge.classList.toggle("hidden", badgeCount <= 0);
  }
  if (duetDraftsTabCount) {
    duetDraftsTabCount.textContent = String(pendingDraftsCount);
    duetDraftsTabCount.classList.toggle("hidden", pendingDraftsCount <= 0);
  }

  // Urgent section
  if (duetUrgentSection && duetUrgentList) {
    duetUrgentList.innerHTML = "";
    duetUrgentSection.classList.toggle("hidden", urgentItems.length === 0);
    for (const item of urgentItems) {
      const card = document.createElement("div");
      card.className = "duet-item-card urgent";
      const top = document.createElement("div");
      top.className = "duet-item-top";
      const t = document.createElement("span");
      t.className = "duet-item-title";
      t.textContent = item.title || "Urgent item";
      const chip = document.createElement("span");
      chip.className = "status-chip urgent";
      chip.textContent = item.kind === "draft" ? "URGENT DRAFT" : "ALERT";
      top.appendChild(t);
      top.appendChild(chip);
      const detail = document.createElement("div");
      detail.className = "duet-item-body";
      detail.textContent = item.detail || "";
      card.appendChild(top);
      card.appendChild(detail);
      duetUrgentList.appendChild(card);
    }
  }

  // Offline -> Online queue
  if (duetQueueList) {
    duetQueueList.innerHTML = "";
    if (!onlineQueue.length) {
      duetQueueList.appendChild(_makeEmptyHint("No offline tasks waiting for internet reconnection."));
    } else {
      for (const task of onlineQueue) {
        const card = document.createElement("div");
        card.className = "duet-item-card";
        const top = document.createElement("div");
        top.className = "duet-item-top";
        const t = document.createElement("span");
        t.className = "duet-item-title";
        t.textContent = task.title || "Queued Task";
        const chip = document.createElement("span");
        chip.className = "status-chip pending";
        chip.textContent = task.status || "pending";
        top.appendChild(t);
        top.appendChild(chip);
        const body = document.createElement("div");
        body.className = "duet-item-body";
        body.textContent = task.instructions || "";
        const actions = document.createElement("div");
        actions.className = "duet-item-actions";
        const runBtn = document.createElement("button");
        runBtn.type = "button";
        runBtn.className = "btn primary btn-xs";
        runBtn.textContent = "Run Now";
        runBtn.addEventListener("click", () => window.myagent.duetRunQueueTask(task.id));
        const dismissBtn = document.createElement("button");
        dismissBtn.type = "button";
        dismissBtn.className = "btn ghost btn-xs";
        dismissBtn.textContent = "Dismiss";
        dismissBtn.addEventListener("click", () => window.myagent.duetDismissQueueTask(task.id));
        actions.appendChild(runBtn);
        actions.appendChild(dismissBtn);
        card.appendChild(top);
        card.appendChild(body);
        card.appendChild(actions);
        duetQueueList.appendChild(card);
      }
    }
  }

  // Scheduled Jobs
  if (duetJobsList) {
    duetJobsList.innerHTML = "";
    if (!jobs.length) {
      duetJobsList.appendChild(_makeEmptyHint("No scheduled jobs yet — add one above (e.g., Morning Plan, daily 07:30)."));
    } else {
      for (const job of jobs) {
        const card = document.createElement("div");
        card.className = "duet-item-card";
        const top = document.createElement("div");
        top.className = "duet-item-top";
        const t = document.createElement("span");
        t.className = "duet-item-title";
        t.textContent = job.name || "Job";
        const meta = document.createElement("span");
        meta.className = "duet-item-meta";
        meta.textContent = `${job.schedule} · ${job.agent_id || "default"}`;
        top.appendChild(t);
        top.appendChild(meta);
        const body = document.createElement("div");
        body.className = "duet-item-body";
        body.textContent = job.prompt || "";
        const actions = document.createElement("div");
        actions.className = "duet-item-actions";
        const runBtn = document.createElement("button");
        runBtn.type = "button";
        runBtn.className = "btn secondary btn-xs";
        runBtn.textContent = "Run Now";
        runBtn.addEventListener("click", () => window.myagent.duetRunJobNow(job.id));
        const cancelBtn = document.createElement("button");
        cancelBtn.type = "button";
        cancelBtn.className = "btn ghost btn-xs";
        cancelBtn.textContent = "Remove";
        cancelBtn.addEventListener("click", () => window.myagent.duetCancelJob(job.id));
        actions.appendChild(runBtn);
        actions.appendChild(cancelBtn);
        card.appendChild(top);
        card.appendChild(body);
        card.appendChild(actions);
        duetJobsList.appendChild(card);
      }
    }
  }

  // Recent Background Runs
  if (duetRunsList) {
    duetRunsList.innerHTML = "";
    if (!runs.length) {
      duetRunsList.appendChild(_makeEmptyHint("Completed background briefings and queued task summaries will appear here."));
    } else {
      for (const run of runs.slice(0, 8)) {
        const card = document.createElement("div");
        card.className = "duet-item-card";
        const top = document.createElement("div");
        top.className = "duet-item-top";
        const t = document.createElement("span");
        t.className = "duet-item-title";
        t.textContent = run.job_name || "Background run";
        const chip = document.createElement("span");
        chip.className = `status-chip ${run.status || "completed"}`;
        chip.textContent = run.status || "completed";
        top.appendChild(t);
        top.appendChild(chip);
        const body = document.createElement("div");
        body.className = "duet-item-body";
        body.textContent = String(run.summary || "").slice(0, 320);
        card.appendChild(top);
        card.appendChild(body);
        duetRunsList.appendChild(card);
      }
    }
  }

  // Drafts Inbox
  if (duetDraftsList) {
    duetDraftsList.innerHTML = "";
    if (!drafts.length) {
      duetDraftsList.appendChild(_makeEmptyHint("No drafts yet. Ask any specialist to draft an email, outreach message, or social post and it will wait here for your approval."));
    } else {
      for (const draft of drafts) {
        const card = document.createElement("div");
        card.className = `duet-item-card${draft.priority === "urgent" && draft.status === "pending" ? " urgent" : ""}`;
        const top = document.createElement("div");
        top.className = "duet-item-top";
        const t = document.createElement("span");
        t.className = "duet-item-title";
        t.textContent = `${(draft.channel || "message").toUpperCase()} · ${draft.subject || "Untitled Draft"}`;
        const chip = document.createElement("span");
        chip.className = `status-chip ${draft.status || "pending"}`;
        chip.textContent = draft.status || "pending";
        top.appendChild(t);
        top.appendChild(chip);
        card.appendChild(top);

        if (draft.status === "pending") {
          const grid = document.createElement("div");
          grid.className = "duet-draft-grid";
          const toInput = document.createElement("input");
          toInput.type = "text";
          toInput.className = "text-input";
          toInput.placeholder = "Recipient (email, phone, handle)";
          toInput.value = draft.recipient || "";
          const subjInput = document.createElement("input");
          subjInput.type = "text";
          subjInput.className = "text-input";
          subjInput.placeholder = "Subject / Title";
          subjInput.value = draft.subject || "";
          grid.appendChild(toInput);
          grid.appendChild(subjInput);
          const bodyArea = document.createElement("textarea");
          bodyArea.className = "duet-draft-textarea";
          bodyArea.value = draft.body || "";
          const actions = document.createElement("div");
          actions.className = "duet-item-actions";
          const saveBtn = document.createElement("button");
          saveBtn.type = "button";
          saveBtn.className = "btn secondary btn-xs";
          saveBtn.textContent = "Save Edits";
          saveBtn.addEventListener("click", () =>
            window.myagent.duetUpdateDraft({
              draft_id: draft.id,
              recipient: toInput.value,
              subject: subjInput.value,
              body: bodyArea.value,
            })
          );
          const approveBtn = document.createElement("button");
          approveBtn.type = "button";
          approveBtn.className = "btn primary btn-xs";
          approveBtn.textContent = "Approve";
          approveBtn.addEventListener("click", async () => {
            await window.myagent.duetUpdateDraft({
              draft_id: draft.id,
              recipient: toInput.value,
              subject: subjInput.value,
              body: bodyArea.value,
            });
            window.myagent.duetResolveDraft({ draft_id: draft.id, decision: "approved" });
          });
          const discardBtn = document.createElement("button");
          discardBtn.type = "button";
          discardBtn.className = "btn ghost btn-xs";
          discardBtn.textContent = "Discard";
          discardBtn.addEventListener("click", () =>
            window.myagent.duetResolveDraft({ draft_id: draft.id, decision: "discarded" })
          );
          actions.appendChild(saveBtn);
          actions.appendChild(approveBtn);
          actions.appendChild(discardBtn);
          card.appendChild(grid);
          card.appendChild(bodyArea);
          card.appendChild(actions);
        } else {
          const body = document.createElement("div");
          body.className = "duet-item-body";
          body.textContent = draft.body || "";
          card.appendChild(body);
          if (draft.result_note) {
            const note = document.createElement("div");
            note.className = "duet-item-meta";
            note.textContent = draft.result_note;
            card.appendChild(note);
          }
        }
        duetDraftsList.appendChild(card);
      }
    }
  }

  // Connectors (MCP)
  if (duetConnectorsList) {
    duetConnectorsList.innerHTML = "";
    for (const conn of connectors) {
      const card = document.createElement("div");
      card.className = "duet-item-card";
      const top = document.createElement("div");
      top.className = "duet-item-top";
      const t = document.createElement("span");
      t.className = "duet-item-title";
      t.textContent = conn.name || conn.id;
      const chip = document.createElement("span");
      chip.className = `status-chip ${conn.status || "disconnected"}`;
      chip.textContent =
        conn.status === "connected"
          ? `Connected (${conn.tool_count || 0} tools)`
          : conn.status === "error"
            ? "Error"
            : "Disconnected";
      top.appendChild(t);
      top.appendChild(chip);
      const desc = document.createElement("div");
      desc.className = "duet-item-meta";
      desc.textContent = conn.description || (conn.command || []).join(" ");
      card.appendChild(top);
      card.appendChild(desc);
      if (conn.error) {
        const err = document.createElement("div");
        err.className = "duet-item-meta";
        err.style.color = "#fca5a5";
        err.textContent = conn.error;
        card.appendChild(err);
      }
      const actions = document.createElement("div");
      actions.className = "duet-item-actions";
      const toggleBtn = document.createElement("button");
      toggleBtn.type = "button";
      toggleBtn.className = conn.enabled ? "btn secondary btn-xs" : "btn primary btn-xs";
      toggleBtn.textContent = conn.enabled ? "Disconnect" : "Enable & Connect";
      toggleBtn.addEventListener("click", () => window.myagent.duetToggleConnector(conn.id, !conn.enabled));
      actions.appendChild(toggleBtn);
      if (conn.category === "custom") {
        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "btn ghost btn-xs";
        delBtn.textContent = "Remove";
        delBtn.addEventListener("click", () => window.myagent.duetDeleteConnector(conn.id));
        actions.appendChild(delBtn);
      }
      card.appendChild(actions);
      duetConnectorsList.appendChild(card);
    }
  }

  // Phone Channels (Telegram & WhatsApp)
  renderChannelsPanel(state.channels || null);

  // Trust Levels
  if (duetTrustList) {
    duetTrustList.innerHTML = "";
    for (const meta of _TRUST_META) {
      const row = document.createElement("div");
      row.className = "duet-trust-row";
      const info = document.createElement("div");
      const title = document.createElement("div");
      title.className = "duet-item-title";
      title.textContent = meta.label;
      const desc = document.createElement("div");
      desc.className = "duet-item-meta";
      desc.textContent = meta.desc;
      info.appendChild(title);
      info.appendChild(desc);
      const select = document.createElement("select");
      select.className = "select-input";
      [
        ["ask", "Always Ask"],
        ["draft_first", "Draft First"],
        ["trusted", "Trusted (Auto)"],
      ].forEach(([val, label]) => {
        const opt = document.createElement("option");
        opt.value = val;
        opt.textContent = label;
        select.appendChild(opt);
      });
      select.value = trustLevels[meta.key] || "ask";
      select.addEventListener("change", () => window.myagent.duetSetTrust(meta.key, select.value));
      row.appendChild(info);
      row.appendChild(select);
      duetTrustList.appendChild(row);
    }
  }
}

function _syncWaModeFields() {
  if (!waModeSelect || !waCloudFields || !waBridgeFields) return;
  const isBridge = waModeSelect.value === "local_bridge";
  waCloudFields.classList.toggle("hidden", isBridge);
  waBridgeFields.classList.toggle("hidden", !isBridge);
}

function _renderPeers(container, channel, peers) {
  if (!container) return;
  container.innerHTML = "";
  const list = Array.isArray(peers) ? peers : [];
  if (!list.length) {
    container.appendChild(_makeEmptyHint("No phones paired yet."));
    return;
  }
  for (const pid of list) {
    const row = document.createElement("div");
    row.className = "peer-row";
    const span = document.createElement("span");
    span.textContent = String(pid);
    const revBtn = document.createElement("button");
    revBtn.type = "button";
    revBtn.className = "btn ghost btn-xs";
    revBtn.textContent = "Revoke";
    revBtn.addEventListener("click", () => window.myagent.channelRevokePeer(channel, pid));
    row.appendChild(span);
    row.appendChild(revBtn);
    container.appendChild(row);
  }
}

function renderChannelsPanel(channels) {
  if (!channels) return;
  const tg = channels.telegram || {};
  const wa = channels.whatsapp || {};
  const wr = channels.web_remote || {};
  const pendingReqs = Array.isArray(channels.pending_requests) ? channels.pending_requests : [];
  const anyConnected = tg.status === "connected" || wa.status === "connected" || wr.status === "connected";
  if (duetChannelsDot) duetChannelsDot.classList.toggle("hidden", !anyConnected);

  // Pending 1-click phone approval cards
  if (pendingPhonesBox && pendingPhonesList) {
    pendingPhonesList.innerHTML = "";
    pendingPhonesBox.classList.toggle("hidden", pendingReqs.length === 0);
    for (const req of pendingReqs) {
      const row = document.createElement("div");
      row.className = "peer-row";
      const info = document.createElement("span");
      info.textContent = `${String(req.channel || "").toUpperCase()} · ${req.sender_name || req.peer_id} ("${req.preview || ""}")`;
      const btns = document.createElement("div");
      btns.className = "duet-item-actions";
      const allowBtn = document.createElement("button");
      allowBtn.type = "button";
      allowBtn.className = "btn primary btn-xs";
      allowBtn.textContent = "Allow This Phone";
      allowBtn.addEventListener("click", () => window.myagent.channelApprovePending(req.channel, req.peer_id));
      const ignBtn = document.createElement("button");
      ignBtn.type = "button";
      ignBtn.className = "btn ghost btn-xs";
      ignBtn.textContent = "Ignore";
      ignBtn.addEventListener("click", () => window.myagent.channelDismissPending(req.channel, req.peer_id));
      btns.appendChild(allowBtn);
      btns.appendChild(ignBtn);
      row.appendChild(info);
      row.appendChild(btns);
      pendingPhonesList.appendChild(row);
    }
  }

  // Offline Wi-Fi Phone Remote card
  lastWebRemoteEnabled = wr.status === "connected";
  if (webRemoteStatusChip) {
    webRemoteStatusChip.className = `status-chip ${wr.status || "disconnected"}`;
    webRemoteStatusChip.textContent =
      wr.status === "connected"
        ? `Ready :${wr.listening_port || wr.port || 8788}`
        : wr.status === "error"
          ? `Error: ${wr.error || "failed"}`.slice(0, 40)
          : "Off";
  }
  if (webRemoteToggleBtn) {
    webRemoteToggleBtn.textContent = lastWebRemoteEnabled ? "Stop Phone Remote" : "Start Phone Remote";
    webRemoteToggleBtn.className = lastWebRemoteEnabled ? "btn secondary btn-xs" : "btn primary btn-xs";
  }
  if (webRemoteQrWrap && webRemoteQrImg && webRemoteUrlText) {
    const hasQr = lastWebRemoteEnabled && Boolean(wr.qr_data_url);
    webRemoteQrWrap.classList.toggle("hidden", !lastWebRemoteEnabled);
    if (hasQr) webRemoteQrImg.src = wr.qr_data_url;
    webRemoteUrlText.textContent = wr.url || "";
  }

  // Telegram 1-scan auto-pair QR code
  lastTgDeepLink = tg.tg_deep_link || "";
  if (tgQrWrap && tgQrImg) {
    const showTgQr = tg.status === "connected" && Boolean(tg.tg_qr_data_url);
    tgQrWrap.classList.toggle("hidden", !showTgQr);
    if (showTgQr) tgQrImg.src = tg.tg_qr_data_url;
  }

  if (tgStatusChip) {
    tgStatusChip.className = `status-chip ${tg.status || "disconnected"}`;
    tgStatusChip.textContent =
      tg.status === "connected"
        ? `Connected${tg.bot_username ? ` @${tg.bot_username}` : ""}`
        : tg.status === "error"
          ? `Error: ${tg.error || "failed"}`.slice(0, 48)
          : "Disconnected";
  }
  if (tgPairingCode) tgPairingCode.textContent = tg.pairing_code || "------";
  if (tgNotifyCheck) tgNotifyCheck.checked = tg.notify_proactive !== false;
  if (tgTokenInput && tg.has_token) {
    tgTokenInput.placeholder = `Saved (${tg.token_hint || "set"}) — leave blank to keep`;
  }
  _renderPeers(tgPeersList, "telegram", tg.allowed_chat_ids);

  if (waStatusChip) {
    waStatusChip.className = `status-chip ${wa.status || "disconnected"}`;
    waStatusChip.textContent =
      wa.status === "connected"
        ? `Listening :${wa.listening_port || wa.webhook_port || 8765}`
        : wa.status === "error"
          ? `Error: ${wa.error || "failed"}`.slice(0, 48)
          : "Disconnected";
  }
  if (waPortLabel) waPortLabel.textContent = String(wa.webhook_port || 8765);
  if (waModeSelect && wa.mode) waModeSelect.value = wa.mode;
  if (waPortInput && !waPortInput.matches(":focus")) waPortInput.value = String(wa.webhook_port || 8765);
  if (waPhoneIdInput && !waPhoneIdInput.matches(":focus")) waPhoneIdInput.value = wa.phone_number_id || "";
  if (waBridgeUrlInput && !waBridgeUrlInput.matches(":focus")) waBridgeUrlInput.value = wa.bridge_send_url || "";
  if (waVerifyTokenInput && !waVerifyTokenInput.matches(":focus")) waVerifyTokenInput.value = wa.verify_token || "";
  if (waAccessTokenInput && wa.has_access_token) {
    waAccessTokenInput.placeholder = `Saved (${wa.token_hint || "set"}) — leave blank to keep`;
  }
  if (waNotifyCheck) waNotifyCheck.checked = wa.notify_proactive !== false;
  if (waPairingCode) waPairingCode.textContent = wa.pairing_code || "------";
  _syncWaModeFields();
  _renderPeers(waPeersList, "whatsapp", wa.allowed_numbers);
}

if (waModeSelect) waModeSelect.addEventListener("change", _syncWaModeFields);
if (tgConfigForm) {
  tgConfigForm.addEventListener("submit", (e) => {
    e.preventDefault();
    window.myagent.channelConfigureTelegram({
      enabled: true,
      bot_token: tgTokenInput ? tgTokenInput.value.trim() : "",
      notify_proactive: Boolean(tgNotifyCheck && tgNotifyCheck.checked),
    });
    if (tgTokenInput) tgTokenInput.value = "";
  });
}
if (tgDisconnectBtn) {
  tgDisconnectBtn.addEventListener("click", () => window.myagent.channelConfigureTelegram({ enabled: false }));
}
if (tgNewCodeBtn) {
  tgNewCodeBtn.addEventListener("click", () => window.myagent.channelRegeneratePairing("telegram"));
}
if (waConfigForm) {
  waConfigForm.addEventListener("submit", (e) => {
    e.preventDefault();
    window.myagent.channelConfigureWhatsapp({
      enabled: true,
      mode: waModeSelect ? waModeSelect.value : "cloud_api",
      webhook_port: Number((waPortInput && waPortInput.value) || 8765),
      phone_number_id: waPhoneIdInput ? waPhoneIdInput.value.trim() : "",
      access_token: waAccessTokenInput ? waAccessTokenInput.value.trim() : "",
      bridge_send_url: waBridgeUrlInput ? waBridgeUrlInput.value.trim() : "",
      verify_token: waVerifyTokenInput ? waVerifyTokenInput.value.trim() : "",
      notify_proactive: Boolean(waNotifyCheck && waNotifyCheck.checked),
    });
    if (waAccessTokenInput) waAccessTokenInput.value = "";
  });
}
if (waDisconnectBtn) {
  waDisconnectBtn.addEventListener("click", () => window.myagent.channelConfigureWhatsapp({ enabled: false }));
}
if (waNewCodeBtn) {
  waNewCodeBtn.addEventListener("click", () => window.myagent.channelRegeneratePairing("whatsapp"));
}
if (webRemoteToggleBtn) {
  webRemoteToggleBtn.addEventListener("click", () =>
    window.myagent.channelConfigureWebRemote({ enabled: !lastWebRemoteEnabled })
  );
}
if (webRemoteNewTokenBtn) {
  webRemoteNewTokenBtn.addEventListener("click", () => window.myagent.channelRegenerateWebToken());
}
if (tgOpenBotBtn) {
  tgOpenBotBtn.addEventListener("click", () => {
    if (lastTgDeepLink && window.myagent.openExternal) window.myagent.openExternal(lastTgDeepLink);
  });
}
if (tgBotFatherBtn) {
  tgBotFatherBtn.addEventListener("click", () => {
    if (window.myagent.openExternal) window.myagent.openExternal("https://t.me/BotFather");
  });
}

if (duetHubBtn) duetHubBtn.addEventListener("click", () => openDuetHub(activeDuetTab));
if (duetCloseBtn) duetCloseBtn.addEventListener("click", closeDuetHub);
if (duetRefreshBtn) duetRefreshBtn.addEventListener("click", () => window.myagent.duetGetState());
if (proactiveOpenBtn) {
  proactiveOpenBtn.addEventListener("click", () => {
    proactiveBanner.classList.add("hidden");
    openDuetHub(proactiveBanner.dataset.tab || "briefing");
  });
}
if (proactiveDismissBtn) proactiveDismissBtn.addEventListener("click", () => proactiveBanner.classList.add("hidden"));
if (planDismissBtn) planDismissBtn.addEventListener("click", () => planChecklist.classList.add("hidden"));
document.querySelectorAll(".duet-tab").forEach((btn) => {
  btn.addEventListener("click", () => setActiveDuetTab(btn.dataset.tab || "briefing"));
});
if (duetJobForm) {
  duetJobForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const name = duetJobName.value.trim();
    const schedule = duetJobSchedule.value.trim();
    const prompt = duetJobPrompt.value.trim();
    if (!name || !schedule || !prompt) return;
    window.myagent.duetCreateJob({ name, schedule, prompt, agent_id: agentSelect ? agentSelect.value : "default" });
    duetJobName.value = "";
    duetJobSchedule.value = "";
    duetJobPrompt.value = "";
  });
}
if (duetConnectorForm) {
  duetConnectorForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const name = mcpNameInput.value.trim();
    const command = mcpCmdInput.value.trim();
    const envRaw = mcpEnvInput.value.trim();
    if (!name || !command) return;
    window.myagent.duetSaveConnector({ name, command, env: envRaw, enabled: true, category: "custom" });
    mcpNameInput.value = "";
    mcpCmdInput.value = "";
    mcpEnvInput.value = "";
  });
}

// Load specialist agents, uploaded files, last project state, and Duet Hub on startup
window.myagent.reloadAgents();
refreshUploadsList();
if (window.myagent.getProjectState) {
  window.myagent.getProjectState();
}
if (window.myagent.duetGetState) {
  window.myagent.duetGetState();
}

// Non-interrupting background auto-updater UI
const updateStatusText = document.getElementById("updateStatusText");
const checkUpdateBtn = document.getElementById("checkUpdateBtn");
const updateReadyCard = document.getElementById("updateReadyCard");
const updateReadyTitle = document.getElementById("updateReadyTitle");
const updateApplyBtn = document.getElementById("updateApplyBtn");
const updateLaterBtn = document.getElementById("updateLaterBtn");

function renderUpdaterState(st) {
  if (!st || !updateStatusText) return;
  const ver = st.currentVersion || "1.0.2";
  if (st.status === "checking") {
    updateStatusText.textContent = `v${ver} · Checking silently...`;
  } else if (st.status === "downloading") {
    const pct = Number.isFinite(st.downloadProgress) ? st.downloadProgress : 0;
    updateStatusText.textContent = `Downloading v${st.availableVersion} (${pct}%)`;
  } else if (st.status === "deferred_until_idle") {
    updateStatusText.textContent = `v${st.availableVersion} queued until idle`;
  } else if (st.status === "applying") {
    updateStatusText.textContent = `Applying v${st.availableVersion}...`;
  } else if (st.status === "ready" && st.availableVersion) {
    updateStatusText.textContent = `v${st.availableVersion} staged for restart`;
  } else {
    updateStatusText.textContent = `v${ver} · Up to date`;
  }

  if (updateReadyCard && updateReadyTitle) {
    const showCard =
      (st.status === "ready" || st.status === "deferred_until_idle") &&
      Boolean(st.availableVersion) &&
      !st.dismissed;
    updateReadyCard.classList.toggle("hidden", !showCard);
    if (showCard) {
      updateReadyTitle.textContent =
        st.status === "deferred_until_idle"
          ? `v${st.availableVersion} queued — applies right after this task`
          : `v${st.availableVersion} ready in background`;
    }
  }
}

if (checkUpdateBtn && window.myagent.updaterCheckNow) {
  checkUpdateBtn.addEventListener("click", () => {
    window.myagent.updaterCheckNow().then(renderUpdaterState).catch(() => {});
  });
}
if (updateApplyBtn && window.myagent.updaterApplyNow) {
  updateApplyBtn.addEventListener("click", () => {
    window.myagent.updaterApplyNow().then((res) => {
      if (res && res.state) renderUpdaterState(res.state);
    }).catch(() => {});
  });
}
if (updateLaterBtn && window.myagent.updaterDeferToQuit) {
  updateLaterBtn.addEventListener("click", () => {
    window.myagent.updaterDeferToQuit().then((res) => {
      if (res && res.state) renderUpdaterState(res.state);
    }).catch(() => {});
  });
}
if (window.myagent.onUpdaterState) {
  window.myagent.onUpdaterState(renderUpdaterState);
}
if (window.myagent.updaterGetState) {
  window.myagent.updaterGetState().then(renderUpdaterState).catch(() => {});
}

// Voluntary, transparent User Feedback modal
const openFeedbackBtn = document.getElementById("openFeedbackBtn");
const feedbackModal = document.getElementById("feedbackModal");
const closeFeedbackBtn = document.getElementById("closeFeedbackBtn");
const cancelFeedbackBtn = document.getElementById("cancelFeedbackBtn");
const feedbackForm = document.getElementById("feedbackForm");
const feedbackCategory = document.getElementById("feedbackCategory");
const feedbackMessage = document.getElementById("feedbackMessage");
const feedbackContact = document.getElementById("feedbackContact");
const feedbackDiagnostics = document.getElementById("feedbackDiagnostics");
const feedbackError = document.getElementById("feedbackError");
const feedbackSuccess = document.getElementById("feedbackSuccess");
const feedbackSuccessText = document.getElementById("feedbackSuccessText");
const feedbackGithubBtn = document.getElementById("feedbackGithubBtn");
const submitFeedbackBtn = document.getElementById("submitFeedbackBtn");
const feedbackRatingButtons = Array.from(document.querySelectorAll("#feedbackRatingRow .rating-pill"));

let selectedFeedbackRating = 5;
let lastFeedbackGithubUrl = "";

function setFeedbackRating(rating) {
  selectedFeedbackRating = rating;
  feedbackRatingButtons.forEach((btn) => {
    const active = Number.parseInt(btn.dataset.rating || "0", 10) === rating;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-pressed", String(active));
  });
}

function openFeedbackModal() {
  if (!feedbackModal) return;
  if (feedbackError) {
    feedbackError.textContent = "";
    feedbackError.classList.add("hidden");
  }
  if (feedbackSuccess) feedbackSuccess.classList.add("hidden");
  setFeedbackRating(selectedFeedbackRating || 5);
  feedbackModal.classList.remove("hidden");
  if (feedbackMessage) feedbackMessage.focus();
}

function closeFeedbackModal() {
  if (feedbackModal) feedbackModal.classList.add("hidden");
}

feedbackRatingButtons.forEach((btn) => {
  btn.addEventListener("click", () => {
    const val = Number.parseInt(btn.dataset.rating || "5", 10);
    if (val >= 1 && val <= 5) setFeedbackRating(val);
  });
});

if (openFeedbackBtn) openFeedbackBtn.addEventListener("click", openFeedbackModal);
if (closeFeedbackBtn) closeFeedbackBtn.addEventListener("click", closeFeedbackModal);
if (cancelFeedbackBtn) cancelFeedbackBtn.addEventListener("click", closeFeedbackModal);
if (feedbackModal) {
  feedbackModal.addEventListener("click", (ev) => {
    if (ev.target === feedbackModal) closeFeedbackModal();
  });
}
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && feedbackModal && !feedbackModal.classList.contains("hidden")) {
    closeFeedbackModal();
  }
});

if (feedbackGithubBtn) {
  feedbackGithubBtn.addEventListener("click", () => {
    if (lastFeedbackGithubUrl && window.myagent.openExternal) {
      window.myagent.openExternal(lastFeedbackGithubUrl);
    }
  });
}

if (feedbackForm) {
  feedbackForm.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if (feedbackError) {
      feedbackError.textContent = "";
      feedbackError.classList.add("hidden");
    }
    if (feedbackSuccess) feedbackSuccess.classList.add("hidden");

    const message = String((feedbackMessage && feedbackMessage.value) || "").trim();
    if (message.length < 3) {
      if (feedbackError) {
        feedbackError.textContent = "Please write at least a short comment (3+ characters).";
        feedbackError.classList.remove("hidden");
      }
      return;
    }

    const payload = {
      rating: selectedFeedbackRating,
      category: feedbackCategory ? feedbackCategory.value : "experience",
      message,
      contact: feedbackContact ? feedbackContact.value.trim() : "",
      includeDiagnostics: Boolean(feedbackDiagnostics && feedbackDiagnostics.checked),
    };

    if (submitFeedbackBtn) {
      submitFeedbackBtn.disabled = true;
      submitFeedbackBtn.textContent = "Saving...";
    }
    try {
      const res = window.myagent.submitFeedback
        ? await window.myagent.submitFeedback(payload)
        : { ok: false, error: "Feedback handler unavailable." };
      if (!res || !res.ok) {
        if (feedbackError) {
          feedbackError.textContent = (res && res.error) || "Could not save feedback.";
          feedbackError.classList.remove("hidden");
        }
        return;
      }
      lastFeedbackGithubUrl = res.githubIssueUrl || "";
      if (feedbackSuccessText) {
        feedbackSuccessText.textContent = res.sentToWebhook
          ? "Thank you! Feedback sent and saved locally."
          : "Thank you! Saved locally — click below to also send via GitHub.";
      }
      if (feedbackSuccess) feedbackSuccess.classList.remove("hidden");
      if (feedbackMessage) feedbackMessage.value = "";
    } catch {
      if (feedbackError) {
        feedbackError.textContent = "Could not save feedback. Please try again.";
        feedbackError.classList.remove("hidden");
      }
    } finally {
      if (submitFeedbackBtn) {
        submitFeedbackBtn.disabled = false;
        submitFeedbackBtn.textContent = "Submit Feedback";
      }
    }
  });
}

// Responsive sidebar drawer (tablet & phone viewports)
(() => {
  const sidebarEl = document.querySelector(".sidebar");
  const toggleBtn = document.getElementById("sidebarToggleBtn");
  const backdropEl = document.getElementById("sidebarBackdrop");
  if (!sidebarEl || !toggleBtn || !backdropEl) return;
  const closeDrawer = () => {
    sidebarEl.classList.remove("open");
    backdropEl.classList.add("hidden");
  };
  toggleBtn.addEventListener("click", () => {
    const isOpen = sidebarEl.classList.toggle("open");
    backdropEl.classList.toggle("hidden", !isOpen);
  });
  backdropEl.addEventListener("click", closeDrawer);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && sidebarEl.classList.contains("open")) closeDrawer();
  });
})();
