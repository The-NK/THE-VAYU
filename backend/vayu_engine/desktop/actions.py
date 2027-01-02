"""Parse and validate the small set of actions a paired PC may be asked to perform.

There is no free-form command here. Every action has fixed fields, and its
summary is always rebuilt from those fields, so the text a person approves
cannot differ from what the PC receives.
"""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any

from vayu_engine.models.memory import assert_no_credentials
from vayu_engine.safety.policy_engine import ActionProposal

WINDOW_OPS = {
    "focus": "Bring {app} to the front",
    "minimize": "Minimize {app}",
    "maximize": "Maximize {app}",
    "restore": "Restore the {app} window",
    "left": "Move {app} to the left half",
    "right": "Move {app} to the right half",
}
FIELDS = {
    "open_app": {"app"},
    "desktop_window": {"app", "op"},
    "desktop_close": {"app"},
    "desktop_scroll": {"app", "direction", "amount"},
    "desktop_click": {"app", "control"},
    "desktop_type": {"app", "text"},
}
# Never run on a bare "yes": the reply must name the exact approval that was shown.
INPUT_ACTIONS = frozenset({"desktop_click", "desktop_type", "desktop_close", "desktop_place"})

# Looked up without spaces or joiners, because recognisers split and respell these names.
APP_NAMES = {
    "notepad": "Notepad",
    "notpad": "Notepad",
    "notped": "Notepad",
    "notpaid": "Notepad",
    "fileexplorer": "File Explorer",
    "explorer": "File Explorer",
    "calc": "Calculator",
}
INDIC_APP_NAMES = {
    "नोटपैड": "Notepad",
    "कैलकुलेटर": "Calculator",
    "पेंट": "Paint",
    "నోట్ప్యాడ్": "Notepad",
    "కాలిక్యులేటర్": "Calculator",
    "పెయింట్": "Paint",
}
# Misheard spellings of these names score 0.75 or more. Other common app names stay at 0.70 or less.
CLOSE_ENOUGH = 0.75


def _known_app(app: str) -> str | None:
    spelling = re.sub(r"[\s\u200c\u200d]", "", unicodedata.normalize("NFC", app.lower()))
    if spelling in APP_NAMES:
        return APP_NAMES[spelling]
    # Only for Hindi and Telugu script. "Notepad++" must never become "Notepad".
    if any(c.isascii() for c in spelling):
        return None

    def letters(text: str) -> str:
        return "".join(c for c in text if unicodedata.category(c) == "Lo")

    def closeness(name: str) -> float:
        return max(
            SequenceMatcher(None, spelling, name).ratio(),
            SequenceMatcher(None, letters(spelling), letters(name)).ratio(),
        )

    nearest = max(INDIC_APP_NAMES, key=closeness)
    return INDIC_APP_NAMES[nearest] if closeness(nearest) >= CLOSE_ENOUGH else None


def is_desktop(action_type: str) -> bool:
    return action_type in FIELDS


def _line(value: Any, name: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"Provide a {name} of 1 to {limit} characters.")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError(f"The {name} must be a single line of text.")
    return value.strip()


def _app(value: Any) -> str:
    app = _line(value, "app name", 60)
    app = re.sub(r"\s+(?:on|in)\s+(?:my|the)\s+(?:pc|computer|laptop|desktop)$", "", app, flags=re.IGNORECASE)
    app = re.sub(r"^(?:the|my)\s+", "", app, flags=re.IGNORECASE)
    app = re.sub(r"\s+(?:app|application|window)$", "", app, flags=re.IGNORECASE).strip()
    if not app or re.search(r"[\\/:*?\"<>|%$`;=]|\.(?:exe|lnk|bat|cmd|ps1|msi|com|vbs)$", app, re.IGNORECASE):
        raise ValueError("Use the app’s name, not a file, address or command.")
    return _known_app(app) or (app[0].upper() + app[1:])


def build(action_type: str, params: dict[str, Any], raw: str = "") -> ActionProposal:
    """Return a validated proposal whose summary states exactly what will happen."""
    if set(params) - FIELDS[action_type]:
        raise ValueError("Unsupported field for a desktop action.")
    app = _app(params.get("app"))
    clean: dict[str, Any] = {"app": app}
    if action_type == "open_app":
        summary = f"Open {app} on your PC"
    elif action_type == "desktop_close":
        summary = f"Close {app} on your PC"
    elif action_type == "desktop_window":
        clean["op"] = params.get("op")
        if clean["op"] not in WINDOW_OPS:
            raise ValueError("Unsupported window action.")
        summary = WINDOW_OPS[clean["op"]].format(app=app) + " on your PC"
    elif action_type == "desktop_scroll":
        clean["direction"], clean["amount"] = params.get("direction"), params.get("amount", 3)
        if clean["direction"] not in ("up", "down"):
            raise ValueError("Scroll up or down.")
        if type(clean["amount"]) is not int or not 1 <= clean["amount"] <= 20:
            raise ValueError("Scroll between 1 and 20 steps.")
        summary = f"Scroll {clean['direction']} {clean['amount']} steps in {app} on your PC"
    elif action_type == "desktop_click":
        clean["control"] = _line(params.get("control"), "control name", 80)
        summary = f"Click “{clean['control']}” in {app} on your PC"
    else:
        _line(params.get("text"), "text", 1000)
        # Typed exactly as approved, including spaces at either end.
        clean["text"] = params["text"]
        assert_no_credentials(clean["text"])
        summary = f"Type “{clean['text']}” in {app} on your PC"
    return ActionProposal(
        action_type=action_type,
        target_app=app,
        summary=summary,
        raw_utterance=raw,
        parameters=clean,
    )


_QUOTES = "\"'“”‘’"
_KARO = r"(?:karo|kar\s+do|karna|करो|करें|कर\s+दो|చెయ్యి|చేయి|చేయండి|cheyyi|cheyi|chey)"
_SCROLL = r"(?:scroll|स्क्रॉल|స్క్రోల్|స్కోల్)"
_CLICK = rf"(?:(?:click|क्लिक|క్లిక్)\s+{_KARO}|dabao|दबाओ|నొక్కు|నొక్కండి)"
_TYPE = rf"(?:(?:type|टाइप|టైప్)\s+{_KARO}|likho|लिखो|లిఖించు|రాయి|రాయండి)"
_IN = r"(?:\s+(?:mein|me|में|lo)|\s*లో)\s+"
_KO = r"(?:\s+(?:ko|को|ని|ను))?\s+"
_DOWN = {"down", "neeche", "niche", "नीचे", "కిందికి", "కిందకు", "kindiki"}

_PATTERNS: tuple[tuple[str, str], ...] = (
    ("open_app", r"(?:open|launch)\s+(?P<app>.+)"),
    (
        "open_app",
        (rf"(?P<app>.+?){_KO}(?:kholo|khol\s+do|खोलो|खोलें|खोल\s+दो|తెరువు|తెరవండి|"
        rf"(?:open|ओपन|ఓపెన్)\s+{_KARO})"),
    ),
    ("desktop_close", r"(?:close|quit)\s+(?P<app>.+)"),
    (
        "desktop_close",
        rf"(?P<app>.+?){_KO}(?:(?:band|बंद|close|क्लोज़|క్లోజ్)\s+{_KARO}|మూసివేయి|మూసివేయండి)",
    ),
    ("minimize", r"minimi[sz]e\s+(?P<app>.+)"),
    ("minimize", rf"(?P<app>.+?){_KO}(?:minimi[sz]e|मिनिमाइज़|మినిమైజ్)\s+{_KARO}"),
    ("maximize", r"maximi[sz]e\s+(?P<app>.+)"),
    ("maximize", rf"(?P<app>.+?){_KO}(?:maximi[sz]e|मैक्सिमाइज़|మా(?:ర్)?క్?సిమై?జ్)\s+{_KARO}"),
    ("restore", r"(?:restore|unmaximi[sz]e)\s+(?P<app>.+)"),
    ("focus", r"(?:focus|switch\s+to|bring\s+up)\s+(?:on\s+)?(?P<app>.+)"),
    ("side", r"(?:snap|move)\s+(?P<app>.+?)\s+(?:to\s+)?(?:the\s+)?(?P<side>left|right)(?:\s+(?:side|half))?"),
    ("move_unplaced", r"(?:move|reposition)\s+(?P<app>.+)"),
    (
        "desktop_scroll",
        (r"scroll\s+(?P<dir>up|down)(?:\s+(?P<amount>\d{1,2})(?:\s+(?:steps?|times?|lines?))?"
        r"|\s+(?P<size>a\s+little|a\s+lot))?(?:\s+(?:in|on)\s+(?P<app>.+))?"),
    ),
    (
        "desktop_scroll",
        (rf"(?:(?P<app>.+?){_IN})?(?P<dir>up|down|neeche|niche|upar|नीचे|ऊपर|కిందికి|కిందకు|పైకి|kindiki|paiki)"
        rf"\s+{_SCROLL}\s+{_KARO}"),
    ),
    (
        "desktop_click",
        r"(?:click|press|tap)\s+(?:on\s+)?(?:the\s+)?(?P<control>.+?)(?:\s+button)?\s+(?:in|on)\s+(?P<app>[^\"“”]+)",
    ),
    ("desktop_click", rf"(?P<app>.+?){_IN}(?P<control>.+?)(?:\s+(?:par|pe|पर|పై|మీద))?\s+{_CLICK}"),
    ("desktop_type", r"(?:type|write)\s+(?!note\b)(?P<text>.+)\s+(?:in|into)\s+(?P<app>[^\"“”]+)"),
    ("desktop_type", rf"(?P<app>.+?){_IN}{_TYPE}\s+(?P<text>.+)"),
    ("desktop_type", rf"(?P<app>.+?){_IN}(?P<text>.+?)\s+{_TYPE}"),
)
_COMPILED = tuple((kind, re.compile(pattern, re.IGNORECASE)) for kind, pattern in _PATTERNS)


def parse(text: str, ctx: dict[str, Any], raw: str) -> ActionProposal | None:
    """Match one utterance. Returns None when it is not a desktop request."""
    text = text.strip().rstrip("।")
    if not text.endswith(('."', ".”")):
        text = text.rstrip(".")
    for kind, pattern in _COMPILED:
        match = pattern.fullmatch(text)
        if not match:
            continue
        found = match.groupdict()
        action, params = kind, {"app": found["app"] or ctx.get("last_desktop_app")}
        if not params["app"]:
            return ActionProposal(
                action_type="assistant_plan",
                summary=text,
                raw_utterance=raw,
                parameters={"hint": "Say which app to use, for example “scroll down in Notepad”."},
            )
        if kind == "move_unplaced":
            return ActionProposal(
                action_type="assistant_plan",
                summary=text,
                raw_utterance=raw,
                parameters={
                    "hint": (
                        "Say which window to move and where, for example "
                        "“Move Notepad to the left”. Nothing ran."
                    )
                },
            )
        if kind in WINDOW_OPS:
            action, params["op"] = "desktop_window", kind
        elif kind == "side":
            action, params["op"] = "desktop_window", found["side"].lower()
        elif kind == "desktop_scroll":
            params["direction"] = "down" if found["dir"].lower() in _DOWN else "up"
            size = (found.get("size") or "").lower()
            params["amount"] = int(found.get("amount") or (1 if "little" in size else 10 if "lot" in size else 3))
        elif kind == "desktop_click":
            params["control"] = found["control"].strip(_QUOTES)
        elif kind == "desktop_type":
            params["text"] = found["text"].strip(_QUOTES)
        try:
            proposal = build(action, params, raw)
        except ValueError as exc:
            return ActionProposal(
                action_type="assistant_plan",
                summary=text,
                raw_utterance=raw,
                parameters={"hint": str(exc)},
            )
        ctx["last_desktop_app"] = proposal.target_app
        return proposal
    return None
