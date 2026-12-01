"""Letter explainer: a photo (or pasted text) of a letter from a program, explained
in plain words by Gemini, with next steps.

- The photo is shrunk, sent to Gemini, and dropped. Nothing is saved.
- Gemini explains what the letter says. It never decides whether she qualifies.
- Code checks the reply: known fields only, short text, a status from our list,
  and 2-1-1 always offered as a next step.

Gemini setup follows HUDS Plate: GEMINI_API_KEY in the environment or .env,
GEMINI_MODEL to change the model.
"""
from __future__ import annotations

import base64
import io
import json
import os
import time
from typing import Any

import requests

from .content import PROGRAMS, TRACK_WORDS
from .store import ROOT

DEFAULT_MODEL = "gemini-flash-latest"
FALLBACK_MODEL = "gemini-flash-lite-latest"
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
BUSY = {429, 500, 503}
PHOTO_MAX_BYTES = 15 * 1024 * 1024
MAX_TEXT = 12000
CALL_211 = "Call 2-1-1 (Mass 211) for free help with this letter, any day."


class LetterError(Exception):
    pass


def _env(name: str) -> str | None:
    value = os.environ.get(name)
    env_path = ROOT / ".env"
    if not value and env_path.exists():
        for line in env_path.read_text().splitlines():
            if line.strip().startswith(f"{name}="):
                value = line.split("=", 1)[1].strip().strip('"').strip("'")
    return value or None


def has_key() -> bool:
    return bool(_env("GEMINI_API_KEY"))


def prepare_photo(data: bytes) -> tuple[str, str]:
    """Upright, at most 1600 px (letters need more detail than food), JPEG. Returns (mime, base64)."""
    from PIL import Image, ImageOps, UnidentifiedImageError
    if not data:
        raise LetterError("The photo was empty")
    if len(data) > PHOTO_MAX_BYTES:
        raise LetterError("That photo is too big (over 15 MB)")
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise LetterError("That file isn't a photo we can read. Try a JPEG or PNG") from None
    img.thumbnail((1600, 1600))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    return "image/jpeg", base64.b64encode(out.getvalue()).decode()


def prompt(text: str | None = None) -> str:
    programs = ", ".join(f"{pid} ({p.name})" for pid, p in PROGRAMS.items())
    statuses = ", ".join(TRACK_WORDS)
    src = ("The letter's text is below." if text else "The letter is in the photo.")
    return (
        "You help a busy working mom in Massachusetts understand a letter from a benefits program. "
        f"{src}\n\n"
        "Explain what the letter says in plain, warm words, like a friend who knows the system. "
        "Short sentences, no jargon. Do not guess anything the letter doesn't say. "
        "Do not tell her whether she qualifies: only say what the letter says. "
        "If there's a deadline, give the exact date from the letter. "
        "If the letter denies or cuts benefits, include how to appeal if the letter says, and note that "
        "she can reapply if things change.\n\n"
        "Reply with JSON only, in this shape:\n"
        "{\n"
        f'  "program": one of [{programs}] or null,\n'
        '  "decision": "approved" | "denied" | "need_more_info" | "appointment" | "renewal" | "other",\n'
        '  "summary": "2-3 plain sentences: what this letter means for her",\n'
        '  "why": "the reason the letter gives, in plain words, or null",\n'
        '  "deadline": "the most important date and what it is for, or null",\n'
        '  "next_steps": ["up to 4 short steps, most urgent first"],\n'
        f'  "status": one of [{statuses}] or null\n'
        "}\n"
        'If it isn\'t a benefits letter, or you can\'t read it, reply {"problem": "short reason"}.'
        + (f"\n\nLETTER TEXT:\n{text[:MAX_TEXT]}" if text else "")
    )


def gemini(prompt_text: str, image: tuple[str, str] | None = None, timeout: int = 25,
           wait: float = 1.0) -> dict[str, Any]:
    api_key = _env("GEMINI_API_KEY")
    if not api_key:
        raise LetterError("The letter helper isn't set up yet (no Gemini key)")
    parts: list[dict[str, Any]] = [{"text": prompt_text}]
    if image:
        parts.append({"inline_data": {"mime_type": image[0], "data": image[1]}})
    models = [_env("GEMINI_MODEL") or DEFAULT_MODEL]
    if FALLBACK_MODEL not in models:
        models.append(FALLBACK_MODEL)
    last = None
    for model in models:
        for attempt in range(2):
            try:
                resp = requests.post(
                    API_URL.format(model=model),
                    headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                    json={"contents": [{"parts": parts}],
                          "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}},
                    timeout=timeout,
                )
            except requests.RequestException:
                last = "We couldn't reach the letter helper"
                break
            if resp.status_code == 200:
                try:
                    return json.loads(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
                except (KeyError, IndexError, ValueError):
                    raise LetterError("The letter helper gave an answer we couldn't read") from None
            if resp.status_code in BUSY:
                last = "The letter helper is busy. Try again in a minute"
                if attempt == 0:
                    time.sleep(wait)
                continue
            break
    raise LetterError(last or "The letter helper didn't answer")


def _short(v: Any, n: int = 600) -> str | None:
    if not isinstance(v, str) or not v.strip():
        return None
    v = " ".join(v.split())
    return v if len(v) <= n else v[: n - 1].rstrip() + "…"


def clean(reply: dict[str, Any]) -> dict[str, Any]:
    """Keep only what we asked for, in the shapes we expect."""
    if not isinstance(reply, dict):
        raise LetterError("The letter helper gave an answer we couldn't read")
    if reply.get("problem"):
        raise LetterError(_short(reply["problem"], 200) or "We couldn't read that letter")
    program = reply.get("program") if reply.get("program") in PROGRAMS else None
    decision = reply.get("decision")
    if decision not in {"approved", "denied", "need_more_info", "appointment", "renewal", "other"}:
        decision = "other"
    status = reply.get("status") if reply.get("status") in TRACK_WORDS else None
    steps = [s for s in (_short(x, 240) for x in (reply.get("next_steps") or [])[:4]
                         if isinstance(reply.get("next_steps"), list)) if s]
    if decision == "denied" and not any("reapply" in s.lower() or "apply again" in s.lower() for s in steps):
        steps.append("If your situation changes, you can apply again.")
    steps.append(CALL_211)
    summary = _short(reply.get("summary"))
    if not summary:
        raise LetterError("The letter helper didn't explain the letter. Try a clearer photo")
    return {"program": program, "program_name": PROGRAMS[program].name if program else "",
            "decision": decision, "summary": summary, "why": _short(reply.get("why")) or "",
            "deadline": _short(reply.get("deadline"), 200) or "", "next_steps": steps,
            "status": status, "status_text": TRACK_WORDS.get(status, "") if status else ""}


def explain(photo: bytes | None = None, text: str | None = None, call=gemini) -> dict[str, Any]:
    """Explain a letter from a photo or pasted text. Raises LetterError with a plain message."""
    if photo:
        return clean(call(prompt(), prepare_photo(photo)))
    if text and text.strip():
        return clean(call(prompt(text.strip())))
    raise LetterError("Add a photo of the letter, or paste its words")
