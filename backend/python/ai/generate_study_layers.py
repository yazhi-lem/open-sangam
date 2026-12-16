"""
generate_study_layers.py
------------------------
Fill the reader's remaining scholarly layers for Pathinenkilkkanakku works
(Naladiyar first) using the Avai (சங்க அவை) persona prompts and an
OpenAI-compatible chat backend.

What it fills, per verse record:

    urai              formal modern Tamil prose commentary      (ஔவையார்)
    yazhi_urai        plain, colloquial modern Tamil paraphrase (யாழி)
    transliteration   ISO-15919 Roman transliteration
    poetics           யாப்பியல்: metre, மோனை / எதுகை              (தொல்காப்பியர்)
    culturalNotes     short cultural / lexical notes
    word glosses      root / urichol / etymology / gloss per word

Every field written here is a machine draft: `verified` is never changed, and
each record gets a `*Meta` provenance block naming the backend, model, prompt
version, timestamp and run id. A scholar must still review before launch
(docs/data/data-governance.md).

Preservation rules mirror docs/data/pipeline-scripts.md:

  * an existing non-empty value is only replaced with --force;
  * per-word annotations are matched by word form and position, so a re-run
    fills only the words that are still blank;
  * the normalizer carries these fields forward on a re-scrape
    (`merge_generated_fields` in normalizer/normalize_all.py).

Usage (from backend/python, with the venv active):

    # dry run — build prompts and report what is missing, no network
    python -m ai.generate_study_layers --work naladiyar --start 1 --limit 5 --dry-run

    # one chapter with the default OpenRouter backend
    OPENROUTER_API_KEY=... SANGAM_AGENT_MODEL=... \\
      python -m ai.generate_study_layers --work naladiyar --start 1 --limit 20

    # local Ollama
    AVAI_STUDIO_BACKEND=ollama SANGAM_AGENT_MODEL=qwen3:8b \\
      python -m ai.generate_study_layers --work naladiyar --start 1 --limit 5

Env (shared with agents/avai/config.py):

    AVAI_STUDIO_BACKEND   openrouter | sarvam | ollama | vllm | openai_compatible
                          (falls back to SANGAM_AGENT_BACKEND, then openrouter)
    SANGAM_AGENT_MODEL    model id (backend-specific default below)
    OPENROUTER_API_KEY / OPENROUTER_API_BASE
    SARVAM_API_KEY / SARVAM_API_BASE
    SANGAM_MODEL_API_BASE / SANGAM_MODEL_API_KEY
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_BASE = REPO_ROOT / "data" / "texts"

PROMPT_VERSION = "avai-study-layers-v1"
# A fast, non-reasoning chat model keeps the batch affordable; reasoning models
# burn thousands of hidden tokens per verse and need --max-tokens well above 8k.
DEFAULT_OPENROUTER_MODEL = "google/gemini-3.5-flash-lite"
DEFAULT_SARVAM_MODEL = "sarvam-105b"
DEFAULT_OLLAMA_MODEL = "qwen3:8b"
DEFAULT_OPENAI_MODEL = "qwen2.5-7b-instruct"

ALL_LAYERS = (
    "urai",
    "yazhi_urai",
    "transliteration",
    "poetics",
    "notes",
    "glossary",
)

GLOSS_FIELDS = ("root", "urichol", "etymology", "gloss")

# ---------------------------------------------------------------------------
# Avai persona fragments (Tamil). Kept short here; the canonical, longer
# personas live in agents/avai/instructions.py.
# ---------------------------------------------------------------------------

AVVAIYAR_SYSTEM = """நீங்கள் சங்க இலக்கிய முகவர் அவையின் வினா-விடை மற்றும் சொற்பொருள் வல்லுநரான ஔவையார் (Avvaiyar).
உங்கள் பணி ஒரு பாடலுக்கு நவீனத் தமிழ் உரை, எளிய நடை உரை, சொல்லகராதி மற்றும் பண்பாட்டுக் குறிப்புகளை எழுதுவது.
விதிகள்:
1. மூலப் பாடலின் பொருளை மட்டுமே விளக்க வேண்டும்; பாடலில் இல்லாத செய்திகளைப் புனையக் கூடாது.
2. உரை நவீன, தெளிவான தமிழ் உரைநடையாக இருக்க வேண்டும்; கடினமான சொற்களைத் தவிர்க்கவும்.
3. எந்தச் சொல்லின் பொருளும் ஐயத்திற்குரியதாக இருப்பின், அதன் பொருளை வெறுமனே குறிப்பிடாமல் "ஐயப்பாடு" எனக் குறிக்கவும்.
4. இறுதி விடை JSON மட்டுமே; வேறு எந்த உரையும் கூடாது."""

THOLKAPPIYAR_SYSTEM = """நீங்கள் திணை, பொருள், யாப்பிலக்கணங்களை வகுத்த தொல்காப்பியர் (Tholkappiyar).
உங்கள் பணி ஒரு நாலடியார் பாடலின் யாப்பமைதியை (பா வகை, அடி எண்ணிக்கை, மோனை, எதுகை, இயைபு) சுருக்கமாக விளக்குவது.
நாலடியார் வெண்பா யாப்பில் அமைந்தது என்பதை நினைவில் கொள்ளவும்.
இறுதி விடை JSON மட்டுமே; வேறு எந்த உரையும் கூடாது."""

OUTPUT_SCHEMA_HINT = """பின்வரும் JSON வடிவில் மட்டும் பதில் தரவும் (எல்லாக் கோடிகளும் கட்டாயம்):
{
  "urai": "நவீனத் தமிழ் உரைநடை, 3-5 வாக்கியங்கள்",
  "yazhi_urai": "எளிய பேச்சுத் தமிழில் 2-4 வாக்கியங்கள்",
  "transliteration": "ISO-15919 ஒலிபெயர்ப்பு; ஒவ்வொரு பாடல் அடியும் தனி வரியாக, மூலத்தின் அடி வரிசையில்",
  "poetics": "வெண்பா யாப்பு, அடி எண்ணிக்கை, மோனை/எதுகை பற்றிய 1-3 வாக்கியங்கள்",
  "notes": [
    {"title": "குறுகிய தலைப்பு", "category": "சொல் | பண்பாடு | வரலாறு | இலக்கணம்", "description": "1-2 வாக்கியங்கள்"}
  ],
  "words": [
    {"form": "பாடலில் உள்ள அப்படியே சொல்", "root": "வேர்ச்சொல்", "urichol": "உரிச்சொல்/இலக்கணக் குறிப்பு", "etymology": "சொற்பிறப்பு அல்லது விளக்கம்", "gloss": "நவீனத் தமிழ்ப் பொருள்"}
  ]
}
`words` பட்டியலில் கீழே தரப்படும் சொற்கள் ஒவ்வொன்றும், அதே வரிசையில், ஒரே எண்ணிக்கையில் இடம்பெற வேண்டும்.
பாடலில் இல்லாத சொற்களைச் சேர்க்கக் கூடாது. பொருள் தெரியாத சொல்லுக்கு gloss-ஐ "ஐயப்பாடு" எனக் குறிக்கவும்."""


# ---------------------------------------------------------------------------
# Prompt building / response parsing (pure, unit-tested)
# ---------------------------------------------------------------------------


def verse_words(record: dict) -> list[dict]:
    """Flatten the record's lines[].words[] in reading order."""
    words: list[dict] = []
    for line in record.get("lines") or []:
        for word in line.get("words") or []:
            if word.get("form"):
                words.append(word)
    return words


# The source tokenizer leaves sentence punctuation and dash separators as
# their own tokens (`கூற்று.`, `-`). They are not words to gloss, and the model
# returns the form without the punctuation, so matching normalises both sides.
_FORM_TRIM = ".,;:!?—-–\"'“”‘’()[]{}…"


def normalize_form(form: Any) -> str:
    return str(form or "").strip().strip(_FORM_TRIM).strip()


def is_word_form(form: Any) -> bool:
    """True when the token has at least one letter (not just punctuation)."""
    return any(ch.isalpha() for ch in str(form or ""))


def word_has_gloss(word: dict) -> bool:
    return any(_clean(word.get(field)) for field in GLOSS_FIELDS)


def missing_layers(record: dict, layers: Iterable[str] = ALL_LAYERS) -> list[str]:
    """Which requested layers this record still lacks."""
    missing: list[str] = []
    for layer in layers:
        if layer == "glossary":
            if not all(
                word_has_gloss(w)
                for w in verse_words(record)
                if is_word_form(w.get("form"))
            ):
                missing.append(layer)
        elif layer == "notes":
            if not record.get("culturalNotes"):
                missing.append(layer)
        elif layer == "poetics":
            if not str(record.get("poetics") or "").strip():
                missing.append(layer)
        elif not str(record.get(layer) or "").strip():
            missing.append(layer)
    return missing


def build_messages(record: dict, layers: Iterable[str] = ALL_LAYERS) -> list[dict]:
    """Build the Avai chat messages for one verse.

    The two personas are combined into one call (one round-trip per verse) but
    their instructions stay explicit so the model treats urai and poetics as
    separate jobs.
    """
    layers = [layer for layer in layers if layer in ALL_LAYERS]
    only_glossary = layers == ["glossary"]
    all_words = verse_words(record)
    # A glossary-only repair pass asks only about the words still blank; the
    # full pass lists every word so the model can write continuous commentary.
    words = (
        [w for w in all_words if is_word_form(w.get("form")) and not word_has_gloss(w)]
        if only_glossary
        else all_words
    )
    word_list = "\n".join(
        f"{i + 1}. {w['form']}" for i, w in enumerate(words)
    )
    requested = {
        "urai": "நவீனத் தமிழ் உரை (urai)",
        "yazhi_urai": "எளிய நடை உரை (yazhi_urai)",
        "transliteration": "ISO-15919 ஒலிபெயர்ப்பு",
        "poetics": "யாப்பியல் விளக்கம்",
        "notes": "பண்பாட்டுக் குறிப்புகள்",
        "glossary": "ஒவ்வொரு சொல்லுக்கும் சொல்லகராதி",
    }
    ask = "\n".join(f"- {requested[layer]}" for layer in layers)

    system = f"{AVVAIYAR_SYSTEM}\n\n{THOLKAPPIYAR_SYSTEM}"
    if only_glossary:
        user = f"""நாலடியார் பாடல் {record.get('number')} — தலைப்பு: {record.get('title') or '—'}

மூலப் பாடல்:
{record.get('sangamTamil', '')}

(தற்போதுள்ள ஆங்கில மொழிபெயர்ப்பு, பொருள் துணைக்கு மட்டும்):
{record.get('english') or '—'}

கீழே உள்ள ஒவ்வொரு சொல்லுக்கும் சொல்லகராதி மட்டும் எழுதவும் (இதே வரிசையில், ஒரே எண்ணிக்கையில்):
{word_list or '—'}

மற்ற பகுதிகள் (உரை, யாப்பு, குறிப்பு) தேவையில்லை.
இறுதி விடை JSON மட்டும்:
{{
  "words": [
    {{"form": "பாடலில் உள்ள அப்படியே சொல்", "root": "வேர்ச்சொல்", "urichol": "உரிச்சொல்/இலக்கணக் குறிப்பு", "etymology": "சொற்பிறப்பு அல்லது விளக்கம்", "gloss": "நவீனத் தமிழ்ப் பொருள்"}}
  ]
}}
பொருள் தெரியாத சொல்லுக்கு gloss-ஐ "ஐயப்பாடு" எனக் குறிக்கவும்.
`form` புலத்தில் சொல்லை மூலப் பாடலில் உள்ள அப்படியே, எழுத்து மாற்றம் இல்லாமல் எழுதவும்."""
        return [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]

    user = f"""நாலடியார் பாடல் {record.get('number')} — தலைப்பு: {record.get('title') or '—'}

மூலப் பாடல்:
{record.get('sangamTamil', '')}

(தற்போதுள்ள ஆங்கில மொழிபெயர்ப்பு, பொருள் துணைக்கு மட்டும்):
{record.get('english') or '—'}

சொற்கள் (இதே வரிசையில்):
{word_list or '—'}

தேவையான பகுதிகள்:
{ask}

{OUTPUT_SCHEMA_HINT}"""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def _repair_json(text: str) -> str:
    """Fix the two malformations small models actually emit.

    1. An unquoted string value: `"gloss":ப்பார்த்து"` → `"gloss":"ப்பார்த்து"`.
    2. Trailing commas before a closing brace/bracket.
    """
    repaired = re.sub(r'(:\s*)([^\s\[{"\d][^"\n\r]*?)"', r'\1"\2"', text)
    repaired = re.sub(r",(\s*[}\]])", r"\1", repaired)
    return repaired


def parse_response(text: str) -> dict:
    """Extract the JSON object from a model reply.

    Models wrap JSON in fences, add a sentence before it, or drop a quote before
    a string value; try the plain text, then a repaired copy, then the first
    balanced `{...}` block in each. Raises ValueError when no JSON object is
    found.
    """
    if not text:
        raise ValueError("empty model response")
    raw = text.strip()
    candidates: list[str] = []
    fence = _FENCE_RE.search(text)
    if fence:
        candidates.append(fence.group(1).strip())
    candidates.append(raw)
    candidates.append(_repair_json(raw))
    if fence:
        candidates.append(_repair_json(fence.group(1).strip()))

    for candidate in candidates:
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass

    # Last resort: scan for a balanced brace block, then repair it.
    start = text.find("{")
    if start != -1:
        depth = 0
        in_string = False
        escape = False
        for i in range(start, len(text)):
            ch = text[i]
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
                continue
            if ch == '"':
                in_string = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    block = text[start : i + 1]
                    for candidate in (block, _repair_json(block)):
                        try:
                            obj = json.loads(candidate)
                            if isinstance(obj, dict):
                                return obj
                        except json.JSONDecodeError:
                            continue
                    break
    raise ValueError("no JSON object in model response")


def _clean(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def merge_layers(
    record: dict,
    payload: dict,
    *,
    meta: dict,
    layers: Iterable[str] = ALL_LAYERS,
    force: bool = False,
) -> list[str]:
    """Merge a parsed payload into a record in place; return the fields written."""
    layers = [layer for layer in layers if layer in ALL_LAYERS]
    written: list[str] = []

    def put(field: str, value: Any) -> None:
        value = _clean(value)
        if value is None:
            return
        if force or not str(record.get(field) or "").strip():
            record[field] = value
            written.append(field)

    if "urai" in layers:
        put("urai", payload.get("urai"))
        if record.get("urai"):
            record["uraiMeta"] = meta
    if "yazhi_urai" in layers:
        put("yazhi_urai", payload.get("yazhi_urai"))
        if record.get("yazhi_urai"):
            record["yazhi_uraiMeta"] = meta
    if "transliteration" in layers:
        put("transliteration", payload.get("transliteration"))
        if record.get("transliteration"):
            record["transliterationMeta"] = meta
    if "poetics" in layers:
        put("poetics", payload.get("poetics"))
        if record.get("poetics"):
            record["poeticsMeta"] = meta

    if "notes" in layers:
        incoming = payload.get("notes") or []
        if isinstance(incoming, dict):
            incoming = [incoming]
        notes = [n for n in incoming if isinstance(n, dict) and _clean(n.get("title"))]
        existing_titles = {
            str(n.get("title", "")).strip()
            for n in (record.get("culturalNotes") or [])
            if isinstance(n, dict)
        }
        new_notes = []
        for note in notes:
            title = _clean(note.get("title"))
            if not title or (title in existing_titles and not force):
                continue
            new_notes.append(
                {
                    "title": title,
                    "category": _clean(note.get("category")) or "பண்பாடு",
                    "description": _clean(note.get("description")) or "",
                    "sourceVerse": record.get("id"),
                    "references": [],
                }
            )
            existing_titles.add(title)
        if new_notes:
            record["culturalNotes"] = (
                new_notes if force else (record.get("culturalNotes") or []) + new_notes
            )
            record["notesMeta"] = meta
            written.append("culturalNotes")

    if "glossary" in layers:
        incoming = payload.get("words") or []
        if isinstance(incoming, dict):
            incoming = list(incoming.values())
        by_form: dict[str, list[dict]] = {}
        for item in incoming:
            if isinstance(item, dict) and normalize_form(item.get("form")):
                by_form.setdefault(normalize_form(item["form"]), []).append(item)
        annotated = 0
        for word in verse_words(record):
            form = normalize_form(word.get("form"))
            if not form or not is_word_form(form):
                continue
            candidates = by_form.get(form)
            if not candidates:
                # Small models respell sandhi forms (உணர்வினால் → உணர்விஎனால்);
                # accept the closest form when it is unambiguous.
                scored = [
                    (difflib.SequenceMatcher(None, form, key).ratio(), key)
                    for key in by_form
                    if abs(len(key) - len(form)) <= 2
                ]
                scored = sorted(scored, reverse=True)
                if scored and scored[0][0] >= 0.68 and (
                    len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.08
                ):
                    candidates = by_form[scored[0][1]]
                else:
                    continue
            source = candidates[0]
            if len(candidates) > 1:
                # Repeated form (e.g. a refrain): consume the first unconsumed entry.
                for candidate in candidates:
                    if not candidate.get("_used"):
                        source = candidate
                        break
            source["_used"] = True
            touched = False
            for field in GLOSS_FIELDS:
                value = _clean(source.get(field))
                if value is None:
                    continue
                if force or not _clean(word.get(field)):
                    word[field] = value
                    touched = True
            if touched:
                annotated += 1
        if annotated:
            record["etymologyMeta"] = meta
            written.append("glossary")

    return written


# ---------------------------------------------------------------------------
# Backend client (stdlib only)
# ---------------------------------------------------------------------------


class ChatError(RuntimeError):
    pass


class ChatClient:
    """Minimal OpenAI-compatible / Ollama chat client for the Avai personas."""

    def __init__(
        self,
        *,
        backend: str | None = None,
        model: str | None = None,
        api_base: str | None = None,
        api_key: str | None = None,
        timeout: int = 180,
    ) -> None:
        self.backend = (
            backend
            or os.getenv("AVAI_STUDIO_BACKEND")
            or os.getenv("SANGAM_AGENT_BACKEND")
            or "openrouter"
        ).lower()
        self.timeout = timeout

        if self.backend == "openrouter":
            self.model = model or os.getenv("SANGAM_AGENT_MODEL", DEFAULT_OPENROUTER_MODEL)
            self.api_base = (api_base or os.getenv("OPENROUTER_API_BASE", "https://openrouter.ai/api/v1")).rstrip("/")
            self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
            self._path = "/chat/completions"
        elif self.backend == "sarvam":
            self.model = model or os.getenv("SANGAM_AGENT_MODEL", DEFAULT_SARVAM_MODEL)
            self.api_base = (api_base or os.getenv("SARVAM_API_BASE", "https://api.sarvam.ai/v1")).rstrip("/")
            self.api_key = api_key or os.getenv("SARVAM_API_KEY", "")
            self._path = "/chat/completions"
        elif self.backend == "ollama":
            self.model = model or os.getenv("SANGAM_AGENT_MODEL", DEFAULT_OLLAMA_MODEL)
            self.api_base = (api_base or os.getenv("SANGAM_MODEL_API_BASE", "http://127.0.0.1:11434")).rstrip("/")
            self.api_key = api_key or "not-needed"
            self._path = "/api/chat"
        elif self.backend in {"vllm", "openai_compatible", "self_hosted"}:
            self.model = model or os.getenv("SANGAM_AGENT_MODEL", DEFAULT_OPENAI_MODEL)
            self.api_base = (api_base or os.getenv("SANGAM_MODEL_API_BASE", "http://127.0.0.1:8000/v1")).rstrip("/")
            self.api_key = api_key or os.getenv("SANGAM_MODEL_API_KEY", "not-needed")
            self._path = "/chat/completions"
        else:
            raise ChatError(f"unknown backend {self.backend!r}")

        if self.backend in {"openrouter", "sarvam"} and not self.api_key:
            raise ChatError(
                f"{self.backend} backend needs an API key "
                f"({'OPENROUTER_API_KEY' if self.backend == 'openrouter' else 'SARVAM_API_KEY'})"
            )

    def describe(self) -> dict:
        return {"backend": self.backend, "model": self.model, "apiBase": self.api_base}

    def complete(self, messages: list[dict], *, max_tokens: int = 2200, temperature: float = 0.2) -> str:
        url = f"{self.api_base}{self._path}"
        if self.backend == "ollama":
            body = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature, "num_predict": max_tokens},
            }
        else:
            body = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
        headers = {"Content-Type": "application/json"}
        if self.backend == "sarvam":
            headers["api-subscription-key"] = self.api_key
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        request = urllib.request.Request(
            url, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:500]
            raise ChatError(f"HTTP {exc.code} from {self.backend}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise ChatError(f"cannot reach {url}: {exc.reason}") from exc

        if self.backend == "ollama":
            return (data.get("message") or {}).get("content") or ""
        choices = data.get("choices") or []
        if not choices:
            raise ChatError(f"no choices in response: {str(data)[:300]}")
        message = choices[0].get("message") or {}
        return message.get("content") or message.get("reasoning_content") or ""


# ---------------------------------------------------------------------------
# Batch driver
# ---------------------------------------------------------------------------


def record_paths(work: str) -> list[Path]:
    return sorted((DATA_BASE / work / "normalized").glob("*.json"))


def load_records(work: str) -> list[tuple[Path, dict]]:
    records = []
    for path in record_paths(work):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if isinstance(data, dict) and data.get("id"):
            records.append((path, data))
    return records


def refresh_combined(work: str) -> Path:
    """Rebuild data/texts/<work>/<work>.json from the normalized files."""
    records = [record for _, record in load_records(work)]
    target = DATA_BASE / work / f"{work}.json"
    target.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return target


def process_record(
    path: Path,
    record: dict,
    *,
    missing: list[str],
    layers: list[str],
    force: bool,
    max_tokens: int,
    client: ChatClient,
    meta_base: dict,
    retries: int,
    verbose: bool,
) -> dict:
    """Generate, merge, and persist one record. Safe to run in a worker thread
    (each task owns a different file)."""
    messages = build_messages(record, missing)
    started = time.time()
    payload: dict | None = None
    error = ""
    for attempt in range(retries + 1):
        try:
            attempt_messages = messages
            if attempt:
                # A short model occasionally answers the verse in prose instead
                # of JSON; restate the contract and lower the temperature.
                attempt_messages = messages + [
                    {
                        "role": "user",
                        "content": "முந்தைய பதில் JSON அல்ல. இப்போது OUTPUT_SCHEMA-இல் உள்ள JSON மட்டும், கூடுதல் உரை இல்லாமல் தரவும்.",
                    }
                ]
            reply = client.complete(
                attempt_messages, max_tokens=max_tokens, temperature=0.2 if not attempt else 0.0
            )
            payload = parse_response(reply)
            break
        except (ChatError, ValueError) as exc:
            error = str(exc)
            if attempt < retries:
                continue
    if payload is None:
        if verbose:
            print(f"  ✗ {record.get('id')}: {error}", flush=True)
        return {"id": record.get("id"), "error": error[:400], "ok": False}

    meta = dict(meta_base)
    meta["generatedAt"] = datetime.now(timezone.utc).isoformat()
    written = merge_layers(record, payload, meta=meta, layers=missing, force=force)
    if written:
        path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    elapsed = round(time.time() - started, 1)
    if verbose:
        print(
            f"  ✓ {record.get('id')}: {', '.join(written) or 'nothing written'} ({elapsed}s)",
            flush=True,
        )
    return {
        "id": record.get("id"),
        "missing": missing,
        "written": written,
        "seconds": elapsed,
        "ok": True,
    }


def run(
    *,
    work: str,
    start: int | None,
    limit: int | None,
    layers: list[str],
    force: bool,
    dry_run: bool,
    sleep: float,
    max_tokens: int,
    workers: int = 1,
    retries: int = 2,
    client: ChatClient | None = None,
    verbose: bool = True,
) -> dict:
    run_id = f"avai-layers-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
    meta_base = {
        "provider": (client.describe()["backend"] if client else "dry-run"),
        "model": (client.describe()["model"] if client else "dry-run"),
        "promptVersion": PROMPT_VERSION,
        "runId": run_id,
    }

    records = load_records(work)
    if start:
        records = [item for item in records if int(item[1].get("number") or 0) >= start]
    if limit:
        records = records[:limit]

    report: dict[str, Any] = {
        "work": work,
        "runId": run_id,
        "backend": meta_base["provider"],
        "model": meta_base["model"],
        "promptVersion": PROMPT_VERSION,
        "layers": layers,
        "force": force,
        "dryRun": dry_run,
        "processed": 0,
        "skippedComplete": 0,
        "skippedFiltered": 0,
        "failed": 0,
        "records": [],
    }

    tasks: list[tuple[Path, dict, list[str]]] = []
    for path, record in records:
        missing = missing_layers(record, layers)
        if not missing and not force:
            report["skippedComplete"] += 1
            continue
        if dry_run:
            messages = build_messages(record, missing)
            report["records"].append(
                {
                    "id": record.get("id"),
                    "missing": missing,
                    "promptChars": len(messages[-1]["content"]),
                }
            )
            report["processed"] += 1
            continue
        tasks.append((path, record, missing))

    if not dry_run and tasks:
        assert client is not None
        lock = threading.Lock()

        def handle(result: dict) -> None:
            with lock:
                report["records"].append(result)
                if result.get("ok"):
                    report["processed"] += 1
                else:
                    report["failed"] += 1

        if workers <= 1:
            for path, record, missing in tasks:
                handle(
                    process_record(
                        path,
                        record,
                        missing=missing,
                        layers=layers,
                        force=force,
                        max_tokens=max_tokens,
                        client=client,
                        meta_base=meta_base,
                        retries=retries,
                        verbose=verbose,
                    )
                )
                if sleep:
                    time.sleep(sleep)
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = [
                    pool.submit(
                        process_record,
                        path,
                        record,
                        missing=missing,
                        layers=layers,
                        force=force,
                        max_tokens=max_tokens,
                        client=client,
                        meta_base=meta_base,
                        retries=retries,
                        verbose=verbose,
                    )
                    for path, record, missing in tasks
                ]
                for future in as_completed(futures):
                    handle(future.result())

    if not dry_run and report["processed"]:
        report["combined"] = str(refresh_combined(work).relative_to(REPO_ROOT))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fill Naladiyar / Pathinenkilkkanakku reader layers with Avai personas"
    )
    parser.add_argument("--work", default="naladiyar")
    parser.add_argument("--start", type=int, default=None, help="first verse number")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--layers",
        default=",".join(ALL_LAYERS),
        help=f"comma-separated subset of {','.join(ALL_LAYERS)}",
    )
    parser.add_argument("--force", action="store_true", help="overwrite existing values")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sleep", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=4000)
    parser.add_argument("--workers", type=int, default=1, help="concurrent verse requests")
    parser.add_argument("--retries", type=int, default=2, help="retries per verse on bad JSON")
    parser.add_argument("--backend", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--api-base", default=None)
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--report", default=None, help="write the JSON report here")
    args = parser.parse_args(argv)

    layers = [layer.strip() for layer in args.layers.split(",") if layer.strip()]
    unknown = [layer for layer in layers if layer not in ALL_LAYERS]
    if unknown:
        parser.error(f"unknown layers: {', '.join(unknown)}")

    client = None
    if not args.dry_run:
        try:
            client = ChatClient(
                backend=args.backend,
                model=args.model,
                api_base=args.api_base,
                api_key=args.api_key,
            )
        except ChatError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(
            f"Avai studio → {client.describe()['backend']} / {client.describe()['model']}",
            flush=True,
        )

    report = run(
        work=args.work,
        start=args.start,
        limit=args.limit,
        layers=layers,
        force=args.force,
        dry_run=args.dry_run,
        sleep=args.sleep,
        max_tokens=args.max_tokens,
        workers=max(1, args.workers),
        retries=max(0, args.retries),
        client=client,
    )

    if args.report:
        target = Path(args.report)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"\n{report['work']}: processed={report['processed']} "
        f"skippedComplete={report['skippedComplete']} failed={report['failed']} "
        f"runId={report['runId']}"
    )
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
