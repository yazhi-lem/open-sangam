"""Integrity tests for the work-name tables in ``avai.poem_names``.

Two things can silently drift here and neither is caught anywhere else:

* ``CANONICAL_WORK_IDS`` against the corpus on disk — a work added or removed
  without updating the table would leave the resolver accepting a work that has
  no records, or refusing one that does;
* the three Tamil work-name maps — ``poem_names.TAMIL_WORK_ALIASES`` (Tamil ->
  id), ``grounding.POEM_NAMES`` (Tamil -> id) and
  ``citation_validator._POEM_TA`` (id -> Tamil). A name changed in one map only
  would make a reader see one spelling and the citation validator another.

No model call, no network access: everything is a read of the committed tree.
"""

import unicodedata

import pytest

import avai.poem_names as poem_names
from avai import grounding
from avai import citation_validator
from avai.tools.corpus import DATA_TEXTS

ALIASES = dict(poem_names.TAMIL_WORK_ALIASES)


def test_canonical_work_ids_match_the_normalized_corpus():
    """Every canonical id has a normalized corpus directory, and only those."""
    on_disk = {
        path.name
        for path in DATA_TEXTS.iterdir()
        if path.is_dir() and (path / "normalized").is_dir()
    }
    assert set(poem_names.CANONICAL_WORK_IDS) == on_disk


def test_every_alias_targets_a_canonical_work():
    assert set(ALIASES.values()) <= set(poem_names.CANONICAL_WORK_IDS)


def test_no_alias_name_or_id_is_listed_twice():
    assert len(ALIASES) == len(poem_names.TAMIL_WORK_ALIASES), "duplicate Tamil name"
    ids = [work for _, work in poem_names.TAMIL_WORK_ALIASES]
    assert len(ids) == len(set(ids)), "duplicate work id"


def test_tamil_work_names_are_nfc():
    """Composed form only: a decomposed alias would not match the corpus text."""
    for tamil, work in poem_names.TAMIL_WORK_ALIASES:
        assert unicodedata.is_normalized("NFC", tamil), work


def test_the_three_tamil_work_maps_agree():
    """poem_names, grounding and the citation validator cannot disagree.

    This is the drift guard the ``TAMIL_WORK_ALIASES`` comment promises: the same
    Tamil spelling must mean the same work in all three places, in both
    directions.
    """
    grounded = dict(grounding.POEM_NAMES)
    validator = dict(citation_validator._POEM_TA)

    assert grounded == ALIASES, "grounding.POEM_NAMES drifted from poem_names"
    assert validator == {work: tamil for tamil, work in ALIASES.items()}, (
        "citation_validator._POEM_TA drifted from poem_names"
    )


@pytest.mark.parametrize("tamil,work", poem_names.TAMIL_WORK_ALIASES)
def test_resolve_work_round_trips_each_alias(tamil, work):
    assert poem_names.resolve_work(tamil) == work
    assert poem_names.resolve_work(work) == work
