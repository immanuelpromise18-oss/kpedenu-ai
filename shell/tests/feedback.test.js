const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const http = require("node:http");
const os = require("node:os");
const path = require("node:path");

const {
  sanitizeFeedback,
  buildGithubIssueUrl,
  submitFeedback,
  listFeedback,
} = require("../main/feedback");

test("sanitizeFeedback validates message and rating", () => {
  assert.equal(sanitizeFeedback({ rating: 5, message: "hi" }).ok, false);
  assert.equal(sanitizeFeedback({ rating: 6, message: "Great app!" }).ok, false);
  assert.equal(sanitizeFeedback({ rating: 0, message: "Great app!" }).ok, false);

  const ok = sanitizeFeedback(
    { rating: 4, category: "unknown-cat", message: "  Very helpful offline!  " },
    { appVersion: "1.0.2", platform: "linux" }
  );
  assert.equal(ok.ok, true);
  assert.equal(ok.entry.rating, 4);
  assert.equal(ok.entry.category, "experience");
  assert.equal(ok.entry.message, "Very helpful offline!");
  assert.equal(ok.entry.diagnostics, undefined);
});

test("sanitizeFeedback respects explicit opt-in for diagnostics only", () => {
  const withoutOptIn = sanitizeFeedback(
    { rating: 5, category: "feature", message: "Please add export.", includeDiagnostics: false },
    { appVersion: "1.0.2", platform: "linux" }
  );
  assert.equal(withoutOptIn.ok, true);
  assert.equal(withoutOptIn.entry.diagnostics, undefined);

  const withOptIn = sanitizeFeedback(
    { rating: 5, category: "bug", message: "Button misaligned on small screen.", includeDiagnostics: true },
    { appVersion: "1.0.2", platform: "linux" }
  );
  assert.equal(withOptIn.ok, true);
  assert.deepEqual(withOptIn.entry.diagnostics, {
    appVersion: "1.0.2",
    platform: "linux",
  });
});

test("submitFeedback saves locally offline and builds GitHub issue URL", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "kpedenu-fb-offline-"));
  try {
    const res = await submitFeedback(
      {
        rating: 5,
        category: "experience",
        message: "Love the Obsidian Gold studio!",
        contact: "user@example.com",
        includeDiagnostics: true,
      },
      {
        feedbackDir: tmpDir,
        appVersion: "1.0.2",
        platform: "linux",
        webhookUrl: "",
      }
    );
    assert.equal(res.ok, true);
    assert.equal(res.sentToWebhook, false);
    assert.ok(res.githubIssueUrl.startsWith("https://github.com/immanuelpromise18-oss/kpedenu-ai/issues/new?"));
    assert.ok(res.githubIssueUrl.includes("labels=feedback"));

    const saved = listFeedback(tmpDir);
    assert.equal(saved.length, 1);
    assert.equal(saved[0].message, "Love the Obsidian Gold studio!");
    assert.equal(saved[0].contact, "user@example.com");
    assert.deepEqual(saved[0].diagnostics, { appVersion: "1.0.2", platform: "linux" });
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});

test("submitFeedback posts to webhook when configured and fails gracefully offline", async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "kpedenu-fb-hook-"));
  let received = null;
  let server;
  try {
    server = http.createServer((req, res) => {
      const chunks = [];
      req.on("data", (c) => chunks.push(c));
      req.on("end", () => {
        received = JSON.parse(Buffer.concat(chunks).toString("utf-8"));
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end('{"ok":true}');
      });
    });
    await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
    const port = server.address().port;

    const okRes = await submitFeedback(
      { rating: 4, category: "performance", message: "Fast startup on Linux." },
      { feedbackDir: tmpDir, webhookUrl: `http://127.0.0.1:${port}/feedback` }
    );
    assert.equal(okRes.ok, true);
    assert.equal(okRes.sentToWebhook, true);
    assert.equal(received.message, "Fast startup on Linux.");
    assert.equal(received.diagnostics, undefined);

    const offlineRes = await submitFeedback(
      { rating: 3, category: "bug", message: "Testing offline webhook fallback." },
      { feedbackDir: tmpDir, webhookUrl: "http://127.0.0.1:1/unreachable", timeoutMs: 1000 }
    );
    assert.equal(offlineRes.ok, true);
    assert.equal(offlineRes.sentToWebhook, false);
    assert.equal(listFeedback(tmpDir).length, 2);

    const issueUrl = buildGithubIssueUrl(okRes.entry);
    assert.ok(issueUrl.includes("Fast+startup+on+Linux."));
  } finally {
    if (server) await new Promise((resolve) => server.close(resolve));
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
});
