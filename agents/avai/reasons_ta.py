"""User-facing Tamil reasons for the முப்பால் gates (Track D, #157).

Each gate records machine-readable ``failed_checks`` and ``evidence``. This
module turns them into short Tamil sentences that name the offending span or
the missing element, so a reader sees *why* an answer was held back.

DRAFT Tamil (AI-written): every template needs native-reviewer sign-off before
launch. The templates are themselves written in தனித்தமிழ் and a test runs them
through ``verify_tamil_purity`` so a reason cannot break the rule it enforces.
A *rendered* loan or Grantha reason is impure by design: it quotes the
offending word in «» so the reader can find it. Audit templates, not rendered
reasons, with the purity gate.

B3 decision (failure mode): **reject and name, never rewrite.** An impure answer
fails அறம்; the harness returns the safe abstention, and the reasons list each
offending word with its native replacement. There is no second model pass to
"fix" the wording — a rewrite would be an unverified generation the citation
validator never saw.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence, Tuple

# --------------------------------------------------------------------------- #
# Templates. Slots: {term}, {replacement}, {ids}, {status}, {percent}, {chars},
# {limit}, {gram}. Keep each template one sentence.
# --------------------------------------------------------------------------- #

ARAM_TEMPLATES: Mapping[str, str] = {
    "not_abstained": "போதிய சான்று கிடைக்காததால் அவை விடை தர விலகியது.",
    "citations_valid": "இந்த மேற்கோள்களைத் தொகுப்பில் உறுதிசெய்ய இயலவில்லை: {ids}.",
    "evidence_status": "விடையின் சான்று நிலை ஏற்கத்தக்கதாக இல்லை ({status}).",
    "loan": "«{term}» என்பது வடசொல்; «{replacement}» என்று தமிழில் எழுதுக.",
    "grantha": "«{term}» என்ற சொல்லில் வடவெழுத்து உள்ளது; தமிழ்ச் சொல்லால் மாற்றுக.",
}

# Tamil names for the validator's evidence statuses, so a reason never shows an
# English token to the reader.
EVIDENCE_STATUS_TA: Mapping[str, str] = {
    "verified": "உறுதிசெய்யப்பட்டது",
    "partially_verified": "பகுதியாக உறுதிசெய்யப்பட்டது",
    "unsupported": "சான்று ஆதரவு இல்லை",
    "conflicting": "சான்றுகள் முரண்படுகின்றன",
    "abstained": "விலகல்",
}

PORUL_TEMPLATES: Mapping[str, str] = {
    "mupporul_present": "விடையில் முப்பொருள் (முதல், கரு, உரி) இணைக்கப்படவில்லை.",
    "nilam_present": "முதற்பொருளில் நிலம் குறிக்கப்படவில்லை.",
    "perumpozhudhu_present": "முதற்பொருளில் பெரும்பொழுது குறிக்கப்படவில்லை.",
    "sirupozhudhu_present": "முதற்பொருளில் சிறுபொழுது குறிக்கப்படவில்லை.",
    "uripporul_present": "உரிப்பொருள் குறிக்கப்படவில்லை.",
    "karupporul_present": "கருப்பொருள் ஒன்றும் குறிக்கப்படவில்லை.",
    "mudhalporul_sources": "முதற்பொருளுக்குச் சான்று இணைக்கப்படவில்லை.",
    "karupporul_sources": "கருப்பொருளுக்குச் சான்று இணைக்கப்படவில்லை.",
    "uripporul_sources": "உரிப்பொருளுக்குச் சான்று இணைக்கப்படவில்லை.",
    "citations_present": "முப்பொருளைத் தாங்கும் பாடல் மேற்கோள் இல்லை.",
}

INBAM_TEMPLATES: Mapping[str, str] = {
    "tamil_ratio": "விடையில் தமிழ் எழுத்துகள் {percent}% மட்டுமே; குறைந்தது பாதி தமிழாக இருக்க வேண்டும்.",
    "sentence_length": "ஒரு தொடர் {chars} எழுத்துகள் நீளம்; {limit} எழுத்துகளுக்குள் சுருக்குக.",
    "no_repetition": "«{gram}» என்ற தொடர் மீண்டும் வருகிறது.",
}

ALL_TEMPLATES: Tuple[str, ...] = (
    *ARAM_TEMPLATES.values(),
    *PORUL_TEMPLATES.values(),
    *INBAM_TEMPLATES.values(),
)


def _dedupe(items: Iterable[str]) -> Tuple[str, ...]:
    seen: dict[str, None] = {}
    for item in items:
        seen.setdefault(item, None)
    return tuple(seen)


def aram_reasons(
    failed_checks: Sequence[str],
    evidence: Mapping[str, Any],
) -> Tuple[str, ...]:
    """Reasons for a failed அறம் gate, one per check and one per impure word."""
    reasons: list[str] = []
    for check in failed_checks:
        if check == "tamil_pure":
            for span in evidence.get("impure_spans", ()):
                if span.get("kind") == "loan" and span.get("replacement"):
                    reasons.append(ARAM_TEMPLATES["loan"].format(**span))
                else:
                    reasons.append(ARAM_TEMPLATES["grantha"].format(term=span["term"]))
        elif check == "citations_valid":
            ids = ", ".join(evidence.get("invalid_citations", ())) or "—"
            reasons.append(ARAM_TEMPLATES["citations_valid"].format(ids=ids))
        elif check == "evidence_status":
            status = str(evidence.get("evidence_status", ""))
            reasons.append(
                ARAM_TEMPLATES["evidence_status"].format(
                    status=EVIDENCE_STATUS_TA.get(status, status)
                )
            )
        elif check in ARAM_TEMPLATES:
            reasons.append(ARAM_TEMPLATES[check])
    return _dedupe(reasons)


def porul_reasons(failed_checks: Sequence[str]) -> Tuple[str, ...]:
    """Reasons for a failed பொருள் gate, naming each missing element."""
    return _dedupe(PORUL_TEMPLATES[c] for c in failed_checks if c in PORUL_TEMPLATES)


def inbam_reasons(
    failed_checks: Sequence[str],
    evidence: Mapping[str, Any],
    *,
    sentence_limit: int,
) -> Tuple[str, ...]:
    """Reasons for a failed இன்பம் gate, with the measured value."""
    reasons: list[str] = []
    for check in failed_checks:
        if check == "tamil_ratio":
            percent = round(float(evidence.get("tamil_ratio", 0.0)) * 100)
            reasons.append(INBAM_TEMPLATES["tamil_ratio"].format(percent=percent))
        elif check == "sentence_length":
            reasons.append(
                INBAM_TEMPLATES["sentence_length"].format(
                    chars=evidence.get("max_sentence_chars", 0), limit=sentence_limit
                )
            )
        elif check == "no_repetition":
            reasons.append(
                INBAM_TEMPLATES["no_repetition"].format(gram=evidence.get("repeated_ngram", ""))
            )
    return _dedupe(reasons)


__all__ = [
    "ARAM_TEMPLATES",
    "PORUL_TEMPLATES",
    "INBAM_TEMPLATES",
    "EVIDENCE_STATUS_TA",
    "ALL_TEMPLATES",
    "aram_reasons",
    "porul_reasons",
    "inbam_reasons",
]
