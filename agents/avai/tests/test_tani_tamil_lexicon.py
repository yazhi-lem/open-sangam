"""B1/B4 (#156): the curated தனித்தமிழ் lexicon and the instruction built from it.

Deterministic; no model calls.
"""

import json

import pytest

from avai.citation_validator import verify_tamil_purity
from avai.instructions import PURE_TAMIL_RULE
from avai.tani_tamil import LEXICON_FILE, load_lexicon, substitution_lines

_GRANTHA = set("ஜஶஷஸஹ")


@pytest.fixture(scope="module")
def raw():
    return json.loads(LEXICON_FILE.read_text(encoding="utf-8"))


def test_lexicon_loads_with_loans_and_allowed_terms():
    lexicon = load_lexicon()
    assert len(lexicon.loans) >= 50
    assert lexicon.allowed
    # The file-level state is one of the two the schema defines; which one it is
    # today is not this test's business. It used to assert "pending", so signing
    # the list failed the suite that exists to make signing safe (#214).
    assert lexicon.native_review in {"pending", "signed"}


def test_every_loan_has_a_pure_native_replacement():
    for entry in load_lexicon().loans:
        assert entry.replacement, entry.term
        report = verify_tamil_purity(entry.replacement)
        assert report.is_pure, (entry.term, entry.replacement, report.offending_terms)


def test_loan_terms_are_unique_and_never_their_own_replacement():
    terms = [entry.term for entry in load_lexicon().loans]
    assert len(terms) == len(set(terms))
    replacements = {entry.replacement for entry in load_lexicon().loans}
    assert not replacements.intersection(terms)


def test_excluded_terms_are_not_listed_as_loans(raw):
    listed = {entry.term for entry in load_lexicon().loans}
    stems = {form for entry in load_lexicon().loans for form in entry.forms}
    for item in raw["excluded"]:
        assert item["term"] not in listed
        assert item["term"] not in stems


def _lexicon_file(tmp_path, *, reviewed, native_review, reviewer=None, signed_off=None):
    """A two-entry lexicon whose header and entries may disagree on purpose.

    ``reviewed`` is one flag for both entries, or a pair for a review in passes.
    """
    flags = (reviewed, reviewed) if isinstance(reviewed, bool) else tuple(reviewed)
    payload = {
        "version": 1,
        "status": "draft",
        "review": {
            "native_review": native_review,
            "reviewer": reviewer,
            "signed_off": signed_off,
        },
        "loans": [{"term": "தர்மம்", "replacement": "அறம்", "reviewed": flags[0]}],
        "allowed": [{"term": "வருணன்", "reason_ta": "காரணம்", "reviewed": flags[1]}],
        "excluded": [],
    }
    path = tmp_path / "lexicon.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def test_a_fully_signed_lexicon_loads(tmp_path):
    path = _lexicon_file(
        tmp_path, reviewed=True, native_review="signed", reviewer="Preethi", signed_off="2026-12-20"
    )
    lexicon = load_lexicon(path)
    assert lexicon.native_review == "signed"
    assert lexicon.unreviewed_count == 0


@pytest.mark.parametrize(
    "kwargs,reason",
    [
        ({"reviewed": True, "native_review": "pending"}, "flip it in the same commit"),
        ({"reviewed": False, "native_review": "signed"}, "still unreviewed"),
        (
            {"reviewed": (True, False), "native_review": "signed", "reviewer": "Preethi",
             "signed_off": "2026-12-20"},
            "1 of 2 entries are still unreviewed",
        ),
        ({"reviewed": True, "native_review": "signed"}, "name its reviewer"),
        (
            {"reviewed": True, "native_review": "signed", "reviewer": "Preethi"},
            "name the date it was signed",
        ),
        (
            {"reviewed": True, "native_review": "signed", "reviewer": "Preethi",
             "signed_off": "whenever"},
            "must be a YYYY-MM-DD date",
        ),
        (
            {"reviewed": True, "native_review": "signed", "reviewer": "Preethi",
             "signed_off": "2026-02-30"},
            "must be a YYYY-MM-DD date",
        ),
    ],
    ids=[
        "header-lags",
        "header-leads-nothing-reviewed",
        "header-leads-partial",
        "no-reviewer",
        "no-date",
        "date-not-a-date",
        "date-not-a-day",
    ],
)
def test_a_half_signed_lexicon_is_refused(tmp_path, kwargs, reason):
    """The header cannot claim more than the entries hold, in either direction.

    These cases used to be invisible — the suite asserted everything was
    unreviewed instead, so it failed the day the reviewer signed (#214).
    """
    path = _lexicon_file(tmp_path, **kwargs)
    with pytest.raises(ValueError) as caught:
        load_lexicon(path)
    assert reason in str(caught.value)


def test_a_string_false_does_not_count_as_a_sign_off(tmp_path):
    """The lexicon is hand-edited JSON, so `"reviewed": "false"` is a real typo.

    `bool("false")` is True, which would let a file signed nowhere carry the
    `signed` header - the overclaim this loader exists to refuse, reached through
    a type.
    """
    path = tmp_path / "lexicon.json"
    payload = json.loads(_lexicon_file(tmp_path, reviewed=False, native_review="pending").read_text(encoding="utf-8"))
    for entry in payload["loans"] + payload["allowed"]:
        entry["reviewed"] = "false"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    lexicon = load_lexicon(path)

    assert lexicon.native_review == "pending"
    assert lexicon.unreviewed_count == 2


def test_a_review_in_passes_stays_pending(tmp_path):
    """Signing 63 of 69 loans and calling the file `signed` would be the overclaim.

    `signed` is a statement about the whole list, so a partially reviewed file
    keeps `pending` and reports the remainder; refusing that state would force
    the header to overclaim after the first entry.
    """
    path = _lexicon_file(tmp_path, reviewed=(True, False), native_review="pending")

    lexicon = load_lexicon(path)

    assert lexicon.native_review == "pending"
    assert lexicon.unreviewed_count == 1


@pytest.mark.parametrize(
    "text, lemma",
    [
        ("தர்மத்தைக் காத்தான்.", "தர்மம்"),
        ("யுத்தத்தில் வென்றான்.", "யுத்தம்"),
        ("அதன் அர்த்தம் என்ன?", "அர்த்தம்"),
        ("எல்லா வாக்கியத்துக்கும் குறிப்பு இல்லை.", "வாக்கியம்"),
        ("இதன் அர்த்தத்திற்கும் பொருள் உண்டு.", "அர்த்தம்"),
        ("ஞானத்தாலும் பயன் இல்லை.", "ஞானம்"),
        ("கோபத்தோடும் பேச வேண்டாம்.", "கோபம்"),
        ("யுத்தத்தினாலும் அழிவு நேரும்.", "யுத்தம்"),
        ("சூரியனுக்கும் வெப்பம் உண்டு.", "சூரியன்"),
        ("சூரியனின் ஒளி.", "சூரியன்"),
    ],
)
def test_inflected_loans_are_caught_with_their_lemma(text, lemma):
    report = verify_tamil_purity(text)
    assert [span.lemma for span in report.loan_spans] == [lemma]
    span = report.loan_spans[0]
    assert text[span.start : span.end] == span.term


@pytest.mark.parametrize(
    "text",
    [
        "புத்தகல் ஏற்றினர்.",  # புது + அகல், not புத்தகம்
        "மெல்ல வருடினாள்.",  # வருடு, a native verb
        "பயம் கெழு பாலை.",  # பயம் in the Sangam sense
        "கோப்பை உடைந்தது.",
        "தினை விதைத்தனர்.",
    ],
)
def test_native_words_sharing_letters_with_loans_pass(text):
    assert verify_tamil_purity(text).is_pure


def test_evidence_keeps_offsets_for_every_occurrence():
    from avai.gates import aram_gate
    from avai.schemas import PulavarAnswer

    result = aram_gate(PulavarAnswer(answer_text="தர்மம் பெரிது; தர்மம் வெல்லும்."))
    [entry] = result.evidence["impure_spans"]
    assert [o["start"] for o in entry["occurrences"]] == [0, 15]
    assert len(result.reasons) == 1


def test_loan_inside_a_word_is_not_matched():
    # A loan matches at a word start only.
    assert verify_tamil_purity("பெருந்தேசம்", loan_terms={"தேசம்": "நாடு"}).is_pure


def test_allowed_terms_are_not_flagged():
    assert verify_tamil_purity("வருணன் மேய பெருமணல் உலகம்.").is_pure
    assert verify_tamil_purity("ஜி. யு. போப் மொழிபெயர்த்தார்.").is_pure


def test_allowed_terms_can_be_passed_explicitly():
    text = "மணிமேகலை ஞானம் பேசும்."
    assert not verify_tamil_purity(text).is_pure
    assert verify_tamil_purity(text, allowed_terms=("ஞானம்",)).is_pure


def test_curated_tinai_data_is_itself_pure():
    conventions = (LEXICON_FILE.parent / "conventions.json").read_text(encoding="utf-8")
    assert verify_tamil_purity(conventions).is_pure


def test_instruction_states_the_three_markers():
    # Grantha letters, Sanskrit-where-Tamil-exists, and Latin script.
    assert "ஜ ஶ ஷ ஸ ஹ, க்ஷ" in PURE_TAMIL_RULE
    assert "வடசொல்லைப் பயன்படுத்தக் கூடாது" in PURE_TAMIL_RULE
    assert "இலத்தீன்" in PURE_TAMIL_RULE


def test_instruction_examples_come_from_the_gate_lexicon():
    lines = substitution_lines()
    assert "தர்மம் → அறம்" in lines
    assert lines in PURE_TAMIL_RULE
    assert not _GRANTHA.intersection(lines), "Grantha words are banned by rule, not listed"


# --------------------------------------------------------------------------- #
# Names built on a loan stem, and a pinned corpus scan (review of #183).
# --------------------------------------------------------------------------- #

import glob  # noqa: E402
from collections import Counter  # noqa: E402
from pathlib import Path  # noqa: E402

_TEXTS = Path(LEXICON_FILE).parents[1] / "texts"

# The Sangam anthologies and idylls: the gate must not flag a single verse.
_SANGAM_WORKS = {
    "natrinai", "kurunthokai", "ainkurunooru", "pathitrupathu", "paripadal",
    "kalithokai", "akananooru", "purananooru", "thirumurugatrupadai",
    "porunaratrupadai", "sirupanatrupadai", "perumpanatrupadai", "mullaippattu",
    "maduraikanchi", "nedunalvadai", "kurinjipattu", "pattinappalai", "malaipadukadam",
}

# Flagged verses per work. Every flag here was read and is a real loan in a
# post-Sangam text. A lexicon change that moves these numbers must update the
# pin, so a reviewer sees the effect on the corpus.
_PINNED_FLAGS = {
    "acharakkovai": 1,
    "elathi": 1,
    "manimekalai": 6,
    "muthumozhikkanchi": 1,
    "naladiyar": 2,
    "pazhamozhi-nanuru": 1,
    "perunkathai": 11,
    "ramavataram": 90,
    "sirupanjamulam": 2,
    "thirukkural": 1,
}


@pytest.mark.parametrize(
    "name",
    ["சந்திரதத்தன்", "ஆகாயகங்கை", "சந்திரசயிலம்", "சூரியகாந்தி"],
)
def test_names_built_on_a_loan_stem_are_not_flagged(name):
    assert verify_tamil_purity(f"மணிமேகலையில் {name} வருகிறது.").is_pure


@pytest.mark.parametrize(
    "text",
    ["இது தினனே.", "மெல்ல வருட.", "கோபச் சிவப்பு."],
)
def test_stem_with_another_class_ending_is_not_a_loan(text):
    # தின + னே is not a form of தினம்; வருட alone is the native verb.
    assert verify_tamil_purity(text).is_pure


def test_kopam_is_a_loan_again():
    # Only இராமாவதாரம் has the word; Sangam இந்திரகோபம் appears as கோபச்/கோபந்.
    report = verify_tamil_purity("கோபம் கொண்டான்.")
    assert [span.replacement for span in report.loan_spans] == ["சினம்"]


def test_corpus_scan_matches_the_pin():
    flagged: Counter[str] = Counter()
    for path in sorted(glob.glob(str(_TEXTS / "*" / "normalized" / "*.json"))):
        record = json.loads(Path(path).read_text(encoding="utf-8"))
        if not verify_tamil_purity(record.get("sangamTamil") or "").is_pure:
            flagged[record["poem"]] += 1
    assert not set(flagged) & _SANGAM_WORKS, {w: flagged[w] for w in _SANGAM_WORKS if flagged[w]}
    assert dict(flagged) == _PINNED_FLAGS
