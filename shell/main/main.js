const { app, BrowserWindow, dialog, globalShortcut, ipcMain, screen } = require("electron");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const readline = require("node:readline");

let mainWindow = null;
let overlayWindow = null;
let engineProc = null;

function resolveRepoRoot() {
  return app.isPackaged ? process.resourcesPath : path.resolve(__dirname, "..", "..");
}

function startEngine() {
  const repoRoot = resolveRepoRoot();
  const pythonBin = process.platform === "win32" ? "python" : "python3";
  const engineSrc = path.join(repoRoot, "engine", "src");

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
      if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.webContents.send("engine:event", event);
      }
    } catch {
      // Ignore malformed stdout lines
    }
  });

  engineProc.stderr.on("data", (chunk) => {
    const text = chunk.toString("utf-8").trim();
    if (text && mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send("engine:event", {
        type: "status",
        session_id: "",
        payload: { stderr: text },
      });
    }
  });

  engineProc.on("exit", (code) => {
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send("engine:event", {
        type: "error",
        session_id: "",
        payload: { reason: `Engine exited with code ${code}` },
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
    title: "Openskill Agent",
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
    title: "Upload files for Openskill Agent",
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
  sendToEngine({ type: "session.cancel", session_id: session_id || "", payload: {} });
  return { ok: true };
});

ipcMain.handle("engine:reload", () => {
  sendToEngine({ type: "agent.reload", session_id: "", payload: {} });
  return { ok: true };
});

ipcMain.handle("computer:runUserCommand", (_ev, { command }) => {
  sendToEngine({ type: "computer.user_command", session_id: "", payload: { command: String(command || "") } });
  return { ok: true };
});

app.whenReady().then(() => {
  createMainWindow();
  createOverlayWindow();
  startEngine();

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
  if (engineProc) {
    engineProc.kill();
    engineProc = null;
  }
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
