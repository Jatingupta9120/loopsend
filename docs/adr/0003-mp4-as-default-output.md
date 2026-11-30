# ADR 0003: Silent MP4 is the default output, not .gif

**Status:** accepted

## Context
Users say "GIF", but X serves animated GIFs as MP4, and WhatsApp converts GIFs to MP4 internally.

## Decision
Default to a small, silent H.264 MP4 tuned for WhatsApp, with a size ladder that keeps files under 8 MB. Offer real .gif and animated WebP stickers as options.

## Consequences
- Files are 5–10x smaller and sharper than equivalent GIFs.
- The UI must explain the formats in plain words ("WhatsApp GIF", "Sticker", ".gif file").
