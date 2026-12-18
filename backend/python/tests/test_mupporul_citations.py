"""Contract: every curated முப்பொருள் value is cited, and gaps are declared.

`conventions.json` carries the hand-curated முப்பொருள் that #155 exists to make
checkable. These tests encode the two rules the issue asks for, without a
network and without claiming a review that has not happened:

1. **Every value has a primary citation or a declared gap.** A section may cite
   Tolkappiyam for `nilam` and still have no statement for `perumpozhudhu`; that
   has to be listed in `review.gaps` with a reason, not left looking sourced.
2. **`source_reviewed: true` is checkable.** It must name the reviewer, the date
   and the edition it was checked against. Nothing in the data is reviewed yet,
   so the current file must pass with the flag false and this test is what stops
   anyone (human or agent) flipping it without evidence.

Run from backend/python/:

    pytest tests/test_mupporul_citations.py
"""

import json
from pathlib import Path

KNOWLEDGE = Path(__file__).resolve().parents[3] / "data" / "knowledge"
CONVENTIONS = KNOWLEDGE / "conventions.json"

TINAIS = ("kurinji", "mullai", "marutam", "neytal", "palai")
SECTIONS = ("mudhalporul", "karupporul", "uripporul")

# The thirteen Tolkappiyam karupporul categories carried by the curated data.
KARU_CATEGORIES = (
    "deity", "people", "food", "village", "water", "tree", "flower",
    "bird", "animal", "drum", "yazh", "pan", "work",
)

PRIMARY_TYPE = "primary_text_transcription"
QUOTE_SCOPES = {"value", "sutra", "section"}
REVIEW_KEYS = {"gaps", "questions"}


def _data() -> dict:
    return json.loads(CONVENTIONS.read_text(encoding="utf-8"))


def _value_paths(section: str) -> list[str]:
    if section == "mudhalporul":
        return ["nilam", "perumpozhudhu", "sirupozhudhu"]
    if section == "karupporul":
        return list(KARU_CATEGORIES)
    return ["ta"]


def _covered_by_primary(section: dict, path: str) -> bool:
    """True when a primary-text source substantiates this value.

    A secondary source covering it does not count: the point of #155 is that
    each value trace back to Tolkappiyam, and where it cannot, the gap is said
    out loud in `review.gaps`.
    """
    for source in section.get("sources") or []:
        if source.get("source_type") == PRIMARY_TYPE and path in (source.get("covers") or []):
            return True
    for gap in (section.get("review") or {}).get("gaps") or []:
        value = gap.get("value")
        if value == path:
            return True
        if isinstance(value, str) and value.endswith(".*"):
            section_name = value[:-2]
            if section_name == section.get("_name"):
                return True
    return False


def test_every_section_cites_the_primary_text():
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            section = data[tinai][name]
            primary = [
                s for s in section.get("sources") or []
                if s.get("source_type") == PRIMARY_TYPE
            ]
            assert primary, f"{tinai}.{name}: no {PRIMARY_TYPE} source"
            for source in primary:
                assert source.get("sutra"), f"{tinai}.{name}: primary source without a sutra number"
                assert source.get("quote"), f"{tinai}.{name}: primary source without a quote"
                assert source.get("url"), f"{tinai}.{name}: primary source without a url"
                assert source.get("retrieved"), f"{tinai}.{name}: primary source without a retrieval date"
                assert source.get("transcription_checked") is True, (
                    f"{tinai}.{name}: primary source is not marked as transcribed"
                )
                assert source.get("edition"), f"{tinai}.{name}: primary source without an edition"
                assert source["sutra"].split("-")[0].isdigit(), (
                    f"{tinai}.{name}: sutra {source['sutra']!r} is not a number"
                )


def test_every_value_is_covered_or_declared_as_a_gap():
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            section = dict(data[tinai][name], _name=name)
            for path in _value_paths(name):
                assert _covered_by_primary(section, path), (
                    f"{tinai}.{name}.{path}: no primary-text source covers it and no review gap "
                    "names it. Cite a sutra or record the gap with a reason."
                )


def test_review_blocks_are_well_formed():
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            review = data[tinai][name].get("review")
            assert review is not None, f"{tinai}.{name}: missing review block"
            assert set(review) <= REVIEW_KEYS, f"{tinai}.{name}: unknown review keys {set(review) - REVIEW_KEYS}"
            for gap in review.get("gaps") or []:
                assert gap.get("value"), f"{tinai}.{name}: gap without a value"
                assert gap.get("reason", "").strip(), f"{tinai}.{name}.{gap['value']}: gap without a reason"
            for question in review.get("questions") or []:
                assert question.get("value"), f"{tinai}.{name}: question without a value"
                assert question.get("question", "").strip(), (
                    f"{tinai}.{name}.{question['value']}: empty question"
                )


def test_declared_gaps_name_real_values():
    """A wildcard gap is allowed; a typo that matches nothing is not."""
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            known = set(_value_paths(name))
            for entry in (data[tinai][name].get("review") or {}).get("gaps") or []:
                value = entry["value"]
                if value.endswith(".*"):
                    assert value.split(".*")[0] == name, (
                        f"{tinai}.{name}: wildcard gap {value!r} does not name its section"
                    )
                    continue
                assert value in known, f"{tinai}.{name}: gap names unknown value {value!r}"


def test_sources_declare_a_quote_scope():
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            for source in data[tinai][name].get("sources") or []:
                scope = source.get("quote_scope")
                assert scope in QUOTE_SCOPES, (
                    f"{tinai}.{name}: source {source.get('source_id')!r} has quote_scope {scope!r}"
                )


def test_primary_source_ids_are_unique_within_a_section():
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            ids = [
                s.get("source_id")
                for s in data[tinai][name].get("sources") or []
                if s.get("source_type") == PRIMARY_TYPE
            ]
            assert len(ids) == len(set(ids)), f"{tinai}.{name}: duplicate primary source ids {ids}"


def test_repeated_secondary_entries_carry_distinct_quotes():
    """One blog source id may be cited per value, but never twice for the same text."""
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            seen: dict[str, str] = {}
            for source in data[tinai][name].get("sources") or []:
                if source.get("source_type") == PRIMARY_TYPE:
                    continue
                quote = source.get("quote")
                key = (source.get("source_id"), quote)
                assert key not in seen, (
                    f"{tinai}.{name}: {source.get('source_id')} quotes {quote!r} twice"
                )
                seen[key] = quote


def test_a_reviewed_source_must_name_its_reviewer():
    """The data must not be able to claim a review it cannot show."""
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            for source in data[tinai][name].get("sources") or []:
                if not source.get("source_reviewed"):
                    continue
                assert source.get("reviewed_by"), (
                    f"{tinai}.{name}: {source.get('source_id')} is marked reviewed with no reviewer"
                )
                assert source.get("reviewed_on"), (
                    f"{tinai}.{name}: {source.get('source_id')} is marked reviewed with no date"
                )
                assert source.get("edition") or source.get("sutra"), (
                    f"{tinai}.{name}: {source.get('source_id')} is marked reviewed with no edition"
                )


def test_the_secondary_source_is_not_presented_as_primary():
    data = _data()
    for tinai in TINAIS:
        for name in SECTIONS:
            for source in data[tinai][name].get("sources") or []:
                if source.get("source_id") == "arangameena_2021_03_07":
                    assert source.get("source_type") == "secondary_blog", (
                        f"{tinai}.{name}: the blog source must stay secondary"
                    )
                    # A reviewer may check the blog's transcription against a
                    # Tolkappiyam edition and sign it; that verifies the *quote*,
                    # it does not promote the source, so `source_type` stays the
                    # signal above. This used to assert `source_reviewed is
                    # False`, which failed on the day the rows were signed — the
                    # packet's own sign-off procedure could never pass (#214).
                    if source.get("source_reviewed"):
                        assert source.get("verification_note"), (
                            f"{tinai}.{name}: a reviewed secondary source must say "
                            "what it was checked against"
                        )
