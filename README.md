# Loopsend

**Any post's GIF, ready for WhatsApp in seconds.** Paste or share a link from X, Reddit, Giphy, Tenor, Imgur, Tumblr or Bluesky; get a small, sharp clip that loops like a GIF in WhatsApp, a video with sound, a real `.gif`, or an animated **WhatsApp sticker**. Free, no sign-up, no ads, nothing kept after an hour.

<img src="docs/img/app.png" alt="Loopsend on a phone: paste a link, pick WhatsApp GIF, video, sticker or .gif" width="360">

## Why

Downloader sites today are full of fake download buttons, take five steps (copy, open site, paste, download, open WhatsApp), hand X "GIFs" over as plain videos, and produce files WhatsApp recompresses into mush. Loopsend is one tap from the share sheet to WhatsApp, with output tuned for it.

## How it works

```mermaid
flowchart LR
    U[Share or paste] --> W[Next.js PWA]
    W --> A[FastAPI]
    A --> G{URL guard}
    G --> C[(Redis cache + jobs)]
    A --> Q[[Queue]] --> K[Workers]
    K --> E[Extractor chain<br/>adapters → yt-dlp → Open Graph]
    K --> F[ffmpeg profiles]
    F --> S[(Signed, 1 h storage)]
    S --> W --> WA[WhatsApp via Web Share]
```

Full design, capacity plan and security model: [`docs/system-design.md`](docs/system-design.md). Decisions: [`docs/adr`](docs/adr).

## Engineering highlights

| Problem | Approach | Where |
|---|---|---|
| A downloader is a textbook SSRF target | Allowlisted sites, separate media-CDN allowlist, public-IP-only DNS resolution, IP literals and credentials rejected, **every redirect re-checked** | `backend/loopsend/guard.py`, `fetch.py` |
| Sites change their pages constantly | Strategy-pattern extractor chain: fast adapters, then yt-dlp (metadata only), then Open Graph; one file per new site | `backend/loopsend/extractors/` |
| WhatsApp recompresses big files | ffmpeg profiles with a **size ladder** (width and CRF step down until the file fits) | `backend/loopsend/transcode.py` |
| Same viral GIF requested by thousands | Job id = hash(canonical URL + profile); one conversion per hour serves everyone | `backend/loopsend/jobs.py` |
| Slow work blocking requests | Stateless API, Redis queue, autoscalable workers, Server-Sent Events for progress | `api.py`, `worker.py` |
| Leaking or keeping user media | HMAC-signed expiring URLs, path-traversal checks, 1 h lifecycle | `storage.py` |
| Getting from X to WhatsApp in one tap | PWA **Web Share Target** in, **Web Share API** with the file out | `apps/web` |

Measured locally: a Giphy link converts in **3 s** to a 4.5 s, **350 KB** WhatsApp clip; the 27-test backend suite runs in under 10 s.

## Run it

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
- Deploy: Vercel + Fly.io workers + Cloudflare R2 and WAF
- AI layer: vision auto-tags, pgvector semantic search ("find a reaction GIF"), an **MCP server** for AI agents, LLM-as-judge evals
- Telegram bot, browser extension, iOS Shortcut

## Responsible use

Public posts only. Loopsend never logs into accounts or bypasses paywalls or DRM, keeps files for one hour, and links back to the original post. Respect creators' rights. Takedown requests: open an issue or email the maintainer.

## Author

Built by [Jatin Gupta](https://www.linkedin.com/in/jatin-gupta9120/): full-stack engineer moving into AI. Also see [ReelForge AI](https://github.com/Jatingupta9120/reelforge-ai).

MIT licensed.
