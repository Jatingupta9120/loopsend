# ADR 0002: yt-dlp behind an adapter chain instead of custom scrapers

**Status:** accepted

## Context
Sites change their pages often. Writing and maintaining a scraper per site is the main long-term cost of a downloader.

## Decision
Use a chain of extractors behind one interface: fast adapters for the most common simple cases (Giphy, Tenor), then yt-dlp for everything it supports, then a generic Open Graph fallback. yt-dlp is used for metadata only; downloads go through our own guarded fetcher.

## Consequences
- Hundreds of sites supported on day one, maintained by a large community.
- Our SSRF guard and size limits still apply to every byte, because yt-dlp never downloads.
- yt-dlp must be updated regularly; CI contract tests catch breakage.
