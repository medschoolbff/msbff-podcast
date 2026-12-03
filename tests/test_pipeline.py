"""Offline tests: the whole pipeline runs with canned AI output (PODCAST_FAKE=1), no API keys needed."""
import json
import os
import shutil
import subprocess
import sys
import xml.dom.minidom
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture()
def repo(tmp_path):
    dst = tmp_path / "repo"
    shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns("build", ".git", "__pycache__"))
    (dst / "data" / "state.json").write_text('{"used_topics": [], "pending": {}}')
    (dst / "data" / "episodes.json").write_text("[]")
    return dst


def run(repo, *args, now="2026-12-03T21:00"):
    env = {**os.environ, "PODCAST_FAKE": "1", "PODCAST_NOW": now, "GITHUB_REPOSITORY": "me/show"}
    return subprocess.run([sys.executable, "-m", "podcast", *args], cwd=repo, env=env,
                          check=True, capture_output=True, text=True).stdout


def test_parse_json_handles_fences():
    sys.path.insert(0, str(REPO))
    from podcast.llm import parse_json
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('Sure! {"a": {"b": 2}} done') == {"a": {"b": 2}}


def test_topics_have_required_fields():
    import yaml
    topics = yaml.safe_load((REPO / "data" / "topics.yaml").read_text())
    ids = [t["id"] for t in topics]
    assert len(ids) == len(set(ids)), "duplicate topic ids"
    for t in topics:
        assert t["title"] and t["angle"] and t["exams"]


def test_sunday_is_news(repo):
    sys.path.insert(0, str(repo))
    os.environ["PODCAST_NOW"] = "2026-12-06T21:00"
    from podcast import pick
    from podcast.config import load_config
    assert pick.choose(load_config())["kind"] == "news"
    os.environ["PODCAST_NOW"] = "2026-12-05T21:00"  # Saturday: teases Sunday's round-up
    assert "Sunday" in pick.choose(load_config())["next_tease"]
    del os.environ["PODCAST_NOW"]


def test_draft_publish_cycle(repo):
    out = run(repo, "draft", "--tag", "t1")
    assert "draft ready" in out
    b = repo / "build" / "t1"
    for f in ("t1.mp3", "t1.mp4", "t1-clip.mp4", "t1.srt", "t1.json", "review.md"):
        assert (b / f).stat().st_size > 0, f
    assert "/approve" in (b / "review.md").read_text()
    assert json.loads((repo / "data/state.json").read_text())["pending"] == {"t1": "sepsis"}

    run(repo, "publish", "--tag", "t1", "--assets", str(b), "--summary", str(repo / "s.md"))
    feed = (repo / "docs" / "feed.xml").read_text()
    xml.dom.minidom.parseString(feed)
    assert "releases/download/t1/t1.mp3" in feed and "<itunes:episode>1</itunes:episode>" in feed
    state = json.loads((repo / "data/state.json").read_text())
    assert state == {"used_topics": ["sepsis"], "pending": {}}

    # next draft moves on to the next topic
    run(repo, "draft", "--tag", "t2")
    assert json.loads((repo / "data/state.json").read_text())["pending"] == {"t2": "abg"}
    run(repo, "reject", "--tag", "t2")
    assert json.loads((repo / "data/state.json").read_text())["pending"] == {}
