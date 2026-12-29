"""Line-level passage retrieval over the Open Sangam corpus.

Pulavar needs passages *with their source ids* so every claim can cite
`<verse_id>:<line>`. The older `search_verses` tool only does whole-query
substring matching, so a natural question ("யாழ் பற்றிய பாடல்கள்") returns
nothing unless the exact phrase occurs.

This module builds an in-memory BM25 index over:
  * every line of every record (field "sangam"), and
  * each record's prose urai and English (fields "urai" / "english").

Design constraints (Sovereignty Rule, Guardrail Pattern):
  * Pure Python, no network, no embeddings API, no foreign model calls.
  * Deterministic: same corpus + query → same ranking.
  * Every passage carries its provenance: verse id, line number in the record,
    whole-poem line number for idyll sections, field, and whether the text is
    an unverified draft (`verified` false, or AI provenance present).

Tamil words are heavily inflected (agglutinative), so each token is indexed
whole and as prefix "stems" of 2 and 3 Tamil grapheme clusters (a consonant
plus its vowel sign or pulli counts as one letter, so a stem never splits
கொ into க + ொ). This is a deliberately simple, explainable baseline; swap in a Tamil morphological
analyser or a locally hosted embedding model later without changing the
passage contract.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from functools import lru_cache
from typing import Any, Optional

from ..poem_names import (
    REFERENCE_REFUSED,
    REFERENCE_RESOLVED,
    resolve_reference,
    resolve_work,
)
from .corpus import (
    _VERSE_INDEX,
    _stored_id_verses,
    _verse_for_stored_id,
    get_verse_by_number,
    normalize_tamil_text,
    numbering_scheme,
)

STEM_GRAPHEMES = (2, 3)
K1 = 1.5
B = 0.75

# A digit run in a query is a verse/section/line locator; see the fallback in
# ``retrieve_passages``.
_LOCATOR_RE = re.compile(r"\d+")

_TOKEN_RE = re.compile(r"[\u0B80-\u0BFFa-zA-Z]+")
# Tamil base letters (vowels, consonants, aytham) and ASCII letters; used to
# distinguish poet colophon lines from trailing hyphen dividers.
_LETTER_RE = re.compile(r"[\u0B83\u0B85-\u0BB9a-zA-Z]")
# Tamil dependent vowel signs, pulli (U+0BCD) and the au length mark (U+0BD7)
# attach to the preceding letter; they never start a grapheme cluster.
_TAMIL_COMBINING = set(range(0x0BBE, 0x0BCE)) | {0x0BD7}


def graphemes(word: str) -> list[str]:
    """Split a word into Tamil grapheme clusters (letters as a reader sees them)."""
    clusters: list[str] = []
    for ch in word:
        if clusters and ord(ch) in _TAMIL_COMBINING:
            clusters[-1] += ch
        else:
            clusters.append(ch)
    return clusters


def tokenize(text: str) -> list[str]:
    """Split Tamil/Latin text into lowercase word tokens plus prefix stems."""
    normalized = normalize_tamil_text(text)
    terms: list[str] = []
    for tok in _TOKEN_RE.findall(normalized):
        tok = tok.lower()
        terms.append(tok)
        letters = graphemes(tok)
        for n in STEM_GRAPHEMES:
            if len(letters) >= n:
                terms.append("~" + "".join(letters[:n]))
    return terms


def _is_draft(verse: dict[str, Any], field: str) -> bool:
    if not verse.get("verified", False):
        return True
    meta_key = {"english": "englishMeta", "urai": "uraiMeta"}.get(field)
    return bool(meta_key and verse.get(meta_key))


def _passages(index: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    passages: list[dict[str, Any]] = []
    for verse_id in sorted(index):
        verse = index[verse_id]
        base = {
            "verse_id": verse_id,
            "poem": verse.get("poem"),
            "poet": verse.get("poet"),
            "tinai": verse.get("tinai"),
        }
        line_start = verse.get("lineStart")
        non_empty_lines = [
            (line, (line.get("text") or "").strip())
            for line in (verse.get("lines") or [])
            if (line.get("text") or "").strip()
        ]
        last_pos = len(non_empty_lines) - 1
        for pos, (line, text) in enumerate(non_empty_lines):
            n = line.get("lineNumber")
            poem_line = (
                line_start + n - 1
                if isinstance(line_start, int) and isinstance(n, int)
                else n
            )
            # Kuṟuntokai/Naṟṟiṇai/Akanāṉūṟu records carry the poet colophon
            # ("- கபிலர்.") as their last non-empty line; it is attribution,
            # not verse. Require a base letter so trailing dividers ("- .",
            # "---------") remain "sangam".
            is_colophon = (
                pos == last_pos
                and text.startswith("-")
                and bool(_LETTER_RE.search(text))
            )
            passages.append(
                {
                    **base,
                    "source_id": f"{verse_id}:{n}",
                    "field": "colophon" if is_colophon else "sangam",
                    "line": n,
                    "poem_line": poem_line,
                    "text": text,
                    "draft": False,  # source text, not a generated layer
                }
            )
        for field in ("urai", "english"):
            text = (verse.get(field) or "").strip()
            if text:
                passages.append(
                    {
                        **base,
                        "source_id": f"{verse_id}:{field}",
                        "field": field,
                        "line": None,
                        "poem_line": None,
                        "text": text,
                        "draft": _is_draft(verse, field),
                    }
                )
    return passages


class BM25Index:
    def __init__(self, passages: list[dict[str, Any]]):
        self.passages = passages
        self.doc_len: list[int] = []
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        for i, p in enumerate(passages):
            counts = Counter(tokenize(p["text"]))
            self.doc_len.append(sum(counts.values()))
            for term, tf in counts.items():
                self.postings[term].append((i, tf))
        n = len(passages)
        self.avgdl = (sum(self.doc_len) / n) if n else 0.0
        self.idf = {
            term: math.log(1 + (n - len(docs) + 0.5) / (len(docs) + 0.5))
            for term, docs in self.postings.items()
        }

    def search(
        self,
        query: str,
        limit: int,
        poem: str | None = None,
        verse_ids: frozenset[str] | set[str] | None = None,
    ) -> list[tuple[float, int]]:
        if verse_ids is not None and not verse_ids:
            return []
        scores: dict[int, float] = defaultdict(float)
        for term in set(tokenize(query)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, tf in self.postings[term]:
                if poem and self.passages[i]["poem"] != poem:
                    continue
                if (
                    verse_ids is not None
                    and self.passages[i]["verse_id"] not in verse_ids
                ):
                    continue
                dl = self.doc_len[i]
                denom = tf + K1 * (1 - B + B * dl / self.avgdl)
                scores[i] += idf * tf * (K1 + 1) / denom
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        return [(score, i) for i, score in ranked[:limit]]


@lru_cache(maxsize=1)
def _default_index() -> BM25Index:
    return BM25Index(_passages(_VERSE_INDEX))


# Optional[...] rather than `str | None`: google-adk 1.18's function-declaration
# parser rejects PEP 604 unions and would fail every agent run.
def retrieve_passages(
    query: str,
    poem: Optional[str] = None,  # noqa: UP045
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Retrieve the corpus passages most relevant to a question, with source ids.

    Use this before answering any question about Sangam poems, poets or
    imagery. Each result is one line of a poem (field "sangam"), a poet
    colophon line (field "colophon"), or a verse's prose
    commentary/translation (field "urai"/"english"), and carries:
    source_id ("<verse_id>:<line>" or "<verse_id>:urai"), verse_id, poem,
    poet, line, poem_line (whole-poem line number for idylls), text, score,
    exact_match, and draft (true for unverified commentary/translation). Cite
    source_id or verse_id for every claim; if nothing relevant is returned, say
    you do not know.

    When the query names a specific poem and number — "புறநானூறு 1-ஆம் பாடல்",
    "Purananuru 1", "மதுரைக்காஞ்சி 5" — or *is* a stored verse id
    ("purananooru_001", "innanarpathu_005"), that record's passages
    come first with ``exact_match: True`` (one slot is reserved for its ``urai``
    when the verse has more passages than ``limit``); BM25 fills the remaining
    slots (``exact_match: False``), de-duplicated by ``source_id``. The number
    is read as a verse number, a section number or a line, whichever the named
    work stores. An explicit line unit ("முல்லைப்பாட்டு 5-ஆம் வரி",
    "Maduraikanchi 5th line", "Kurinjipattu line 5") forces the line reading, so
    the section with the same number is never offered as an exact match. If the
    named work's number does not exist, the result is empty rather than passages
    from a different poem — except for a section/line work whose number could not
    be placed at all, where BM25 is scoped to that work instead with every
    result marked ``exact_match: False``.

    An empty ``poem`` string means "no filter".

    For exact matches ``score`` is a within-call ordering sentinel above that
    call's best BM25 score — not a globally comparable relevance value.

    The exact-match policy matches ``search_verses``'s with one deliberate
    difference: that tool answers an unplaceable locator with nothing, this one
    keeps the ask inside the named work. Do not "unify" that fallback without
    deciding which recall behaviour each tool should have.

    Args:
        query: the user's question or key words, in Tamil or English.
        poem: optional poem id to restrict to, e.g. "maduraikanchi".
        limit: maximum number of passages (1-20). ``limit <= 0`` returns
            nothing, so ask for a positive limit.
    """
    query_normalized = normalize_tamil_text(query)
    if not query_normalized or not query_normalized.strip():
        return []
    limit = int(limit)
    if limit <= 0:
        return []
    limit = min(limit, 20)
    poem = poem or None
    if poem:
        poem = resolve_work(poem) or poem
    index = _default_index()

    exact_passages: list[dict[str, Any]] = []
    fallback_scope: Optional[str] = None
    resolution = resolve_reference(query_normalized)
    if resolution.state == REFERENCE_RESOLVED:
        reference = resolution.reference
        work_id = reference.work_id
        if poem and poem != work_id:
            return []
        verse = get_verse_by_number(work_id, reference.number, reference.scheme)
        if "error" in verse:
            if reference.scheme is None and numbering_scheme(work_id) == "verse":
                # A verse number is the work's canonical index: an absent one is
                # reported as absent, never answered with a neighbouring verse.
                return []
            # A section, or an explicit line, we could not place. The work is
            # known, so keep the ask inside it instead of falling back to another
            # poem, and leave every result marked exact_match: False — a line we
            # could not locate is never answered with a section as if it matched.
            fallback_scope = work_id
        elif [v for v in _stored_id_verses(query_normalized) if v["id"] != verse["id"]]:
            # A stored id for a different verse elsewhere in the query names a
            # second verse, so no one-sided exact match is offered; BM25 fills
            # the answer the way it does for any other multi-verse question.
            exact_passages = []
        else:
            exact_passages = [
                passage
                for passage in index.passages
                if passage["verse_id"] == verse["id"]
            ]
            # Reserve one slot for the commentary when the verse has more
            # passages than the caller asked for: lines alone would drop the
            # urai that explains them. The requested limit is still respected.
            if len(exact_passages) > limit >= 2:
                commentary = [
                    passage for passage in exact_passages if passage["field"] == "urai"
                ]
                if commentary:
                    exact_passages = exact_passages[: limit - 1] + commentary[:1]
    elif resolution.state != REFERENCE_REFUSED:
        # No "<work> <number>" reference, so the query may still *be* a stored
        # id ("innanarpathu_005"). A refusal is left alone: the text names more
        # than one verse, and one of them would be an arbitrary pick.
        stored = _verse_for_stored_id(query_normalized)
        if stored is not None:
            if poem and poem != stored.get("poem"):
                return []
            exact_passages = [
                passage for passage in index.passages if passage["verse_id"] == stored["id"]
            ]
            if len(exact_passages) > limit >= 2:
                commentary = [
                    passage for passage in exact_passages if passage["field"] == "urai"
                ]
                if commentary:
                    exact_passages = exact_passages[: limit - 1] + commentary[:1]

    # The unresolved number is the locator, so it is dropped from the fallback
    # text: "மதுரைக்காஞ்சி 9999 மழை" scopes to the rain lines of Maduraikkanchi.
    search_query = _LOCATOR_RE.sub(" ", query_normalized) if fallback_scope else query_normalized
    scored = index.search(search_query, limit, poem=fallback_scope or poem)
    # A deterministic score above this call's best BM25 hit keeps an exact
    # reference first even for a caller that sorts by score.
    exact_score = round(max((score for score, _ in scored), default=0.0) + 1.0, 4)

    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    for passage in exact_passages:
        if len(results) >= limit:
            break
        results.append({**passage, "score": exact_score, "exact_match": True})
        seen.add(passage["source_id"])
    for score, i in scored:
        if len(results) >= limit:
            break
        passage = index.passages[i]
        if passage["source_id"] in seen:
            continue
        results.append({**passage, "score": round(score, 4), "exact_match": False})
    return results
