# Openskill Agent Mobile (Android APK — v1.0.2)

This Capacitor project wraps the **Openskill Agent v1.0.2** mobile UI into a real installable **Android `.apk`**.

## Two Modes for Any User
1. **Standalone Mode (no laptop needed):** Paste any free Google AI Studio Gemini API key (or any OpenAI-compatible API URL + key) in **Settings** to chat with all **28 Openskill Specialists**, speak in English, hear replies aloud, and keep a local **Drafts Inbox**.
2. **Laptop Companion Mode (pair with Windows / macOS / Linux):** Paste your laptop's **Wi-Fi Phone Remote** URL (`http://<LAN-IP>:8788/?token=...` from `Duet Hub → Phone (TG / WA)`) to unlock your full desktop engine, Ollama offline brain, Duet Briefings, and file uploads.

## Build the Android APK

### Option A — Automatic (Recommended)
Push tag `v1.0.2` to GitHub:
```bash
git push -u origin main --tags
```
GitHub Actions (`.github/workflows/release.yml`) automatically builds and publishes:
- **Android:** `OpenskillAgent-v1.0.2-android.apk`
- **Windows:** `.exe` installer
- **macOS:** `.dmg` installer
- **Linux:** `.AppImage` & `.deb`

### Option B — Local Build (Requires Java 21 + Android SDK)
```bash
cd mobile
npm install
npx cap add android
npx cap sync android
cd android && ./gradlew assembleDebug
```
Output APK: `mobile/android/app/build/outputs/apk/debug/app-debug.apk`.
