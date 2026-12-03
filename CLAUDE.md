# Notes for Claude (and any developer) working on this repo

Med School BFF Daily: an automated, physician-approved daily podcast. Two fictional AI-voiced hosts (Jess, a newer nurse; Dr. Kim, a hospitalist) teach one topic a day to nursing/PA/NP/med/pre-health students. Owner: Sarah Zubair, MD (@medschoolbff). She is not a developer — explain changes in plain language.

## Flow
1. `.github/workflows/draft.yml` (nightly cron, or manual with topic/kind/feedback) → `python -m podcast draft`
   pick (`pick.py`) → [Sunday: news.py feeds → Claude picks stories] → `writer.write_script` (Claude, prompts/script.md)
   → `writer.fact_check` (Claude + web_search, prompts/factcheck.md) → `apply_fixes` → second check if anything changed
   → `tts.speak_all` (OpenAI TTS, one file per line, + disclaimer line) → `media.assemble` (ffmpeg concat + loudnorm)
   → SRT + full 1920×1080 video + vertical clip (`writer.pick_clip`, prompts/clip.md) → `build/<tag>/`
   → GitHub prerelease `<tag>` with assets → review issue (label `episode-review`, body ends with `<!-- tag:... -->`).
2. `.github/workflows/review.yml` on owner comments: `/approve` → `python -m podcast publish` (appends data/episodes.json,
   rebuilds docs/feed.xml + docs/index.html, optional YouTube upload) and un-marks the prerelease; `/reject`; `/redo <notes>`
   (re-dispatches draft.yml with same topic + feedback).

## Files
- `data/scripts/<topic_id>.json`: a script Dr. Sarah approved word for word in chat. `draft` uses it as-is (fact-check only flags, never rewrites) unless `--feedback` is given.
- `python -m podcast voices` / `.github/workflows/voices.yml`: samples every OpenAI voice so she can pick host voices.
- `config.yaml` show settings, hosts/voices, models. `data/topics.yaml` curriculum queue. `data/feeds.yaml` news feeds.
- `data/state.json` used + pending topics. `data/episodes.json` published episodes (source of truth for the feed).
- `docs/` is GitHub Pages: feed.xml, index.html, cover.png. Audio is served from GitHub release assets.
- `assets/` cover + video backgrounds (re-render with `tools/render_art.py`), Fredoka fonts (OFL) for captions.

## Content rules that must never be weakened (they are in prompts/script.md + factcheck.md)
Gen Z voice + analogies; plain language then detail; fictional patients only (HIPAA); never invite listeners to share patient
details; never tell nurses what to order; not condescending; spell out abbreviations; generic + current brand names (never Vasostrict or Solu-Cortef); explain jargon like "crystalloids" in plain words;
**no specific doses, infusion rates or hard cutoffs listeners could copy**; never "explain like I'm 5"; never "you asked"
unless a real question was given; no character named Layla and no Indian names; disclaimer appended to every episode;
the owner approves every episode before it is public.

## Testing
`PODCAST_FAKE=1` runs everything offline with fixtures in tests/fixtures (no API keys). `pytest -q` (~90 s, needs ffmpeg).
`PODCAST_NOW=2026-12-06T21:00` fakes the clock (that date is a Sunday → news episode).

## Ideas not built yet
- Cloudflare R2 audio hosting (if a podcast app rejects GitHub release URLs): upload mp3 in publish, swap `audio_url`.
- Listener questions inbox (would need moderation for HIPAA).
- Auto-posting clips (TikTok/Meta APIs require approved business apps).
