"""Command line entry point.

  python -m podcast draft    [--topic ID] [--kind news|topic] [--feedback "..."] [--tag TAG]
  python -m podcast publish  --tag TAG --assets DIR
  python -m podcast reject   --tag TAG
  python -m podcast site     (rebuild feed.xml + index.html)
"""
from __future__ import annotations

import argparse
import os
import shutil
from email.utils import format_datetime
from pathlib import Path

from . import feed, media, news, pick, state, tts, voices, writer, youtube
from .config import ASSETS, BUILD, DATA, DOCS, load_config, now, read_json, write_json


def release_url(tag: str, name: str) -> str:
    repo = os.environ.get("GITHUB_REPOSITORY", "OWNER/REPO")
    return f"https://github.com/{repo}/releases/download/{tag}/{name}"


# ── draft ────────────────────────────────────────────────────────────────
def cmd_draft(args) -> None:
    cfg = load_config()
    choice = pick.choose(cfg, force_topic=args.topic, force_kind=args.kind)
    tag = args.tag or f"draft-{now(cfg):%Y%m%d-%H%M}"
    out = BUILD / tag
    out.mkdir(parents=True, exist_ok=True)
    print(f"▶ {tag}: {choice['kind']} · {choice['topic']['title']}")

    stories = None
    if choice["kind"] == "news":
        stories = news.pick_stories(cfg, news.fetch_headlines())
        write_json(out / "stories.json", stories)
        print(f"  picked {len(stories)} stories")

    approved = DATA / "scripts" / f"{choice['topic']['id']}.json"
    if approved.exists() and not args.feedback:
        # A script Dr. Sarah already approved word for word: check it, but never rewrite it.
        script = read_json(approved, None)
        writer.validate(script)
        print(f"  using approved script {approved.name}: {len(script['lines'])} lines")
        report = writer.fact_check(cfg, script)
        second, changes = None, []
    else:
        script = writer.write_script(cfg, choice, stories, feedback=args.feedback or "")
        write_json(out / "script.draft.json", script)
        print(f"  script: {len(script['lines'])} lines")
        report = writer.fact_check(cfg, script)
        changes = writer.apply_fixes(script, report)
        second = None
        if changes:
            second = writer.fact_check(cfg, script)
            changes += writer.apply_fixes(script, second)
    write_json(out / "factcheck.json", {"first": report, "second": second, "changes": changes})
    write_json(out / "script.json", script)
    print(f"  fact-check: {report.get('verdict')} · {len(changes)} fixes")

    audio_lines = script["lines"] + [{"speaker": "kim", "text": cfg["disclaimer"].strip()}]
    files = tts.speak_all(cfg, audio_lines, out / "lines")
    mp3 = out / f"{tag}.mp3"
    timings = media.assemble(cfg, files, out / "work", mp3)
    total = media.duration(mp3)
    events = media.caption_events(cfg, audio_lines, timings)
    media.write_srt(cfg, events, out / f"{tag}.srt")
    print(f"  audio: {total / 60:.1f} min")

    video = media.make_full_video(cfg, audio_lines, timings, mp3, out)
    video.rename(out / f"{tag}.mp4")
    clip = writer.pick_clip(cfg, script)
    clip_video = media.make_clip(cfg, script["lines"], timings, mp3, clip, out)
    clip_video.rename(out / f"{tag}-clip.mp4")
    print("  video + clip rendered")

    meta = {"tag": tag, "kind": choice["kind"], "topic_id": choice["topic"]["id"],
            "exams": choice["topic"].get("exams", []), "title": script["title"],
            "description": script["description"], "hashtags": script.get("hashtags", []),
            "sources": script["sources"], "clip": clip, "duration_s": round(total, 1),
            "created": now(cfg).isoformat(), "feedback": args.feedback or ""}
    write_json(out / f"{tag}.json", meta)
    (out / "review.md").write_text(review_markdown(cfg, meta, script, report, second, changes))
    state.mark_pending(tag, choice["topic"]["id"])
    for f in out.glob("*.ass"):
        f.unlink()
    print(f"✔ draft ready in {out}")


def review_markdown(cfg, meta, script, report, second, changes) -> str:
    tag = meta["tag"]
    names = {k: v["name"] for k, v in cfg["hosts"].items()}
    final = second or report
    verdict = "✅ passed" if final.get("verdict") == "pass" else "⚠️ the checker still has concerns, read below"
    issues = "\n".join(f"- line {i.get('line_index')}: {i.get('problem')}" for i in final.get("issues", [])) or "- none"
    fixes = "\n".join(f"- {c.splitlines()[0]}" for c in changes) or "- none needed"
    lines = "\n\n".join(f"**{names[l['speaker']]}:** {l['text']}" for l in script["lines"])
    srcs = "\n".join(f"- [{s['title']}]({s.get('url', '')})" for s in script["sources"])
    return f"""## 🎧 {meta['title']}

**Listen:** [{tag}.mp3]({release_url(tag, tag + '.mp3')}) · **Video:** [{tag}.mp4]({release_url(tag, tag + '.mp4')}) · **TikTok/IG clip:** [{tag}-clip.mp4]({release_url(tag, tag + '-clip.mp4')})
Length: {meta['duration_s'] / 60:.1f} min · Topic: `{meta['topic_id']}`

### Fact-check: {verdict}
**Notes for you:** {final.get('notes_for_dr_sarah', '—')}

Fixed automatically:
{fixes}

Still flagged:
{issues}

### Clip caption (copy for TikTok/IG)
> **On-screen hook:** {meta['clip'].get('hook_caption', '')}

```
{meta['clip'].get('post_caption', '')}
```

### What to do
- Comment **`/approve`** to publish to Spotify, Apple and YouTube.
- Comment **`/redo` + your notes** (example: `/redo make the intro shorter and add the ADA name`) to rewrite it.
- Comment **`/reject`** to throw it away. The topic goes back in the queue.

<details><summary>📄 Full script</summary>

{lines}

**Sources**
{srcs}
</details>
"""


# ── publish / reject ────────────────────────────────────────────────────
def cmd_publish(args) -> None:
    cfg = load_config()
    assets = Path(args.assets)
    tag = args.tag
    meta = read_json(assets / f"{tag}.json", None)
    if not meta:
        raise SystemExit(f"{tag}.json not found in {assets}")
    eps = state.load_episodes()
    if any(e["guid"] == tag for e in eps):
        raise SystemExit(f"{tag} is already published")
    number = max((e["number"] for e in eps), default=0) + 1
    mp3 = assets / f"{tag}.mp3"
    title = f"{number}. {meta['title']}"
    ep = {"number": number, "title": title, "description": meta["description"],
          "hashtags": meta.get("hashtags", []), "sources": meta.get("sources", []),
          "audio_url": release_url(tag, f"{tag}.mp3"), "audio_bytes": mp3.stat().st_size,
          "duration_s": meta["duration_s"], "pub_date": format_datetime(now(cfg)), "guid": tag,
          "transcript_url": release_url(tag, f"{tag}.srt"), "topic_id": meta["topic_id"]}

    summary = [f"🎉 Published **Episode {number}**: {meta['title']}"]
    video = assets / f"{tag}.mp4"
    if cfg["publish"]["youtube"] and youtube.configured() and video.exists():
        try:
            desc = meta["description"] + "\n\nSources:\n" + "\n".join(
                f"- {s['title']}: {s.get('url', '')}" for s in meta.get("sources", []))
            desc += "\n\n" + " ".join(meta.get("hashtags", []))
            ep["youtube_url"] = youtube.upload(cfg, video, title, desc, [h.lstrip("#") for h in meta.get("hashtags", [])])
            summary.append(f"▶️ YouTube: {ep['youtube_url']}")
        except Exception as e:
            summary.append(f"⚠️ YouTube upload failed ({e}). Upload `{tag}.mp4` by hand from the release.")
    elif cfg["publish"]["youtube"]:
        summary.append("ℹ️ YouTube not set up yet, so the video was not uploaded (see SETUP.md step 6).")

    eps.append(ep)
    state.save_episodes(eps)
    state.mark_published(tag, meta["topic_id"])
    if not (DOCS / "cover.png").exists():
        shutil.copy(ASSETS / "cover.png", DOCS / "cover.png")
    feed.write_site(cfg)
    summary += ["🎧 Spotify + Apple pick it up from the feed within a few hours.",
                f"📱 TikTok/IG clip: {release_url(tag, tag + '-clip.mp4')}",
                f"Caption:\n```\n{meta['clip'].get('post_caption', '')}\n```"]
    Path(args.summary or "publish-summary.md").write_text("\n\n".join(summary) + "\n")
    print("\n".join(summary))


def cmd_reject(args) -> None:
    topic = state.release_pending(args.tag)
    print(f"rejected {args.tag}" + (f"; topic {topic} is back in the queue" if topic else ""))


def cmd_voices(args) -> None:
    cfg = load_config()
    made = voices.make_samples(cfg, BUILD / "voices")
    print(f"made {len(made)} samples")


def cmd_site(args) -> None:
    cfg = load_config()
    if not (DOCS / "cover.png").exists():
        shutil.copy(ASSETS / "cover.png", DOCS / "cover.png")
    feed.write_site(cfg)
    print("site rebuilt")


def main() -> None:
    p = argparse.ArgumentParser(prog="podcast")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draft"); d.add_argument("--topic"); d.add_argument("--kind", choices=["news", "topic"])
    d.add_argument("--feedback"); d.add_argument("--tag"); d.set_defaults(fn=cmd_draft)
    pu = sub.add_parser("publish"); pu.add_argument("--tag", required=True); pu.add_argument("--assets", required=True)
    pu.add_argument("--summary"); pu.set_defaults(fn=cmd_publish)
    r = sub.add_parser("reject"); r.add_argument("--tag", required=True); r.set_defaults(fn=cmd_reject)
    s = sub.add_parser("site"); s.set_defaults(fn=cmd_site)
    v = sub.add_parser("voices"); v.set_defaults(fn=cmd_voices)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
