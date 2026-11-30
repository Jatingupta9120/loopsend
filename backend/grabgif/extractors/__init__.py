from .base import ExtractionError, Extractor, NotFound, run_chain
from .giphy_tenor import GiphyExtractor, TenorExtractor
from .opengraph import OpenGraph
from .ytdlp import YtDlpExtractor


def default_chain() -> list[Extractor]:
    """Fast, specific adapters first; yt-dlp for everything it knows; page preview tags last."""
    return [GiphyExtractor(), TenorExtractor(), YtDlpExtractor(), OpenGraph()]


__all__ = ["ExtractionError", "Extractor", "NotFound", "default_chain", "run_chain"]
