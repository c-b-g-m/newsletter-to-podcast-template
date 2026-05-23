#!/usr/bin/env python3
"""Regenerate index.xml from episodes/*.mp3.

Each MP3 must be named digest-YYYY-MM-DD.mp3. Date drives title, GUID,
and pubDate. Duration is read from MP3 metadata via mutagen. File size
populates the RSS enclosure length attribute.

All podcast metadata comes from feed_config.py at the repo root.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from mutagen.mp3 import MP3

REPO_ROOT = Path(__file__).resolve().parent.parent
EPISODES_DIR = REPO_ROOT / "episodes"
OUTPUT = REPO_ROOT / "index.xml"

sys.path.insert(0, str(REPO_ROOT))
from feed_config import (  # noqa: E402
    BASE_URL,
    EPISODE_DESC,
    GENERATOR,
    PODCAST_AUTHOR,
    PODCAST_CATEGORY,
    PODCAST_COPYRIGHT,
    PODCAST_DESC,
    PODCAST_EMAIL,
    PODCAST_LANGUAGE,
    PODCAST_TITLE,
    PUBLISH_TIME,
    PUBLISH_TZ,
)


def parse_pub_dt(filename: str) -> datetime:
    stem = filename.removeprefix("digest-").removesuffix(".mp3")
    date_only = datetime.strptime(stem, "%Y-%m-%d").date()
    return datetime.combine(date_only, PUBLISH_TIME, tzinfo=PUBLISH_TZ)


def rfc822(dt: datetime) -> str:
    return dt.strftime("%a, %d %b %Y %H:%M:%S %z")


def hhmmss(seconds: float) -> str:
    total = round(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def pretty_date(dt: datetime) -> str:
    return f"{dt.strftime('%B')} {dt.day}, {dt.year}"


def build_item(path: Path) -> str:
    filename = path.name
    pub_dt = parse_pub_dt(filename)
    title = f"{PODCAST_TITLE} — {pretty_date(pub_dt)}"
    duration = MP3(path).info.length
    size_bytes = path.stat().st_size
    audio_url = f"{BASE_URL}/episodes/{filename}"
    guid = filename.removesuffix(".mp3")

    return (
        "    <item>\n"
        f"      <title>{escape(title)}</title>\n"
        f"      <description>{escape(EPISODE_DESC)}</description>\n"
        f"      <pubDate>{rfc822(pub_dt)}</pubDate>\n"
        f"      <enclosure url={quoteattr(audio_url)} "
        f"length=\"{size_bytes}\" type=\"audio/mpeg\"/>\n"
        f"      <guid isPermaLink=\"false\">{escape(guid)}</guid>\n"
        f"      <itunes:author>{escape(PODCAST_AUTHOR)}</itunes:author>\n"
        f"      <itunes:duration>{hhmmss(duration)}</itunes:duration>\n"
        "      <itunes:explicit>false</itunes:explicit>\n"
        "    </item>"
    )


def main() -> None:
    mp3s = sorted(
        EPISODES_DIR.glob("digest-*.mp3"),
        key=lambda p: p.name,
        reverse=True,
    )
    items_xml = "\n".join(build_item(p) for p in mp3s)
    last_build = (
        rfc822(parse_pub_dt(mp3s[0].name))
        if mp3s
        else rfc822(datetime.now(PUBLISH_TZ))
    )

    base_url_text = escape(BASE_URL)
    feed_self_attr = quoteattr(f"{BASE_URL}/index.xml")
    cover_attr = quoteattr(f"{BASE_URL}/cover.png")
    email_text = escape(PODCAST_EMAIL)

    feed = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0"\n'
        '     xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"\n'
        '     xmlns:content="http://purl.org/rss/1.0/modules/content/"\n'
        '     xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{escape(PODCAST_TITLE)}</title>\n"
        f"    <link>{base_url_text}</link>\n"
        f'    <atom:link href={feed_self_attr} rel="self" type="application/rss+xml"/>\n'
        f"    <description>{escape(PODCAST_DESC)}</description>\n"
        f"    <language>{escape(PODCAST_LANGUAGE)}</language>\n"
        f"    <copyright>{escape(PODCAST_COPYRIGHT)}</copyright>\n"
        f"    <managingEditor>{email_text} ({escape(PODCAST_AUTHOR)})</managingEditor>\n"
        f"    <lastBuildDate>{last_build}</lastBuildDate>\n"
        f"    <generator>{escape(GENERATOR)}</generator>\n"
        f"    <itunes:author>{escape(PODCAST_AUTHOR)}</itunes:author>\n"
        f"    <itunes:summary>{escape(PODCAST_DESC)}</itunes:summary>\n"
        "    <itunes:owner>\n"
        f"      <itunes:name>{escape(PODCAST_AUTHOR)}</itunes:name>\n"
        f"      <itunes:email>{email_text}</itunes:email>\n"
        "    </itunes:owner>\n"
        f"    <itunes:image href={cover_attr}/>\n"
        f'    <itunes:category text={quoteattr(PODCAST_CATEGORY)}/>\n'
        "    <itunes:explicit>false</itunes:explicit>\n"
        "    <itunes:type>episodic</itunes:type>\n"
        "    <image>\n"
        f"      <url>{base_url_text}/cover.png</url>\n"
        f"      <title>{escape(PODCAST_TITLE)}</title>\n"
        f"      <link>{base_url_text}</link>\n"
        "    </image>\n"
        f"{items_xml}\n"
        "  </channel>\n"
        "</rss>\n"
    )

    OUTPUT.write_text(feed, encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(REPO_ROOT)} with {len(mp3s)} episode(s)")


if __name__ == "__main__":
    main()
