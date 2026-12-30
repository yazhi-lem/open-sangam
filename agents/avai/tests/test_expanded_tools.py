"""Tests for expanded tools (etymology, prosody, colophon metadata, parallel verses)."""

import pytest
from avai.tools import (
    analyze_word_etymology,
    analyze_prosody,
    get_colophon_metadata,
    find_parallel_verses,
)


def test_analyze_word_etymology():
    result = analyze_word_etymology("காந்தள்")
    assert result["queryWord"] == "காந்தள்"
    assert isinstance(result["totalOccurrences"], int)
    assert isinstance(result["verses"], list)
    if result["totalOccurrences"] > 0:
        first = result["verses"][0]
        assert "verseId" in first
        assert "matchedLines" in first


@pytest.mark.parametrize("query", ["", "   ", "\u200c", "\u200d", "\u200c   \u200d"])
def test_analyze_word_etymology_blank_or_joiner_query_returns_empty(query):
    result = analyze_word_etymology(query)
    assert result == {"queryWord": query, "totalOccurrences": 0, "verses": []}


def test_analyze_word_etymology_normalizes_zwnj_and_nfd():
    import unicodedata

    baseline = analyze_word_etymology("காந்தள்")
    assert baseline["totalOccurrences"] > 0
    for variant in ("கா\u200cந்தள்", unicodedata.normalize("NFD", "காந்தள்")):
        result = analyze_word_etymology(variant)
        assert result["totalOccurrences"] == baseline["totalOccurrences"]
        assert [v["verseId"] for v in result["verses"]] == [
            v["verseId"] for v in baseline["verses"]
        ]


def test_analyze_word_etymology_excludes_colophon_and_preserves_dividers(monkeypatch):
    from avai.tools import analysis

    assert analyze_word_etymology("கபிலர்")["totalOccurrences"] == 0

    fake_index = {
        "synth_002": {
            "poem": "kurunthokai",
            "tinai": "kurinji",
            "poet": "கபிலர்.",
            "lines": [
                {"lineNumber": 1, "text": "காந்தள் மலர்", "words": [{"form": "கா\u200cந்தள்", "root": "காந்தள்"}]},
                {"lineNumber": 2, "text": "- கபிலர்."},
                {"lineNumber": 3, "text": "   "},
            ],
        },
        "synth_001": {
            "poem": "kurunthokai",
            "tinai": "kurinji",
            "poet": "கபிலர்.",
            "lines": [
                {"lineNumber": 1, "text": "காந்தள் வேலி", "words": []},
                {"lineNumber": 2, "text": "---------"},
            ],
        },
    }
    monkeypatch.setattr(analysis, "_VERSE_INDEX", fake_index)

    assert analyze_word_etymology("கபிலர்")["totalOccurrences"] == 0
    divider = analyze_word_etymology("---")
    assert [v["verseId"] for v in divider["verses"]] == ["synth_001"]
    assert divider["verses"][0]["matchedLines"][0]["text"] == "---------"

    ordered = analyze_word_etymology("காந்தள்")
    assert [v["verseId"] for v in ordered["verses"]] == ["synth_001", "synth_002"]
    assert len(ordered["verses"][1]["matchedLines"][0]["matchedWords"]) == 1


def test_analyze_word_etymology_is_deterministic():
    first = analyze_word_etymology("காந்தள்")
    second = analyze_word_etymology("காந்தள்")
    assert first == second
    ids = [v["verseId"] for v in first["verses"]]
    assert ids == sorted(ids)


def test_analyze_prosody_valid():
    result = analyze_prosody("kurunthokai_001")
    assert "error" not in result
    assert result["verseId"] == "kurunthokai_001"
    assert result["poem"] == "kurunthokai"
    assert result["lineCount"] > 0
    assert result["meter"] == "ஆசிரியப்பா / அகவற்பா (Akavartpa - Standard Sangam Meter)"
    assert result["meterStatus"] == "work_default"
    assert "monai" in result["prosodicElements"]
    assert "etukai" in result["prosodicElements"]


@pytest.mark.parametrize(
    "verse_id,expected_meter",
    [
        ("kurunthokai_001", "ஆசிரியப்பா / அகவற்பா (Akavartpa - Standard Sangam Meter)"),
        ("kalithokai_002", "கலிப்பா (Kalippa)"),
        ("paripadal_01", "பரிபாடல் (Paripadal Meter)"),
    ],
)
def test_analyze_prosody_supported_sangam_works(verse_id, expected_meter):
    result = analyze_prosody(verse_id)
    assert "error" not in result
    assert result["meter"] == expected_meter
    assert result["meterStatus"] == "work_default"


@pytest.mark.parametrize(
    "verse_id",
    [
        "thirukkural_0001",
        "naladiyar_001",
        "ramavataram_001",
        "manimekalai_001",
        "perunkathai_001",
    ],
)
def test_analyze_prosody_unsupported_works_return_unrecorded(verse_id):
    result = analyze_prosody(verse_id)
    assert "error" not in result
    assert result["meter"] is None
    assert result["meterStatus"] == "unrecorded"


@pytest.mark.parametrize("poem_name", ["kalithokai_commentary", "paripadal_notes", "unknown_work", ""])
def test_analyze_prosody_requires_exact_work_id_match(monkeypatch, poem_name):
    from avai.tools import analysis

    monkeypatch.setattr(
        analysis,
        "get_verse",
        lambda vid: {"poem": poem_name, "lines": [{"text": "வணக்கம்"}]},
    )
    result = analyze_prosody("synthetic_001")
    assert result["meter"] is None
    assert result["meterStatus"] == "unrecorded"


def test_analyze_prosody_invalid():
    result = analyze_prosody("nonexistent_verse_9999")
    assert "error" in result


def test_analyze_prosody_kurunthokai_001_graphemes_and_colophon():
    result = analyze_prosody("kurunthokai_001")
    assert result["lineCount"] == 4
    assert all(not line.startswith("-") for line in result["lines"])
    monai = result["prosodicElements"]["monai"]
    etukai = result["prosodicElements"]["etukai"]
    assert any(entry.startswith("Lines 1-2: 'செ'") for entry in monai)
    assert not any(entry.startswith("Lines 3-4:") for entry in monai)
    assert any(entry.startswith("Lines 1-2: 'ங்'") for entry in etukai)


def test_analyze_prosody_excludes_colophon_without_trailing_period():
    result = analyze_prosody("kurunthokai_076")
    assert result["lineCount"] == 6
    assert all(not line.startswith("-") for line in result["lines"])


@pytest.mark.parametrize(
    "verse_id,expected_lines",
    [
        ("kurunthokai_322", 7),  # 8 stored lines: 7 verse lines + the '- .' placeholder
        ("kurunthokai_368", 8),  # 9 stored lines: 8 verse lines + the '- .' placeholder
    ],
)
def test_analyze_prosody_excludes_empty_colophon_placeholder(verse_id, expected_lines):
    result = analyze_prosody(verse_id)
    assert result["lineCount"] == expected_lines
    assert "- ." not in result["lines"]
    assert result["lines"][-1] != "- ."


@pytest.mark.parametrize(
    "verse_id,pair_prefix",
    [
        ("ainkurunooru_002", "Lines 1-2:"),  # வாழி vs விளைக
        ("ainkurunooru_006", "Lines 1-2:"),  # வாழி vs வேந்துபகை
    ],
)
def test_analyze_prosody_avoids_raw_code_unit_monai_false_positives(verse_id, pair_prefix):
    result = analyze_prosody(verse_id)
    assert not any(entry.startswith(pair_prefix) for entry in result["prosodicElements"]["monai"])


@pytest.mark.parametrize(
    "verse_id,pair_prefix",
    [
        ("ainkurunooru_003", "Lines 1-2:"),  # வாழி vs பால்பல (raw 'ா' != 2nd grapheme)
        ("ainkurunooru_001", "Lines 3-4:"),  # எனவேட் vs நனைய (ன vs னை)
    ],
)
def test_analyze_prosody_avoids_raw_code_unit_etukai_false_positives(verse_id, pair_prefix):
    result = analyze_prosody(verse_id)
    assert not any(entry.startswith(pair_prefix) for entry in result["prosodicElements"]["etukai"])


@pytest.mark.parametrize(
    "verse_id,expected_prefix",
    [
        ("ainkurunooru_007", "Lines 5-6: 'ண்'"),  # தண் vs கொண்
        ("ainkurunooru_012", "Lines 3-4: 'ற்'"),  # ஆற் vs தோற்
    ],
)
def test_analyze_prosody_detects_grapheme_etukai_matches(verse_id, expected_prefix):
    result = analyze_prosody(verse_id)
    assert any(entry.startswith(expected_prefix) for entry in result["prosodicElements"]["etukai"])


def test_analyze_prosody_strips_leading_punctuation_and_colophon():
    from avai.tools import analysis

    ak = analyze_prosody("akananooru_001")
    assert ak["lineCount"] == 19
    assert ak["lines"][0].startswith("'வண்டு")
    assert all(not line.startswith("-") for line in ak["lines"])
    assert analysis._line_graphemes(ak["lines"][0])[:2] == ["வ", "ண்"]


def test_analyze_prosody_strips_leading_quotes_during_matching(monkeypatch):
    from avai.tools import analysis

    monkeypatch.setattr(
        analysis,
        "get_verse",
        lambda vid: {
            "poem": "kurunthokai",
            "lines": [
                {"text": "'வண்டு படத் ததைந்த கண்ணி"},
                {"text": "வண்டின் நீலம் ஒத்த கண்"},
            ],
        },
    )
    result = analyze_prosody("synthetic_quote")
    assert any(entry.startswith("Lines 1-2: 'வ'") for entry in result["prosodicElements"]["monai"])
    assert any(entry.startswith("Lines 1-2: 'ண்'") for entry in result["prosodicElements"]["etukai"])


@pytest.mark.parametrize(
    "verse_id,expected_lines,divider",
    [
        ("pattinappalai_29", 15, "- - - - - - -"),
        ("sirupanatrupadai_22", 15, "---------"),
    ],
)
def test_analyze_prosody_preserves_non_last_divider_lines(verse_id, expected_lines, divider):
    result = analyze_prosody(verse_id)
    assert result["lineCount"] == expected_lines
    assert divider in result["lines"]


@pytest.mark.parametrize("divider", ["---------", "- - - - - - -"])
def test_analyze_prosody_preserves_trailing_divider_line(monkeypatch, divider):
    from avai.tools import analysis

    monkeypatch.setattr(
        analysis,
        "get_verse",
        lambda vid: {
            "poem": "kurunthokai",
            "lines": [
                {"text": "செங்களம் படக் கொன்ற"},
                {"text": divider},
            ],
        },
    )
    result = analyze_prosody("synthetic_divider")
    assert result["lineCount"] == 2
    assert result["lines"][-1] == divider


@pytest.mark.parametrize(
    "verse_id,line_index,expected_pair",
    [
        ("elathi_043", 0, ["சூ", "து"]),        # சூ(து)...
        ("kalithokai_094", 21, ["போ", "சீ"]),   # 'போ, சீத்தை!...
        ("paripadal_03", 8, ["மூ", "ஏ"]),       # மூ-ஏழ்...
        ("paripadal_03", 13, ["நீ", "எ"]),      # நீ' என...
        ("perunkathai_002", 87, ["து", "க"]),   # து… க…
        ("pattinappalai_06", 23, ["ம", "ல"]),   # ம\u200cலவ...
        ("pattinappalai_06", 25, ["ம", "க"]),   # ம\u200cகலாக்...
    ],
)
def test_analyze_prosody_skips_internal_punctuation_and_zwnj(verse_id, line_index, expected_pair):
    from avai.tools import analysis

    result = analyze_prosody(verse_id)
    assert analysis._line_graphemes(result["lines"][line_index])[:2] == expected_pair


@pytest.mark.parametrize("joiner", ["\u200c", "\u200d"])
def test_analyze_prosody_ignores_zwnj_and_zwj_in_etukai(monkeypatch, joiner):
    from avai.tools import analysis

    monkeypatch.setattr(
        analysis,
        "get_verse",
        lambda vid: {
            "poem": "pattinappalai",
            "lines": [
                {"text": f"ம{joiner}லவ னாட்டியு"},
                {"text": f"ம{joiner}கலாக் காதலொடு"},
            ],
        },
    )
    result = analyze_prosody("synthetic_zw")
    assert any(entry.startswith("Lines 1-2: 'ம'") for entry in result["prosodicElements"]["monai"])
    assert not any(entry.startswith("Lines 1-2:") for entry in result["prosodicElements"]["etukai"])


def test_analyze_prosody_normalizes_nfd_tamil_to_nfc(monkeypatch):
    from avai.tools import analysis

    mk = analyze_prosody("maduraikanchi_001")
    # Line 11 stores NFD 'தொடுப்பின' (த + U+0BC6 + U+0BBE); NFC yields 'தொ'.
    assert analysis._line_graphemes(mk["lines"][10])[0] == "தொ"

    nfd_line = "\u0ba4\u0bc6\u0bbe\u0b9f\u0bc1\u0baa\u0bcd\u0baa\u0bbf\u0ba9"  # தொடுப்பின (NFD)
    nfc_line = "\u0ba4\u0bca\u0b9f\u0bc1\u0b95\u0bcd\u0b95\u0bc1"              # தொடுக்கு (NFC)
    monkeypatch.setattr(
        analysis,
        "get_verse",
        lambda vid: {
            "poem": "maduraikanchi",
            "lines": [{"text": nfd_line}, {"text": nfc_line}],
        },
    )
    result = analyze_prosody("synthetic_nfc")
    assert any(entry.startswith("Lines 1-2: 'தொ'") for entry in result["prosodicElements"]["monai"])
    assert any(entry.startswith("Lines 1-2: 'டு'") for entry in result["prosodicElements"]["etukai"])


@pytest.mark.parametrize(
    "raw_line,expected_clusters",
    [
        ("ம\u200c\u0bbeல", ["மா", "ல"]),        # ZWNJ before vowel sign 'ா'
        ("ம\u200d\u0bcdல", ["ம்", "ல"]),        # ZWJ before pulli '்'
        ("ம'\u0bcdல", ["ம்", "ல"]),             # punctuation before pulli '்'
        ("த\u0bc6\u200c\u0bbeட", ["தொ", "ட"]),  # ZWNJ inside split vowel 'ெ' + 'ா'
        ("த\u0bc6\u200d\u0bbeட", ["தொ", "ட"]),  # ZWJ inside split vowel 'ெ' + 'ா'
        ("'\u0bbeவண்டு", ["வ", "ண்", "டு"]),    # leading orphan mark still discarded
        ("க \u0bbeல", ["க", "ல"]),              # space blocks cross-word attachment
    ],
)
def test_line_graphemes_preserves_tamil_marks_past_joiners_and_punctuation(
    raw_line, expected_clusters
):
    from avai.tools import analysis

    assert analysis._line_graphemes(raw_line) == expected_clusters


@pytest.mark.parametrize(
    "raw_line,expected_clusters",
    [
        # digit stays visible, so the mark must not fuse into 'வா'
        ("வ1\u0bbeண்டு", ["வ", "ண்", "டு"]),
        # the comma takes the mark; 'அ' must never be followed by a bare mark
        ("அ,'\u0bbeப", ["அ", "ப"]),
        # emoji stays visible, so the mark must not fuse into 'கா'
        ("க\U0001F600\u0bbeல", ["க", "ல"]),
    ],
)
def test_line_graphemes_does_not_fuse_marks_across_visible_characters(
    raw_line, expected_clusters
):
    """Only joiners (and an intra-word apostrophe) may be skipped for a mark.

    Deleting digits, commas, or emoji before NFC would fuse the mark onto the
    preceding letter and invent one (a vowel followed by a bare dependent vowel
    sign is not a Tamil letter). Leaving them in place strands the mark on a
    visible character, and the grapheme filter drops the stranded cluster.
    """
    from avai.tools import analysis

    assert analysis._line_graphemes(raw_line) == expected_clusters


@pytest.mark.parametrize(
    "raw_line,expected_clusters",
    [
        ("\u0ba6வ்ருஉம்", ["வ்", "ரு", "உ", "ம்"]),  # U+0BA6 (thirukkural_0599)
        ("நா\u0ba2மா", ["நா", "மா"]),  # U+0BA2 (naladiyar_152)
        ("\u0ba1ளர்", ["ள", "ர்"]),  # U+0BA1 (elathi_056)
    ],
)
def test_line_graphemes_drops_unassigned_tamil_code_points(raw_line, expected_clusters):
    """Unassigned code points inside the Tamil block are OCR damage, not letters.

    They must not occupy a monai/etukai position; the corpus fix is to repair
    the source line (tracked separately), not to treat the damage as a letter.
    """
    from avai.tools import analysis

    assert analysis._line_graphemes(raw_line) == expected_clusters


def test_analyze_prosody_skips_unassigned_code_points_in_corpus():
    from avai.tools import analysis

    thirukkural = analyze_prosody("thirukkural_0599")
    assert analysis._line_graphemes(thirukkural["lines"][1])[0] == "வ்"

    naladiyar = analyze_prosody("naladiyar_152")
    clusters = analysis._line_graphemes(naladiyar["lines"][2])
    assert clusters[:2] == ["நா", "மா"]


def test_analyze_prosody_matches_across_zwnj_zwj_and_punctuation_marks(monkeypatch):
    from avai.tools import analysis

    monkeypatch.setattr(
        analysis,
        "get_verse",
        lambda vid: {
            "poem": "kurunthokai",
            "lines": [
                {"text": "த\u0bc6\u200c\u0bbeம\u200c\u0bbeல"},  # தொ + மா
                {"text": "\u0ba4\u0bca\u0bae\u0bbeல"},          # தொ + மா (NFC)
                {"text": "தொம'\u0bcdல"},                        # தொ + ம்
                {"text": "தொம\u200d\u0bcdல"},                   # தொ + ம்
            ],
        },
    )
    result = analyze_prosody("synthetic_marks")
    assert result["meterStatus"] == "work_default"
    monai = result["prosodicElements"]["monai"]
    etukai = result["prosodicElements"]["etukai"]
    assert any(entry.startswith("Lines 1-2: 'தொ'") for entry in monai)
    assert any(entry.startswith("Lines 1-2: 'மா'") for entry in etukai)
    assert any(entry.startswith("Lines 3-4: 'ம்'") for entry in etukai)
    # Line 2 is 'தொ மா ல', line 3 is 'தொ ம் ல': first clusters agree, seconds
    # ('மா' vs 'ம்') do not, so only monai may report for that pair.
    assert any(entry.startswith("Lines 2-3: 'தொ'") for entry in monai)
    assert not any(entry.startswith("Lines 2-3:") for entry in etukai)


@pytest.mark.parametrize(
    "nfd_line,nfc_line,expected_monai,expected_etukai",
    [
        (
            "\u0ba4\u0bc7\u0bbe\u0b9f\u0bc1",  # தோடு (U+0BC7 + U+0BBE -> U+0BCB)
            "\u0ba4\u0bcb\u0b9f\u0bc1",        # தோடு
            "தோ",
            "டு",
        ),
        (
            "\u0b95\u0bc6\u0bd7\u0bb0\u0bb5\u0bae\u0bcd",  # கௌரவம் (U+0BC6 + U+0BD7 -> U+0BCC)
            "\u0b95\u0bcc\u0bb0\u0bb5\u0bae\u0bcd",        # கௌரவம்
            "கௌ",
            "ர",
        ),
        (
            "\u0b92\u0bd7\u0bb5\u0bc8",  # ஔவை (U+0B92 + U+0BD7 -> U+0B94)
            "\u0b94\u0bb5\u0bc8",        # ஔவை
            "ஔ",
            "வை",
        ),
        (
            "\u0ba4\u0bc6\u200c\u0bbe\u0b9f\u0bc1",  # த + ெ + ZWNJ + ா + டு
            "\u0ba4\u0bca\u0b9f\u0bc1",              # தொடு
            "தொ",
            "டு",
        ),
    ],
)
def test_analyze_prosody_normalizes_remaining_tamil_nfc_compositions(
    monkeypatch, nfd_line, nfc_line, expected_monai, expected_etukai
):
    from avai.tools import analysis

    monkeypatch.setattr(
        analysis,
        "get_verse",
        lambda vid: {
            "poem": "maduraikanchi",
            "lines": [{"text": nfd_line}, {"text": nfc_line}],
        },
    )
    result = analyze_prosody("synthetic_nfc_variants")
    assert any(
        entry.startswith(f"Lines 1-2: '{expected_monai}'")
        for entry in result["prosodicElements"]["monai"]
    )
    assert any(
        entry.startswith(f"Lines 1-2: '{expected_etukai}'")
        for entry in result["prosodicElements"]["etukai"]
    )


def test_get_colophon_metadata_valid():
    result = get_colophon_metadata("kurunthokai_001")
    assert "error" not in result
    assert result["verseId"] == "kurunthokai_001"
    assert result["poem"] == "kurunthokai"
    assert result["poet"] == "திப்புத் தோளார்."
    assert result["poetStatus"] == "recorded"
    assert result["tinai"] == "kurinji"
    assert "culturalNotes" in result


def test_get_colophon_metadata_missing_poet_returns_none(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {
            "id": verse_id,
            "poem": "kurunthokai",
            "number": 191,
            "poet": None,
            "tinai": "mullai",
            "culturalNotes": [],
            "source": "http://example.test/kurunthokai-191.html",
            "verified": False,
            "audioUrl": None,
        },
    )

    result = colophon.get_colophon_metadata("kurunthokai_191")
    assert "error" not in result
    assert result["poet"] is None
    assert result["poetStatus"] == "unrecorded"


def test_get_colophon_metadata_missing_poet_preserves_existing_keys(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {
            "id": verse_id,
            "poem": "kurunthokai",
            "number": 191,
            "poet": None,
            "tinai": "mullai",
            "culturalNotes": ["note"],
            "source": "http://example.test/kurunthokai-191.html",
            "verified": False,
            "audioUrl": "http://example.test/audio.mp3",
        },
    )

    result = colophon.get_colophon_metadata("kurunthokai_191")
    assert result["verseId"] == "kurunthokai_191"
    assert result["poem"] == "kurunthokai"
    assert result["verseNumber"] == 191
    assert result["tinai"] == "mullai"
    assert result["culturalNotes"] == ["note"]
    assert result["source"] == "http://example.test/kurunthokai-191.html"
    assert result["verified"] is False
    assert result["hasAudio"] is True


def test_get_colophon_metadata_missing_poet_does_not_fabricate_unknown(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {"id": verse_id, "poem": "kurunthokai", "poet": None},
    )

    result = colophon.get_colophon_metadata("kurunthokai_191")
    assert result["poet"] is None
    assert result["poet"] != "Unknown Sangam Poet"
    assert result["poetStatus"] == "unrecorded"


def test_get_colophon_metadata_whitespace_poet_treated_as_unrecorded(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {"id": verse_id, "poem": "kurunthokai", "poet": "   "},
    )

    result = colophon.get_colophon_metadata("kurunthokai_191")
    assert result["poet"] is None
    assert result["poetStatus"] == "unrecorded"


def test_get_colophon_metadata_recorded_poet_status_preserved(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {"id": verse_id, "poem": "kurunthokai", "poet": "திப்புத் தோளார்."},
    )

    result = colophon.get_colophon_metadata("kurunthokai_001")
    assert result["poet"] == "திப்புத் தோளார்."
    assert result["poetStatus"] == "recorded"


def test_get_colophon_metadata_invalid():
    result = get_colophon_metadata("invalid_id_123")
    assert "error" in result


def test_find_parallel_verses():
    results = find_parallel_verses("kurunthokai_001", limit=3)
    assert isinstance(results, list)
    assert len(results) <= 3
    if results:
        first = results[0]
        assert "verseId" in first
        assert first["verseId"] != "kurunthokai_001"
        assert "score" in first
        assert "reasons" in first

def test_stripped_trailing_lines_look_like_colophons():
    """Guard the trailing-dash heuristic so a future dialogue dash fails loudly."""
    import re
    from avai.tools import analysis, corpus

    colophon_shape = re.compile(r"^-\s*(?:[\u0B80-\u0BFF]|\.\s*$)")
    stripped = []
    for vid, verse in corpus._VERSE_INDEX.items():
        lines = [line.get("text", "").strip() for line in verse.get("lines", []) if line.get("text", "").strip()]
        kept = analysis._strip_trailing_colophon(lines)
        if len(kept) < len(lines):
            last = lines[-1]
            assert colophon_shape.match(last), f"{vid}: unexpected stripped trailing line {last!r}"
            stripped.append(vid)
    assert len(stripped) > 0


def test_find_parallel_verses_insufficient_evidence_for_unknown_tinai_and_poet():
    # Purananooru 2 has no usable tinai/poet evidence in normalized data.
    results = find_parallel_verses("purananooru_002", limit=3)
    assert isinstance(results, list)
    assert len(results) == 1
    assert results[0]["verseId"] == "purananooru_002"
    assert results[0]["insufficientEvidence"] is True
    assert "keyword-only" in results[0]["reason"].lower()


def test_find_parallel_verses_unknown_poet_marker_blocks_keyword_only_false_parallels():
    # kurunthokai_191 has tinai but poet is the Tamil unrecorded-marker string.
    # Unsupported keyword-only cross-collection matches must not be surfaced.
    results = find_parallel_verses("kurunthokai_191", limit=10)
    assert isinstance(results, list)
    assert results
    assert all("insufficientEvidence" not in r for r in results)
    assert all(any(reason.startswith("Matching ti") or reason.startswith("Same poet:") for reason in r.get("reasons", [])) for r in results)
    assert all(r.get("poem") != "ramavataram" for r in results)


def test_find_parallel_verses_keeps_tinai_based_matches():
    # Kurunthokai 1 has usable tinai/poet evidence; normal parallel search should remain.
    results = find_parallel_verses("kurunthokai_001", limit=3)
    assert isinstance(results, list)
    assert results
    assert all("insufficientEvidence" not in r for r in results)
    assert all(r.get("verseId") != "kurunthokai_001" for r in results)
    assert all(isinstance(r.get("score", 0), int) and r["score"] > 0 for r in results)
    assert all(any(reason.startswith("Matching ti") or reason.startswith("Same poet:") for reason in r.get("reasons", [])) for r in results)


@pytest.mark.parametrize(
    "marker",
    [
        "ஆசிரியர் அறியப்படவில்லை.",
        "ஆசிரியர் அறியப்படவில்லை..",
        "ஆசிரியர் அறியப்படவில்லை. .",
        "ஆசிரியர்\u200c அறியப்படவில்லை..",
        "ஆசிரியர் பெயர் தெரியவில்லை.",
        "பாடியவர் பெயர் தெரியவில்லை.",
        "பாடியவர் பெயர் கிடைக்கவில்லை.",
        "  Author   Unknown.\t.",
        "\u200b\u200c\u200d",
        ". . -",
    ],
)
def test_usable_poet_rejects_all_tamil_unknown_markers(marker):
    from avai.tools.crossref import _usable_poet

    assert _usable_poet(marker) is None


_PERUNGADUNGO_VARIANTS = [
    "பாலை பாடிய பெருங் கடுங்கோ.",
    "பாலை பாடிய பெருங் கடுங்கோ.\t.",
    "பாலை பாடிய பெருங்கடுங்கோ",
    "பாலை பாடிய பெருங்கடுங்கோ.",
    "பாலைபாடிய பெருங் கடுங்கோ.",
    "பாலைபாடிய பெருங்கடுங்கோ.",
]


def test_usable_poet_cleans_display_names():
    from avai.tools.crossref import _usable_poet

    assert _usable_poet("கபிலர்.") == "கபிலர்"
    assert _usable_poet("  ஓரம்\tபோகியார்.\t. ") == "ஓரம் போகியார்"
    assert _usable_poet("பாலை பாடிய பெருங் கடுங்கோ.\t.") == "பாலை பாடிய பெருங் கடுங்கோ"
    assert _usable_poet("பாலை\u200bபாடிய\u200c பெருங்\u200dகடுங்கோ.") == "பாலைபாடிய பெருங்கடுங்கோ"
    assert _usable_poet("ஓரம்பே\u200cாகியார்") == "ஓரம்போகியார்"
    assert _usable_poet("கபிலர\u0bcd.") == "கபிலர்"


def test_poet_match_key_normalizes_tamil_and_latin():
    import unicodedata
    from avai.tools.crossref import _poet_match_key

    # Trailing punctuation, internal whitespace, tabs, NFC/NFD, and ZWSP/ZWNJ/ZWJ.
    expected = _poet_match_key("பாலைபாடிய பெருங்கடுங்கோ")
    for variant in _PERUNGADUNGO_VARIANTS:
        assert _poet_match_key(variant) == expected
        assert _poet_match_key(unicodedata.normalize("NFD", variant)) == expected
    assert _poet_match_key("பாலை\u200bபாடிய\u200c பெருங்\u200dகடுங்கோ") == expected
    assert _poet_match_key("ஓரம்பே\u200cாகியார்") == _poet_match_key("ஓரம்போகியார்")
    assert _poet_match_key("கபிலர்") == _poet_match_key("கபிலர்.")
    assert _poet_match_key("பரணர்") == _poet_match_key("பரணர்.")
    assert _poet_match_key("ஓரம்போகியார்") == _poet_match_key("ஓரம் போகியார்.")

    # Latin fallback: lowercase and whitespace-insensitive, not collapsed to empty.
    assert _poet_match_key("Kapilar") == "kapilar"
    assert _poet_match_key("  Ka pi lar. ") == "kapilar"
    assert _poet_match_key("\tKapilar.\t") == "kapilar"
    assert _poet_match_key("\n  Ka\tpi\nlar.\t. ") == "kapilar"
    assert _poet_match_key("Avvaiyar") != _poet_match_key("Kapilar")
    assert _poet_match_key(None) == ""
    assert _poet_match_key(" . - ") == ""


def test_find_parallel_verses_matches_all_six_poet_variants(monkeypatch):
    from avai.tools import crossref

    records = {
        f"synth_{idx:03d}": {
            "id": f"synth_{idx:03d}",
            "poem": "synth",
            "number": idx,
            "tinai": "unknown",
            "poet": poet,
            "sangamTamil": f"கல்{idx}",
        }
        for idx, poet in enumerate(_PERUNGADUNGO_VARIANTS, start=1)
    }
    records["synth_other"] = {
        "id": "synth_other",
        "poem": "synth",
        "number": 99,
        "tinai": "unknown",
        "poet": "கபிலர்.",
        "sangamTamil": "கல்1",
    }

    monkeypatch.setattr(crossref, "_VERSE_INDEX", records)
    monkeypatch.setattr(crossref, "get_verse", lambda vid: records[vid])

    results = crossref.find_parallel_verses("synth_001", limit=10)
    assert [r["verseId"] for r in results] == [f"synth_{idx:03d}" for idx in range(2, 7)]
    assert all(r["score"] == 4 for r in results)
    assert all(r["reasons"] == ["Same poet: பாலை பாடிய பெருங் கடுங்கோ"] for r in results)
    assert len(crossref.find_parallel_verses("synth_001", limit=2)) == 2


def test_find_parallel_verses_matches_nfd_and_zero_width_poet_variants(monkeypatch):
    import unicodedata
    from avai.tools import crossref

    records = {
        "target_001": {
            "id": "target_001",
            "poem": "synth",
            "number": 1,
            "tinai": "unknown",
            "poet": "ஓரம்பே\u200cாகியார்.",
            "sangamTamil": "நீர்",
        },
        "match_nfd": {
            "id": "match_nfd",
            "poem": "synth",
            "number": 2,
            "tinai": "unknown",
            "poet": unicodedata.normalize("NFD", "ஓரம்\u200bபோகியார்\u200d."),
            "sangamTamil": "மலை",
        },
        "unknown_001": {
            "id": "unknown_001",
            "poem": "synth",
            "number": 3,
            "tinai": "unknown",
            "poet": "ஆசிரியர்\u200c அறியப்படவில்லை..",
            "sangamTamil": "நீர்",
        },
    }

    monkeypatch.setattr(crossref, "_VERSE_INDEX", records)
    monkeypatch.setattr(crossref, "get_verse", lambda vid: records[vid])

    results = crossref.find_parallel_verses("target_001", limit=5)
    assert [r["verseId"] for r in results] == ["match_nfd"]
    assert results[0]["reasons"] == ["Same poet: ஓரம்போகியார்"]


def test_usable_poet_rejects_marker_with_trailing_note_and_strips_invisibles():
    from avai.tools import crossref

    assert crossref._usable_poet("ஆசிரியர் அறியப்படவில்லை (சான்று)") is None
    assert crossref._usable_poet("Unknown poet (manuscript note)") is None
    assert crossref._usable_poet("கபிலர்\ufeff\u2060\u00ad.") == "கபிலர்"


def test_corpus_poet_match_keys_match_poet_aliases():
    import json
    import re
    import unicodedata
    from collections import defaultdict
    from pathlib import Path
    from avai.tools import corpus, crossref

    aliases_path = Path(__file__).resolve().parents[3] / "data" / "library" / "poet-aliases.json"
    aliases = json.loads(aliases_path.read_text(encoding="utf-8"))["aliases"]

    raw_usable = set()
    by_key = defaultdict(set)
    by_alias = defaultdict(set)
    affected_verses = 0
    verse_counts = defaultdict(int)

    for verse in corpus._VERSE_INDEX.values():
        raw_poet = verse.get("poet")
        if crossref._usable_poet(raw_poet) is None:
            continue
        raw_key_stripped = raw_poet.strip()
        raw_usable.add(raw_key_stripped)
        verse_counts[raw_key_stripped] += 1
        by_key[crossref._poet_match_key(raw_poet)].add(raw_key_stripped)

        # Mirrors backend/python/normalizer/poet_alias.py:clean_poet (at f968a6f6)
        # without importing backend/python from the Avai test job.
        cleaned = unicodedata.normalize("NFC", raw_poet).replace("\u200b", "").replace("\t", " ")
        cleaned = re.sub(r"\s+", " ", cleaned).strip().strip(".。,;:·-").strip()
        if any(m in cleaned for m in ("அறியப்படவில்லை", "பெயர் தெரியவில்லை", "unknown", "Unknown")):
            continue
        by_alias[aliases.get(cleaned, cleaned)].add(raw_key_stripped)

    multi_key_groups = [group for group in by_key.values() if len(group) > 1]
    multi_alias_groups = [group for group in by_alias.values() if len(group) > 1]

    # Snapshot at f968a6f6 (regenerate with `python -m normalizer.canonicalize_poets`):
    # 576 raw usable -> 507 keys, 56 multi-variant groups covering 1,199 verses.
    assert "" not in by_key
    assert len(multi_key_groups) >= 1
    assert len(by_key) == len(by_alias)
    assert {frozenset(g) for g in multi_key_groups} == {frozenset(g) for g in multi_alias_groups}

    # Verify crossref has zero runtime dependency on poet-aliases.json or normalizer.poet_alias.
    import ast

    source = Path(crossref.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    docstring_nodes = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                docstring_nodes.add(node.body[0].value)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all("normalizer" not in alias.name and "poet_alias" not in alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            assert "normalizer" not in mod and "poet_alias" not in mod
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node not in docstring_nodes:
            assert "poet-aliases" not in node.value
            assert "data/library" not in node.value


@pytest.mark.parametrize("limit", [0, -1, -5])
def test_find_parallel_verses_non_positive_limit_returns_empty(limit):
    assert find_parallel_verses("kurunthokai_001", limit=limit) == []


def test_find_parallel_verses_excludes_colophon_and_preserves_body_and_divider(monkeypatch):
    from avai.tools import crossref

    fake_index = {
        "target_001": {
            "id": "target_001",
            "poem": "kurunthokai",
            "number": 1,
            "tinai": "kurinji",
            "poet": "ஆலங்குடி வங்கனார்.",
            "sangamTamil": "காந்தள் மலர்\n---------\n- ஆலங்குடி வங்கனார்.\n   ",
        },
        "cand_001": {
            "id": "cand_001",
            "poem": "natrinai",
            "number": 10,
            "tinai": "kurinji",
            "poet": "ஆலங்குடி வங்கனார்.",
            "sangamTamil": "காந்தள் வேலி\n---------\n- ஆலங்குடி வங்கனார்.",
        },
    }
    monkeypatch.setattr(crossref, "_VERSE_INDEX", fake_index)
    monkeypatch.setattr(crossref, "get_verse", lambda vid: fake_index.get(vid, {"error": "missing"}))

    # Divider lines are preserved by _body_text(), trailing colophon is stripped.
    assert "---------" in crossref._body_text(fake_index["target_001"])
    assert "---------" in crossref._body_text({"sangamTamil": "காந்தள் மலர்\n---------"})
    assert "வங்கனார்" not in crossref._body_text(fake_index["target_001"])

    results = crossref.find_parallel_verses("target_001", limit=5)
    assert len(results) == 1
    hit = results[0]
    shared = next(r for r in hit["reasons"] if r.startswith("Shared words:"))
    assert "ஆலங்குடி" not in shared
    assert "வங்கனார்" not in shared
    assert shared == "Shared words: காந்தள்"
    # Same poet (+4) + matching tinai (+3) + 1 unique shared body word (+2) = 9.
    assert hit["score"] == 9


def test_find_parallel_verses_excludes_colophon_words_on_real_corpus():
    cases = [
        ("kurunthokai_008", ("ஆலங்குடி", "வங்கனார்")),
        ("kurunthokai_015", ("ஔவையார்",)),
        ("kurunthokai_024", ("பரணர்",)),
        ("kurunthokai_027", ("வெள்ளிவீதியார்",)),
    ]
    for verse_id, poet_tokens in cases:
        for hit in find_parallel_verses(verse_id, limit=5):
            shared = [r for r in hit["reasons"] if r.startswith("Shared words:")]
            for reason in shared:
                for token in poet_tokens:
                    assert token not in reason, (verse_id, hit["verseId"], reason)


def test_find_parallel_verses_deduplicates_keywords_and_breaks_ties_by_verse_id(monkeypatch):
    from avai.tools import crossref

    fake_index = {
        "target_001": {
            "id": "target_001",
            "poem": "kurunthokai",
            "number": 1,
            "tinai": "kurinji",
            "poet": "கபிலர்.",
            "sangamTamil": "காந்தள் காந்தள் காந்தள் மலர்",
        },
        "zeta_002": {
            "id": "zeta_002",
            "poem": "natrinai",
            "number": 2,
            "tinai": "kurinji",
            "poet": "கபிலர்.",
            "sangamTamil": "காந்தள்",
        },
        "alpha_001": {
            "id": "alpha_001",
            "poem": "akananooru",
            "number": 1,
            "tinai": "kurinji",
            "poet": "கபிலர்.",
            "sangamTamil": "காந்தள்",
        },
    }
    monkeypatch.setattr(crossref, "_VERSE_INDEX", fake_index)
    monkeypatch.setattr(crossref, "get_verse", lambda vid: fake_index.get(vid, {"error": "missing"}))

    results = crossref.find_parallel_verses("target_001", limit=5)
    assert [r["verseId"] for r in results] == ["alpha_001", "zeta_002"]
    # Same poet (+4) + matching tinai (+3) + 1 unique shared word "காந்தள்" (+2) = 9.
    assert [r["score"] for r in results] == [9, 9]
    for hit in results:
        assert "Shared words: காந்தள்" in hit["reasons"]
