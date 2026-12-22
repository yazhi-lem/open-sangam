"""
suvadi.py
---------
சுவடி: small, checkable research leaves on Sangam life and emotions.

    cd backend/python
    python -m knowledge.suvadi collect --next 3 --base-url http://127.0.0.1:8080
    python -m knowledge.suvadi check
    python -m knowledge.suvadi index
    python -m knowledge.suvadi preread <id>

`collect` asks a running Avai one starter question at a time and writes
data/library/suvadi/leaves/<id>.json as a draft. Verse text always comes from
the corpus files, never from the model. `preread` refuses a leaf no person has
reviewed. See docs/library/SUVADI.md.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[3]
HOME = REPO / "data" / "library" / "suvadi"
STARTERS = HOME / "starters.json"
LEAVES = HOME / "leaves"
FRONTEND = REPO / "frontend" / "src" / "data" / "avaiStarters.generated.js"
MAX_LINES = 8
# Verse ids are the only Latin text a Tamil leaf may hold.
LATIN = re.compile(r"[A-Za-z]")
VERSE_ID = re.compile(r"[A-Za-z][A-Za-z0-9-]*_\d{1,4}")
WORD = re.compile(r"[\u0b80-\u0bff]+")


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def corpus_verse(verse_id: str) -> dict | None:
    if not VERSE_ID.fullmatch(verse_id):
        return None
    for path in (REPO / "data" / "texts").glob(f"*/normalized/{verse_id}.json"):
        return load(path)
    return None


def life_nodes(text: str) -> list[str]:
    """Curated emotion/object nodes whose attested word forms occur in ``text``."""
    words, found = set(WORD.findall(text)), []
    for name, field, prefix in (
        ("corpus-entities.json", "entities", "entity"),
        ("corpus-artifacts.json", "artifacts", "artifact"),
    ):
        for row in load(REPO / "data" / "library" / name)[field]:
            if words & {form["form"] for form in row.get("forms", [])}:
                found.append(f"{prefix}:{row['id']}")
    return found


def make_leaf(starter: dict, answer: dict) -> dict:
    """Build a draft leaf from one Avai reply, or raise ValueError saying why not."""
    if answer.get("is_abstained"):
        raise ValueError("Avai abstained")
    body = answer.get("response_text", "").strip()
    if answer.get("question_ta"):
        body = body.split("\n", 1)[1].strip() if "\n" in body else ""
    verses = []
    for verse_id in dict.fromkeys(c["verse_id"] for c in answer.get("citations", [])):
        verse = corpus_verse(verse_id)
        if verse is None:
            continue
        lines = [ln.strip() for ln in (verse.get("sangamTamil") or "").splitlines() if ln.strip()]
        verses.append({"id": verse_id, "tinai": verse.get("tinai"), "lines": lines[:MAX_LINES]})
    nodes = [n for v in verses for n in life_nodes("\n".join(v["lines"]))]
    leaf = {
        "schemaVersion": 1,
        "id": starter["id"],
        "theme": starter["theme"],
        "questionTa": starter["questionTa"],
        "poet": starter["poet"],
        "answerTa": body,
        "verses": verses,
        "graphNodes": list(dict.fromkeys([*starter["graphNodes"], *nodes])),
        "today": starter["today"],
        "model": (answer.get("metadata") or {}).get("model", ""),
        "collectedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "status": "draft",
        "reviewedBy": None,
        "reviewNotes": [],
    }
    problems = leaf_problems(leaf)
    if problems:
        raise ValueError("; ".join(problems))
    return leaf


def leaf_problems(leaf: dict, nodes: set[str] | None = None) -> list[str]:
    problems = []
    if not leaf["answerTa"]:
        problems.append("empty answer")
    if LATIN.search(VERSE_ID.sub("", leaf["answerTa"])):
        problems.append("Latin letters in the answer")
    if not leaf["verses"]:
        problems.append("no verified verse")
    for verse in leaf["verses"]:
        source = corpus_verse(verse["id"])
        text = (source or {}).get("sangamTamil") or ""
        if source is None:
            problems.append(f"unknown verse {verse['id']}")
        elif any(line not in text for line in verse["lines"]):
            problems.append(f"{verse['id']} does not match the corpus")
    if leaf["status"] not in ("draft", "reviewed"):
        problems.append("status must be draft or reviewed")
    if leaf["status"] == "reviewed" and not leaf["reviewedBy"]:
        problems.append("reviewed without a reviewer")
    if leaf["status"] == "reviewed" and leaf.get("reviewNotes"):
        problems.append("reviewed with open review notes")
    if nodes is not None:
        problems += [f"unknown graph node {n}" for n in leaf["graphNodes"] if n not in nodes]
    return problems


def curated_nodes() -> set[str]:
    return {n["id"] for n in load(REPO / "data" / "knowledge" / "graph.json")["nodes"]}


def frontend_module() -> str:
    data = load(STARTERS)
    groups = [
        {
            "id": theme,
            "title": label["ta"],
            "hint": label["hintTa"],
            "topics": [
                {"text": s["questionTa"], "poet": s["poet"]}
                for s in data["starters"]
                if s["theme"] == theme
            ],
        }
        for theme, label in data["themes"].items()
    ]
    body = json.dumps(groups, ensure_ascii=False, indent=2)
    return (
        "// GENERATED by `python -m knowledge.suvadi index` from "
        "data/library/suvadi/starters.json. Do not edit.\n"
        f"export const STARTER_GROUPS = {body}\n"
    )


def collect(args) -> int:
    starters = [s for s in load(STARTERS)["starters"] if not (LEAVES / f"{s['id']}.json").exists()]
    if args.id:
        starters = [s for s in starters if s["id"] == args.id]
    failed = 0
    for starter in starters[: args.next]:
        news = f" இன்றைய செய்தி: {starter['today']['factTa']}" if starter["today"] else ""
        message = (
            f"{starter['questionTa']}{news} பொருத்தமான சங்கப் பாடல்களைக் கருவியால் தேடி, "
            "ஒவ்வொன்றையும் அதன் அடையாளத்துடன் சுட்டி விளக்குங்க."
        )
        try:
            reply = requests.post(
                f"{args.base_url.rstrip('/')}/avai/ask",
                json={"message": message, "pulavar": starter["poet"]},
                timeout=args.timeout,
            )
            reply.raise_for_status()
            leaf = make_leaf(starter, reply.json())
        except (requests.RequestException, ValueError) as exc:
            failed += 1
            print(f"✗ {starter['id']}: {exc}")
            continue
        save(LEAVES / f"{starter['id']}.json", leaf)
        print(f"✓ {starter['id']}: {len(leaf['verses'])} verses, {len(leaf['graphNodes'])} graph links")
    return 1 if failed and failed == len(starters[: args.next]) else 0


def check(_args=None) -> int:
    nodes, bad = curated_nodes(), 0
    for path in sorted(LEAVES.glob("*.json")):
        for problem in leaf_problems(load(path), nodes):
            bad += 1
            print(f"✗ {path.stem}: {problem}")
    if FRONTEND.read_text(encoding="utf-8") != frontend_module():
        bad += 1
        print("✗ frontend starters are stale: run `python -m knowledge.suvadi index`")
    print(f"{len(list(LEAVES.glob('*.json')))} leaves, {bad} problems")
    return 1 if bad else 0


def index(_args=None) -> int:
    FRONTEND.write_text(frontend_module(), encoding="utf-8")
    return 0


def preread_text(leaf: dict, date: str) -> str:
    if leaf["status"] != "reviewed" or not leaf["reviewedBy"] or leaf.get("reviewNotes"):
        raise SystemExit("A person must review this leaf and clear its reviewNotes first.")
    verse = leaf["verses"][0]
    quote = "\n".join(f"> {line}" for line in verse["lines"])
    room = "agam" if leaf["theme"] == "emotion" else "puram"
    return (
        f'---\ntitle: "{leaf["questionTa"]}"\nslug: {leaf["id"]}\ndate: {date}\nroom: {room}\n'
        f'verses: [{verse["id"]}]\nsummary: "{leaf["questionTa"]}"\nminutes: 3\nreviewed: false\n---\n\n'
        f"## பாடல்\n\n{quote}\n\n## பொருள்\n\n{VERSE_ID.sub('', leaf['answerTa']).replace('[]', '')}\n\n"
        f"## இன்று இதை எப்படிப் படிப்பது?\n\n{(leaf['today'] or {}).get('factTa', '')}\n\n"
        f"## அவையில் பேச ஒரு வினா\n\n{leaf['questionTa']}\n"
    )


def preread(args) -> int:
    leaf = load(LEAVES / f"{args.id}.json")
    preread_text(leaf, "")  # refuse before creating a file
    # The existing script owns the three-day rhythm; it picks the date.
    subprocess.run(
        ["npm", "run", "prereads:new", "--", args.id], cwd=REPO / "frontend", check=True
    )
    path = next((REPO / "content" / "avai-prereads").glob(f"*-{args.id}.md"))
    path.write_text(preread_text(leaf, path.name[:10]), encoding="utf-8")
    print(f"{path}: edit it, then `npm run prereads` in frontend/")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    collecting = commands.add_parser("collect")
    collecting.add_argument("--next", type=int, default=3)
    collecting.add_argument("--id")
    collecting.add_argument("--base-url", default="http://127.0.0.1:8080")
    collecting.add_argument("--timeout", type=int, default=120)
    collecting.set_defaults(run=collect)
    commands.add_parser("check").set_defaults(run=check)
    commands.add_parser("index").set_defaults(run=index)
    writing = commands.add_parser("preread")
    writing.add_argument("id")
    writing.set_defaults(run=preread)
    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    raise SystemExit(main())
