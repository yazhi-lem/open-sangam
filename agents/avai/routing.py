"""Deterministic intent router for Avai — the single source of truth.

Both doors use this table: ``POST /avai/ask`` (``api/app.py``) and the ADK
agent (``swarm.py``). Keeping the mapping here means REST and ``adk web``
cannot route the same message to different pulavars.

Pure stdlib (``re`` only): importing this module must not pull in a model
client, so the routing tests stay fast and offline.
"""

from __future__ import annotations

import re

# workflow -> pulavar. Owned here; ``health.py`` and ``api/app.py`` re-export
# it so the capability catalogue and the router cannot drift apart.
WORKFLOW_TO_PULAVAR = {
    "qa": "avvaiyar",
    "search": "kapilar",
    "reimagine": "kapilar",
    "scenario": "tholkappiyar",
    "imagery": "paranar",
    "general": "nakkirar",
}

PULAVAR_TO_DEFAULT_WORKFLOW = {
    "avvaiyar": "qa",
    "kapilar": "search",
    "tholkappiyar": "scenario",
    "paranar": "imagery",
    "nakkirar": "general",
    "swarm": "qa",
}

# Ordered rules: (workflow, routing_reason, patterns). The first match wins, so
# order is the precedence — meta/greeting before search, imagery before grammar,
# grammar before qa. Do not reorder without updating tests/test_routing.py.
_ROUTING_RULES: list[tuple[str, str, list[str]]] = [
    (
        "general",
        "greeting_or_meta",
        [
            r"^(hi+|hello|hey|vanakkam|வணக்கம்|நலமா)[!.,?\s]*$",
            r"\b(who are you|what is your workflow|how do you work|your workflow)\b",
            r"(?:^|[^\w])(நீ\s*யார்|யார்\s*நீ|உன்\s*பணி|உன்\s*வேலை|அவை\s*எவ்வாறு\s*செயல்படுகிறது)(?:[^\w]|$)",
            r"\b(vera edhum|pesa mttiya)\b|(?:^|[^\w])(வேற\s*எதுவும்|பேச\s*மாட்டியா)(?:[^\w]|$)",
        ],
    ),
    (
        "search",
        "verse_search_intent",
        [
            r"\b(find|search|look for|discover|list|show)\b.*(?:\b(verse|verses|poem|poems|song|songs)\b|(?:^|[^\w])(பாடல்|பாடல்கள்)(?:[^\w]|$))",
            r"\b(verses|poems|songs)\b.*\b(about|on|for)\b",
            r"(பாடல்களைத்\s*தேடு|பாடல்\s*தேடல்|பாடல்கள்\s*தேடு|தேடித்\s*தருக|கண்டுபிடி)",
            r"(பற்றிய\s*பாடல்கள்|குறித்த\s*பாடல்கள்|பாடல்கள்\s*(?:எவை|யாவை)|வருணிக்கும்.*பாடல்கள்)",
        ],
    ),
    (
        "imagery",
        "imagery_intent",
        [
            # Plain "image" is deliberately absent: "the image of a king" is an
            # ordinary question, not a request for a scene.
            r"\b(draw|paint|illustrate)\b",
            r"\b(generate|create|make)\s+(an?\s+)?(image|picture)\b",
            r"\bpicture\s+of\b",
            r"\b(imagery|metaphors?|similes?|symbolis[mt]\w*)\b",
            r"(?:ஓவியம்|படம்|காட்சி|காட்சியை|காட்சியின்|சித்திரம்)\s*(?:வரை|வரைக|வரையவும்|வரைந்து)|காட்சிப்படுத்து",
            r"(?:உருவகம்|உருவக|உருவகிக்க|உருவகிப்பு|மெய்யுணர்வு)",
        ],
    ),
    (
        "scenario",
        "grammar_scenario_intent",
        [
            r"\b(grammar|meter|prosody|poetics|tholkappiyam|tolkappiyam|rule)\b",
            r"(இலக்கணம்|யாப்பு|தொல்காப்பியம்|சூத்திரம்|அணி)",
        ],
    ),
    (
        "qa",
        "qa_commentary_intent",
        [
            r"\b[a-z]+_\d{2,4}\b",
            r"\b(meaning|explain|commentary|philosoph|significance|tiṇai|tinai)\b",
            r"(பொருள்|விளக்கம்|விளக்குக|கருத்து|தத்துவம்|திணை)",
        ],
    ),
]

DEFAULT_WORKFLOW = "general"
DEFAULT_REASON = "default_convener"

_COMPILED_RULES: list[tuple[str, str, list[re.Pattern[str]]]] = [
    (workflow, reason, [re.compile(p) for p in patterns])
    for workflow, reason, patterns in _ROUTING_RULES
]


def classify_message(message: str) -> tuple[str, str]:
    """Classify a user message into ``(workflow, routing_reason)``.

    Default for greetings, meta questions, and unknown intent is
    ``("general", "default_convener")`` or ``("general", "greeting_or_meta")``.
    """
    msg_lower = message.strip().lower()
    for workflow, reason, patterns in _COMPILED_RULES:
        for pattern in patterns:
            if pattern.search(msg_lower):
                return workflow, reason
    return DEFAULT_WORKFLOW, DEFAULT_REASON


def route_to_pulavar(message: str) -> str:
    """Return the pulavar id a message should go to.

    This is the one call both doors make. It never returns ``swarm`` — the
    peer mesh is an explicit opt-in, not a routing outcome.
    """
    workflow, _ = classify_message(message)
    return WORKFLOW_TO_PULAVAR.get(workflow, "nakkirar")
