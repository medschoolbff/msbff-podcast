"""Remembers which topics are published, which are waiting for review, and the episode list.

data/state.json    -> {"used_topics": [...], "pending": {draft_tag: topic_id}}
data/episodes.json -> list of published episodes (newest last), used to build the RSS feed
"""
from __future__ import annotations

from .config import DATA, read_json, write_json

STATE = DATA / "state.json"
EPISODES = DATA / "episodes.json"


def load_state() -> dict:
    s = read_json(STATE, {})
    s.setdefault("used_topics", [])
    s.setdefault("pending", {})
    return s


def save_state(s: dict) -> None:
    write_json(STATE, s)


def load_episodes() -> list[dict]:
    return read_json(EPISODES, [])


def save_episodes(eps: list[dict]) -> None:
    write_json(EPISODES, eps)


def mark_pending(tag: str, topic_id: str) -> None:
    s = load_state()
    s["pending"][tag] = topic_id
    save_state(s)


def mark_published(tag: str, topic_id: str) -> None:
    s = load_state()
    s["pending"].pop(tag, None)
    if topic_id not in s["used_topics"]:
        s["used_topics"].append(topic_id)
    save_state(s)


def release_pending(tag: str) -> str | None:
    """Rejected draft: free its topic so it can be drafted again."""
    s = load_state()
    topic = s["pending"].pop(tag, None)
    save_state(s)
    return topic
