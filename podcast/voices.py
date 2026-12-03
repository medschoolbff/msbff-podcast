"""Makes short voice samples so Dr. Sarah can pick the voices for Jess and Dr. Kim."""
from __future__ import annotations

from pathlib import Path

from . import tts

VOICES = ["alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer", "verse", "marin", "cedar"]

JESS_LINE = ("Okay, story time. It's 3 a.m. on step-down, and my patient was literally showing me pictures "
             "of his tomato plants at midnight. And now? He's confused and his heart rate is climbing. I'm lowkey panicking.")
KIM_LINE = ("Okay, take a breath. Your gut is right, and that gut feeling is real clinical data. "
            "Think of the body like a house with a really intense sprinkler system. Let me walk you through it.")


def make_samples(cfg: dict, out_dir: Path) -> list[Path]:
    """One file per voice per host, using each host's current style. Voices the API rejects are skipped."""
    out_dir.mkdir(parents=True, exist_ok=True)
    made = []
    for host, line in (("jess", JESS_LINE), ("kim", KIM_LINE)):
        for v in VOICES:
            path = out_dir / f"{host}-{v}.mp3"
            local = {**cfg, "hosts": {**cfg["hosts"], host: {**cfg["hosts"][host], "voice": v}}}
            try:
                tts._speak(local, {"speaker": host, "text": line}, path)
                made.append(path)
                print(f"  ✓ {path.name}")
            except Exception as e:
                print(f"  ✗ {host}-{v}: {e}")
    return made
