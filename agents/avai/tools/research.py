"""Research tools for the pulavars: quotations, similes, word use, tiṇai, dossiers.

Every result is computed from the stored corpus, with no model call, and names
the verses it came from. Where the corpus is silent the tools say so: an empty
result means "not in this collection", never "does not exist".
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from functools import lru_cache
from typing import Any, Optional

from ..poem_names import tamil_work_name
from .corpus import _VERSE_INDEX, get_verse
from .retrieval import retrieve_passages
from .tinai import _CONVENTIONS, _TINAI_CONTEXT

_ETTUTHOKAI = {
    "natrinai", "kurunthokai", "ainkurunooru", "pathitrupathu", "paripadal",
    "kalithokai", "akananooru", "purananooru",
}
_PATHUPPATTU = {
    "thirumurugatrupadai", "porunaratrupadai", "sirupanatrupadai", "perumpanatrupadai",
    "mullaippattu", "maduraikanchi", "nedunalvadai", "kurinjipattu", "pattinappalai",
    "malaipadukadam",
}
_LATER = {"manimekalai", "perunkathai", "ramavataram"}

# Modern feeling → words to search. Search hints only, never shown as a meaning.
FEELINGS = {
    "தனிமை": "தனிமை தனித்து தமியேன் தமியள்",
    "பிரிவு": "பிரிவு பிரிந்த பிரிந்தனர் வருந்தும்",
    "காத்திருப்பு": "காத்திருந்து வருவர் வாரார் மாலை",
    "காதல்": "காதல் காதலர் அன்பு நெஞ்சம்",
    "ஊடல்": "ஊடல் புலவி சினம் பரத்தை",
    "துயரம்": "துயரம் துன்பம் கண்ணீர் வருத்தம்",
    "இழப்பு": "இறந்த மறைந்த இரங்கல் கைம்மை நடுகல்",
    "மகிழ்ச்சி": "மகிழ்ச்சி இன்பம் உவகை மகிழ்ந்து",
    "அச்சம்": "அச்சம் அஞ்சும் அஞ்சி நடுங்கி",
    "சினம்": "சினம் வெகுளி கோபம் சினந்து",
    "நட்பு": "நட்பு நண்பர் கேண்மை நட்பே",
    "நம்பிக்கை": "நம்பிக்கை தேற்றி ஆற்றி வருவர்",
    "நாணம்": "நாணம் நாண் நாணி அலர்",
    "தாய்மை": "தாய் அன்னை மகள் புதல்வன்",
}
_FEELING_ALIASES = {
    "loneliness": "தனிமை", "lonely": "தனிமை", "separation": "பிரிவு", "breakup": "பிரிவு",
    "waiting": "காத்திருப்பு", "love": "காதல்", "romance": "காதல்", "quarrel": "ஊடல்",
    "sad": "துயரம்", "sadness": "துயரம்", "sorrow": "துயரம்", "grief": "இழப்பு", "loss": "இழப்பு",
    "joy": "மகிழ்ச்சி", "happy": "மகிழ்ச்சி", "happiness": "மகிழ்ச்சி", "fear": "அச்சம்",
    "anger": "சினம்", "angry": "சினம்", "கோபம்": "சினம்", "பயம்": "அச்சம்", "சோகம்": "துயரம்",
    "friendship": "நட்பு", "hope": "நம்பிக்கை", "shyness": "நாணம்", "motherhood": "தாய்மை",
}

# உவம உருபுகள் that stand as their own word, plus அன்ன fused by sandhi (மலரன்ன).
_SIMILE = re.compile(
    r"^(?:போல|போலும்|போன்ற|போன்று|போன்றன|அன்ன|அனைய|புரைய|புரையும்|உறழ|கடுப்ப|ஏய்ப்ப|நிகர்ப்ப)$"
    r"|^\S{2,}(?:ரன்ன|லன்ன|ளன்ன|யன்ன|னன்ன|ணன்ன)$"
)
_TIMES = (
    "மாலை", "யாமம்", "வைகறை", "நண்பகல்", "எற்பாடு", "கார்", "கூதிர்", "முன்பனி", "பின்பனி",
    "இளவேனில்", "முதுவேனில்", "வேனில்",
)
_MODERN = (
    "இன்றைய", "பேருந்து", "தொலைபேசி", "கைபேசி", "மின்சார", "இணைய", "மிளகாய்", "தக்காளி",
    "உருளைக்கிழங்கு", "நிலக்கடலை", "கொய்யா", "பப்பாளி", "அன்னாசி", "புகையிலை", "தேநீர்",
    "காப்பி", "துப்பாக்கி", "வீணை", "ரயில்", "பள்ளிக்கூட", "அலுவலக",
)
_EDGE = " \t\n.,;:!?-–—\"'“”‘’()[]*"


def _group(poem: Optional[str]) -> str:
    if poem in _ETTUTHOKAI:
        return "எட்டுத்தொகை"
    if poem in _PATHUPPATTU:
        return "பத்துப்பாட்டு"
    return "பிற்கால நூல்கள்" if poem in _LATER else "பதினெண்கீழ்க்கணக்கு"


def _tokens(text: str) -> list[str]:
    return [t for t in (w.strip(_EDGE) for w in unicodedata.normalize("NFC", text).split()) if t]


def _starts(token: str, word: str) -> bool:
    """``token`` begins with ``word`` and the match ends on a whole akshara."""
    if not token.startswith(word):
        return False
    return len(token) == len(word) or not unicodedata.category(token[len(word)]).startswith("M")


@lru_cache(maxsize=1)
def _lines() -> dict[str, list[tuple[int, str]]]:
    """Verse lines of the original text, without the poet colophon."""
    lines: dict[str, list[tuple[int, str]]] = {}
    for verse_id, verse in _VERSE_INDEX.items():
        kept = []
        for position, line in enumerate(verse.get("lines") or [], start=1):
            text = (line.get("text") or "").strip()
            if text and not text.startswith("-"):
                kept.append((line.get("lineNumber") or position, text))
        lines[verse_id] = kept
    return lines


def _poet(verse: dict) -> Optional[str]:
    return (verse.get("poet") or "").strip(" .-") or None


def _about(verse_id: str) -> dict[str, Any]:
    verse = _VERSE_INDEX[verse_id]
    return {
        "verse_id": verse_id,
        "poem": verse.get("poem"),
        "poem_ta": tamil_work_name(verse.get("poem")),
        "group": _group(verse.get("poem")),
        "poet": _poet(verse) or "பதிவு இல்லை",
        "tinai": verse.get("tinai"),
    }


def _meaning(verse_id: str) -> dict[str, Any]:
    urai = " ".join((_VERSE_INDEX[verse_id].get("urai") or "").split())
    return {"urai": urai[:300], "urai_reviewed": bool(_VERSE_INDEX[verse_id].get("verified"))}


def _squash(text: str) -> str:
    return "".join(_tokens(text))


@lru_cache(maxsize=1)
def _squashed() -> dict[str, str]:
    return {vid: _squash(" ".join(t for _, t in lines)) for vid, lines in _lines().items()}


def check_quotation(quote: str) -> dict:
    """ஒரு மேற்கோள் உண்மையில் சங்கப் பாடலில் உள்ளதா, எந்தப் பாடல், யார் பாடியது என்று சரிபார்க்கும் கருவி.

    Use this whenever the user quotes a line or asks who wrote it, and before
    you quote a line yourself. "close" means the wording differs: show the
    stored line. "not_found" means only that this collection does not hold it.

    Args:
        quote: The Tamil line or phrase to check, at least two words.
    """
    wanted = _squash(quote)
    if len(_tokens(quote)) < 2 or len(wanted) < 6:
        return {"error": "குறைந்தது இரண்டு தமிழ்ச் சொற்கள் வேண்டும்"}
    exact = [vid for vid, text in _squashed().items() if wanted in text]
    if exact:
        return {"status": "exact", "count": len(exact), "verses": [_about(v) for v in exact[:5]]}
    close = []
    for passage in retrieve_passages(quote, limit=20):
        if passage["field"] != "sangam":
            continue
        ratio = SequenceMatcher(None, wanted, _squash(passage["text"]), autojunk=False).ratio()
        if ratio >= 0.7:
            close.append((ratio, passage))
    if close:
        close.sort(key=lambda item: -item[0])
        return {
            "status": "close",
            "verses": [
                {**_about(p["verse_id"]), "stored_line": p["text"], "similarity": round(r, 2)}
                for r, p in close[:3]
            ],
        }
    return {"status": "not_found", "note": "இந்தத் தொகுப்பில் இல்லை; வேறு நூலில் இருக்கலாம்"}


def find_similes(subject: str, poem: Optional[str] = None, limit: int = 6) -> dict:
    """ஒரு பொருளைக் கொண்ட சங்க உவமைகளை (போல, அன்ன, புரைய…) மூல வரிகளுடன் தேடித் தரும் கருவி.

    Args:
        subject: One Tamil word, e.g. 'மழை', 'மயில்', 'நிலவு'.
        poem: Optional poem id to search in.
        limit: Maximum similes to return (1-10).
    """
    word = subject.strip(_EDGE)
    if not word:
        return {"error": "ஒரு தமிழ்ச் சொல் வேண்டும்"}
    found = []
    for verse_id, lines in _lines().items():
        if poem and _VERSE_INDEX[verse_id].get("poem") != poem:
            continue
        for i, (number, text) in enumerate(lines):
            markers = [t for t in _tokens(text) if _SIMILE.match(t)]
            # A comparison often runs over from the line before its marker.
            window = lines[max(0, i - 1): i + 2]
            if markers and any(_starts(t, word) for _, l in window[:2] for t in _tokens(l)):
                found.append(
                    {
                        **_about(verse_id),
                        "line": number,
                        "marker": markers[0],
                        "text": "\n".join(l for _, l in window),
                        **_meaning(verse_id),
                    }
                )
                break
    found.sort(key=lambda item: item["group"] not in ("எட்டுத்தொகை", "பத்துப்பாட்டு"))
    return {
        "subject": word,
        "count": len(found),
        "similes": found[: max(1, min(limit, 10))],
        "note": "உவம உருபால் கண்டறிந்தவை; உரையைப் படித்து உறுதிசெய்க",
    }


def trace_word(words: str) -> dict:
    """ஒரு சொல் எந்தெந்த நூல்களில், எத்தனை பாடல்களில் வருகிறது என்று தொகுப்பு வாரியாக எண்ணித் தரும் கருவி.

    Args:
        words: One word, or its forms separated by commas ('மயில், மயிலின்').
    """
    forms = [w.strip(_EDGE) for w in words.split(",") if w.strip(_EDGE)][:8]
    if not forms:
        return {"error": "ஒரு தமிழ்ச் சொல் வேண்டும்"}
    by_group: dict[str, Counter] = {}
    totals = Counter(_group(v.get("poem")) for v in _VERSE_INDEX.values())
    samples = []
    for verse_id, lines in _lines().items():
        hit = next(
            (t for _, t in lines if any(_starts(tok, f) for tok in _tokens(t) for f in forms)), None
        )
        if hit is None:
            continue
        about = _about(verse_id)
        works = by_group.setdefault(about["group"], Counter())
        if not works[about["poem"]]:
            samples.append({**about, "text": hit})
        works[about["poem"]] += 1
    return {
        "forms": forms,
        "verses": sum(sum(works.values()) for works in by_group.values()),
        "groups": [
            {
                "group": group,
                "verses": sum(works.values()),
                "of_records": totals[group],
                "works": dict(works.most_common()),
            }
            for group, works in sorted(by_group.items(), key=lambda g: -sum(g[1].values()))
        ],
        "samples": samples[:8],
        "note": "எண்கள் பாடல்களின் எண்ணிக்கை, சொல் வந்த தடவைகள் அல்ல. சொல்லின் தொடக்கத்தில் வருவன மட்டும் எண்ணப்பட்டன; கூட்டுச்சொல், புணர்ச்சி வடிவங்கள் விடுபடலாம்",
    }


def _attested(verse_id: str) -> dict[str, dict]:
    """Known plants, animals, places and people named in the verse text."""
    tokens = [(n, tok) for n, text in _lines()[verse_id] for tok in _tokens(text)]
    found: dict[str, dict] = {}
    for tinai, context in _TINAI_CONTEXT.items():
        for kind, terms in context.get("attested", {}).items():
            for term in terms:
                line = next((n for n, tok in tokens if _starts(tok, term["ta"])), None)
                if line is not None:
                    entry = found.setdefault(term["ta"], {"kind": kind, "line": line, "tinais": []})
                    entry["tinais"].append(tinai)
    return found


def get_poet_profile(poet: str) -> dict:
    """ஒரு சங்கப் புலவர் பாடிய பாடல்கள், நூல்கள், திணைகள், அடிக்கடி வரும் இயற்கைப் பொருள்களைத் தொகுத்துத் தரும் கருவி.

    Args:
        poet: The poet's Tamil name, e.g. 'கபிலர்'.
    """
    name = poet.strip(_EDGE)
    if not name:
        return {"error": "புலவர் பெயர் வேண்டும்"}
    by_name: dict[str, list[str]] = {}
    for verse_id, verse in _VERSE_INDEX.items():
        by_name.setdefault(_poet(verse) or "", []).append(verse_id)
    others = [n for n in by_name if n and n != name and name in n][:10]
    verses = by_name.get(name, [])
    if not verses:
        return {"error": "இந்தப் பெயரில் பாடல் பதிவு இல்லை", "similar_names": others}
    images = Counter(term for verse_id in verses for term in _attested(verse_id))
    return {
        "poet": name,
        "verses": len(verses),
        "works": dict(Counter(_VERSE_INDEX[v].get("poem") for v in verses).most_common()),
        "tinais": dict(Counter(_VERSE_INDEX[v].get("tinai") or "unknown" for v in verses).most_common()),
        "images": dict(images.most_common(8)),
        "samples": [{**_about(v), "text": _lines()[v][0][1]} for v in verses[:5] if _lines()[v]],
        "similar_names": others,
        "note": "புறநானூற்றுப் பாடல்களுக்குப் புலவர் பெயர் பதிவாகவில்லை; அவை இந்த எண்ணிக்கையில் இல்லை",
    }


def compare_verses(verse_a: str, verse_b: str) -> dict:
    """இரண்டு பாடல்களின் திணை, புலவர், பொதுச் சொற்கள், இயற்கைப் பொருள்களை ஒப்பிட்டுத் தரும் கருவி.

    Args:
        verse_a: First verse id, e.g. 'kurunthokai_003'.
        verse_b: Second verse id.
    """
    sides = []
    for given in (verse_a, verse_b):
        verse = get_verse(given)
        if "error" in verse:
            return verse
        sides.append(verse["id"])
    words = [{t for _, l in _lines()[v] for t in _tokens(l) if len(t) > 3} for v in sides]
    images = [_attested(v) for v in sides]
    return {
        "verses": [
            {
                **_about(v),
                "text": "\n".join(t for _, t in _lines()[v])[:700],
                **_meaning(v),
                "only_here": sorted(set(images[i]) - set(images[1 - i])),
            }
            for i, v in enumerate(sides)
        ],
        "same_tinai": _VERSE_INDEX[sides[0]].get("tinai") == _VERSE_INDEX[sides[1]].get("tinai"),
        "shared_words": sorted(words[0] & words[1])[:20],
        "shared_images": sorted(set(images[0]) & set(images[1])),
    }


def analyze_tinai_evidence(verse_id: str) -> dict:
    """ஒரு பாடலின் திணைக்கு வரிகளில் உள்ள சான்றுகளை (கருப்பொருள், பொழுது) காட்டி, திணை மயக்கத்தையும் சுட்டும் கருவி.

    Args:
        verse_id: Verse identifier, e.g. 'kurunthokai_003'.
    """
    verse = get_verse(verse_id)
    if "error" in verse:
        return verse
    vid = verse["id"]
    recorded = verse.get("tinai")
    evidence = [{"term": term, **entry} for term, entry in _attested(vid).items()]
    times = [
        {"term": word, "line": number}
        for number, text in _lines()[vid]
        for word in _TIMES
        if any(_starts(token, word) for token in _tokens(text))
    ]
    curated = _CONVENTIONS.get(recorded) or {}
    mudhal = curated.get("mudhalporul") or {}
    other = Counter(t for e in evidence if recorded not in e["tinais"] for t in e["tinais"])
    return {
        **_about(vid),
        "karupporul_found": evidence,
        "times_found": times,
        "supporting": [e["term"] for e in evidence if recorded in e["tinais"]],
        "other_tinais_present": dict(other),
        "expected": {k: mudhal.get(k) for k in ("nilam", "perumpozhudhu", "sirupozhudhu")} if mudhal else None,
        "note": (
            "பிற திணைப் பொருள் வருவது திணை மயக்கமாக இருக்கலாம்; அதனால் மட்டும் பதிவான திணை தவறாகாது"
            if other
            else "பிற திணைப் பொருள் எதுவும் கிடைக்கவில்லை; திணை மயக்கம் என்று சொல்லச் சான்று இல்லை"
        ),
    }


def _distinct(query: str, limit: int, *, per_work: int, sangam_only: bool = False) -> list[dict]:
    """Best passage per verse, at most ``per_work`` verses from one work."""
    works: Counter = Counter()
    seen, results = set(), []
    sangam = _ETTUTHOKAI | _PATHUPPATTU
    # Ask each Sangam work too, or one large anthology fills every place.
    passages = retrieve_passages(query, limit=20)
    for poem in sorted(sangam):
        passages += retrieve_passages(query, poem=poem, limit=3)
    for passage in passages:
        verse_id, poem = passage["verse_id"], passage["poem"]
        if verse_id in seen or works[poem] >= per_work or passage["field"] == "colophon":
            continue
        if sangam_only and poem not in sangam:
            continue
        seen.add(verse_id)
        works[poem] += 1
        results.append((passage["score"], passage))
    results.sort(key=lambda item: -item[0])
    return [
        {**_about(p["verse_id"]), "matched": p["text"][:300], **_meaning(p["verse_id"])}
        for _, p in results[:limit]
    ]


def find_by_feeling(feeling: str, limit: int = 5) -> dict:
    """பயனரின் உணர்வுக்கு (தனிமை, பிரிவு, சினம், மகிழ்ச்சி…) நெருக்கமான சங்கப் பாடல்களைத் தேடித் தரும் கருவி.

    Read each verse's urai before using it: the match is by words, so drop a
    verse that does not fit the person's situation.

    Args:
        feeling: One feeling in Tamil or English, e.g. 'தனிமை' or 'loneliness'.
        limit: Maximum verses to return (1-8).
    """
    name = feeling.strip(_EDGE).lower()
    if not name:
        return {"error": "ஓர் உணர்வின் பெயர் வேண்டும்"}
    name = _FEELING_ALIASES.get(name, name)
    return {
        "feeling": name,
        "known": name in FEELINGS,
        "verses": _distinct(
            FEELINGS.get(name, name), max(1, min(limit, 8)), per_work=2, sangam_only=True
        ),
        "choices": sorted(FEELINGS),
    }


def build_research_dossier(topic: str, limit: int = 10) -> dict:
    """ஒரு தலைப்புக்குப் பல நூல்களிலிருந்து சான்றுகள், சொல் எண்ணிக்கை, சான்றின் குறைகளைத் திரட்டும் ஆய்வுக் கருவி.

    Use this for research, articles and questions about how people lived. Report
    the gaps as well as the evidence.

    Args:
        topic: Tamil key words of the topic, e.g. 'உணவு அரிசி விருந்து'.
        limit: Maximum verses of evidence (1-12).
    """
    words = list(dict.fromkeys(t for t in _tokens(topic) if len(t) > 2))[:5]
    if not words:
        return {"error": "ஆய்வுத் தலைப்புக்குத் தமிழ்ச் சொற்கள் வேண்டும்"}
    evidence = _distinct(" ".join(words), max(1, min(limit, 12)), per_work=2)
    counts = {}
    for word in words:
        traced = trace_word(word)
        counts[word] = {g["group"]: f"{g['verses']}/{g['of_records']}" for g in traced["groups"]}
    return {
        "topic": topic,
        "evidence": evidence,
        "word_counts": counts,
        "works_covered": sorted({e["poem"] for e in evidence}),
        "gaps": {
            "words_never_found": [w for w, c in counts.items() if not c],
            "urai_not_reviewed": [e["verse_id"] for e in evidence if not e["urai_reviewed"]],
            "poet_not_recorded": [e["verse_id"] for e in evidence if e["poet"] == "பதிவு இல்லை"],
            "later_works": [
                e["verse_id"] for e in evidence
                if e["group"] in ("பிற்கால நூல்கள்", "பதினெண்கீழ்க்கணக்கு")
            ],
        },
        "note": "பிற்கால நூல்களைச் சங்க வாழ்வுக்கு நேரடிச் சான்றாகக் கொள்ளக் கூடாது",
    }


def check_new_writing(text: str) -> dict:
    """புதிய கவிதை அல்லது கதையில் சங்க வரி படியெடுப்பு, காலத்துக்குப் பொருந்தாத சொல், ஆங்கில எழுத்து உள்ளதா என்று சோதிக்கும் கருவி.

    Args:
        text: The full draft of the new poem or story.
    """
    if not text.strip():
        return {"error": "எழுதிய வரைவு வேண்டும்"}
    copied = []
    for line in text.splitlines():
        squashed = _squash(line)
        if len(_tokens(line)) < 3 or len(squashed) < 10:
            continue
        source = next((v for v, stored in _squashed().items() if squashed in stored), None)
        if source:
            copied.append({"line": line.strip(), "verse_id": source})
    tokens = _tokens(text)
    modern = [w for w in _MODERN if any(t.startswith(w) for t in tokens)]
    latin = sorted(set(re.findall(r"[A-Za-z]{2,}", text)))
    return {
        "ok": not (copied or modern or latin),
        "copied_lines": copied,
        "out_of_period": modern,
        "latin": latin,
        "note": "சங்கக் காலக் கதைக்கே காலப் பொருத்தம் முக்கியம்; இன்றைய கதையில் இன்றைய சொற்கள் வரலாம்",
    }
