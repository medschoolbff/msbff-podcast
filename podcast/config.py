"""Settings, paths and small helpers shared by every step."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PROMPTS = ROOT / "prompts"
ASSETS = ROOT / "assets"
DOCS = ROOT / "docs"
BUILD = ROOT / "build"
FONTS = ASSETS / "fonts"


def load_config() -> dict:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    if not cfg["show"].get("site_url"):
        repo = os.environ.get("GITHUB_REPOSITORY", "")  # "owner/name" inside GitHub Actions
        if "/" in repo:
            owner, name = repo.split("/", 1)
            cfg["show"]["site_url"] = f"https://{owner.lower()}.github.io/{name}"
        else:
            cfg["show"]["site_url"] = "https://example.github.io/msbff-podcast"
    return cfg


def fake_mode() -> bool:
    """PODCAST_FAKE=1 runs the whole pipeline offline with canned AI output (for tests + dry runs)."""
    return os.environ.get("PODCAST_FAKE") == "1"


def now(cfg: dict) -> datetime:
    override = os.environ.get("PODCAST_NOW")  # e.g. 2026-12-06T21:00 for testing a Sunday
    tz = ZoneInfo(cfg["schedule"]["timezone"])
    if override:
        return datetime.fromisoformat(override).replace(tzinfo=tz)
    return datetime.now(tz)


def read_json(path: Path, default):
    return json.loads(path.read_text()) if path.exists() else default


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def prompt(name: str, **values) -> str:
    return (PROMPTS / f"{name}.md").read_text().format(**values)
