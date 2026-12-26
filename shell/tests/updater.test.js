const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const http = require("node:http");
const os = require("node:os");
const path = require("node:path");

const { AppUpdater, compareVersions, selectAssetForPlatform } = require("../main/updater");

test("compareVersions compares semver with or without v prefix", () => {
  assert.equal(compareVersions("1.0.3", "1.0.2"), 1);
  assert.equal(compareVersions("v1.1.0", "1.0.9"), 1);
  assert.equal(compareVersions("v1.0.2", "1.0.2"), 0);
  assert.equal(compareVersions("1.0.1", "1.0.2"), -1);
});

test("selectAssetForPlatform picks the right installer for each OS", () => {
  const assets = [
    { name: "Openskill-Agent-1.0.3.deb", browser_download_url: "https://example.com/a.deb" },
    { name: "Openskill-Agent-1.0.3.AppImage", browser_download_url: "https://example.com/a.AppImage" },
    { name: "Openskill-Agent-Setup-1.0.3.exe", browser_download_url: "https://example.com/a.exe" },
    { name: "Openskill-Agent-1.0.3.dmg", browser_download_url: "https://example.com/a.dmg" },
  ];
  assert.equal(selectAssetForPlatform(assets, "linux").name, "Openskill-Agent-1.0.3.AppImage");
  assert.equal(selectAssetForPlatform(assets, "win32").name, "Openskill-Agent-Setup-1.0.3.exe");
  assert.equal(selectAssetForPlatform(assets, "darwin").name, "Openskill-Agent-1.0.3.dmg");
});

test("checkForUpdates fails silently when offline", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "openskill-upd-offline-"));
  const updater = new AppUpdater({
    currentVersion: "1.0.2",
    updatesDir: tmpDir,
    updateUrl: "http://127.0.0.1:1/nonexistent",
    initialDelayMs: 60_000,
  });
  const state = await updater.checkForUpdates();
  assert.equal(state.status, "idle");
  assert.equal(state.availableVersion, null);
  updater.stop();
  fs.rmSync(tmpDir, { recursive: true, force: true });
});

test("downloads update silently in background and defers apply while user is busy", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "openskill-upd-mock-"));
  const dummyBytes = Buffer.from("#!/bin/sh\necho openskill-1.0.3\n");
  let server;
  try {
    server = http.createServer((req, res) => {
      if (req.url === "/latest") {
        const port = server.address().port;
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            tag_name: "v1.0.3",
            html_url: "https://github.com/immanuelpromise18-oss/openskill-agent/releases/tag/v1.0.3",
            body: "Silent updates and faster startup.",
            assets: [
              {
                name: "Openskill-Agent-1.0.3.AppImage",
                browser_download_url: `http://127.0.0.1:${port}/Openskill-Agent-1.0.3.AppImage`,
              },
            ],
          })
        );
        return;
      }
      if (req.url === "/Openskill-Agent-1.0.3.AppImage") {
        res.writeHead(200, {
          "Content-Type": "application/octet-stream",
          "Content-Length": String(dummyBytes.length),
        });
        res.end(dummyBytes);
        return;
      }
      res.writeHead(404);
      res.end();
    });

    await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
    const port = server.address().port;

    let appliedState = null;
    const updater = new AppUpdater({
      currentVersion: "1.0.2",
      updatesDir: tmpDir,
      updateUrl: `http://127.0.0.1:${port}/latest`,
      platform: "linux",
      onApply: (st) => {
        appliedState = st;
      },
    });

    const checked = await updater.checkForUpdates();
    assert.equal(checked.status, "ready");
    assert.equal(checked.availableVersion, "1.0.3");
    assert.equal(checked.applyOnQuit, true);
    assert.ok(checked.stagedFile && fs.existsSync(checked.stagedFile));
    assert.deepEqual(fs.readFileSync(checked.stagedFile), dummyBytes);

    // Zero-interruption guarantee: while busy, do NOT apply immediately
    updater.setBusy(true);
    const reqRes = updater.requestApplyNow();
    assert.equal(reqRes.ok, true);
    assert.equal(reqRes.deferred, true);
    assert.equal(updater.getState().status, "deferred_until_idle");
    assert.equal(appliedState, null);

    // Once user task finishes and app becomes idle, apply cleanly
    updater.setBusy(false);
    assert.ok(appliedState);
    assert.equal(appliedState.availableVersion, "1.0.3");
    assert.equal(appliedState.stagedFile, checked.stagedFile);
    updater.stop();
  } finally {
    if (server) await new Promise((resolve) => server.close(resolve));
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
