# Loopsend

**Any post's GIF, ready for WhatsApp in seconds.** Paste or share a link from X, Reddit, Giphy, Tenor, Imgur, Tumblr or Bluesky; get a small, sharp clip that loops like a GIF in WhatsApp, a video with sound, a real `.gif`, or an animated **WhatsApp sticker**. Free, no sign-up, no ads, nothing kept after an hour.

<img src="docs/img/app.png" alt="Loopsend on a phone: paste a link, pick WhatsApp GIF, video, sticker or .gif" width="360">

## Why

Downloader sites today are full of fake download buttons, take five steps (copy, open site, paste, download, open WhatsApp), hand X "GIFs" over as plain videos, and produce files WhatsApp recompresses into mush. Loopsend is one tap from the share sheet to WhatsApp, with output tuned for it.

## How it works: zero-cost architecture

Hosting costs **$0**: the heavy work runs on the user's own device.

```mermaid
flowchart LR
    U[Share or paste] --> W[Next.js PWA<br/>Vercel, free]
    W -- POST /v1/resolve --> E[Edge API: FastAPI<br/>Vercel function, free]
    E --> G{URL guard}
    G --> X[Extractor chain<br/>adapters → yt-dlp → Open Graph]
    E -- media URL --> W
    W -- download direct<br/>(CDN sends CORS) --> CDN[(X / Giphy / Imgur CDN)]
    W --> F[ffmpeg.wasm<br/>converts in the browser]
    F --> WA[WhatsApp via Web Share]
```

1. The **edge API** (one stateless Vercel Python function) only answers "what media is in this link?": URL guard, then the extractor chain. No storage, no queue.
2. The **browser downloads the media directly** from the platform's CDN. Giphy, X, Imgur and Reddit send CORS headers, so no bandwidth passes through our servers. CDNs without CORS go through a signed, 10-minute, size-capped proxy.
3. **ffmpeg.wasm converts on the device** with the same profiles and size ladder as the server. Files never leave the phone.

A **scale-out server mode** is also included (FastAPI + Redis queue + autoscaled ffmpeg workers + signed storage, `docker compose up`) for when server-side conversion is worth paying for. Full design: [`docs/system-design.md`](docs/system-design.md). Decisions: [`docs/adr`](docs/adr).

## Engineering highlights

| Problem | Approach | Where |
|---|---|---|
| A downloader is a textbook SSRF target | Allowlisted sites, separate media-CDN allowlist, public-IP-only DNS resolution, IP literals and credentials rejected, **every redirect re-checked** | `backend/loopsend/guard.py`, `fetch.py` |
| Sites change their pages constantly | Strategy-pattern extractor chain: fast adapters, then yt-dlp (metadata only), then Open Graph; one file per new site | `backend/loopsend/extractors/` |
| WhatsApp recompresses big files | ffmpeg profiles with a **size ladder** (width and CRF step down until the file fits) | `backend/loopsend/transcode.py` |
| Same viral GIF requested by thousands | Job id = hash(canonical URL + profile); one conversion per hour serves everyone | `backend/loopsend/jobs.py` |
| Paying for servers | **Zero-cost mode**: conversion moved to the browser with ffmpeg.wasm; the API is one free serverless function | `apps/web/lib/convert.ts`, `backend/loopsend/edge.py` |
| Becoming an open proxy | Media proxy only serves URLs the API itself resolved: HMAC-signed, 10-minute expiry, allowlisted CDNs, 4 MB cap | `backend/loopsend/edge.py` |
| Slow work blocking requests (server mode) | Stateless API, Redis queue, autoscalable workers, Server-Sent Events for progress | `api.py`, `worker.py` |
| Leaking or keeping user media | HMAC-signed expiring URLs, path-traversal checks, 1 h lifecycle | `storage.py` |
| Getting from X to WhatsApp in one tap | PWA **Web Share Target** in, **Web Share API** with the file out | `apps/web` |

Measured on the live site in headless Chrome: a Giphy link becomes a **0.54 MB WhatsApp clip in 4.6 s** and a **0.46 MB animated sticker in 7 s**, converted entirely in the browser. The 31-test backend suite runs in about 10 s.

**Live:** https://loopsend-nu.vercel.app

## Run it

Zero-cost mode (what the live site runs):

```bash
cd backend && python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn api.index:app --port 8000 &          # edge API
cd ../apps/web && npm install && npm run dev              # → http://localhost:3000
```

Deploy: `vercel deploy` in `backend/` (edge API) and in `apps/web/` (set `NEXT_PUBLIC_API_URL`).

Server mode (queue + workers):

```bash
docker compose up --build          # → http://localhost:3000 (API on :8000)
```

Or without Docker:

```bash
docker run -d -p 6379:6379 redis:7-alpine
cd backend && python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn loopsend.api:app --port 8000 &
.venv/bin/rq worker convert &
cd ../apps/web && npm install && npm run dev
```

Tests: `cd backend && .venv/bin/pytest -q` · Lint: `ruff check loopsend tests` and `npm run lint`.

## API

Edge mode:

```http
POST /v1/resolve        {"url": "https://x.com/…/status/123"}  → {platform, download_url, proxied, duration, …}
GET  /v1/proxy?u=…&e=…&s=…   signed fallback for CDNs without CORS
```

Server mode:

```http
POST /v1/resolve        {"url": "https://x.com/…/status/123", "profile": "whatsapp|video|sticker|gif"}
GET  /v1/jobs/{id}      current status
GET  /v1/jobs/{id}/events   Server-Sent Events until ready or failed
GET  /f/{file}?e=…&s=…  signed, expiring file
```

## Project layout

```
backend/loopsend/    FastAPI app, worker, guard, extractors, ffmpeg profiles, storage
backend/tests/      guard, extractors, all profiles on a real clip, API + worker flow
apps/web/           Next.js 15 PWA (share target, live progress, one-tap share)
docs/               system design, ADRs
.github/workflows/  CI: lint, tests, builds, Docker images
```

## Roadmap

- Trim, crop and meme captions before sending
- AI layer: vision auto-tags, pgvector semantic search ("find a reaction GIF"), an **MCP server** for AI agents, LLM-as-judge evals
- Telegram bot, browser extension, iOS Shortcut

## Responsible use

Public posts only. Loopsend never logs into accounts or bypasses paywalls or DRM, keeps files for one hour, and links back to the original post. Respect creators' rights. Takedown requests: open an issue or email the maintainer.

## Author

Built by [Jatin Gupta](https://www.linkedin.com/in/jatin-gupta9120/): full-stack engineer moving into AI. Also see [ReelForge AI](https://github.com/Jatingupta9120/reelforge-ai).

MIT licensed.
