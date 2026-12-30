const crypto = require("node:crypto");
const fs = require("node:fs");
const http = require("node:http");
const https = require("node:https");
const os = require("node:os");
const path = require("node:path");

const ALLOWED_CATEGORIES = ["experience", "feature", "bug", "performance"];
const DEFAULT_REPO_SLUG = "immanuelpromise18-oss/kpedenu-ai";
const DEFAULT_FEEDBACK_DIR = path.join(os.homedir(), ".kpedenu-ai", "feedback");

function sanitizeFeedback(input = {}, meta = {}) {
  const raw = input && typeof input === "object" ? input : {};
  const rating = raw.rating === undefined || raw.rating === null || raw.rating === ""
    ? 5
    : Number.parseInt(String(raw.rating), 10);

  if (!Number.isInteger(rating) || rating < 1 || rating > 5) {
    return { ok: false, error: "Please choose a rating between 1 and 5." };
  }

  const rawCategory = String(raw.category || "experience").trim().toLowerCase();
  const category = ALLOWED_CATEGORIES.includes(rawCategory) ? rawCategory : "experience";

  const message = String(raw.message || "").trim().slice(0, 2000);
  if (message.length < 3) {
    return { ok: false, error: "Please write at least a short comment (3+ characters)." };
  }

  const contact = String(raw.contact || "").trim().slice(0, 160);
  const includeDiagnostics = Boolean(raw.includeDiagnostics);

  const entry = {
    id: `fb_${Date.now()}_${crypto.randomBytes(2).toString("hex")}`,
    rating,
    category,
    message,
    submittedAt: new Date().toISOString(),
  };

  if (contact) {
    entry.contact = contact;
  }

  // Strictly opt-in: include ONLY non-personal app version & OS type.
  // Never collect location, IP address, hostname, username, or hardware IDs.
  if (includeDiagnostics) {
    entry.diagnostics = {
      appVersion: String(meta.appVersion || "1.0.2"),
      platform: String(meta.platform || process.platform),
    };
  }

  return { ok: true, entry };
}

function buildGithubIssueUrl(entry, repoSlug = DEFAULT_REPO_SLUG) {
  const title = `[Feedback] ${entry.category} (${entry.rating}/5)`;
  const lines = [
    `**Rating:** ${entry.rating}/5`,
    `**Category:** ${entry.category}`,
    "",
    entry.message,
  ];
  if (entry.contact) {
    lines.push("", `**Contact (provided voluntarily):** ${entry.contact}`);
  }
  if (entry.diagnostics) {
    lines.push(
      "",
      `**App Version:** ${entry.diagnostics.appVersion}`,
      `**OS Platform:** ${entry.diagnostics.platform}`
    );
  }
  const params = new URLSearchParams({
    title,
    body: lines.join("\n"),
    labels: "feedback",
  });
  return `https://github.com/${repoSlug}/issues/new?${params.toString()}`;
}

function isAllowedWebhookUrl(urlString) {
  try {
    const parsed = new URL(String(urlString || "").trim());
    if (parsed.protocol === "https:") return parsed;
    if (
      parsed.protocol === "http:" &&
      (parsed.hostname === "127.0.0.1" || parsed.hostname === "localhost")
    ) {
      return parsed;
    }
    return null;
  } catch {
    return null;
  }
}

function postWebhook(webhookUrl, entry, timeoutMs = 5000) {
  const parsed = isAllowedWebhookUrl(webhookUrl);
  if (!parsed) return Promise.resolve(false);

  const body = JSON.stringify(entry);
  const client = parsed.protocol === "http:" ? http : https;

  return new Promise((resolve) => {
    const req = client.request(
      parsed,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Content-Length": Buffer.byteLength(body),
          "User-Agent": "Kpedenu-AI-Feedback",
        },
        timeout: timeoutMs,
      },
      (res) => {
        res.resume();
        const code = res.statusCode || 0;
        resolve(code >= 200 && code < 300);
      }
    );
    req.on("timeout", () => {
      req.destroy();
      resolve(false);
    });
    req.on("error", () => resolve(false));
    req.write(body);
    req.end();
  });
}

async function submitFeedback(input, options = {}) {
  const check = sanitizeFeedback(input, {
    appVersion: options.appVersion,
    platform: options.platform,
  });
  if (!check.ok) return check;

  const entry = check.entry;
  const feedbackDir = options.feedbackDir || DEFAULT_FEEDBACK_DIR;
  const savedPath = path.join(feedbackDir, "feedback.jsonl");

  fs.mkdirSync(feedbackDir, { recursive: true });
  fs.appendFileSync(savedPath, JSON.stringify(entry) + "\n", "utf-8");

  const webhookUrl =
    options.webhookUrl !== undefined
      ? String(options.webhookUrl || "").trim()
      : String(process.env.KPEDENU_FEEDBACK_WEBHOOK || "").trim();

  const sentToWebhook = webhookUrl ? await postWebhook(webhookUrl, entry, options.timeoutMs) : false;
  const githubIssueUrl = buildGithubIssueUrl(entry, options.repoSlug || DEFAULT_REPO_SLUG);

  return {
    ok: true,
    entry,
    savedPath,
    sentToWebhook,
    githubIssueUrl,
  };
}

function listFeedback(feedbackDir = DEFAULT_FEEDBACK_DIR) {
  const filePath = path.join(feedbackDir, "feedback.jsonl");
  if (!fs.existsSync(filePath)) return [];
  const raw = fs.readFileSync(filePath, "utf-8");
  const out = [];
  for (const line of raw.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    try {
      out.push(JSON.parse(trimmed));
    } catch {
      // Skip malformed lines
    }
  }
  return out;
}

module.exports = {
  ALLOWED_CATEGORIES,
  sanitizeFeedback,
  buildGithubIssueUrl,
  postWebhook,
  submitFeedback,
  listFeedback,
};
