"""முப்பால் gate implementations.

D2 implements the அறம் gate here. பொருள் (D3) and இன்பம் (D4) follow.

The gates consume the *already validated* ``PulavarAnswer`` that
``PulavarCitationValidator.validate_answer`` produced. They do not re-run the
model or re-parse raw output — the REST door and the ADK door both validate
first, and the gate is the second, deterministic read of that result.

Each gate fills user-facing Tamil ``reasons`` from ``avai.reasons_ta`` (draft
wording, pending native review) and keeps the structured detail in
``evidence`` so the caller can render or log it without parsing prose. B3 is
decided there: an impure answer is rejected and the reasons name each word and
its replacement; there is no rewrite pass.
"""

from __future__ import annotations

import re
from typing import Mapping, Optional

from .citation_validator import UNRECORDED_TINAI_SENTINEL, verify_tamil_purity
from .tani_tamil import load_lexicon
from .harness import GateResult, MuppalGate
from .reasons_ta import aram_reasons, inbam_reasons, porul_reasons
from .schemas import PulavarAnswer

# The validator only reaches these statuses when the answer is safe to show.
_ACCEPTED_EVIDENCE_STATUSES = frozenset({"verified", "partially_verified"})

# The corpus' own sentinel for "no tiṇai recorded" (Purananooru: 398/400 records).
# Imported from the validator so the two definitions cannot drift; that module's
# set is wider by the blank value on purpose (a missing field is missing
# metadata, never this sentinel), which is why only the literal is exempted here.
_UNRECORDED_TINAI = frozenset({UNRECORDED_TINAI_SENTINEL})

# --------------------------------------------------------------------------- #
# இன்பம் (inbam) tunables — lenient by design; this gate flags, it does not
# rewrite. Calque detection is the flagged LLM-judge stage from the plan, not
# implemented here: a deterministic gate must not become a second hallucination
# source.
# ---------------------------------------------------------------------------
_TAMIL_CHAR_RE = re.compile(r"[\u0B80-\u0BFF]")
_LATIN_CHAR_RE = re.compile(r"[A-Za-z]")
_SENTENCE_SPLIT_RE = re.compile(r"[.!?।\n]+")

MIN_TAMIL_RATIO = 0.5
MAX_SENTENCE_CHARS = 300
REPEAT_NGRAM = 5

# The thirteen Tolkappiyam karupporul categories represented in the tiṇai data.
_KARU_CATEGORIES = (
    "deity",
    "people",
    "food",
    "village",
    "water",
    "tree",
    "flower",
    "bird",
    "animal",
    "drum",
    "yazh",
    "pan",
    "work",
)


def _has_source(sources) -> bool:
    return any(
        getattr(source, "source_id", "") and (getattr(source, "quote", None) or getattr(source, "url", None))
        for source in sources
    )


def _verified_quotes(answer: PulavarAnswer) -> tuple[str, ...]:
    quotes: list[str] = []
    for citation in answer.citations:
        if not citation.is_valid:
            continue
        if citation.quote:
            quotes.append(citation.quote)
        if citation.source and citation.source.verified and citation.source.matched_quote:
            quotes.append(citation.source.matched_quote)
    return tuple(quote for quote in quotes if quote.strip())


def aram_gate(
    answer: PulavarAnswer,
    *,
    loan_terms: Optional[Mapping[str, str]] = None,
) -> GateResult:
    """அறம் gate — evidence integrity and தனித்தமிழ் purity.

    Passes only when all of these hold:

    1. the answer did not abstain,
    2. every citation present is valid (the validator already rejects fabricated
       sources, wrong attribution, and unsupported factual claims),
    3. the evidence status is ``verified`` or ``partially_verified``,
    4. both ``answer_text`` and ``answer_text_ta`` are Grantha-free.

    A greeting with no citations still passes: the validator only leaves a
    non-abstained answer when its factual claims are supported, so "no
    citations" is not the same as "no evidence".
    """
    checks: list[tuple[str, bool]] = []
    evidence: dict[str, object] = {}

    # 1. Abstention.
    checks.append(("not_abstained", not answer.is_abstained))
    if answer.is_abstained:
        evidence["abstention_reason"] = answer.abstention_reason

    # 2. Citations, if any, must all be valid.
    citations = list(answer.citations)
    invalid = [c.citation_id for c in citations if not c.is_valid]
    checks.append(("citations_valid", not invalid))
    evidence["citation_count"] = len(citations)
    if invalid:
        evidence["invalid_citations"] = invalid

    # 3. Evidence status.
    checks.append(
        ("evidence_status", answer.evidence_status in _ACCEPTED_EVIDENCE_STATUSES)
    )
    evidence["evidence_status"] = answer.evidence_status

    # 4. தனித்தமிழ் purity on both text fields.
    texts = [("answer_text", answer.answer_text)]
    if answer.answer_text_ta:
        texts.append(("answer_text_ta", answer.answer_text_ta))
    # Verified verse quotes are the source's own words, not the answer's: a
    # Manimekalai line may carry ஞானம். Shield them, and the lexicon's allowed
    # terms, from the scan.
    shielded = (*load_lexicon().allowed_terms, *_verified_quotes(answer))
    # One entry per distinct word (so the reader gets one reason per word),
    # with every occurrence's offsets so a caller can highlight each one.
    impure_spans: dict[str, dict[str, object]] = {}
    for field, text in texts:
        report = verify_tamil_purity(text, loan_terms=loan_terms, allowed_terms=shielded)
        for span in report.spans:
            entry = impure_spans.setdefault(
                span.term,
                {
                    "term": span.term,
                    "kind": span.kind,
                    "replacement": span.replacement,
                    "lemma": span.lemma,
                    "occurrences": [],
                },
            )
            entry["occurrences"].append({"field": field, "start": span.start, "end": span.end})
    checks.append(("tamil_pure", not impure_spans))
    if impure_spans:
        evidence["impure_terms"] = sorted(impure_spans)
        evidence["impure_spans"] = list(impure_spans.values())

    failed = [name for name, ok in checks if not ok]
    passed = not failed
    evidence["checks"] = {name: ok for name, ok in checks}
    if failed:
        evidence["failed_checks"] = failed

    return GateResult(
        gate=MuppalGate.ARAM,
        passed=passed,
        score=sum(1 for _, ok in checks if ok) / len(checks),
        reasons=aram_reasons(failed, evidence),
        evidence=evidence,
    )


def _cited_tinais(answer: PulavarAnswer) -> set[str]:
    """Tiṇai values carried by the answer's valid citations, normalised.

    Read from the verified source metadata, never from the answer text: the
    corpus is the authority on which tiṇai (if any) a poem belongs to. A
    non-string value is never coerced: it normalises to the blank string, which
    cannot match the ``unknown`` sentinel, so a malformed record can never earn
    the not-applicable exemption.
    """
    tinais: set[str] = set()
    for citation in answer.citations:
        if not citation.is_valid or citation.source is None:
            continue
        value = getattr(citation.source, "tinai", None)
        tinais.add(value.strip().lower() if isinstance(value, str) else "")
    return tinais


def porul_gate(answer: PulavarAnswer) -> GateResult:
    """பொருள் gate — does the answer carry the three-fold subject matter?

    The validator attaches ``mupporul`` from the cited verse's tiṇai data. This
    gate checks that all three elements are present and each carries a source.
    An abstention is already the safe outcome; a greeting or other non-factual
    reply with no citations has nothing to substantiate and passes.

    When a cited poem's tiṇai is the corpus' ``unknown`` sentinel, mupporul
    cannot be derived and is **not applicable** rather than missing: the gate
    passes with ``status: thinai_not_recorded`` instead of failing a correct,
    cited answer. That is a data gap, not an answer defect, and it is never a
    licence to assert a tiṇai — அறம் still rejects a claim the cited text does
    not support, and this gate cannot invent the missing classification.

    The condition is "**some** cited poem records no tiṇai", not "every cited
    poem does". ``attach_mupporul`` leaves the subject unresolved for one
    unrecorded citation exactly as it does for one unrecorded-only set, so an
    all-or-nothing test failed a correct two-poem answer (one unknown, one
    recorded) that asserted no classification — the same "the door replaced a
    correct answer" defect this change exists to remove. A set of two
    *recorded* tiṇais still fails: that ambiguity is the model's to resolve.
    """
    checks: list[tuple[str, bool]] = []
    evidence: dict[str, object] = {}

    if answer.is_abstained:
        return GateResult(
            gate=MuppalGate.PORUL,
            passed=True,
            score=1.0,
            reasons=(),
            evidence={"status": "abstained"},
        )

    if not answer.citations and not answer.claims:
        return GateResult(
            gate=MuppalGate.PORUL,
            passed=True,
            score=1.0,
            reasons=(),
            evidence={"status": "no_factual_claims"},
        )

    mupporul = answer.mupporul
    cited_tinais = _cited_tinais(answer)
    unrecorded_tinais = cited_tinais & _UNRECORDED_TINAI
    thinai_not_recorded = bool(cited_tinais) and bool(unrecorded_tinais)

    if mupporul is None and thinai_not_recorded:
        evidence["status"] = "thinai_not_recorded"
        evidence["tinai"] = None
        evidence["tinais"] = sorted(cited_tinais)
        evidence["unrecorded_tinais"] = sorted(unrecorded_tinais)
        evidence["checks"] = {
            "thinai_not_recorded": True,
            "citations_present": bool(answer.citations),
        }
        return GateResult(
            gate=MuppalGate.PORUL,
            passed=True,
            score=1.0,
            reasons=(),
            evidence=evidence,
        )

    checks.append(("mupporul_present", mupporul is not None))
    if mupporul is None:
        evidence["status"] = "missing_mupporul"
        evidence["checks"] = {name: ok for name, ok in checks}
        evidence["failed_checks"] = ["mupporul_present"]
        return GateResult(
            gate=MuppalGate.PORUL,
            passed=False,
            score=0.0,
            reasons=porul_reasons(["mupporul_present"]),
            evidence=evidence,
        )

    mudhal = mupporul.mudhalporul
    uri = mupporul.uripporul
    karu = mupporul.karupporul

    checks.extend(
        [
            ("nilam_present", bool(mudhal.nilam.strip())),
            ("perumpozhudhu_present", bool(mudhal.perumpozhudhu)),
            ("sirupozhudhu_present", bool(mudhal.sirupozhudhu)),
            ("uripporul_present", bool(uri.ta.strip())),
            (
                "karupporul_present",
                any(getattr(karu, category) for category in _KARU_CATEGORIES),
            ),
            ("mudhalporul_sources", _has_source(mudhal.sources)),
            ("karupporul_sources", _has_source(karu.sources)),
            ("uripporul_sources", _has_source(uri.sources)),
            ("citations_present", bool(answer.citations)),
        ]
    )

    failed = [name for name, ok in checks if not ok]
    passed = not failed
    evidence["checks"] = {name: ok for name, ok in checks}
    evidence["tinai"] = answer.citations[0].source.tinai if answer.citations and answer.citations[0].source else None
    if failed:
        evidence["failed_checks"] = failed

    return GateResult(
        gate=MuppalGate.PORUL,
        passed=passed,
        score=sum(1 for _, ok in checks if ok) / len(checks),
        reasons=porul_reasons(failed),
        evidence=evidence,
    )


def _tamil_ratio(text: str) -> float:
    """Share of letters that are Tamil, ignoring digits and punctuation."""
    tamil = len(_TAMIL_CHAR_RE.findall(text))
    latin = len(_LATIN_CHAR_RE.findall(text))
    total = tamil + latin
    return tamil / total if total else 0.0


def _max_sentence_length(text: str) -> int:
    parts = [part.strip() for part in _SENTENCE_SPLIT_RE.split(text) if part.strip()]
    return max((len(part) for part in parts), default=0)


def _repeated_ngram(text: str, n: int = REPEAT_NGRAM) -> Optional[str]:
    """Return the first repeated n-gram, or None."""
    tokens = text.split()
    if len(tokens) < n * 2:
        return None
    seen: set[str] = set()
    for index in range(len(tokens) - n + 1):
        gram = " ".join(tokens[index : index + n])
        if gram in seen:
            return gram
        seen.add(gram)
    return None


def inbam_gate(answer: PulavarAnswer) -> GateResult:
    """இன்பம் gate — does the answer read as natural Tamil?

    Deterministic checks only:
    1. Tamil ratio — at least ``MIN_TAMIL_RATIO`` of the letters are Tamil, so
       an English answer cannot pass the Tamil-first contract;
    2. sentence length — no sentence longer than ``MAX_SENTENCE_CHARS``;
    3. repetition — no repeated ``REPEAT_NGRAM``-word span.

    Calque detection is deliberately not here: it needs a judge, and the judge is
    a flagged second stage. ``evidence`` records the measured values so a caller
    can surface them without parsing prose.
    """
    text = answer.answer_text_ta or answer.answer_text
    checks: list[tuple[str, bool]] = []
    evidence: dict[str, object] = {}

    ratio = _tamil_ratio(text)
    checks.append(("tamil_ratio", ratio >= MIN_TAMIL_RATIO))
    evidence["tamil_ratio"] = round(ratio, 3)

    longest = _max_sentence_length(text)
    checks.append(("sentence_length", longest <= MAX_SENTENCE_CHARS))
    evidence["max_sentence_chars"] = longest

    repeated = _repeated_ngram(text)
    checks.append(("no_repetition", repeated is None))
    if repeated is not None:
        evidence["repeated_ngram"] = repeated

    failed = [name for name, ok in checks if not ok]
    passed = not failed
    evidence["checks"] = {name: ok for name, ok in checks}
    if failed:
        evidence["failed_checks"] = failed

    return GateResult(
        gate=MuppalGate.INBAM,
        passed=passed,
        score=sum(1 for _, ok in checks if ok) / len(checks),
        reasons=inbam_reasons(failed, evidence, sentence_limit=MAX_SENTENCE_CHARS),
        evidence=evidence,
    )


__all__ = ["aram_gate", "porul_gate", "inbam_gate"]
