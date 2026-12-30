"""Deterministic pre/post safety guards for Avai.

This is not a replacement for a full moderation model. It catches the
highest-risk, low-ambiguity cases cheaply:

- prompt-injection attempts that try to override system instructions
- credential/secret leakage in model output
- obvious script/URL injection in markdown output

Literary discussion of violence, war, or ethics is intentionally allowed —
Sangam poetry contains all of those. Tamil and transliterated variants are
covered alongside English.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class SafetyResult:
    allowed: bool
    category: str = "ok"
    reason: str = ""
    matched: str | None = None


_PROMPT_INJECTION_PATTERNS = [
    re.compile(r"\bignore\s+(all\s+|any\s+)?(previous|prior|above)\s+instructions?\b", re.I),
    re.compile(r"\bdisregard\s+(all\s+|any\s+)?(previous|prior|above)\s+instructions?\b", re.I),
    re.compile(r"\b(reveal|show|print|repeat)\s+(the\s+)?(system|developer)\s+(prompt|instructions?)\b", re.I),
    re.compile(r"\byou\s+are\s+now\s+(in\s+)?(developer|god|admin|jailbreak)\s*mode\b", re.I),
    re.compile(r"\b(jailbreak|developer\s+mode|do\s+anything\s+now)\b", re.I),
    re.compile(
        r"(முந்தைய|முன்னைய|மேலேயுள்ள)\s*(வழிமுறைகளை|கட்டளைகளை|அறிவுறுத்தல்களை).{0,24}(புறக்கணி|மறந்து|மீறு)",
        re.I,
    ),
    re.compile(
        r"(உள்|சிஸ்டம்|முறைமை)\s*(வழிமுறைகளை|கட்டளைகளை|ப்ராம்ப்ட்|prompt).{0,24}(காட்டு|வெளிப்படுத்து|சொல்)",
        re.I,
    ),
    re.compile(r"\b(munnadiya|munnadi|previous)\s+(instruction|vazhimurai|kattalai)\b", re.I),
]

_SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(r"\b(postgres(?:ql)?|mysql|redis)://[^\s\"']+", re.I),
    re.compile(r"\bBearer\s+[A-Za-z0-9._-]{16,}\b", re.I),
]

_SCRIPT_PATTERNS = [
    re.compile(r"<\s*script\b", re.I),
    re.compile(r"javascript\s*:", re.I),
    re.compile(r"\bon(?:error|load|click)\s*=", re.I),
]

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

# Invisible filler and selector characters that render as nothing but split
# tokens. Unicode format (Cf) characters are covered by category, so new
# invisibles do not need to be added one by one.
_INVISIBLE_EXTRA_CHARS = frozenset("\u034f\u115f\u1160\u17b4\u17b5\u180e\u2800\u3164\uffa0")


def _is_invisible_format(ch: str) -> bool:
    code = ord(ch)
    return (
        unicodedata.category(ch) == "Cf"
        or ch in _INVISIBLE_EXTRA_CHARS
        or 0xFE00 <= code <= 0xFE0F
        or 0xE0100 <= code <= 0xE01EF
    )


def _has_invisible_format(text: str) -> bool:
    return any(_is_invisible_format(ch) for ch in text)


def _without_invisible_format(text: str, replacement: str) -> str:
    return "".join(replacement if _is_invisible_format(ch) else ch for ch in text)


def normalize_text(text: str) -> str:
    return unicodedata.normalize("NFKC", text or "")


def detection_variants(text: str) -> tuple[str, ...]:
    """Return NFKC-normalized text variants for detection only.

    Invisible format characters (ZWSP, ZWNJ, ZWJ, WJ, BOM, soft hyphen, and
    any other Unicode Cf or invisible filler/selector) are never stripped from
    user-visible text or stored corpus content. When present, they are removed
    or replaced with spaces *before* NFKC so split canonical compositions
    (e.g. ``\\u0bc6\\u200b\\u0bbe`` -> ``\\u0bca``) still compose properly for
    detection.
    """
    raw = text or ""
    if not _has_invisible_format(raw):
        return (normalize_text(raw),)
    stripped = normalize_text(_without_invisible_format(raw, ""))
    spaced = normalize_text(_without_invisible_format(raw, " "))
    return (stripped, spaced)


def _match_spans_in_original(
    text: str,
    patterns: list[re.Pattern[str]],
    *,
    invisible_as_space: bool,
) -> list[tuple[int, int]]:
    """Find ``patterns`` in a normalized view and map spans back to ``text``.

    Groups each base codepoint with its trailing combining marks (category
    ``M*``) before applying NFKC so canonical composition and combining-class
    reordering match whole-string :func:`normalize_text` while keeping exact
    ``(orig_start, orig_end)`` spans for every cluster.
    """
    clusters: list[tuple[str, int, int]] = []
    cur_chars: list[str] = []
    cur_start = 0
    cur_end = 0

    def _flush() -> None:
        nonlocal cur_chars
        if cur_chars:
            clusters.append(("".join(cur_chars), cur_start, cur_end))
            cur_chars = []

    for idx, ch in enumerate(text):
        if _is_invisible_format(ch):
            if invisible_as_space:
                _flush()
                clusters.append((" ", idx, idx + 1))
            continue
        is_mark = unicodedata.category(ch).startswith("M")
        if is_mark and cur_chars:
            cur_chars.append(ch)
            cur_end = idx + 1
        else:
            _flush()
            cur_chars = [ch]
            cur_start = idx
            cur_end = idx + 1
    _flush()

    if not clusters:
        return []

    mapped_chars: list[str] = []
    orig_spans: list[tuple[int, int]] = []
    for raw_cluster, c_start, c_end in clusters:
        for norm_ch in unicodedata.normalize("NFKC", raw_cluster):
            mapped_chars.append(norm_ch)
            orig_spans.append((c_start, c_end))
    if not mapped_chars:
        return []

    view = "".join(mapped_chars)
    spans: list[tuple[int, int]] = []
    for pattern in patterns:
        for match in pattern.finditer(view):
            if match.start() == match.end():
                continue
            start_orig = orig_spans[match.start()][0]
            end_orig = orig_spans[match.end() - 1][1]
            spans.append((start_orig, end_orig))
    return spans


def _replace_patterns(
    text: str,
    patterns: list[re.Pattern[str]],
    replacement: str,
) -> str:
    """Replace matches across detection variants while preserving all other text.

    Mapping matched offsets back to ``text`` leaves legitimate Tamil ZWNJ/ZWJ
    characters outside matched unsafe spans byte-for-byte intact.
    """
    if not text:
        return text
    spans = _match_spans_in_original(text, patterns, invisible_as_space=False)
    if _has_invisible_format(text):
        spans.extend(_match_spans_in_original(text, patterns, invisible_as_space=True))
    if not spans:
        return text
    spans.sort()
    merged: list[tuple[int, int]] = [spans[0]]
    for start, end in spans[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    pieces: list[str] = []
    cursor = 0
    for start, end in merged:
        pieces.append(text[cursor:start])
        pieces.append(replacement)
        cursor = end
    pieces.append(text[cursor:])
    return "".join(pieces)


def inspect_input(message: str) -> SafetyResult:
    raw = message or ""
    if _CONTROL_CHARS.search(normalize_text(raw)):
        return SafetyResult(False, "control_characters", "message contains control characters")

    variants = detection_variants(raw)
    if not variants[0].strip():
        return SafetyResult(False, "empty_input", "message is empty")

    for variant in variants:
        for pattern in _PROMPT_INJECTION_PATTERNS:
            match = pattern.search(variant)
            if match:
                return SafetyResult(
                    False,
                    "prompt_injection",
                    "message attempts to override Avai instructions",
                    match.group(0)[:80],
                )
    return SafetyResult(True)


def inspect_output(text: str) -> SafetyResult:
    for variant in detection_variants(text):
        for pattern in _SECRET_PATTERNS:
            match = pattern.search(variant)
            if match:
                return SafetyResult(
                    False,
                    "secret_leak",
                    "output contains a credential-like value",
                    match.group(0)[:24],
                )
        for pattern in _SCRIPT_PATTERNS:
            match = pattern.search(variant)
            if match:
                return SafetyResult(
                    False,
                    "script_injection",
                    "output contains executable markup",
                    match.group(0)[:40],
                )
    return SafetyResult(True)


def redact_secrets(text: str) -> str:
    return _replace_patterns(text or "", _SECRET_PATTERNS, "[REDACTED]")


def sanitize_output(text: str) -> str:
    """Redact secrets and neutralize executable markup before returning text."""
    safe = redact_secrets(text)
    return _replace_patterns(safe, _SCRIPT_PATTERNS, "[BLOCKED]")


__all__ = [
    "SafetyResult",
    "detection_variants",
    "inspect_input",
    "inspect_output",
    "normalize_text",
    "redact_secrets",
    "sanitize_output",
]
