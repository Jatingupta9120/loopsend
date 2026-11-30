# ADR 0001: Run conversion in containers, not serverless functions

**Status:** accepted

## Context
Conversion needs ffmpeg and yt-dlp, about 100 MB of binaries, and a job can take tens of seconds for long clips.

## Decision
Run the API and workers as Docker containers (Fly.io Machines or Cloud Run). Keep only the web app on Vercel.

## Consequences
- No function size limits or short timeouts; ffmpeg can be capped with our own timeouts.
- We manage scaling ourselves: workers scale on queue depth.
- Slightly higher idle cost, kept near zero by scaling workers down at night.
