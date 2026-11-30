# ADR 0005: Convert in the browser with ffmpeg.wasm to run at zero cost

**Status:** accepted (supersedes ADR 0001 for the public deployment)

## Context
The project must run for free. In 2026 almost no container host offers a lasting free tier without a card, and an always-on ffmpeg worker is exactly what those tiers exclude. Checking the media CDNs showed that Giphy, X (twimg), Imgur and Reddit all send `Access-Control-Allow-Origin`.

## Decision
Split the work: a tiny stateless edge API (one Vercel Python function) resolves links with the existing guard and extractor chain, the browser downloads media straight from the CDN, and ffmpeg.wasm converts it on the device with the same profiles and size ladder. CDNs without CORS go through an HMAC-signed, 10-minute, size-capped proxy. The queue-and-workers server mode stays in the repo for when paid scale is justified.

## Consequences
- Hosting cost is $0, and capacity grows with users, since each brings their own CPU.
- Privacy improves: converted files never touch our servers.
- First use downloads about 30 MB of ffmpeg.wasm (cached afterwards); conversion is slower on old phones.
- Reddit blocks requests from Vercel's servers, so Reddit links may fail in edge mode.
- No shared cache between users, so popular GIFs are converted once per device, not once per hour.
