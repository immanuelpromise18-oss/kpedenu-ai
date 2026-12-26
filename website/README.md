# Openskill Agent Website

Zero-build, responsive product website for **Openskill Agent v1.0.2** (28 specialists, 29 skills, custom `Openskill-1.7B` model pipeline, silent background updates, Windows/macOS/Linux/Android).

## Local Preview
```bash
python3 -m http.server 8080 -d website
```
Then open `http://localhost:8080`.

## Free Deployment Options
- **GitHub Pages (automatic):** Push to `main` — [`.github/workflows/pages.yml`](../.github/workflows/pages.yml) deploys `website/` automatically. Enable **Settings -> Pages -> Source: GitHub Actions**.
- **Cloudflare Pages / Netlify / Vercel:** Point the root/output directory directly to `website` with no build command required.
