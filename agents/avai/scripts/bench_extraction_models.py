"""A/B bench for the layer-extraction prompts across models.

Runs the *same* Tamil prompts from `avai/extraction_instructions.py` against
several models on the same verses, then scores each reply with deterministic
checks (schema validity, Tamil purity, glossary grounding, cost, latency) so a
model choice rests on measured output, not vibes.

Quality here is *mechanical*: this cannot tell whether an உரை is good Tamil.
It tells you whether the model obeyed the contract, stayed in Tamil, grounded
its glossary in the verse, and what it cost. A human Tamil reviewer still picks
the winner — this narrows the field to two or three candidates.

Two modes:
  --probe   one tiny call per model to find which are reachable at all
            (a zero-data-retention guardrail rejects a model with HTTP 404).
  --run     the full A/B, writing JSON results.

Examples (from `agents/`):
  python -m avai.scripts.bench_extraction_models --probe --models a,b,c
  python -m avai.scripts.bench_extraction_models --run --numbers 1,2 --out results.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import statistics
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from avai.extraction_instructions import (
    EXTRACTABLE_LAYERS,
    LAYER_SPECS,
    PROMPT_VERSION,
    build_extraction_prompt,
)
from avai.scripts.extract_layers import (
    DEFAULT_POEM,
    load_records,
    parse_numbers,
    validate_payload,
    verse_number,
)
from avai.scripts.openrouter_adapter import OpenRouterAdapter, OpenRouterError, load_env

TAMIL_LETTER_RE = re.compile(r"[\u0B80-\u0BFF]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]{2,}")

# Cheap-first shortlist; the bench drops whatever the guardrail rejects.
DEFAULT_MODELS = (
    "mistralai/mistral-nemo",
    "google/gemma-3-12b-it",
    "mistralai/mistral-small-3.2-24b-instruct",
    "google/gemma-3-27b-it",
    "qwen/qwen3-32b",
    "openai/gpt-4o-mini",
)


def fetch_pricing(api_base: str, api_key: str, timeout: float = 30.0) -> dict[str, dict]:
    """`{model_id: {'prompt': $/token, 'completion': $/token}}` from /models."""
    request = urllib.request.Request(
        f"{api_base.rstrip('/')}/models",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.loads(response.read().decode("utf-8"))
    return {
        item["id"]: item.get("pricing") or {} for item in body.get("data") or []
    }


def tamil_ratio(text: str) -> float:
    tamil = len(TAMIL_LETTER_RE.findall(text))
    latin = len(re.findall(r"[A-Za-z]", text))
    return tamil / (tamil + latin) if tamil + latin else 0.0


def latin_words(text: str) -> int:
    return len(LATIN_WORD_RE.findall(text))


def glossary_grounding(words: list[dict], verse_text: str) -> float:
    """Share of glossary forms that actually occur in the verse."""
    if not words:
        return 0.0
    haystack = re.sub(r"\s+", "", verse_text)
    grounded = 0
    for word in words:
        form = re.sub(r"\s+", "", str(word.get("form") or ""))
        if form and form in haystack:
            grounded += 1
    return grounded / len(words)


def payload_text(layer_id: str, payload: dict) -> str:
    if payload.get("abstain") is True:
        return ""
    if layer_id == "glossary":
        return " ".join(
            f"{w.get('form', '')} {w.get('gloss', '')}" for w in payload.get("words") or []
        )
    if layer_id == "notes":
        return " ".join(
            f"{n.get('title', '')} {n.get('description', '')}"
            for n in payload.get("culturalNotes") or []
        )
    return str(payload.get(LAYER_SPECS[layer_id].output_keys[0]) or "")


def call_cost(pricing: dict, prompt_tokens: int | None, completion_tokens: int | None) -> float:
    if not pricing or prompt_tokens is None or completion_tokens is None:
        return 0.0
    try:
        return float(pricing.get("prompt", 0)) * prompt_tokens + float(
            pricing.get("completion", 0)
        ) * completion_tokens
    except (TypeError, ValueError):
        return 0.0


def probe(models: list[str], api_base: str | None, key_env: str) -> list[dict]:
    results = []
    for model in models:
        adapter = OpenRouterAdapter(
            model=model,
            api_base=api_base,
            api_key=os.getenv(key_env),
            max_retries=1,
        )
        try:
            completion = adapter.complete(
                "Reply with the single word: ok", "ping", max_tokens=8, json_mode=False
            )
            results.append(
                {"model": model, "reachable": True, "latencyMs": completion.latency_ms}
            )
            print(f"  ✓ {model}: reachable ({completion.latency_ms} ms)")
        except OpenRouterError as exc:
            message = str(exc)
            reason = "ZDR guardrail" if "ZDR" in message else message[:120]
            results.append({"model": model, "reachable": False, "error": reason})
            print(f"  ✗ {model}: {reason}")
    return results


def run(
    models: list[str],
    poem: str,
    numbers: list[int],
    layers: list[str],
    root: Path,
    api_base: str | None,
    key_env: str,
    temperature: float,
    max_tokens: int,
    edition_note: bool = False,
) -> dict:
    records = load_records(poem, root)
    selected = [r for r in records if verse_number(r) in numbers]
    if not selected:
        raise SystemExit(f"no verses {numbers} in {poem}")

    api_key = os.getenv(key_env) or ""
    api_base = api_base or os.getenv("OPENROUTER_API_BASE") or "https://openrouter.ai/api/v1"
    if not api_key:
        raise SystemExit(f"{key_env} is not set — export it or add it to agents/avai/.env")
    pricing = fetch_pricing(api_base, api_key)

    report = {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "poem": poem,
        "numbers": numbers,
        "layers": layers,
        "promptVersion": PROMPT_VERSION,
        "temperature": temperature,
        "editionNote": edition_note,
        "models": [],
    }

    for model in models:
        adapter = OpenRouterAdapter(
            model=model, api_base=api_base, api_key=api_key, max_retries=2
        )
        model_row = {"model": model, "pricing": pricing.get(model, {}), "calls": []}
        print(f"\n== {model}")
        for verse in selected:
            verse_text = " ".join(
                str(line.get("text", "")) for line in verse.get("lines") or []
            ) or str(verse.get("sangamTamil") or "")
            for layer_id in layers:
                system, user = build_extraction_prompt(
                    layer_id, verse, edition_note=edition_note
                )
                call = {
                    "verse": verse["id"],
                    "layer": layer_id,
                    "status": "failed",
                }
                try:
                    payload, completion = adapter.complete_json(
                        system,
                        user,
                        required_keys=LAYER_SPECS[layer_id].output_keys,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                except OpenRouterError as exc:
                    call["error"] = str(exc)[:300]
                    print(f"  ✗ {verse['id']} {layer_id}: {call['error'][:90]}")
                    model_row["calls"].append(call)
                    continue

                status, error = validate_payload(layer_id, payload)
                text = payload_text(layer_id, payload)
                call.update(
                    {
                        "status": status,
                        "error": error,
                        "latencyMs": completion.latency_ms,
                        "promptTokens": completion.prompt_tokens,
                        "completionTokens": completion.completion_tokens,
                        "costUsd": round(
                            call_cost(
                                pricing.get(model, {}),
                                completion.prompt_tokens,
                                completion.completion_tokens,
                            ),
                            8,
                        ),
                        "tamilRatio": round(tamil_ratio(text), 3),
                        "latinWords": latin_words(text),
                        "chars": len(text),
                        "value": payload,
                    }
                )
                if layer_id == "glossary":
                    call["glossaryGrounded"] = round(
                        glossary_grounding(payload.get("words") or [], verse_text), 3
                    )
                flag = "✓" if status == "draft" else ("–" if status == "abstained" else "!")
                print(f"  {flag} {verse['id']} {layer_id}: {status} {call['chars']}c"
                      f" tamil {call['tamilRatio']} latin {call['latinWords']}"
                      f" ${call['costUsd']:.6f}")
                model_row["calls"].append(call)

        model_row["summary"] = summarise_model(model_row["calls"])
        report["models"].append(model_row)
    return report


def summarise_model(calls: list[dict]) -> dict:
    drafts = [c for c in calls if c["status"] == "draft"]
    tamil_layers = [c for c in drafts if c["layer"] in ("urai", "notes", "poetics")]
    glossary = [c for c in drafts if c["layer"] == "glossary"]
    return {
        "calls": len(calls),
        "draft": len(drafts),
        "abstained": sum(1 for c in calls if c["status"] == "abstained"),
        "invalid": sum(1 for c in calls if c["status"] == "invalid"),
        "failed": sum(1 for c in calls if c["status"] == "failed"),
        "totalCostUsd": round(sum(c.get("costUsd", 0) for c in calls), 6),
        "meanLatencyMs": int(statistics.mean([c["latencyMs"] for c in drafts])) if drafts else None,
        "meanTamilRatio": round(
            statistics.mean([c["tamilRatio"] for c in tamil_layers]), 3
        ) if tamil_layers else None,
        "meanLatinWords": round(
            statistics.mean([c["latinWords"] for c in tamil_layers]), 1
        ) if tamil_layers else None,
        "glossaryGrounded": round(
            statistics.mean([c["glossaryGrounded"] for c in glossary]), 3
        ) if glossary else None,
    }


def print_table(report: dict) -> None:
    print("\n| model | draft/abst/inv/fail | $ total | ms | tamil | latin | glossary |")
    print("|---|---|---|---|---|---|---|")
    for row in report["models"]:
        s = row["summary"]
        print(
            f"| `{row['model']}` | {s['draft']}/{s['abstained']}/{s['invalid']}/{s['failed']}"
            f" | {s['totalCostUsd']:.6f} | {s['meanLatencyMs']} | {s['meanTamilRatio']}"
            f" | {s['meanLatinWords']} | {s['glossaryGrounded']} |"
        )


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    load_env()

    parser = argparse.ArgumentParser(description="A/B the extraction prompts across models.")
    parser.add_argument("--models", default=",".join(DEFAULT_MODELS))
    parser.add_argument("--poem", default=DEFAULT_POEM)
    parser.add_argument("--numbers", default="1,2")
    parser.add_argument("--layers", default="urai,english,glossary")
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", type=int, default=1500)
    parser.add_argument("--api-base", default=None, help="OpenAI-compatible base URL")
    parser.add_argument("--api-key-env", default="OPENROUTER_API_KEY")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[3]))
    parser.add_argument(
        "--edition-note",
        action="store_true",
        help="add SOURCE_EDITION_NOTE (joined/split words in the source edition)",
    )
    parser.add_argument("--probe", action="store_true", help="one tiny call per model")
    parser.add_argument("--run", action="store_true", help="full A/B run")
    parser.add_argument("--out", default=None, help="write JSON results here")
    args = parser.parse_args(argv)

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    layers = [layer.strip() for layer in args.layers.split(",") if layer.strip()]
    unknown = [layer for layer in layers if layer not in EXTRACTABLE_LAYERS]
    if unknown:
        parser.error(f"not extractable: {unknown}; choose from {list(EXTRACTABLE_LAYERS)}")

    if not args.probe and not args.run:
        parser.error("choose --probe or --run")

    if args.probe:
        results = probe(models, args.api_base, args.api_key_env)
        if args.out:
            Path(args.out).write_text(json.dumps(results, indent=2), encoding="utf-8")
        return 0 if any(r["reachable"] for r in results) else 1

    root = Path(args.root)
    available = [
        n for n in (verse_number(r) for r in load_records(args.poem, root)) if n is not None
    ]
    numbers = parse_numbers(args.numbers, available)
    report = run(
        models,
        args.poem,
        numbers,
        layers,
        root,
        args.api_base,
        args.api_key_env,
        args.temperature,
        args.max_tokens,
        args.edition_note,
    )
    print_table(report)
    if args.out:
        Path(args.out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
