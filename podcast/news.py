"""Sunday episode: pull the week's medical headlines and let Claude pick the ones students care about."""
from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

import yaml

from .config import DATA, fake_mode, prompt
from .llm import ask_json


def _clean(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).strip()


def fetch_headlines(days: int = 7, per_feed: int = 25) -> list[dict]:
    if fake_mode():
        return [{"source": "FDA Press Announcements", "title": "FDA approves example therapy", "summary": "Example.",
                 "link": "https://www.fda.gov/news-events"}]
    import feedparser

    feeds = yaml.safe_load((DATA / "feeds.yaml").read_text())
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    items: list[dict] = []
    for f in feeds:
        try:
            parsed = feedparser.parse(f["url"], agent="MedSchoolBFFDaily/1.0 (+podcast)")
        except Exception as e:  # one bad feed never stops the episode
            print(f"  feed failed: {f['name']}: {e}")
            continue
        for e in parsed.entries[:per_feed]:
            t = e.get("published_parsed") or e.get("updated_parsed")
            when = datetime.fromtimestamp(time.mktime(t), timezone.utc) if t else None
            if when and when < cutoff:
                continue
            items.append({"source": f["name"], "title": _clean(e.get("title", "")),
                          "summary": _clean(e.get("summary", ""))[:400], "link": e.get("link", "")})
    return dedupe(items)


def dedupe(items: list[dict], threshold: float = 0.72) -> list[dict]:
    kept: list[dict] = []
    for it in items:
        if not it["title"]:
            continue
        if any(SequenceMatcher(None, it["title"].lower(), k["title"].lower()).ratio() > threshold for k in kept):
            continue
        kept.append(it)
    return kept


def pick_stories(cfg: dict, items: list[dict], count: int = 4) -> list[dict]:
    if not items:
        raise SystemExit("No headlines found this week; check data/feeds.yaml.")
    listing = "\n".join(f"{i}. [{it['source']}] {it['title']} — {it['summary'][:200]}" for i, it in enumerate(items[:150]))
    result = ask_json(model=cfg["models"]["writer"], system=prompt("news", count=count),
                      user=listing, max_tokens=2000, fake_name="news_picks")
    picks = []
    for p in result.get("picks", [])[:count]:
        if 0 <= p["index"] < len(items):
            picks.append({**items[p["index"]], "why_it_matters": p.get("why_it_matters", "")})
    return picks
