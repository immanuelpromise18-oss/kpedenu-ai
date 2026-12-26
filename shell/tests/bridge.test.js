const test = require("node:test");
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const path = require("node:path");
const readline = require("node:readline");
const fs = require("node:fs");

const REPO_ROOT = path.resolve(__dirname, "..", "..");

test("shell files exist and preload exposes safe narrow API", () => {
  const preload = fs.readFileSync(path.join(REPO_ROOT, "shell", "preload", "preload.js"), "utf8");
  assert.match(preload, /contextBridge\.exposeInMainWorld\("myagent"/);
  assert.match(preload, /pickFiles:/);
  assert.match(preload, /listUploads:/);
  assert.match(preload, /deleteUpload:/);
  assert.doesNotMatch(preload, /nodeIntegration/);

  const mainJs = fs.readFileSync(path.join(REPO_ROOT, "shell", "main", "main.js"), "utf8");
  assert.match(mainJs, /contextIsolation:\s*true/);
  assert.match(mainJs, /sandbox:\s*true/);
  assert.match(mainJs, /CommandOrControl\+Shift\+Escape/);
  assert.match(mainJs, /ipcMain\.handle\("files:pick"/);
  assert.match(mainJs, /ipcMain\.handle\("files:listUploads"/);
});

test("Node -> Python engine.server JSON-lines stdio bridge roundtrip", async () => {
  const proc = spawn("python3", ["-m", "engine.server"], {
    cwd: REPO_ROOT,
    env: {
      ...process.env,
      PYTHONPATH: path.join(REPO_ROOT, "engine", "src"),
      PYTHONUNBUFFERED: "1",
    },
    stdio: ["pipe", "pipe", "pipe"],
  });

  try {
    const rl = readline.createInterface({ input: proc.stdout });
    const nextLine = new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("Engine response timed out")), 5000);
      rl.once("line", (line) => {
        clearTimeout(timer);
        resolve(JSON.parse(line));
      });
    });

    proc.stdin.write(JSON.stringify({ type: "agent.reload", session_id: "bridge-1", payload: {} }) + "\n");
    const event = await nextLine;
    assert.equal(event.type, "status");
    assert.equal(event.session_id, "bridge-1");
    assert.equal(event.payload.reloaded, true);
  } finally {
    proc.kill();
  }
});
