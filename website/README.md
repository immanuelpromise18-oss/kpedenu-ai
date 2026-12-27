# Kpedenu AI Website

Zero-build, responsive product website for **Kpedenu AI v1.0.2** (28 specialists, 29 skills, custom `Kpedenu-1.7B` model pipeline, silent background updates, Windows/macOS/Linux/Android).

## Local Preview
```bash
python3 -m http.server 8080 -d website
```
Then open `http://localhost:8080`.

## Free Deployment Options
- **GitHub Pages (automatic):** Push to `main` — [`.github/workflows/pages.yml`](../.github/workflows/pages.yml) deploys `website/` automatically. Enable **Settings -> Pages -> Source: GitHub Actions**.
- **Cloudflare Pages / Netlify / Vercel:** Point the root/output directory directly to `website` with no build command required.

## Connecting Newsletter Signups (Free on GitHub Pages)
Every download button opens a registration modal collecting **Name, Location, Email, and Phone / WhatsApp**. Because GitHub Pages is static, connect any free form backend to receive submissions automatically:

1. Create a free form on [Formspree](https://formspree.io) (or a Google Sheets Apps Script Web App).
2. Add this snippet before `<script src="app.js"></script>` in `website/index.html` (or paste the URL into `LEAD_WEBHOOK_URL` in `website/app.js`):
   ```html
   <script>window.KPEDENU_LEAD_ENDPOINT = "https://formspree.io/f/YOUR_FORM_ID";</script>
   ```
3. Submissions POST as JSON with `{ name, location, email, phone, device_model, device_os, device_type, screen_resolution, timezone, newsletter, platform, version, submitted_at }`.
   *(Even if the endpoint is unset or a user is offline, submissions save locally and downloads still unlock smoothly.)*
