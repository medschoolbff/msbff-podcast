"""Audio assembly, captions, the full YouTube video and the vertical TikTok/IG clip. Everything is plain ffmpeg."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .config import ASSETS, FONTS, ROOT

NAVY, ROSE, WHITE = "&H006B4624", "&H005F47A8", "&H00FDFFFF"


def ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                         check=True, capture_output=True, text=True).stdout
    return float(json.loads(out)["format"]["duration"])


# ── audio ────────────────────────────────────────────────────────────────
def assemble(cfg: dict, line_files: list[Path], work: Path, out_mp3: Path) -> list[dict]:
    """Joins all lines (+ optional intro/outro) with short gaps. Returns per-line timing."""
    work.mkdir(parents=True, exist_ok=True)
    gap = work / "gap.wav"
    ff("-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono", "-t", f"{cfg['audio']['gap_ms'] / 1000:.3f}", str(gap))

    parts: list[Path] = []
    timings: list[dict] = []
    t = 0.0
    intro = ROOT / cfg["audio"].get("intro", "")
    if cfg["audio"].get("intro") and intro.is_file():
        iw = work / "intro.wav"
        ff("-i", str(intro), "-ar", "24000", "-ac", "1", str(iw))
        parts.append(iw)
        t += duration(iw)

    gap_s = duration(gap)
    for i, f in enumerate(line_files):
        w = work / f"{f.stem}.wav"
        ff("-i", str(f), "-ar", "24000", "-ac", "1", str(w))
        d = duration(w)
        timings.append({"index": i, "start": round(t, 3), "end": round(t + d, 3)})
        parts += [w, gap]
        t += d + gap_s

    outro = ROOT / cfg["audio"].get("outro", "")
    if cfg["audio"].get("outro") and outro.is_file():
        ow = work / "outro.wav"
        ff("-i", str(outro), "-ar", "24000", "-ac", "1", str(ow))
        parts.append(ow)

    listing = work / "concat.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    joined = work / "joined.wav"
    ff("-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", str(joined))
    ff("-i", str(joined), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1",
       "-b:a", "128k", str(out_mp3))
    return timings


# ── captions ────────────────────────────────────────────────────────────
def _chunks(text: str, words_per: int) -> list[str]:
    w = text.split()
    return [" ".join(w[i:i + words_per]) for i in range(0, len(w), words_per)] or [""]


def _ts_srt(s: float) -> str:
    h, rem = divmod(s, 3600); m, sec = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(sec):02d},{int(round((sec % 1) * 1000)):03d}"


def _ts_ass(s: float) -> str:
    h, rem = divmod(max(0.0, s), 3600); m, sec = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{sec:05.2f}"


def caption_events(cfg: dict, lines: list[dict], timings: list[dict], words_per: int = 9, offset: float = 0.0):
    """Splits every line into short caption chunks timed by length inside that line."""
    events = []
    for ln, tm in zip(lines, timings):
        chunks = _chunks(ln["text"], words_per)
        total = sum(len(c) for c in chunks) or 1
        start, span = tm["start"] - offset, tm["end"] - tm["start"]
        for c in chunks:
            d = span * len(c) / total
            events.append({"speaker": ln["speaker"], "start": start, "end": start + d, "text": c})
            start += d
    return events


def write_srt(cfg: dict, events: list[dict], path: Path) -> None:
    names = {k: v["name"] for k, v in cfg["hosts"].items()}
    out = []
    for i, e in enumerate(events, 1):
        out.append(f"{i}\n{_ts_srt(e['start'])} --> {_ts_srt(e['end'])}\n{names[e['speaker']]}: {e['text']}\n")
    path.write_text("\n".join(out))


def write_ass(cfg: dict, events: list[dict], path: Path, *, w: int, h: int, size: int, margin_v: int,
              hook: str = "", hook_size: int = 0) -> None:
    names = {k: v["name"] for k, v in cfg["hosts"].items()}
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Fredoka Light SemiBold,{size},{NAVY},{NAVY},{WHITE},{WHITE},0,0,0,0,100,100,0,0,3,{max(8, size // 4)},0,2,90,90,{margin_v},1
Style: Hook,Fredoka Light SemiBold,{hook_size or size},{WHITE},{WHITE},{ROSE},{ROSE},0,0,0,0,100,100,0,0,3,{max(10, (hook_size or size) // 3)},0,8,80,80,{int(h * 0.12)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []
    if hook and events:
        rows.append(f"Dialogue: 1,{_ts_ass(0)},{_ts_ass(events[-1]['end'] + 1)},Hook,,0,0,0,,{hook}")
    for e in events:
        label = "{\\c" + ROSE + "}" + names[e["speaker"]] + "{\\c" + NAVY + "}  "
        rows.append(f"Dialogue: 0,{_ts_ass(e['start'])},{_ts_ass(e['end'])},Cap,,0,0,0,,{label}{e['text']}")
    path.write_text(head + "\n".join(rows) + "\n")


# ── video ────────────────────────────────────────────────────────────────
def _escape_filter_path(p: Path) -> str:
    return str(p.resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def render_video(bg: Path, audio: Path, ass: Path, out: Path) -> None:
    vf = f"ass='{_escape_filter_path(ass)}':fontsdir='{_escape_filter_path(FONTS)}'"
    ff("-loop", "1", "-framerate", "10", "-i", str(bg), "-i", str(audio), "-vf", vf,
       "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "28", "-pix_fmt", "yuv420p",
       "-r", "10", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out))


def make_full_video(cfg: dict, lines, timings, audio: Path, out_dir: Path) -> Path:
    events = caption_events(cfg, lines, timings, words_per=9)
    ass = out_dir / "episode.ass"
    write_ass(cfg, events, ass, w=1920, h=1080, size=54, margin_v=110)
    out = out_dir / "episode.mp4"
    render_video(ASSETS / "video_bg.png", audio, ass, out)
    return out


def make_clip(cfg: dict, lines, timings, audio: Path, clip: dict, out_dir: Path) -> Path:
    a, b = clip["start_index"], clip["end_index"]
    start, end = timings[a]["start"], timings[b]["end"] + 0.4
    seg = out_dir / "clip.m4a"
    ff("-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(audio), "-c:a", "aac", "-b:a", "160k", str(seg))
    events = caption_events(cfg, lines[a:b + 1], timings[a:b + 1], words_per=5, offset=start)
    ass = out_dir / "clip.ass"
    write_ass(cfg, events, ass, w=1080, h=1920, size=70, margin_v=520,
              hook=clip.get("hook_caption", ""), hook_size=74)
    out = out_dir / "clip.mp4"
    render_video(ASSETS / "clip_bg.png", seg, ass, out)
    return out
