# Loopsend system design

**Goal:** paste or share a link from X, Reddit, Giphy and more, and get a WhatsApp-ready GIF, video or sticker in about five seconds. Public, free, no sign-up, nothing kept after an hour.

Timings, capacity and costs here are design targets and estimates, not measurements, unless marked *measured*.

## 1. Requirements

| | Requirement | Target |
|---|---|---|
| Functional | Paste a link, or share it from any app (Android share sheet) | Web Share Target in the PWA |
| | Choose output: WhatsApp GIF (silent MP4), video, sticker (WebP), real .gif | Four ffmpeg profiles |
| | Send to WhatsApp in one tap | Web Share API with the file |
| Non-functional | Latency | ~5 s typical, < 1 s cached (*measured locally: 3 s for a Giphy link*) |
| | Scale | 100k conversions a day, 5x peak hour |
| | Availability | 99.5%; a broken platform degrades only that platform |
| | Privacy | No accounts; files deleted after 1 h; links not logged beyond 24 h |
| | Safety | SSRF-proof fetching, rate limits, public media only |

## 2. Deployment modes

| | Zero-cost mode (live) | Server mode |
|---|---|---|
| Conversion | ffmpeg.wasm in the user's browser | ffmpeg workers behind a Redis queue |
| API | One stateless Vercel Python function (`loopsend/edge.py`) | FastAPI + Redis + RQ (`loopsend/api.py`, `worker.py`) |
| Media bytes | Browser ← platform CDN directly (CORS); signed proxy fallback | Worker ← CDN, then signed storage |
| Cost | $0 | ~$150–400/month at 100k/day |
| Cache | Per device | Shared across users |

See [ADR 0005](adr/0005-zero-cost-browser-conversion.md). The rest of this document describes server mode, which the zero-cost mode reuses for the guard and extractors.

## 2b. Server-mode architecture

```mermaid
flowchart LR
    U[Phone: share sheet or paste] --> W[Next.js PWA<br/>Vercel]
    W -- POST /v1/resolve --> A[FastAPI<br/>stateless]
    A --> G{URL guard<br/>allowlist + SSRF}
    G -- blocked --> W
    G --> C[(Redis<br/>jobs + cache + rate limits)]
    C -- cache hit --> W
    A -- enqueue --> Q[[Redis queue]]
    Q --> K[Workers, autoscaled]
    K --> E[Extractor chain<br/>Giphy/Tenor → yt-dlp → Open Graph]
    E --> P[(Platform CDN)]
    K --> F[ffmpeg profiles]
    F --> S[(Cloudflare R2<br/>1 h lifecycle)]
    K -- status --> C
    W -- SSE /events --> A
    S -- signed URL --> W
    W -- Web Share API --> WA[WhatsApp]
```

## 3. Request lifecycle

```mermaid
sequenceDiagram
    participant P as Phone (PWA)
    participant A as API
    participant R as Redis
    participant K as Worker
    participant X as Platform CDN
    P->>A: POST /v1/resolve {url, profile}
    A->>A: guard.check(url)  (scheme, allowlist, public IPs)
    A->>R: SET job:<hash(url, profile)> NX
    alt already exists
        A-->>P: 202 {status, cached: true}
    else new
        A->>R: enqueue process(job)
        A-->>P: 202 {status: queued}
    end
    P->>A: GET /v1/jobs/<id>/events (SSE)
    K->>K: extractor chain → media URL
    K->>X: download (every redirect re-checked, 50 MB cap)
    K->>K: ffmpeg profile with size ladder
    K->>R: status ready + signed file URL
    A-->>P: data: {status: ready, file_url}
    P->>P: navigator.share({files}) → WhatsApp
```

## 4. Key components

| Component | Choice | Why |
|---|---|---|
| Web | Next.js 15 PWA on Vercel | Installable; Android share target; free tier |
| API | FastAPI, stateless | Fast, typed, easy to scale horizontally |
| Queue | Redis + RQ | Simple, reliable; workers scale on queue depth |
| Extractors | Strategy pattern: adapters → yt-dlp → Open Graph | yt-dlp covers hundreds of sites; adapters for speed; one file per new site |
| Transcoder | ffmpeg profiles with a size ladder | Retries smaller widths/higher CRF until the file fits WhatsApp's sweet spot |
| Storage | Cloudflare R2, 1 h lifecycle, signed URLs | Zero egress fees, which dominate cost at scale |
| Edge | Cloudflare WAF, rate limiting, Turnstile | Abuse stopped before paid compute |

### Output profiles

| Profile | Settings | Budget |
|---|---|---|
| `whatsapp` | H.264 main, yuv420p, no audio, ≤ 640 px, CRF 24→32 ladder, faststart | 8 MB |
| `video` | Same with AAC audio, ≤ 720 px | 16 MB |
| `sticker` | 512×512 animated WebP, transparent padding, ≤ 6 s | 500 KB |
| `gif` | palettegen + paletteuse, 10–15 fps, ≤ 480 px | 8 MB |

## 5. Capacity at 100,000 conversions a day

| Quantity | Estimate | Working |
|---|---|---|
| Average load | ~1.2 jobs/s | 100,000 ÷ 86,400 |
| Peak | ~6 jobs/s | 5x average |
| Worker CPU at peak | ~12–18 vCPU | ~2–3 CPU-s per job; 30–50% cache hits reduce this |
| Live storage | ~15 GB | ~3 MB × ~5,000 files/h × 1 h TTL |
| Egress | ~300 GB/day | Free from R2 |
| Compute cost | ~$150–400/month | Autoscaled workers, scale to near zero at night |

## 6. Security

- **SSRF:** only http(s); allowlisted sites for submitted links and a separate allowlist for media CDNs; hosts must resolve to public IPs only; IP literals and credentials in URLs rejected; every redirect re-checked (`loopsend/guard.py`, `loopsend/fetch.py`).
- **Resource limits:** 50 MB input, 60 s duration, 120 s ffmpeg timeout, size ladder per profile.
- **Abuse:** per-IP hourly limit in Redis plus Cloudflare rate limiting and Turnstile.
- **Files:** HMAC-signed, expiring URLs; path traversal blocked; no file outlives its TTL.
- **No logins:** platform cookies are never used; private posts fail with a clear message.

## 7. Failure modes

| What breaks | Detection | Response |
|---|---|---|
| A site changes its pages | Success rate per platform < 90% | Chain falls through; weekly yt-dlp update; contract tests in CI |
| A platform blocks our servers | 403/429 rates per platform | Serve from cache; `DISABLED_PLATFORMS` kill switch |
| ffmpeg hangs | Job timeout | Process killed; job marked failed; worker survives |
| Worker crash mid-job | Job stuck in a running state | Every exception path marks the job failed; RQ retries on worker death |
| Takedown request | Email or form | Blocklist + cache purge within 24 h |

## 8. Legal guardrails

Public media only; no bypassing logins, paywalls or DRM; files are temporary and link back to the original post; terms of use, privacy policy and a takedown address at launch; no proxy rotation or browser impersonation to dodge platform blocks. Platform terms (X included) restrict automated access, so every platform can be switched off in one config change.

## 9. Roadmap

1. **Done (v0.1):** extractor chain, four profiles including stickers, API + worker + Redis, signed storage, PWA with share target, tests, CI, Docker.
2. **Next:** trim and meme captions, R2 in production, Cloudflare in front, deploy.
3. **AI layer:** vision-model auto-tags, pgvector semantic search ("find a reaction GIF"), an MCP server so AI agents can call Loopsend, LLM-as-judge evals and Langfuse tracing.
4. **Growth:** Telegram bot, browser extension, iOS Shortcut.

Decisions and their reasons are recorded in [`docs/adr`](adr).
