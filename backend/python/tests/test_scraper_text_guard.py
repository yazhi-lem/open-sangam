"""The scrape writers must refuse to replace stored verse text (#180).

A scrape re-reads a live source. When the source disagrees with what the corpus
already holds, the run used to overwrite it silently: `scrape_poem` rewrote
`raw/` and the next `normalize_all` rebuilt the record from it, so a verse
edited by a reviewer — or repaired from a second edition — reverted to whatever
the page said that day. The mullaippattu dry run found four such records, one of
them losing a Project Madurai line outright.

The rule these tests pin:

* a fresh record whose verse text (`sangamTamil` / `lines`) differs from the
  stored one refuses the run, writes nothing, and names every record with a
  short diff;
* `--allow-text-change` is the operator saying they have read that diff;
* a scrape that finds no change still succeeds and stays byte-stable.

Pure local: HTML fixtures, no network, no real corpus. Run from backend/python/:

    pytest tests/test_scraper_text_guard.py
"""

import argparse
import json
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from normalizer import corpus_write
from scraper import scrape_poem

# The real registry entry, so the CLI path (which resolves the poem itself) and
# the direct-call path scrape exactly the same URLs.
POEM = dict(scrape_poem.POEM_BY_ID["mullaippattu"])

# The Project Madurai line that the committed corpus holds for section 15.
PM_LINE = "யின்றுயில் வதியுநற் காணா டுயருழந்து"
# What sangathamizh.com says instead: a lacuna marker plus two words.
SITE_LINE = "........................... காணாள், துயர் உழந்து,"
TAIL = "நெஞ்சை ஆற்றுப்படுத்த, நிறைதபு புலம்பொடு,"


def index_page(section_numbers):
    links = "".join(
        f'<a href="mullaippattu/mullaippattu-முல்லைப்பாட்டு{n:02d}.html">{n:02d}. முல்லை</a>'
        for n in section_numbers
    )
    return f'<html><body><div id="centerContent">{links}</div></body></html>'


def section_page(lines, title="மன்னன் இருப்பிடத்தில் யவனர்", line_range="59 - 63"):
    body = "<br/>".join(lines)
    return f"""<html><body>
      <div class="head-title2"><h1>{title}</h1><h2>{line_range}</h2></div>
      <div id="centerContent">
        <div id="p1">{body}</div>
        <h4>உரை</h4><p>இடையில் கச்சமாகக் கட்டிய உடை.</p>
      </div>
    </body></html>"""


@pytest.fixture
def tree(tmp_path, monkeypatch):
    """Point scrape_poem at a tmp texts root and serve pages from a dict."""
    texts = tmp_path / "texts"
    texts.mkdir()
    monkeypatch.setattr(scrape_poem, "DATA_BASE", texts)
    monkeypatch.setattr(scrape_poem.time, "sleep", lambda _seconds: None)
    return texts


def serve(monkeypatch, pages: dict[str, str]):
    def fake_fetch(url):
        if url not in pages:
            raise AssertionError(f"unexpected fetch: {url}")
        return BeautifulSoup(pages[url], "html.parser")

    monkeypatch.setattr(scrape_poem, "fetch", fake_fetch)


def two_section_poem(monkeypatch, *, second_lines, range_first="59 - 63", range_second="63 - 67"):
    """Serve a two-section poem; only section 02's text is configurable."""
    pages = {
        POEM["index_url"]: index_page([1, 2]),
        "http://www.sangathamizh.com/10paddu/mullaippattu/mullaippattu-முல்லைப்பாட்டு01.html":
            section_page(["மத்திகை வளைஇய மறிந்து வீங்கு செறிவுடை"], line_range=range_first),
        "http://www.sangathamizh.com/10paddu/mullaippattu/mullaippattu-முல்லைப்பாட்டு02.html":
            section_page(second_lines, line_range=range_second),
    }
    serve(monkeypatch, pages)


def write_stored(tree: Path, records: list[dict]) -> Path:
    norm = tree / POEM["id"] / "normalized"
    norm.mkdir(parents=True, exist_ok=True)
    for record in records:
        (norm / f"{record['id']}.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return norm


def stored_section(number, lines, *, line_end=None):
    return {
        "id": f"{POEM['id']}_{number:02d}",
        "poem": POEM["id"],
        "sectionNumber": number,
        "title": "stored",
        "lineStart": 59,
        "lineEnd": line_end if line_end is not None else 59 + len(lines) - 1,
        "tinai": "mullai",
        "sangamTamil": "\n".join(lines),
        "urai": "stored urai",
        "poet": "நப்பூதனார்",
        "verified": False,
        "lines": [
            {"lineNumber": i + 1, "text": text, "words": []}
            for i, text in enumerate(lines)
        ],
    }


def raw_files(tree: Path) -> dict[str, bytes]:
    raw = tree / POEM["id"] / "raw"
    if not raw.exists():
        return {}
    return {p.name: p.read_bytes() for p in sorted(raw.glob("*.json"))}


# --------------------------------------------------------------------------- #
# Refusal
# --------------------------------------------------------------------------- #


def test_a_replaced_verse_line_refuses_the_run_and_writes_nothing(tree, monkeypatch):
    """The mullaippattu _15 case: a Project Madurai line replaced by a site fragment."""
    write_stored(tree, [stored_section(2, [PM_LINE, TAIL])])
    two_section_poem(monkeypatch, second_lines=[SITE_LINE, TAIL])

    with pytest.raises(corpus_write.TextChangeError) as excinfo:
        scrape_poem.scrape_poem(POEM, resume=False)

    message = str(excinfo.value)
    assert "mullaippattu_02" in message
    # The diff has to show both sides, or a reviewer cannot decide anything.
    assert "காணாள்" in message
    assert "யின்றுயில்" in message
    # Refusing means writing nothing at all — not even the section that did not change.
    assert raw_files(tree) == {}


def test_an_inserted_line_refuses_the_run_and_names_the_added_text(tree, monkeypatch):
    """The +1 line case: the site gained a lacuna line the corpus does not have."""
    write_stored(tree, [stored_section(2, ["பகைவர் சுட்டிய படைகொள் நோன் விரல்,"], line_end=59)])
    two_section_poem(
        monkeypatch,
        second_lines=["பகைவர் சுட்டிய படைகொள் நோன் விரல்,", "இன் துயில் வதியுநன்.............."],
    )

    with pytest.raises(corpus_write.TextChangeError) as excinfo:
        scrape_poem.scrape_poem(POEM, resume=False)

    assert "mullaippattu_02" in str(excinfo.value)
    assert "இன் துயில் வதியுநன்" in str(excinfo.value)
    assert raw_files(tree) == {}


def test_the_refusal_lists_every_changed_record_not_just_the_first(tree, monkeypatch):
    write_stored(
        tree,
        [stored_section(1, ["வேறு வரி"]), stored_section(2, ["மற்றுமொரு வரி"])],
    )
    pages = {
        POEM["index_url"]: index_page([1, 2]),
        "http://www.sangathamizh.com/10paddu/mullaippattu/mullaippattu-முல்லைப்பாட்டு01.html":
            section_page(["புதிய வரி"], line_range="1 - 1"),
        "http://www.sangathamizh.com/10paddu/mullaippattu/mullaippattu-முல்லைப்பாட்டு02.html":
            section_page(["இன்னொரு புதிய வரி"], line_range="2 - 2"),
    }
    serve(monkeypatch, pages)

    with pytest.raises(corpus_write.TextChangeError) as excinfo:
        scrape_poem.scrape_poem(POEM, resume=False)

    assert "mullaippattu_01" in str(excinfo.value)
    assert "mullaippattu_02" in str(excinfo.value)
    assert raw_files(tree) == {}


# --------------------------------------------------------------------------- #
# Allowing it, and the no-change path
# --------------------------------------------------------------------------- #


def test_allow_text_change_lets_the_reviewed_diff_through(tree, monkeypatch):
    write_stored(tree, [stored_section(2, [PM_LINE, TAIL])])
    two_section_poem(monkeypatch, second_lines=[SITE_LINE, TAIL])

    scrape_poem.scrape_poem(POEM, resume=False, allow_text_change=True)

    written = raw_files(tree)
    assert len(written) == 2
    second = json.loads(written["section_02.json"].decode("utf-8"))
    assert SITE_LINE in second["sangamTamil"]


def test_an_unchanged_rescrape_succeeds_and_is_byte_stable(tree, monkeypatch):
    write_stored(tree, [stored_section(2, [PM_LINE, TAIL])])
    two_section_poem(monkeypatch, second_lines=[PM_LINE, TAIL])

    scrape_poem.scrape_poem(POEM, resume=False)
    first = raw_files(tree)
    scrape_poem.scrape_poem(POEM, resume=False)
    second = raw_files(tree)

    assert first == second
    assert len(first) == 2


def test_a_new_section_is_not_a_text_change(tree, monkeypatch):
    """Nothing is stored for section 02, so there is no text to contradict."""
    write_stored(tree, [stored_section(1, ["மத்திகை வளைஇய மறிந்து வீங்கு செறிவுடை"])])
    two_section_poem(monkeypatch, second_lines=[SITE_LINE])

    scrape_poem.scrape_poem(POEM, resume=False)

    assert len(raw_files(tree)) == 2


# --------------------------------------------------------------------------- #
# CLI wiring
# --------------------------------------------------------------------------- #


def namespaced(**overrides):
    base = {
        "poem": POEM["id"],
        "no_resume": True,
        "allow_text_change": False,
    }
    base.update(overrides)
    return argparse.Namespace(**base)


def test_cli_exits_2_on_a_text_change(tree, monkeypatch, capsys):
    write_stored(tree, [stored_section(2, [PM_LINE, TAIL])])
    two_section_poem(monkeypatch, second_lines=[SITE_LINE, TAIL])

    code = scrape_poem.main_from_cli(namespaced())

    assert code == 2
    captured = capsys.readouterr()
    assert "mullaippattu_02" in (captured.out + captured.err)
    assert raw_files(tree) == {}


def test_cli_writes_when_allow_text_change_is_passed(tree, monkeypatch):
    write_stored(tree, [stored_section(2, [PM_LINE, TAIL])])
    two_section_poem(monkeypatch, second_lines=[SITE_LINE, TAIL])

    code = scrape_poem.main_from_cli(namespaced(allow_text_change=True))

    assert code == 0
    assert len(raw_files(tree)) == 2


def test_a_refused_scrape_creates_no_raw_directory(tree, monkeypatch):
    """mullaippattu is exactly this case: `normalized/` committed, `raw/` absent.

    "Writes nothing" has to include the directory, or a refused first scrape
    leaves an empty `raw/` behind and the claim in the message is not true.
    """
    write_stored(tree, [stored_section(2, [PM_LINE, TAIL])])
    two_section_poem(monkeypatch, second_lines=[SITE_LINE, TAIL])

    with pytest.raises(corpus_write.TextChangeError):
        scrape_poem.scrape_poem(POEM, resume=False)

    assert not (tree / POEM["id"] / "raw").exists()
