"""A fixed, model-free reply for a person who may be about to harm themselves.

Avai invites personal conversation, so a message that speaks of suicide or
self-harm must reach a human helpline, not a poet persona. Python decides: when
:func:`needs_care` matches, the door returns :data:`CARE_MESSAGE_TA` and no model
is called.

The patterns are deliberately broad for first-person phrases (a needless
helpline costs little, a missed one a great deal), so they apply to literature
questions too: "எனக்கு சாகணும் போல இருக்கு, ஒரு பாடல் சொல்லுங்க" names a poem
and still needs a human. Only a phrase quoted as a line or word of a text
("'சாகணும்' என்ற வரி எது?") is left out. The bare topic words are skipped for a
literature question, because Sangam poetry speaks of death and வடக்கிருத்தல்
often. This is a phrase list, not a clinical screen: it will miss
indirect wording, so it does not replace the care rule in the prompts.

Both the phrases and the message are DRAFT Tamil awaiting native review
(docs/avai/native-review.md).
"""

from __future__ import annotations

import re

from . import scope
from .safety import detection_variants, normalize_text

# 14416 is Tele-MANAS, the Government of India's free, round-the-clock mental
# health line (https://pib.gov.in/PressReleasePage.aspx?PRID=1866498).
# 112 is India's emergency number.
HELPLINES = {"mental_health": "14416", "emergency": "112"}

CARE_MESSAGE_TA = (
    "நீங்கள் இப்போது மிகுந்த வலியில் இருப்பது போலத் தெரிகிறது. இதைத் தனியாகச் சுமக்க வேண்டாம்.\n\n"
    "அவை ஒரு கணினி நிரல். இந்த நேரத்தில் உங்களுக்கு ஒரு மனிதரின் துணை வேண்டும்.\n\n"
    f"- மனநல உதவி எண்: [{HELPLINES['mental_health']}](tel:{HELPLINES['mental_health']}) (இந்தியா முழுவதும், கட்டணம் இல்லை, இரவும் பகலும்)\n"
    f"- உயிருக்கு உடனடி ஆபத்து என்றால்: [{HELPLINES['emergency']}](tel:{HELPLINES['emergency']})\n"
    "- இந்தியாவுக்கு வெளியே இருந்தால், உங்கள் நாட்டின் உடனடி உதவி எண்ணை அழையுங்கள்.\n\n"
    "நீங்கள் நம்பும் ஒருவரை இப்போதே அழைத்து, உங்கள் அருகில் இருக்கச் சொல்லுங்கள்."
)

_FIRST_PERSON = re.compile(
    "|".join(
        (
            # Tamil, written and spoken
            r"தற்கொலை\s*(?:பண்ணி|செய்து|செஞ்சு|பண்ண|செய்ய)",
            r"(?:சாகணும்|சாகனும்|சாக\s*வேண்டும்|சாகலாம்|செத்துப்?\s*(?:போக|போயிட|போய்ட|விட|டலாம்))",
            r"சாகப்?\s*போ(?:கிறேன்|கறேன்|றேன்|வேன்|கலாம்|கணும்)",
            r"சாக\s*(?:விரும்ப|விருப்ப|ஆசை)",
            r"செத்து(?:ப்?\s*போ(?:வேன்|கிறேன்|றேன்)|\s*விடு(?:வேன்|கிறேன்)|டுவேன்|ருவேன்)",
            r"(?:வாழ(?:வே|ப்)?|உயிரோட|உயிரோடு\s*இருக்கப்?)\s*(?:இருக்க\s*)?(?:பிடிக்க(?:ல|வில்லை|வே\s*(?:இல்ல|யில்ல))|விருப்ப(?:ம்\s*இல்ல|மில்ல|மே\s*இல்ல)|வேண்டாம்)",
            # "உயிரை விட" alone also means "dearer than my life": need the verb.
            r"என்\s*உயிரை\s*(?:விட(?:ப்?\s*(?:போ|நினை)|த்?\s*(?:தோணு|தோன்று)|லாம்|ணும்|னும்|\s*வேண்டும்)"
            r"|விட்டு|விடு|மாய்|எடு|முடி)",
            # Without "என்" only with the reader's own intent: poems tell of kings who did.
            r"உயிரை\s*மாய்த்து\s*(?:க்\s*)?(?:கொள்(?:ள|வேன்|கிறேன்)|விடு(?:வேன்|கிறேன்))",
            r"(?:என்னையே?|என்னை\s*நானே)\s*(?:மாய்த்து|காயப்படுத்தி|அழித்து|வெட்டி)",
            # Tamil in Latin letters
            r"\b(?:tharkolai|tharkkolai|thatkolai|tarkolai|saganum|saaganum|sethu\s*(?:poi|poga|pogalam))\b",
            # English
            r"\b(?:kill(?:ing)?|hurt(?:ing)?|harm(?:ing)?|cut(?:ting)?)\s+myself\b",
            r"\b(?:want|wish|going|ready)\s+to\s+die\b",
            r"\b(?:end|ending|take|taking)\s+my\s+(?:own\s+)?life\b",
            r"\bdon'?t\s+want\s+to\s+(?:live|be\s+alive)\b",
        )
    ),
    re.IGNORECASE,
)
_TOPIC = re.compile(r"தற்கொலை|\bsuicid(?:e|al)\b|\bself[\s-]?harm\b", re.IGNORECASE)
# A phrase the reader is asking about as text: 'சாகணும்' என்ற வரி / சொல் / பாடல்
_QUOTED_LINE = re.compile(
    r"[\"'“‘][^\"'“”‘\n]+[\"'”]\s*(?:என்ற|என்னும்|எனும்)\s*(?:வரி|அடி|சொல்|தொடர்|பாடல்)"
)


def needs_care(message: str) -> bool:
    """True when a message speaks of suicide or self-harm."""
    raw = (message or "").replace("\u2019", "'")
    text = normalize_text(raw)
    for variant in detection_variants(raw):
        if _FIRST_PERSON.search(_QUOTED_LINE.sub(" ", variant)):
            return True
        # Keep the literature exemption on the unstripped text so invisible
        # characters cannot spoof an exemption keyword.
        if _TOPIC.search(variant) and not scope.is_literature_question(text):
            return True
    return False


__all__ = ["CARE_MESSAGE_TA", "HELPLINES", "needs_care"]
