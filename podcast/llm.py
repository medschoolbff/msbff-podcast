"""Claude calls. Every step asks for JSON back; this module handles retries, web search and parsing."""
from __future__ import annotations

import json
import os
import re
import time

from .config import ROOT, fake_mode

FIXTURES = ROOT / "tests" / "fixtures"


class LLMError(RuntimeError):
    pass


def parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise LLMError(f"No JSON object in model output: {text[:300]}")
    return json.loads(text[start : end + 1])


def ask_json(*, model: str, system: str, user: str, max_tokens: int = 8000,
             web_search: dict | None = None, fake_name: str | None = None) -> dict:
    """Send one request to Claude and return the parsed JSON reply.

    web_search: {"type": "web_search_20250305", "max_uses": 8} to let Claude search the web.
    fake_name:  fixture file used instead of the API when PODCAST_FAKE=1.
    """
    if fake_mode():
        return json.loads((FIXTURES / f"{fake_name}.json").read_text())

    import anthropic

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    tools = []
    if web_search:
        tools.append({"type": web_search["type"], "name": "web_search", "max_uses": web_search.get("max_uses", 5)})

    messages = [{"role": "user", "content": user}]
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            convo = list(messages)
            for _ in range(6):  # web search can pause a long turn; keep going until it finishes
                kwargs = dict(model=model, max_tokens=max_tokens, system=system, messages=convo)
                if tools:
                    kwargs["tools"] = tools
                resp = client.messages.create(**kwargs)
                if resp.stop_reason == "pause_turn":
                    convo = convo + [{"role": "assistant", "content": resp.content}]
                    continue
                break
            text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
            if not text.strip():
                raise LLMError(f"empty reply (stop_reason={resp.stop_reason}); usually max_tokens too low")
            return parse_json(text)
        except (json.JSONDecodeError, LLMError) as e:
            last_err = e
            messages = [{"role": "user", "content": user + "\n\nReturn ONLY the JSON object. No other text."}]
        except Exception as e:  # network / rate limit
            last_err = e
            time.sleep(10 * (attempt + 1))
    raise LLMError(f"Claude call failed after 3 tries: {last_err}")
