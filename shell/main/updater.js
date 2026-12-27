const { EventEmitter } = require("node:events");
const fs = require("node:fs");
const http = require("node:http");
const https = require("node:https");
const os = require("node:os");
const path = require("node:path");

function parseSemver(raw) {
  const cleaned = String(raw || "0.0.0").trim().replace(/^[vV]/, "").split("-")[0];
  const parts = cleaned.split(".").map((n) => {
    const parsed = Number.parseInt(n, 10);
    return Number.isFinite(parsed) && parsed >= 0 ? parsed : 0;
  });
  while (parts.length < 3) parts.push(0);
  return parts.slice(0, 3);
}

function compareVersions(a, b) {
  const pa = parseSemver(a);
  const pb = parseSemver(b);
  for (let i = 0; i < 3; i += 1) {
    if (pa[i] > pb[i]) return 1;
    if (pa[i] < pb[i]) return -1;
  }
  return 0;
}

function selectAssetForPlatform(assets, platform = process.platform) {
  if (!Array.isArray(assets) || assets.length === 0) return null;
  const pickBySuffix = (suffixes) => {
    for (const suffix of suffixes) {
      const hit = assets.find((asset) => {
        const name = String((asset && asset.name) || "").toLowerCase();
        return name.endsWith(suffix) && Boolean(asset.browser_download_url);
      });
      if (hit) return hit;
    }
    return null;
  };
  if (platform === "linux") return pickBySuffix([".appimage", ".deb"]);
  if (platform === "win32") return pickBySuffix([".exe", ".msi"]);
  if (platform === "darwin") return pickBySuffix([".dmg", ".zip"]);
  return null;
}

function httpRequestWithRedirects(urlString, options = {}, redirectsLeft = 5) {
  return new Promise((resolve, reject) => {
    let parsed;
    try {
      parsed = new URL(urlString);
    } catch (err) {
      reject(err);
      return;
    }
    const client = parsed.protocol === "http:" ? http : https;
    const req = client.get(
      parsed,
      {
        headers: {
          "User-Agent": "Kpedenu-AI-Updater",
          Accept: options.accept || "application/vnd.github+json",
          ...(options.headers || {}),
        },
        timeout: options.timeoutMs || 15_000,
      },
      (res) => {
        const code = res.statusCode || 0;
        if ([301, 302, 303, 307, 308].includes(code) && res.headers.location) {
          res.resume();
          if (redirectsLeft <= 0) {
            reject(new Error("Too many redirects"));
            return;
          }
          const nextUrl = new URL(res.headers.location, parsed).toString();
          httpRequestWithRedirects(nextUrl, options, redirectsLeft - 1).then(resolve, reject);
          return;
        }
        resolve(res);
      }
    );
    req.on("timeout", () => {
      req.destroy(new Error("Request timed out"));
    });
    req.on("error", reject);
  });
}

async function fetchJson(urlString, timeoutMs = 10_000) {
  const res = await httpRequestWithRedirects(urlString, {
    accept: "application/vnd.github+json",
    timeoutMs,
  });
  if ((res.statusCode || 0) < 200 || (res.statusCode || 0) >= 300) {
    res.resume();
    throw new Error(`HTTP ${res.statusCode}`);
  }
  const chunks = [];
  for await (const chunk of res) {
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf-8"));
}

async function downloadFile(urlString, destPath, onProgress) {
  const res = await httpRequestWithRedirects(urlString, {
    accept: "application/octet-stream",
    timeoutMs: 60_000,
  });
  if ((res.statusCode || 0) < 200 || (res.statusCode || 0) >= 300) {
    res.resume();
    throw new Error(`Download HTTP ${res.statusCode}`);
  }
  fs.mkdirSync(path.dirname(destPath), { recursive: true });
  const tmpPath = `${destPath}.part`;
  const totalBytes = Number.parseInt(String(res.headers["content-length"] || "0"), 10) || 0;
  let received = 0;

  await new Promise((resolve, reject) => {
    const out = fs.createWriteStream(tmpPath);
    res.on("data", (chunk) => {
      received += chunk.length;
      if (typeof onProgress === "function" && totalBytes > 0) {
        onProgress(Math.min(100, Math.round((received / totalBytes) * 100)));
      }
    });
    res.on("error", (err) => {
      out.destroy();
      try {
        fs.unlinkSync(tmpPath);
      } catch {}
      reject(err);
    });
    out.on("error", (err) => {
      try {
        fs.unlinkSync(tmpPath);
      } catch {}
      reject(err);
    });
    out.on("finish", () => {
      out.close(() => {
        try {
          fs.renameSync(tmpPath, destPath);
          resolve();
        } catch (err) {
          reject(err);
        }
      });
    });
    res.pipe(out);
  });
  return destPath;
}

class AppUpdater extends EventEmitter {
  constructor(options = {}) {
    super();
    this.repoOwner = options.repoOwner || "immanuelpromise18-oss";
    this.repoName = options.repoName || "openskill-agent";
    this.updatesDir = options.updatesDir || path.join(os.homedir(), ".kpedenu-ai", "updates");
    this.updateUrl =
      options.updateUrl ||
      process.env.KPEDENU_UPDATE_URL ||
      process.env.OPENSKILL_UPDATE_URL ||
      `https://api.github.com/repos/${this.repoOwner}/${this.repoName}/releases/latest`;
    this.checkIntervalMs = options.checkIntervalMs ?? 4 * 60 * 60 * 1000;
    this.initialDelayMs = options.initialDelayMs ?? 15_000;
    this.platform = options.platform || process.platform;
    this.autoDownload = options.autoDownload !== false;
    this.onApply = typeof options.onApply === "function" ? options.onApply : null;

    this._initialTimer = null;
    this._intervalTimer = null;
    this._checkInFlight = null;

    this.state = {
      currentVersion: String(options.currentVersion || "0.0.0"),
      status: "idle",
      availableVersion: null,
      releaseNotes: "",
      releaseUrl: "",
      stagedFile: null,
      downloadProgress: 0,
      isBusy: false,
      applyOnQuit: false,
      dismissed: false,
      lastCheckedAt: null,
    };
  }

  getState() {
    return { ...this.state };
  }

  _emitState(patch = {}) {
    Object.assign(this.state, patch);
    this.emit("state", this.getState());
    return this.getState();
  }

  _pendingMarkerPath() {
    return path.join(this.updatesDir, "pending.json");
  }

  _writePendingMarker(extra = {}) {
    try {
      fs.mkdirSync(this.updatesDir, { recursive: true });
      const payload = {
        version: this.state.availableVersion,
        stagedFile: this.state.stagedFile,
        releaseUrl: this.state.releaseUrl,
        applyOnQuit: this.state.applyOnQuit,
        updatedAt: new Date().toISOString(),
        ...extra,
      };
      fs.writeFileSync(this._pendingMarkerPath(), JSON.stringify(payload, null, 2), "utf-8");
    } catch {
      // Never interrupt the user if disk marker cannot be written
    }
  }

  start() {
    this.stop();
    this._initialTimer = setTimeout(() => {
      this.checkForUpdates().catch(() => {});
    }, this.initialDelayMs);
    if (typeof this._initialTimer.unref === "function") this._initialTimer.unref();

    this._intervalTimer = setInterval(() => {
      this.checkForUpdates().catch(() => {});
    }, this.checkIntervalMs);
    if (typeof this._intervalTimer.unref === "function") this._intervalTimer.unref();
  }

  stop() {
    if (this._initialTimer) {
      clearTimeout(this._initialTimer);
      this._initialTimer = null;
    }
    if (this._intervalTimer) {
      clearInterval(this._intervalTimer);
      this._intervalTimer = null;
    }
  }

  setBusy(busy) {
    const nextBusy = Boolean(busy);
    if (this.state.isBusy === nextBusy) return this.getState();
    this._emitState({ isBusy: nextBusy });
    if (!nextBusy && this.state.status === "deferred_until_idle") {
      this.applyStagedUpdate();
    }
    return this.getState();
  }

  async checkForUpdates() {
    if (this._checkInFlight) return this._checkInFlight;
    if (this.state.status === "downloading" || this.state.status === "applying") {
      return this.getState();
    }

    this._checkInFlight = (async () => {
      const prevStatus = this.state.status;
      this._emitState({ status: "checking" });
      try {
        const release = await fetchJson(this.updateUrl, 10_000);
        const tag = String((release && (release.tag_name || release.name)) || "").trim();
        const checkedAt = new Date().toISOString();

        if (!tag || compareVersions(tag, this.state.currentVersion) <= 0) {
          return this._emitState({
            status: prevStatus === "ready" || prevStatus === "deferred_until_idle" ? prevStatus : "up_to_date",
            lastCheckedAt: checkedAt,
          });
        }

        const cleanVersion = tag.replace(/^[vV]/, "");
        const asset = selectAssetForPlatform(release.assets, this.platform);
        const releaseUrl = String(release.html_url || "");
        const releaseNotes = String(release.body || "").slice(0, 600);

        if (this.state.availableVersion === cleanVersion && this.state.stagedFile && fs.existsSync(this.state.stagedFile)) {
          return this._emitState({
            status: this.state.status === "deferred_until_idle" ? "deferred_until_idle" : "ready",
            lastCheckedAt: checkedAt,
            applyOnQuit: true,
          });
        }

        if (this.autoDownload && asset && asset.browser_download_url) {
          const safeName = path.basename(String(asset.name || `kpedenu-${cleanVersion}.bin`));
          const destPath = path.join(this.updatesDir, cleanVersion, safeName);
          this._emitState({
            status: "downloading",
            availableVersion: cleanVersion,
            releaseNotes,
            releaseUrl,
            downloadProgress: 0,
            dismissed: false,
            lastCheckedAt: checkedAt,
          });

          await downloadFile(asset.browser_download_url, destPath, (pct) => {
            if (pct !== this.state.downloadProgress) {
              this._emitState({ downloadProgress: pct });
            }
          });

          this._emitState({
            status: "ready",
            stagedFile: destPath,
            downloadProgress: 100,
            applyOnQuit: true,
          });
          this._writePendingMarker();
          return this.getState();
        }

        this._emitState({
          status: "ready",
          availableVersion: cleanVersion,
          releaseNotes,
          releaseUrl,
          stagedFile: null,
          downloadProgress: 100,
          applyOnQuit: false,
          dismissed: false,
          lastCheckedAt: checkedAt,
        });
        return this.getState();
      } catch {
        // Offline or network hiccups fail silently without ever interrupting the user
        return this._emitState({
          status: prevStatus === "ready" || prevStatus === "deferred_until_idle" ? prevStatus : "idle",
          lastCheckedAt: new Date().toISOString(),
        });
      } finally {
        this._checkInFlight = null;
      }
    })();

    return this._checkInFlight;
  }

  requestApplyNow() {
    if (this.state.status !== "ready" && this.state.status !== "deferred_until_idle") {
      return { ok: false, reason: "no_update_ready", state: this.getState() };
    }
    if (this.state.isBusy) {
      this._emitState({ status: "deferred_until_idle", applyOnQuit: true, dismissed: false });
      return { ok: true, deferred: true, state: this.getState() };
    }
    const applied = this.applyStagedUpdate();
    return { ok: true, deferred: false, applied, state: this.getState() };
  }

  applyStagedUpdate() {
    if (this.state.status !== "ready" && this.state.status !== "deferred_until_idle") {
      return false;
    }
    this._emitState({ status: "applying" });
    this._writePendingMarker({ applyingAt: new Date().toISOString() });
    if (this.onApply) {
      try {
        this.onApply(this.getState());
      } catch {
        this._emitState({ status: "ready" });
        return false;
      }
    }
    return true;
  }

  deferToNextRestart() {
    if (!this.state.availableVersion) {
      return this.getState();
    }
    const hasStaged = Boolean(this.state.stagedFile && fs.existsSync(this.state.stagedFile));
    const next = this._emitState({
      dismissed: true,
      applyOnQuit: hasStaged || this.state.applyOnQuit,
      status: this.state.status === "deferred_until_idle" ? "ready" : this.state.status,
    });
    if (hasStaged) this._writePendingMarker();
    return next;
  }

  handleAppWillQuit() {
    if (this.state.applyOnQuit && this.state.stagedFile && fs.existsSync(this.state.stagedFile)) {
      this._writePendingMarker({ readyForNextLaunch: true });
      if (this.onApply && this.state.status !== "applying") {
        try {
          this.onApply({ ...this.getState(), onQuit: true });
        } catch {
          // Do not block shutdown
        }
      }
    }
  }
}

module.exports = {
  AppUpdater,
  compareVersions,
  selectAssetForPlatform,
};
