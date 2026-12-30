const { app, BrowserWindow, Notification, dialog, globalShortcut, ipcMain, screen, session, shell } = require("electron");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const readline = require("node:readline");
const { AppUpdater } = require("./updater");
const { submitFeedback, listFeedback } = require("./feedback");
const pkgInfo = require("../package.json");

let mainWindow = null;
let overlayWindow = null;
let engineProc = null;
let appUpdater = null;
let lastEngineStderr = "";

function resolveRepoRoot() {
  return app.isPackaged ? process.resourcesPath : path.resolve(__dirname, "..", "..");
}

function startEngine() {
  const repoRoot = resolveRepoRoot();
  const pythonBin = process.platform === "win32" ? "python" : "python3";
  const engineSrc = path.join(repoRoot, "engine", "src");
  lastEngineStderr = "";

  engineProc = spawn(pythonBin, ["-m", "engine.server"], {
    cwd: repoRoot,
    env: {
      ...process.env,
      PYTHONPATH: engineSrc,
      PYTHONUNBUFFERED: "1",
    },
    stdio: ["pipe", "pipe", "pipe"],
  });

  const rl = readline.createInterface({ input: engineProc.stdout });
  rl.on("line", (line) => {
    if (!line.trim()) return;
    try {
      const event = JSON.parse(line);
      if (event.type === "overlay.update" && overlayWindow && !overlayWindow.isDestroyed()) {
        if (event.payload && event.payload.clear) {
          overlayWindow.hide();
        } else {
          if (!overlayWindow.isVisible()) overlayWindow.showInactive();
          overlayWindow.webContents.send("overlay:update", event.payload);
        }
      }
      if ((event.type === "done" || event.type === "error") && overlayWindow && !overlayWindow.isDestroyed()) {
        overlayWindow.hide();
      }
      if (appUpdater) {
        if (event.type === "tool_call" || event.type === "thinking" || event.type === "step") {
          appUpdater.setBusy(true);
        } else if (event.type === "done" || event.type === "error") {
          appUpdater.setBusy(false);
        }
      }
      if (event.type === "duet.proactive" && event.payload && event.payload.notify && Notification.isSupported()) {
        try {
          const note = new Notification({
            title: String(event.payload.title || "Kpedenu AI"),
            body: String(event.payload.message || "A new proactive update is ready."),
          });
          note.on("click", () => {
            if (mainWindow && !mainWindow.isDestroyed()) {
              if (mainWindow.isMinimized()) mainWindow.restore();
              mainWindow.show();
              mainWindow.focus();
              mainWindow.webContents.send("engine:event", {
                type: "duet.open_hub",
                session_id: "",
                payload: { tab: event.payload.kind === "pairing_request" ? "channels" : "briefing" },
              });
            }
          });
          note.show();
        } catch {}
      }
      if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.webContents.send("engine:event", event);
      }
    } catch {
      // Ignore malformed stdout lines
    }
  });

  engineProc.stderr.on("data", (chunk) => {
    const text = chunk.toString("utf-8").trim();
    if (text) {
      lastEngineStderr = (lastEngineStderr + "\n" + text).trim().slice(-400);
      if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.webContents.send("engine:event", {
          type: "status",
          session_id: "",
          payload: { stderr: text },
        });
      }
    }
  });

  engineProc.on("exit", (code) => {
    const detail = lastEngineStderr ? `\n${lastEngineStderr}` : "";
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send("engine:event", {
        type: "error",
        session_id: "",
        payload: { reason: `Engine exited with code ${code}${detail}` },
      });
    }
    engineProc = null;
  });
}

function sendToEngine(message) {
  if (!engineProc || !engineProc.stdin.writable) {
    startEngine();
  }
  if (engineProc && engineProc.stdin.writable) {
    engineProc.stdin.write(JSON.stringify(message) + "\n");
  }
}

function createMainWindow() {
  mainWindow = new BrowserWindow({
    width: 1360,
    height: 780,
    minWidth: 900,
    minHeight: 560,
    backgroundColor: "#0b1020",
    title: "Kpedenu AI",
    icon: path.join(__dirname, "..", "renderer", "icon.png"),
    webPreferences: {
      preload: path.join(__dirname, "..", "preload", "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  mainWindow.loadFile(path.join(__dirname, "..", "renderer", "index.html"));
}

function createOverlayWindow() {
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  overlayWindow = new BrowserWindow({
    width,
    height,
    x: 0,
    y: 0,
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    focusable: false,
    hasShadow: false,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "..", "preload", "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  overlayWindow.setIgnoreMouseEvents(true, { forward: true });
  overlayWindow.loadFile(path.join(__dirname, "..", "renderer", "overlay.html"));
}

function resolveUploadsDir() {
  const dir = path.join(resolveRepoRoot(), ".agent_computer", "uploads");
  fs.mkdirSync(dir, { recursive: true });
  return dir;
}

function sanitizeFileName(rawName) {
  const base = path.basename(String(rawName || "file"));
  return base.replace(/[^a-zA-Z0-9._-]/g, "_") || "file";
}

function stageUploadedFiles(filePaths) {
  const uploadsDir = resolveUploadsDir();
  const staged = [];
  for (const src of filePaths) {
    if (!src || !fs.existsSync(src)) continue;
    const stat = fs.statSync(src);
    if (!stat.isFile()) continue;
    const safeName = sanitizeFileName(src);
    const parsed = path.parse(safeName);
    let destName = safeName;
    let destPath = path.join(uploadsDir, destName);
    let counter = 1;
    while (fs.existsSync(destPath)) {
      destName = `${parsed.name}_${counter}${parsed.ext}`;
      destPath = path.join(uploadsDir, destName);
      counter += 1;
    }
    fs.copyFileSync(src, destPath);
    staged.push({ name: destName, path: destPath, size: stat.size });
  }
  return staged;
}

ipcMain.handle("files:pick", async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: "Upload files for Kpedenu AI",
    properties: ["openFile", "multiSelections"],
  });
  if (result.canceled || !result.filePaths.length) {
    return { ok: true, canceled: true, files: [] };
  }
  return { ok: true, canceled: false, files: stageUploadedFiles(result.filePaths) };
});

ipcMain.handle("files:listUploads", () => {
  const uploadsDir = resolveUploadsDir();
  const items = [];
  for (const entry of fs.readdirSync(uploadsDir)) {
    const full = path.join(uploadsDir, entry);
    try {
      const stat = fs.statSync(full);
      if (stat.isFile()) {
        items.push({ name: entry, path: full, size: stat.size, mtimeMs: stat.mtimeMs });
      }
    } catch {}
  }
  items.sort((a, b) => b.mtimeMs - a.mtimeMs);
  return items.slice(0, 50).map(({ name, path: p, size }) => ({ name, path: p, size }));
});

ipcMain.handle("files:deleteUpload", (_ev, { name }) => {
  const uploadsDir = path.resolve(resolveUploadsDir());
  const safeName = path.basename(String(name || ""));
  const target = path.resolve(uploadsDir, safeName);
  if (safeName && path.dirname(target) === uploadsDir && fs.existsSync(target)) {
    fs.unlinkSync(target);
    return { ok: true };
  }
  return { ok: false };
});

ipcMain.handle("engine:sendChat", (_ev, { session_id, text, prefer_local, agent_id, voice_mode, attachments }) => {
  if (appUpdater) appUpdater.setBusy(true);
  sendToEngine({
    type: "chat.send",
    session_id: session_id || "",
    payload: {
      text: String(text || ""),
      prefer_local: Boolean(prefer_local),
      agent_id: String(agent_id || "default"),
      voice_mode: Boolean(voice_mode),
      attachments: Array.isArray(attachments) ? attachments : [],
    },
  });
  return { ok: true };
});

ipcMain.handle("engine:resolveApproval", (_ev, { request_id, decision }) => {
  sendToEngine({
    type: "approval.resolve",
    session_id: "",
    payload: { request_id: String(request_id || ""), decision: String(decision || "deny") },
  });
  return { ok: true };
});

ipcMain.handle("engine:cancel", (_ev, { session_id }) => {
  if (appUpdater) appUpdater.setBusy(false);
  sendToEngine({ type: "session.cancel", session_id: session_id || "", payload: {} });
  return { ok: true };
});

ipcMain.handle("engine:reload", () => {
  sendToEngine({ type: "agent.reload", session_id: "", payload: {} });
  return { ok: true };
});

function defaultProjectsRoot() {
  const dir = path.join(os.homedir(), "KpedenuProjects");
  fs.mkdirSync(dir, { recursive: true });
  return dir;
}

ipcMain.handle("projects:defaultRoot", () => {
  return { ok: true, path: defaultProjectsRoot() };
});

ipcMain.handle("projects:pickFolder", async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: "Choose or Create Project Folder",
    defaultPath: defaultProjectsRoot(),
    properties: ["openDirectory", "createDirectory"],
  });
  if (result.canceled || !result.filePaths.length) {
    return { ok: true, canceled: true, folder_path: "" };
  }
  return { ok: true, canceled: false, folder_path: result.filePaths[0] };
});

ipcMain.handle("projects:createFolder", (_ev, { parent_dir, folder_name }) => {
  const baseDir = String(parent_dir || "").trim() || defaultProjectsRoot();
  const safeName = String(folder_name || "")
    .trim()
    .replace(/[^a-zA-Z0-9 _-]/g, "_")
    .replace(/\s+/g, " ")
    .slice(0, 80);
  if (!safeName) {
    return { ok: false, error: "Please enter a valid project folder name." };
  }
  const target = path.resolve(baseDir, safeName);
  fs.mkdirSync(target, { recursive: true });
  return { ok: true, name: safeName, folder_path: target };
});

ipcMain.handle("projects:getState", () => {
  sendToEngine({ type: "project.get_state", session_id: "", payload: {} });
  return { ok: true };
});

ipcMain.handle("projects:create", (_ev, { name, folder_path }) => {
  sendToEngine({
    type: "project.create",
    session_id: "",
    payload: { name: String(name || ""), folder_path: String(folder_path || "") },
  });
  return { ok: true };
});

ipcMain.handle("projects:open", (_ev, { project_id, folder_path, name, resume_session }) => {
  sendToEngine({
    type: "project.open",
    session_id: "",
    payload: {
      project_id: String(project_id || ""),
      folder_path: String(folder_path || ""),
      name: String(name || ""),
      resume_session: resume_session !== false,
    },
  });
  return { ok: true };
});

ipcMain.handle("computer:runUserCommand", (_ev, { command }) => {
  sendToEngine({ type: "computer.user_command", session_id: "", payload: { command: String(command || "") } });
  return { ok: true };
});

ipcMain.handle("voice:transcribe", (_ev, { audio_b64, mime_type }) => {
  sendToEngine({
    type: "voice.transcribe",
    session_id: "",
    payload: { audio_b64: String(audio_b64 || ""), mime_type: String(mime_type || "audio/webm") },
  });
  return { ok: true };
});

ipcMain.handle("desktop:connect", () => {
  sendToEngine({ type: "desktop.connect", session_id: "", payload: {} });
  return { ok: true };
});

ipcMain.handle("duet:getState", () => {
  sendToEngine({ type: "duet.get_state", session_id: "", payload: {} });
  return { ok: true };
});

ipcMain.handle("duet:updateDraft", (_ev, payload) => {
  sendToEngine({ type: "duet.draft_update", session_id: "", payload: payload || {} });
  return { ok: true };
});

ipcMain.handle("duet:resolveDraft", (_ev, payload) => {
  sendToEngine({ type: "duet.draft_resolve", session_id: "", payload: payload || {} });
  return { ok: true };
});

ipcMain.handle("duet:createJob", (_ev, payload) => {
  sendToEngine({ type: "duet.job_create", session_id: "", payload: payload || {} });
  return { ok: true };
});

ipcMain.handle("duet:cancelJob", (_ev, { job_id }) => {
  sendToEngine({ type: "duet.job_cancel", session_id: "", payload: { job_id: String(job_id || "") } });
  return { ok: true };
});

ipcMain.handle("duet:runJobNow", (_ev, { job_id }) => {
  sendToEngine({ type: "duet.job_run_now", session_id: "", payload: { job_id: String(job_id || "") } });
  return { ok: true };
});

ipcMain.handle("duet:runQueueTask", (_ev, { task_id }) => {
  sendToEngine({ type: "duet.queue_run", session_id: "", payload: { task_id: String(task_id || "") } });
  return { ok: true };
});

ipcMain.handle("duet:dismissQueueTask", (_ev, { task_id }) => {
  sendToEngine({ type: "duet.queue_dismiss", session_id: "", payload: { task_id: String(task_id || "") } });
  return { ok: true };
});

ipcMain.handle("duet:setTrust", (_ev, { category, level }) => {
  sendToEngine({
    type: "duet.trust_set",
    session_id: "",
    payload: { category: String(category || ""), level: String(level || "") },
  });
  return { ok: true };
});

ipcMain.handle("duet:toggleConnector", (_ev, { id, enabled }) => {
  sendToEngine({
    type: "duet.connector_toggle",
    session_id: "",
    payload: { id: String(id || ""), enabled: Boolean(enabled) },
  });
  return { ok: true };
});

ipcMain.handle("duet:saveConnector", (_ev, payload) => {
  sendToEngine({ type: "duet.connector_save", session_id: "", payload: payload || {} });
  return { ok: true };
});

ipcMain.handle("duet:deleteConnector", (_ev, { id }) => {
  sendToEngine({ type: "duet.connector_delete", session_id: "", payload: { id: String(id || "") } });
  return { ok: true };
});

ipcMain.handle("channel:configureTelegram", (_ev, payload) => {
  sendToEngine({ type: "channel.configure_telegram", session_id: "", payload: payload || {} });
  return { ok: true };
});

ipcMain.handle("channel:configureWhatsapp", (_ev, payload) => {
  sendToEngine({ type: "channel.configure_whatsapp", session_id: "", payload: payload || {} });
  return { ok: true };
});

ipcMain.handle("channel:regeneratePairing", (_ev, { channel }) => {
  sendToEngine({ type: "channel.regenerate_pairing", session_id: "", payload: { channel: String(channel || "telegram") } });
  return { ok: true };
});

ipcMain.handle("channel:revokePeer", (_ev, { channel, peer_id }) => {
  sendToEngine({
    type: "channel.revoke_peer",
    session_id: "",
    payload: { channel: String(channel || "telegram"), peer_id: String(peer_id || "") },
  });
  return { ok: true };
});

ipcMain.handle("channel:approvePending", (_ev, { channel, peer_id }) => {
  sendToEngine({
    type: "channel.approve_pending",
    session_id: "",
    payload: { channel: String(channel || "telegram"), peer_id: String(peer_id || "") },
  });
  return { ok: true };
});

ipcMain.handle("channel:dismissPending", (_ev, { channel, peer_id }) => {
  sendToEngine({
    type: "channel.dismiss_pending",
    session_id: "",
    payload: { channel: String(channel || "telegram"), peer_id: String(peer_id || "") },
  });
  return { ok: true };
});

ipcMain.handle("channel:configureWebRemote", (_ev, payload) => {
  sendToEngine({ type: "channel.configure_web_remote", session_id: "", payload: payload || {} });
  return { ok: true };
});

ipcMain.handle("channel:regenerateWebToken", () => {
  sendToEngine({ type: "channel.regenerate_web_token", session_id: "", payload: {} });
  return { ok: true };
});

ipcMain.handle("shell:openExternal", (_ev, { url }) => {
  const safe = String(url || "").trim();
  if (safe.startsWith("https://")) {
    shell.openExternal(safe);
    return { ok: true };
  }
  return { ok: false };
});

ipcMain.handle("updater:getState", () => {
  return appUpdater ? appUpdater.getState() : { currentVersion: pkgInfo.version || "1.0.2", status: "idle" };
});

ipcMain.handle("updater:checkNow", async () => {
  if (!appUpdater) return { currentVersion: pkgInfo.version || "1.0.2", status: "idle" };
  return appUpdater.checkForUpdates();
});

ipcMain.handle("updater:applyNow", () => {
  if (!appUpdater) return { ok: false, reason: "updater_unavailable" };
  return appUpdater.requestApplyNow();
});

ipcMain.handle("updater:deferToQuit", () => {
  if (!appUpdater) return { ok: false };
  return { ok: true, state: appUpdater.deferToNextRestart() };
});

ipcMain.handle("feedback:submit", async (_ev, payload) => {
  return submitFeedback(payload, {
    appVersion: pkgInfo.version || "1.0.2",
    platform: process.platform,
  });
});

ipcMain.handle("feedback:list", () => {
  return listFeedback();
});

function launchStagedUpdate(state) {
  if (state.stagedFile && fs.existsSync(state.stagedFile)) {
    if (process.platform === "linux" && state.stagedFile.toLowerCase().endsWith(".appimage")) {
      try {
        fs.chmodSync(state.stagedFile, 0o755);
        const child = spawn(state.stagedFile, [], { detached: true, stdio: "ignore" });
        child.unref();
        if (!state.onQuit) app.quit();
        return;
      } catch {}
    }
    shell.openPath(state.stagedFile);
    if (!state.onQuit) app.quit();
    return;
  }
  if (state.releaseUrl && state.releaseUrl.startsWith("https://")) {
    shell.openExternal(state.releaseUrl);
  }
}

app.whenReady().then(() => {
  session.defaultSession.setPermissionRequestHandler((_webContents, permission, callback) => {
    callback(permission === "media" || permission === "audioCapture");
  });
  session.defaultSession.setPermissionCheckHandler((_webContents, permission) => {
    return permission === "media" || permission === "audioCapture";
  });
  createMainWindow();
  createOverlayWindow();
  startEngine();

  appUpdater = new AppUpdater({
    currentVersion: pkgInfo.version || "1.0.2",
    onApply: launchStagedUpdate,
  });
  appUpdater.on("state", (st) => {
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send("updater:state", st);
    }
  });
  appUpdater.start();

  // Emergency Stop hotkey (always stops running agent immediately)
  globalShortcut.register("CommandOrControl+Shift+Escape", () => {
    sendToEngine({ type: "session.cancel", session_id: "", payload: { emergency: true } });
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send("engine:event", {
        type: "status",
        session_id: "",
        payload: { emergency_stop: true },
      });
    }
  });
});

app.on("will-quit", () => {
  globalShortcut.unregisterAll();
  if (appUpdater) {
    appUpdater.stop();
    appUpdater.handleAppWillQuit();
  }
  if (engineProc) {
    engineProc.kill();
    engineProc = null;
  }
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
