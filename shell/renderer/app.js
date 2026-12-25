const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chatForm");
const promptInput = document.getElementById("promptInput");
const offlineToggle = document.getElementById("offlineToggle");
const debugToolsToggle = document.getElementById("debugToolsToggle");
const brainStatus = document.getElementById("brainStatus");
const stopBtn = document.getElementById("stopBtn");
const reloadBtn = document.getElementById("reloadBtn");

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
  window.myagent.cancel(sessionId);
  addBubble("tool", "[Emergency Stop requested]");
});

reloadBtn.addEventListener("click", () => {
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
  const text = promptInput.value.trim();
  if (!text) return;
  promptInput.value = "";
  addBubble("user", text);
  brainStatus.textContent = "Brain: Thinking...";
  await window.myagent.sendChat({
    session_id: sessionId,
    text,
    prefer_local: offlineToggle.checked,
  });
});

window.myagent.onEvent((ev) => {
  if (ev.session_id) sessionId = ev.session_id;
  const p = ev.payload || {};
  if (ev.type === "status") {
    if (p.thinking === true) brainStatus.textContent = "Brain: Thinking...";
    if (p.provider) brainStatus.textContent = `Brain: ${p.provider} (${p.model || ""})`;
    if (p.emergency_stop) addBubble("tool", "[Emergency Stop triggered via hotkey]");
    if (p.reloaded) addBubble("tool", "[Skills & Agents reloaded]");
  } else if (ev.type === "tool.call") {
    brainStatus.textContent = `Working: ${p.tool || "running action"}...`;
    if (debugToolsToggle && debugToolsToggle.checked) {
      addBubble("tool", `Calling ${p.tool} ${JSON.stringify(p.args || {})}`);
    }
  } else if (ev.type === "tool.result") {
    if (debugToolsToggle && debugToolsToggle.checked) {
      addBubble("tool", `[${p.ok ? "ok" : "denied/err"}] ${p.summary || ""}`);
    }
  } else if (ev.type === "approval.request") {
    openApproval(p);
  } else if (ev.type === "token") {
    addBubble("assistant", p.delta || "");
  } else if (ev.type === "error") {
    brainStatus.textContent = "Brain: Error (see chat)";
    addBubble("tool", `[error] ${p.reason || "Unknown error"}`);
  }
});
