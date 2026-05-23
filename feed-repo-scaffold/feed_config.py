"""Podcast metadata + feed configuration.

Edit this file once when setting up. Values here drive the generated
index.xml. Everything in build_feed.py reads from here.

Values should match config.yml in the template root (this file is
the feed-repo-side mirror — they're separate repos, so we duplicate
here rather than share a single source).
"""
from __future__ import annotations

from datetime import time
from zoneinfo import ZoneInfo

# -------- Podcast metadata (visible in podcast apps) --------
PODCAST_TITLE = "Your Weekly Digest"
PODCAST_DESC = "Weekly audio digest of newsletters you actually want to read."
PODCAST_AUTHOR = "Your Name"
PODCAST_EMAIL = "you@example.com"
PODCAST_LANGUAGE = "en-us"
PODCAST_COPYRIGHT = "Your Name"
PODCAST_CATEGORY = "Technology"  # https://podcasters.apple.com/support/1691-apple-podcasts-categories

# -------- Deployment URL --------
# Matches Netlify subdomain. <subdomain>.netlify.app
BASE_URL = "https://your-podcast-feed.netlify.app"

# -------- Publish time --------
# Used to populate <pubDate> for each episode. Matches your n8n cron.
PUBLISH_TZ = ZoneInfo("America/Chicago")
PUBLISH_TIME = time(7, 0)  # 7:00 AM in PUBLISH_TZ

# -------- Per-episode description --------
# Static template used for every episode's <description>. The title
# carries the date, so per-episode uniqueness here is optional. Edit
# build_feed.py's build_item() if you want dynamic descriptions
# (e.g., from a per-episode .md sidecar — see docs/architecture.md).
EPISODE_DESC = (
    "Weekly synthesis of newsletter signals. "
    "Generated automatically every week."
)

# -------- Generator banner --------
# Shown in the RSS <generator> tag.
GENERATOR = "n8n + Anthropic + ElevenLabs"
