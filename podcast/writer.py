"""Claude writes the two-host script, fact-checks it with web search, fixes it, and picks the short clip."""
from __future__ import annotations

from .config import PROMPTS, prompt
from .llm import ask_json

WORDS_PER_MIN = 155


def episode_brief(choice: dict, stories: list[dict] | None) -> str:
    t = choice["topic"]
    if choice["kind"] == "news":
        lines = [f"This is the Sunday 'what's new in medicine' episode. Cover these stories, one segment each, "
                 f"and for every one say why it matters to students and new clinicians. Cite the source by name."]
        for i, s in enumerate(stories or [], 1):
            lines.append(f"{i}. {s['title']} ({s['source']}) — {s['summary'][:300]} | why it matters: "
                         f"{s.get('why_it_matters', '')} | link: {s['link']}")
        lines.append("Only state what the sources support. If a detail is unclear, say so instead of guessing.")
        return "\n".join(lines)
    return (f"Topic: {t['title']}\nFocus: {t['angle']}\nExams this helps with: {', '.join(t['exams'])}")


def write_script(cfg: dict, choice: dict, stories: list[dict] | None = None, feedback: str = "") -> dict:
    h = cfg["hosts"]
    minutes = cfg["episode"]["target_minutes"]
    fb = ""
    if feedback:
        fb = ("## Notes from Dr. Sarah on the last draft (follow these exactly)\n" + feedback.strip())
    system = prompt(
        "script",
        show_title=cfg["show"]["title"],
        jess_name=h["jess"]["name"], jess_role=h["jess"]["role"],
        kim_name=h["kim"]["name"], kim_role=h["kim"]["role"],
        episode_brief=episode_brief(choice, stories), feedback_block=fb,
        target_words=minutes * WORDS_PER_MIN, target_minutes=minutes,
        next_topic=choice["next_tease"],
    )
    script = ask_json(model=cfg["models"]["writer"], system=system,
                      user="Write today's episode now.", max_tokens=12000, fake_name="script")
    validate(script)
    return script


def validate(script: dict) -> None:
    for key in ("title", "description", "lines", "sources", "key_claims"):
        if key not in script:
            raise ValueError(f"script is missing '{key}'")
    for i, ln in enumerate(script["lines"]):
        if ln.get("speaker") not in ("jess", "kim") or not ln.get("text", "").strip():
            raise ValueError(f"bad line {i}: {ln}")


def fact_check(cfg: dict, script: dict) -> dict:
    import json
    numbered = {**script, "lines": [{"index": i, **ln} for i, ln in enumerate(script["lines"])]}
    return ask_json(
        model=cfg["models"]["checker"], system=(PROMPTS / "factcheck.md").read_text(),
        user=json.dumps(numbered, ensure_ascii=False), max_tokens=8000,
        web_search={"type": cfg["models"]["web_search_tool"], "max_uses": cfg["models"]["web_search_max_uses"]},
        fake_name="factcheck",
    )


def apply_fixes(script: dict, report: dict) -> list[str]:
    """Swap in the checker's corrected wording. Returns a human-readable change log."""
    log = []
    for issue in report.get("issues", []):
        i, fix = issue.get("line_index"), (issue.get("fix") or "").strip()
        if isinstance(i, int) and 0 <= i < len(script["lines"]) and fix:
            before = script["lines"][i]["text"]
            script["lines"][i]["text"] = fix
            log.append(f"line {i}: {issue.get('problem', '')}\n  before: {before}\n  after:  {fix}")
    known = {s.get("url") for s in script["sources"]}
    for s in report.get("verified_sources", []):
        if s.get("url") and s["url"] not in known:
            script["sources"].append(s)
    return log


def pick_clip(cfg: dict, script: dict) -> dict:
    lo, hi = cfg["episode"]["clip_seconds"]
    numbered = "\n".join(f"{i}: {ln['speaker']}: {ln['text']}" for i, ln in enumerate(script["lines"]))
    n = len(script["lines"])
    try:
        clip = ask_json(model=cfg["models"]["writer"], system=prompt("clip", min_s=lo, max_s=hi, numbered_lines=numbered),
                        user="Pick the clip.", max_tokens=8000, fake_name="clip")
    except Exception as e:  # the clip is a bonus; never lose the episode over it
        print(f"  clip pick failed ({e}); using a default clip")
        clip = fallback_clip(script, lo, hi)
    clip["start_index"] = max(0, min(int(clip["start_index"]), n - 1))
    clip["end_index"] = max(clip["start_index"], min(int(clip["end_index"]), n - 1))
    return clip


def fallback_clip(script: dict, lo: int, hi: int) -> dict:
    """Takes the opening story lines up to about the target length (2.6 words per second)."""
    lines, words, end = script["lines"], 0, 0
    target = (lo + hi) / 2 * 2.6
    for i, ln in enumerate(lines):
        words += len(ln["text"].split())
        end = i
        if words >= target:
            break
    return {"start_index": 0, "end_index": end, "hook_caption": script["title"][:60],
            "post_caption": f"{script['title']} 🎧 Full episode: Med School BFF Daily on Spotify, link in bio. "
                            + " ".join(script.get("hashtags", [])[:5])}
