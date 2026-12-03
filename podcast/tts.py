"""Turns each script line into speech with OpenAI TTS (one voice per host)."""
from __future__ import annotations

import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .config import fake_mode


def speak_all(cfg: dict, lines: list[dict], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(i, ln, out_dir / f"{i:03d}-{ln['speaker']}.mp3") for i, ln in enumerate(lines)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda j: _speak(cfg, j[1], j[2]), jobs))
    return [p for _, _, p in jobs]


def _speak(cfg: dict, line: dict, path: Path) -> None:
    if path.exists() and path.stat().st_size > 0:
        return  # resume-friendly
    if fake_mode():
        _fake_voice(line, path)
        return
    from openai import OpenAI

    host = cfg["hosts"][line["speaker"]]
    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    for attempt in range(3):
        try:
            with client.audio.speech.with_streaming_response.create(
                model=cfg["models"]["tts"], voice=host["voice"], input=line["text"],
                instructions=host.get("style", ""), response_format="mp3",
            ) as resp:
                resp.stream_to_file(path)
            return
        except Exception:
            if attempt == 2:
                raise


def _fake_voice(line: dict, path: Path) -> None:
    """Offline stand-in: a soft tone as long as the line would take to say."""
    seconds = max(1.0, len(line["text"].split()) / 2.6)
    freq = 440 if line["speaker"] == "jess" else 330
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    f"sine=frequency={freq}:duration={seconds:.2f}", "-af", "volume=0.15",
                    "-ar", "24000", "-ac", "1", str(path)], check=True)
