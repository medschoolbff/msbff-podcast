"""Decide what tonight's episode is about."""
from __future__ import annotations

import yaml

from .config import DATA, now
from .state import load_state


def load_topics() -> list[dict]:
    return yaml.safe_load((DATA / "topics.yaml").read_text())


def topic_by_id(topic_id: str) -> dict | None:
    return next((t for t in load_topics() if t["id"] == topic_id), None)


def next_topics(n: int = 2) -> list[dict]:
    s = load_state()
    taken = set(s["used_topics"]) | set(s["pending"].values())
    return [t for t in load_topics() if t["id"] not in taken][:n]


def choose(cfg: dict, force_topic: str | None = None, force_kind: str | None = None) -> dict:
    """Returns {"kind": "topic"|"news", "topic": {...}, "next_tease": "..."}."""
    today = now(cfg)
    is_news_day = today.strftime("%A") == cfg["schedule"]["news_day"]
    kind = force_kind or ("news" if is_news_day and not force_topic else "topic")

    if kind == "news":
        upcoming = next_topics(1)
        tease = upcoming[0]["title"] if upcoming else "a brand-new topic"
        return {"kind": "news",
                "topic": {"id": f"news-{today:%Y-%m-%d}", "title": "What's new in medicine this week",
                          "exams": ["NCLEX", "USMLE", "PANCE", "MCAT"]},
                "next_tease": tease}

    if force_topic:
        topic = topic_by_id(force_topic)
        if not topic:
            raise SystemExit(f"Unknown topic id: {force_topic}")
        upcoming = [t for t in next_topics(2) if t["id"] != force_topic]
    else:
        upcoming = next_topics(2)
        if not upcoming:
            raise SystemExit("Topic bank is empty. Add more topics to data/topics.yaml.")
        topic, upcoming = upcoming[0], upcoming[1:]

    tomorrow_is_news = (today.weekday() + 1) % 7 == _weekday_index(cfg["schedule"]["news_day"])
    if tomorrow_is_news:
        tease = "Sunday's what's-new-in-medicine round-up"
    else:
        tease = upcoming[0]["title"] if upcoming else "a brand-new topic"
    return {"kind": "topic", "topic": topic, "next_tease": tease}


def _weekday_index(name: str) -> int:
    return ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].index(name)
