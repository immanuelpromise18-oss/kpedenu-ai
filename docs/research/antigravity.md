# Phase 0 Research Note — Antigravity (REA Shipped-Artifact Analysis)

**Target:** Local packaged Electron app `/home/promise/Apps/Antigravity/Antigravity-x64/`  
**Method:** REA 7.0.0 (`inspect-artifact` + `inspect-electron-fuses`)

---

## 1. REA-Observed Facts (Shipped Artifact Evidence)
- **ASAR Inventory (`ev_8cb9a3f5e4977d8588761ae6f9ffe01682afbacc5d27078bc68c08c1a2e379b5`, parent `ev_a0d6da857ae20951a63a862ecdb263354475bde37e8befb3c211c8fa29821dd5`):**
  - `resources/app.asar` (`sha256: e9b27e4583b0809d7a9b209b09553bb65b31beb0e8b9ebc1857ca0a85fe1f123`, **7.6 MB**): **1,195 files**, **148 directories**, **0 integrity contradictions**.
- **Two-Process Architecture Confirmed (`resources/bin/`):**
  - The Electron shell (`app.asar`) is kept deliberately thin (~7.6 MB), while the heavy agent/runtime engine lives in a completely separate native binary (`resources/bin/language_server`, **268 MB**), communicating over local HTTP/JSON + CSRF token.
- **Electron Security Fuses (`ev_aad8d6fdb5237cf8d67b9de3a97f3d16e31e05b945c0fafdac85e28451ed8ca9`):**
  - Inspected `/home/promise/Apps/Antigravity/Antigravity-x64/antigravity` (`sha256: 3ba9114b7fbaafaf548f72c5d1bc86b7dc81098a85361784359c2c1199625bfc`):
    - `RunAsNode`: `enabled`, `EnableNodeOptionsEnvironmentVariable`: `enabled`, `EnableNodeCliInspectArguments`: `enabled`, `EnableCookieEncryption`: `disabled`, `EnableEmbeddedAsarIntegrityValidation`: `disabled`, `OnlyLoadAppFromAsar`: `disabled`.
  - *Limitation:* Static artifact/fuse inspection only; does not execute the binary or assert runtime behavior.

---

## 2. What We Borrow for MyAgent
- **Thin Electron Shell + Separate Engine Process:** Directly validates our **Option B** architecture (`shell/` Electron UI ↔ `engine/` Python 3.12 engine).
- **Structured Artifact & Live Checklist UX:** Presenting plans/reports as clean Markdown artifacts + live step checklists instead of walls of chat text.
- **Sandbox-First Execution + Explicit Approval Escalation:** Run safe commands automatically in a scoped environment; escalate only consequential/network/destructive actions to the user.

## 3. What We Harden in MyAgent Release Builds
- Flip Electron production fuses during M3 packaging: disable `RunAsNode`, `EnableNodeOptionsEnvironmentVariable`, and `EnableNodeCliInspectArguments`; enable `OnlyLoadAppFromAsar` and `EnableEmbeddedAsarIntegrityValidation`.
