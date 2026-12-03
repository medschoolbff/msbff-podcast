"""Builds the podcast RSS feed (what Spotify + Apple read) and a simple listening page, both in docs/."""
from __future__ import annotations

import html
from email.utils import format_datetime
from datetime import datetime

from .config import DOCS
from .state import load_episodes

ITUNES = "http://www.itunes.com/dtds/podcast-1.0.dtd"
PODCAST_NS = "https://podcastindex.org/namespace/1.0"


def _x(s: str) -> str:
    return html.escape(s or "", quote=True)


def _dur(sec: float) -> str:
    sec = int(round(sec)); h, r = divmod(sec, 3600); m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def build_feed(cfg: dict) -> str:
    show = cfg["show"]
    site = show["site_url"].rstrip("/")
    eps = sorted(load_episodes(), key=lambda e: e["number"], reverse=True)
    last = eps[0]["pub_date"] if eps else format_datetime(datetime.now().astimezone())
    items = []
    for e in eps:
        desc = e["description"]
        if e.get("sources"):
            desc += "\n\nSources:\n" + "\n".join(f"- {s['title']}: {s.get('url', '')}" for s in e["sources"])
        transcript = (f'\n      <podcast:transcript url="{_x(e["transcript_url"])}" type="application/x-subrip"/>'
                      if e.get("transcript_url") else "")
        items.append(f"""    <item>
      <title>{_x(e['title'])}</title>
      <description>{_x(desc)}</description>
      <itunes:summary>{_x(desc)}</itunes:summary>
      <enclosure url="{_x(e['audio_url'])}" length="{e['audio_bytes']}" type="audio/mpeg"/>
      <guid isPermaLink="false">{_x(e['guid'])}</guid>
      <pubDate>{e['pub_date']}</pubDate>
      <itunes:duration>{_dur(e['duration_s'])}</itunes:duration>
      <itunes:episode>{e['number']}</itunes:episode>
      <itunes:episodeType>full</itunes:episodeType>
      <itunes:explicit>{'true' if show['explicit'] else 'false'}</itunes:explicit>{transcript}
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="{ITUNES}" xmlns:podcast="{PODCAST_NS}" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{_x(show['title'])}</title>
    <link>{_x(show.get('website') or site)}</link>
    <atom:link href="{site}/feed.xml" rel="self" type="application/rss+xml"/>
    <language>{show['language']}</language>
    <description>{_x(show['description'])}</description>
    <itunes:subtitle>{_x(show['subtitle'])}</itunes:subtitle>
    <itunes:summary>{_x(show['description'])}</itunes:summary>
    <itunes:author>{_x(show['author'])}</itunes:author>
    <itunes:owner><itunes:name>{_x(show['author'])}</itunes:name><itunes:email>{_x(show['owner_email'])}</itunes:email></itunes:owner>
    <itunes:image href="{site}/cover.png"/>
    <image><url>{site}/cover.png</url><title>{_x(show['title'])}</title><link>{site}</link></image>
    <itunes:category text="{_x(show['category'])}"><itunes:category text="{_x(show['subcategory'])}"/></itunes:category>
    <itunes:explicit>{'true' if show['explicit'] else 'false'}</itunes:explicit>
    <itunes:type>episodic</itunes:type>
    <lastBuildDate>{last}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""


def build_page(cfg: dict) -> str:
    show = cfg["show"]
    eps = sorted(load_episodes(), key=lambda e: e["number"], reverse=True)
    cards = "\n".join(
        f"""<article><p class="n">Episode {e['number']} · {_x(e['pub_date'][:16])}</p><h2>{_x(e['title'])}</h2>
<p>{_x(e['description'])}</p><audio controls preload="none" src="{_x(e['audio_url'])}"></audio>
{f'<p><a href="{_x(e["youtube_url"])}">Watch on YouTube</a></p>' if e.get('youtube_url') else ''}</article>"""
        for e in eps) or "<p>First episode coming soon.</p>"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_x(show['title'])}</title><link rel="alternate" type="application/rss+xml" href="feed.xml">
<style>body{{margin:0;font-family:system-ui,sans-serif;background:#dcebf7;color:#24466b}}main{{max-width:720px;margin:0 auto;padding:40px 20px}}
header{{display:flex;gap:20px;align-items:center}}header img{{width:120px;height:120px;border-radius:24px}}h1{{margin:0;font-size:32px}}
article{{background:#fffdf8;border-radius:24px;padding:20px 24px;margin:18px 0}}h2{{margin:4px 0 8px;font-size:21px}}.n{{margin:0;font-size:13px;color:#a8475f;font-weight:700}}
audio{{width:100%}}a{{color:#a8475f}}footer{{font-size:13px;opacity:.8}}</style></head><body><main>
<header><img src="cover.png" alt="{_x(show['title'])} cover art"><div><h1>{_x(show['title'])}</h1><p>{_x(show['subtitle'])}</p>
<p><a href="feed.xml">RSS feed</a> · <a href="{_x(show['website'])}">@medschoolbff</a></p></div></header>
{cards}
<footer><p>Jess, Dr. Kim and every patient are fictional. Education only, not medical advice. Always follow your hospital's protocols and your provider's orders.</p></footer>
</main></body></html>
"""


def write_site(cfg: dict) -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "feed.xml").write_text(build_feed(cfg))
    (DOCS / "index.html").write_text(build_page(cfg))
    (DOCS / ".nojekyll").write_text("")
