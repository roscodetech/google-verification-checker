"""gverify — audit a web app against Google OAuth verification requirements."""
from __future__ import annotations

__version__ = "0.1.0"

USER_AGENT = f"gverify/{__version__} (+https://github.com/roscodetech/google-verification-checker)"
DEFAULT_TIMEOUT = 15.0
DEFAULT_MAX_FRAMES = 14
REQUIRED_TOOLS = ("yt-dlp", "ffmpeg")
PAGE_KINDS = ("privacy", "terms", "about", "pricing")
