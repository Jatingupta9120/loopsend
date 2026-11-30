# ADR 0004: Temporary files with signed URLs, deleted after one hour

**Status:** accepted

## Context
Keeping user-requested media long term creates cost, privacy and copyright exposure. But the share sheet needs a real file, and caching saves most of the compute.

## Decision
Store results for one hour (R2 lifecycle rule in production, a sweep locally), served through HMAC-signed, expiring URLs. Cache key = hash(canonical URL + profile), shared across users.

## Consequences
- Popular GIFs are converted once per hour, not once per user.
- No galleries, no permanent hosting, and a small takedown surface.
- A link shared after an hour has expired; users re-run the conversion (usually a cache-cold 3–5 s).
