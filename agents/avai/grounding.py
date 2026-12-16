"""Deterministic Tamil grounding plugin for ADK Web.

Small local models often fail to call `get_verse` with the right id even when
the Tamil question is unambiguous. This plugin detects Tamil/English poem
names plus verse numbers, prefetches the canonical verse, and appends verified
evidence to the model request. The model still answers; Python supplies the
grounding and the Tamil-language instruction.

Enable in ADK Web:
    adk web --extra_plugins avai.grounding.TamilGroundingPlugin
"""

from __future__ import annotations

import re

from google.adk.plugins.base_plugin import BasePlugin
from google.genai import types

from .poem_names import REFERENCE_REFUSED, resolve_reference
from .tools.corpus import get_verse, get_verse_by_number

# The work-name table lives in ``poem_names`` (``TAMIL_WORK_ALIASES``); the
# ``POEM_NAMES`` compatibility copy this module used to expose had no caller in
# the tree and was removed rather than kept as a second spelling surface.


_TAMIL_DIGITS = str.maketrans("௦௧௨௩௪௫௬௭௮௯", "0123456789")
# A canonical id is at most 28 characters ("thinaimalai-nurraimpathu_999");
# ``get_verse`` is only ever asked about a run this long, so the scan stays
# linear.
_MAX_ID_RUN = 40

# Id-shaped runs: the characters a canonical id is written with. Splitting the
# question into these leaves each lookup bounded to one run, which is what keeps
# it linear — matching an id pattern against the whole question backtracks
# quadratically on a long hyphenated run (60 KB of "ab-ab-…" used to take ~15 s).
_ID_RUN_RE = re.compile(r"[A-Za-z0-9_-]+")
_TAMIL_SCRIPT_RE = re.compile(r"[\u0B80-\u0BFF]")


def _normalise_digits(text: str) -> str:
    return text.translate(_TAMIL_DIGITS)


def extract_verse_id(text: str) -> str | None:
    """Return a canonical verse id from a Tamil or English query, if present.

    Returns the *actual stored* verse id, or ``None`` when no such record
    exists — never a reconstructed ``<work>_<number>`` string. Canonical ids and
    natural-language references are both resolved through the corpus index, so
    Tamil, romanised, hyphenated and collection names use one policy.

    Both readings of the text are always consulted, and every distinct verse they
    name is collected: a question that cites two distinct verses gets no hint
    (one verse would be picked arbitrarily), whether it cites them as ids, as
    names, or one of each — "kurunthokai_100 and புறநானூறு 1" is two verses, so it
    gets no hint. The same verse cited twice still resolves, and a token that
    names no record is ignored, so "see version_2, poem kurunthokai_100" still
    resolves the poem.

    ``poem_names.resolve_reference`` is tri-state, and the refused state is
    honoured in both of its directions:

    * refused with *no* candidates — a spelling that means two works — injects no
      hint at all, because no candidate is trustworthy;
    * refused *with* candidates — two references, one of which names no record
      ("குறுந்தொகை 100 மற்றும் குறுந்தொகை 9999") — resolves the record that does
      exist. That is the same rule as any other token that names no record, not
      an exception to the refusal: the refusal exists to stop a one-sided choice
      between two *existing* verses, which resolves nothing ("…100 மற்றும்
      …200").
    """
    normalized = _normalise_digits(text or "")
    resolved = set()
    for run in _ID_RUN_RE.findall(normalized):
        if "_" not in run or len(run) > _MAX_ID_RUN:
            continue
        # The run is read as the *stored* id it is, never rebuilt from a prefix:
        # nine works drop the hyphen in their ids ("innanarpathu_005" belongs to
        # "inna-narpathu"), so splitting the run and re-resolving the prefix
        # found no record and silently dropped the hint on 872 records.
        verse = get_verse(run.lower())
        if "error" not in verse:
            resolved.add(verse["id"])

    natural = resolve_reference(text)
    if natural.state == REFERENCE_REFUSED and not natural.references:
        # The text names a spelling known to mean more than one work, so no
        # candidate is trustworthy and no hint is injected.
        return None
    for reference in natural.references:
        verse = get_verse_by_number(
            reference.work_id, reference.number, reference.scheme
        )
        if "error" not in verse:
            resolved.add(verse["id"])

    if len(resolved) > 1:
        return None
    return next(iter(resolved)) if resolved else None


def _evidence_hint(verse_id: str) -> str | None:
    verse = get_verse(verse_id)
    if "error" in verse:
        return None
    text = (verse.get("sangamTamil") or "").strip()
    if len(text) > 700:
        text = text[:700] + "…"
    return (
        "\n\n[Verified corpus evidence — use this instead of calling get_verse "
        "again. Cite the verse id exactly.]\n"
        f"verse_id={verse.get('id')}\n"
        f"poem={verse.get('poem')}\n"
        f"tinai={verse.get('tinai')}\n"
        f"poet={verse.get('poet')}\n"
        f"tamil={text}\n"
    )


class TamilGroundingPlugin(BasePlugin):
    """Prefetch verse evidence and enforce Tamil replies for Tamil inputs."""

    def __init__(self):
        super().__init__(name="tamil_grounding")

    async def before_model_callback(self, callback_context, llm_request):
        user_text = ""
        user_content = None
        for content in reversed(llm_request.contents or []):
            if getattr(content, "role", None) == "user":
                user_content = content
                for part in content.parts or []:
                    if getattr(part, "text", None):
                        user_text += part.text
                break

        if not user_text or user_content is None:
            return None

        hint = ""
        verse_id = extract_verse_id(user_text)
        if verse_id:
            evidence = _evidence_hint(verse_id)
            if evidence:
                hint += evidence

        if _TAMIL_SCRIPT_RE.search(user_text):
            hint += "\n[Reply in Tamil because the user wrote in Tamil.]\n"

        if not hint or hint.strip() in user_text:
            return None

        parts = list(user_content.parts or [])
        for index, part in enumerate(parts):
            if getattr(part, "text", None):
                parts[index] = types.Part(text=part.text + hint)
                break
        else:
            parts.append(types.Part(text=hint))
        user_content.parts = parts
        return None


__all__ = ["TamilGroundingPlugin", "extract_verse_id"]
