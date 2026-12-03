"""Uploads the episode video to YouTube with the Data API (resumable upload, no extra libraries)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import httpx

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"


def configured() -> bool:
    return all(os.environ.get(k) for k in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"))


def _access_token() -> str:
    r = httpx.post(TOKEN_URL, data={
        "client_id": os.environ["YOUTUBE_CLIENT_ID"], "client_secret": os.environ["YOUTUBE_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def upload(cfg: dict, video: Path, title: str, description: str, tags: list[str]) -> str:
    token = _access_token()
    meta = {"snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:15],
                        "categoryId": cfg["publish"]["youtube_category_id"]},
            "status": {"privacyStatus": cfg["publish"]["youtube_privacy"], "selfDeclaredMadeForKids": False,
                       "containsSyntheticMedia": True}}
    size = video.stat().st_size
    start = httpx.post(UPLOAD_URL, headers={"Authorization": f"Bearer {token}",
                                            "Content-Type": "application/json; charset=UTF-8",
                                            "X-Upload-Content-Length": str(size),
                                            "X-Upload-Content-Type": "video/mp4"},
                       content=json.dumps(meta), timeout=60)
    start.raise_for_status()
    with video.open("rb") as fh:
        put = httpx.put(start.headers["Location"], headers={"Authorization": f"Bearer {token}",
                                                            "Content-Type": "video/mp4"},
                        content=fh.read(), timeout=600)
    put.raise_for_status()
    return f"https://youtu.be/{put.json()['id']}"
