"""Native-review gate for the Avai Python-served Tamil copy.

Mirrors the frontend/APK gate for ``docs/avai/TAMIL_REVIEW.md``
(``frontend/src/data/avaiTamilReview.test.js`` +
``mobile/scripts/avaiReviewGate.mjs``): the strings served by
``citation_validator.ABSTENTION_MESSAGES_TA`` and ``reasons_ta`` are listed in
``docs/avai/avai-gate-and-abstention-tamil-review.md``, and that worksheet's
``Reviewer:`` / ``Signed:`` pair is validated like a sign-off — a placeholder
reviewer, a word that names nobody, or a date that is not a real ``YYYY-MM-DD``
never counts as signed.

Deterministic; no model calls.
"""

import re
import unicodedata
from datetime import date
from pathlib import Path

import pytest

from avai import reasons_ta
from avai.citation_validator import ABSTENTION_MESSAGES_TA
from avai.output_contract import HARNESS_REJECTION_TEXT

WORKSHEET = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "avai"
    / "avai-gate-and-abstention-tamil-review.md"
)

# Same rules as mobile/scripts/avaiReviewGate.mjs.
PLACEHOLDER = re.compile(
    r"^(?:|\(unfilled\)|_unfilled_|unfilled|todo|tbd|pending|n/a|—|-+)$",
    re.IGNORECASE,
)
NAMES_NOBODY = re.compile(
    r"^(?:anonymous|unknown|someone|somebody|anyone|nobody|guest|admin|system|bot|ai)$",
    re.IGNORECASE,
)
TRAILING_PUNCTUATION = re.compile(r"[.\-–—'’]+$")
ISO_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
NAME_PUNCTUATION = " .'’-"


def is_real_iso_date(value) -> bool:
    """True when ``value`` is a real ``YYYY-MM-DD`` calendar date."""
    match = ISO_DATE.fullmatch((value or "").strip() if isinstance(value, str) else "")
    if not match:
        return False
    try:
        date(int(match[1]), int(match[2]), int(match[3]))
    except ValueError:
        return False
    return True


def is_named_reviewer(value) -> bool:
    """True when ``value`` names a person: a letter first, at least two letters."""
    name = (value or "").strip() if isinstance(value, str) else ""
    bare = TRAILING_PUNCTUATION.sub("", name).strip()
    if PLACEHOLDER.fullmatch(bare) or NAMES_NOBODY.fullmatch(bare):
        return False
    if not name or not name[0].isalpha():
        return False
    for char in name:
        if char.isalpha():
            continue
        if unicodedata.category(char).startswith("M"):
            continue
        if char in NAME_PUNCTUATION:
            continue
        return False
    return sum(1 for char in name if char.isalpha()) >= 2


def read_signoff(doc_text: str) -> dict:
    """Read the first top-level ``Reviewer:`` / ``Signed:`` lines of the worksheet."""
    text = doc_text or ""
    reviewer = (re.search(r"^Reviewer:[ \t]*(.*)$", text, re.MULTILINE) or [None, ""])[1]
    signed_on = (re.search(r"^Signed:[ \t]*(.*)$", text, re.MULTILINE) or [None, ""])[1]
    reviewer = reviewer.strip()
    signed_on = signed_on.strip()
    return {
        "signed": is_named_reviewer(reviewer) and is_real_iso_date(signed_on),
        "reviewer": reviewer,
        "signed_on": signed_on,
    }


def _sheet_text() -> str:
    return WORKSHEET.read_text(encoding="utf-8")


def test_every_abstention_message_is_listed_in_the_worksheet():
    sheet = _sheet_text()
    missing = [
        key
        for key, message in ABSTENTION_MESSAGES_TA.items()
        if message and message not in sheet
    ]
    assert missing == [], (
        "these abstention messages are served to users but missing from "
        "docs/avai/avai-gate-and-abstention-tamil-review.md"
    )


def test_the_harness_rejection_alias_is_listed():
    assert HARNESS_REJECTION_TEXT in _sheet_text()


@pytest.mark.parametrize("name", ["ARAM_TEMPLATES", "PORUL_TEMPLATES", "INBAM_TEMPLATES"])
def test_every_gate_reason_template_is_listed(name):
    sheet = _sheet_text()
    templates = getattr(reasons_ta, name)
    missing = [key for key, template in templates.items() if template not in sheet]
    assert missing == [], f"{name} strings missing from the Tamil review worksheet"


def test_every_evidence_status_name_is_listed():
    sheet = _sheet_text()
    missing = [
        key for key, label in reasons_ta.EVIDENCE_STATUS_TA.items() if label not in sheet
    ]
    assert missing == [], "EVIDENCE_STATUS_TA labels missing from the Tamil review worksheet"


def test_the_committed_worksheet_carries_exactly_one_signoff_pair():
    """A bullet, a quote or a second pair must not look like the sign-off."""
    sheet = _sheet_text()
    assert len(re.findall(r"^Reviewer:", sheet, re.MULTILINE)) == 1
    assert len(re.findall(r"^Signed:", sheet, re.MULTILINE)) == 1


def test_the_committed_worksheet_state_is_unsigned_or_validly_signed():
    result = read_signoff(_sheet_text())
    assert result["signed"] == (
        is_named_reviewer(result["reviewer"]) and is_real_iso_date(result["signed_on"])
    )


@pytest.mark.parametrize(
    "value",
    ["Preethi", "பிரீத்தி", "A. Kumar", "Preethi R."],
)
def test_a_person_name_reads_as_a_reviewer(value):
    assert is_named_reviewer(value) is True


@pytest.mark.parametrize(
    "value",
    [
        "",
        "(unfilled)",
        "unfilled",
        "TBD",
        "pending",
        "anonymous",
        "bot",
        "AI",
        "A",
        "123",
        "்்",
        "Preethi; rm -rf",
    ],
)
def test_placeholders_and_non_names_never_sign(value):
    assert is_named_reviewer(value) is False


@pytest.mark.parametrize(
    "value", ["2026-12-29", "2026-12-30", "2024-02-29"]
)
def test_a_real_iso_date_reads_as_signed_on(value):
    assert is_real_iso_date(value) is True


@pytest.mark.parametrize(
    "value",
    ["", "(unfilled)", "TBD", "2026-2-3", "20261229", "20-12-2026", "2026-02-30", "2025-02-29"],
)
def test_placeholders_and_impossible_dates_never_sign(value):
    assert is_real_iso_date(value) is False


def test_a_placeholder_pair_does_not_count_as_signed():
    placeholder_doc = "Reviewer: (unfilled)\nSigned: (unfilled)\n"
    assert read_signoff(placeholder_doc)["signed"] is False

    tbd_doc = "Reviewer: TBD\nSigned: 2026-02-30\n"
    assert read_signoff(tbd_doc)["signed"] is False

    signed_doc = "Reviewer: Preethi\nSigned: 2026-12-29\n"
    assert read_signoff(signed_doc)["signed"] is True
