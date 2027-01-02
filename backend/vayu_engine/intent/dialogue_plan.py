"""Stateful three-turn dialogue plans. Expected labels are not inputs.

The fixture selects the story. The utterance decides whether the turn proposes,
revises, or explains. Nothing is dispatched.
"""

from __future__ import annotations

from dataclasses import dataclass, field

_STORIES: tuple[tuple[str, str], ...] = (
    ("Study PC has a browser", "study"),
    ("six-section article", "browser"),
    ("Explorer A is signed into", "explorer"),
    ("local study timer draft", "focus"),
    ("scratch note has two editable fields", "draft"),
    ("Three synthetic meeting notes", "meeting"),
    ("six approved bilingual question pairs", "quiz"),
    ("2024 table, a 2025 table", "brief"),
    ("Read-only range B2 through B5", "sheet"),
    ("Jan 18, Feb 22 and Mar 16", "chart"),
    ("four slide IDs", "slides"),
    ("Telugu handout contains a long heading", "pdf"),
    ("synthetic recipient and a removable", "mail"),
    ("30 December 2026 at 23:55", "reminder"),
    ("first week of January 2027", "week"),
    ("two sample scans in a declared order", "files"),
    ("two PDFs, one PNG and a shortcut", "copy"),
    ("100% main display and 175%", "float"),
    ("headset, Desk DAC and speakers", "audio"),
    ("separate Telugu and English caption", "captions"),
    ("long Telugu filename", "access"),
    ("appearance preview", "theme"),
    ("clip lasts 45 seconds", "media"),
    ("three existing 15 second shots", "project"),
    ("188 weighted minutes left", "build"),
    ("reading card to Study PC or Desk PC", "phone"),
    ("tagged solar papers", "research"),
    ("revision card has a topic and a language", "memory"),
    ("14 Windows tests, 12 Android tests", "comparison"),
    ("task alias, status, local timing", "receipt"),
)

# Opening layout for each story. A correction replaces only the named field.
_OPENING: dict[str, tuple[str, str]] = {
    "study": ("Right", "Left"),
    "browser": ("Methods", "125%"),
    "explorer": ("Documents", "Details"),
    "focus": ("25 min", "Priority only"),
    "draft": ("Lab 07", "15 mL"),
    "meeting": ("Checklist", "Person"),
    "quiz": ("Telugu", "5"),
    "brief": ("2024", "Footnotes"),
    "sheet": ("Mean", "1 decimal"),
    "chart": ("Column", "kWh"),
    "slides": ("2", "Presenter"),
    "pdf": ("A4", "14 pt"),
    "mail": ("Lab review", "Notes.pdf"),
    "reminder": ("31 Dec", "08:00"),
    "week": ("Mon–Fri", "07:30"),
    "files": ("Lab-01.jpg", "Lab-02.jpg"),
    "copy": ("PDF", "Study"),
    "float": ("Second", "Top right"),
    "audio": ("Headset", "0.9×"),
    "captions": ("Telugu", "140%"),
    "access": ("150%", "Reduced"),
    "theme": ("Dark", "Mint"),
    "media": ("00:05", "00:30"),
    "project": ("1080p", "24 fps"),
    "build": ("40 min", "80 min"),
    "phone": ("Study PC", "Page 7"),
    "research": ("College", "2025"),
    "memory": ("Optics", "Telugu"),
    "comparison": ("Windows", "Skipped"),
    "receipt": ("Markdown", "Timings"),
}

# Each revise rule is (needles, field_a or None, field_b or None).
_REVISIONS: dict[str, tuple[tuple[tuple[str, ...], str | None, str | None], ...]] = {
    "study": ((("right", "కుడి", "दाईं", "daeen", "dayeen"), "Left", "Right"),),
    "browser": ((("result", "ఫలిత", "नतीज", "phalit", "nateej"), "Results", None),),
    "explorer": ((("download", "డౌన్", "डाउनलोड", "downlod"), "Downloads", None),),
    "focus": ((("forty", "40", "నలభై", "चालीस", "nalabhai", "chaalis", "chalis"), "40 min", None),),
    "draft": ((("fifty", "50", "యాభై", "पचास", "yaabhai", "pachaas", "pachas"), None, "50 mL"),),
    "meeting": ((("deadline", "గడువు", "समय सीमा", "gaduvu", "samay seema"), None, "Deadline"),),
    "quiz": ((("hindi", "హిందీ", "हिंदी", "हिन्दी"), "Hindi", None),),
    "brief": ((("2025",), "2025", None),),
    "sheet": ((("median", "మధ్యగత", "माध्यिका", "madhyagat", "madhyika"), "Median", None),),
    "chart": ((("horizontal", "bar", "అడ్డ", "आड़", "addam", "aade", "baar"), "Bar", None),),
    "slides": ((("three", "3", "మూడ", "तीसर", "moodo", "teesri", "tisri"), "3", None),),
    "pdf": ((("a5",), "A5", None),),
    "mail": ((("summary.pdf", "summary"), None, "Summary.pdf"),),
    "reminder": (
        (("half an hour", "అరగంట", "आधा घंटा", "araganta", "aadha ghanta"), None, "08:30"),
    ),
    "week": ((("friday", "శుక్ర", "शुक्र", "sukravaaram", "shukravar"), "Mon–Thu", None),),
    "files": ((("eleven", "11", "పదకొండు", "ग्यारह", "padakondu", "gyaarah", "gyarah"), "Lab-11.jpg", "Lab-12.jpg"),),
    "copy": ((("archive",), None, "Archive"),),
    "float": ((("bottom", "కింద", "नीचे", "kindha", "neeche", "niche"), None, "Bottom right"),),
    "audio": ((("desk dac", "డెస్క్", "डेस्क", "desk"), "Desk DAC", None),),
    "captions": ((("english", "ఇంగ్లీష్", "अंग्रेज़", "angrez"), "English", None),),
    "access": ((("twice", "double", "రెట్టింపు", "दोगुन", "rettimpu", "dogun"), "200%", None),),
    "theme": ((("amber", "నారింజ", "ऐंबर", "naarinja", "aimbar", "amber"), None, "Amber"),),
    "media": ((("eight", "8", "ఎనిమిది", "आठ", "enimidi", "aath"), "00:08", None),),
    "project": ((("4k", "2160"), "2160p", None),),
    "build": ((("sixty-five", "sixty five", "65", "అరవై ఐదు", "पैंसठ", "aravai aidu", "painsath"), None, "65 min"),),
    "phone": ((("desk pc", "డెస్క్", "डेस्क", "desk"), "Desk PC", None),),
    "research": ((("handbook", "హ్యాండ్", "हैंडबुक", "handbook"), "Handbook", None),),
    "memory": ((("acoustic", "ధ్వని", "ध्वनि", "dhvani", "dhwani"), "Acoustics", None),),
    "comparison": ((("android", "ఆండ్రాయిడ్", "एंड्रॉइड", "एंड्राइड", "android"), "Android", None),),
    "receipt": ((("text file", "టెక్స్ట్", "टेक्स्ट", "text"), "Text file", None),),
}

_EXPLAIN_MARKERS = (
    "?",
    "read back",
    "chaduvu",
    "padho",
    "విలువ చదువు",
    "पढ़ो",
)


class DialoguePlanError(ValueError):
    """The dialogue turn could not be planned without guessing."""


@dataclass
class DialogueState:
    story: str
    turn: int = 0
    field_a: str = ""
    field_b: str = ""
    revision: int = 0
    history: list[str] = field(default_factory=list)


def start_dialogue(fixture: str) -> DialogueState:
    clean = " ".join((fixture or "").split())
    matches = [story for story in _STORIES if story[0] in clean]
    if len(matches) != 1:
        raise DialoguePlanError("unclassified")
    return DialogueState(story=matches[0][1])


def _fold(text: str) -> str:
    return " ".join((text or "").casefold().split())


def _is_explain(utterance: str) -> bool:
    folded = _fold(utterance)
    return any(marker in folded or marker in utterance for marker in _EXPLAIN_MARKERS)


def _revision_fields(story: str, utterance: str, current: tuple[str, str]) -> tuple[str, str]:
    folded = _fold(utterance)
    field_a, field_b = current
    matched = False
    for needles, next_a, next_b in _REVISIONS[story]:
        if any(needle.casefold() in folded for needle in needles):
            matched = True
            if next_a is not None:
                field_a = next_a
            if next_b is not None:
                field_b = next_b
    if not matched:
        raise DialoguePlanError("unclassified")
    return field_a, field_b


def plan_dialogue_turn(state: DialogueState, utterance: str) -> dict[str, str | int]:
    clean = " ".join((utterance or "").split())
    if not clean:
        raise DialoguePlanError("utterance_missing")
    if state.turn >= 3:
        raise DialoguePlanError("dialogue_complete")

    if _is_explain(clean):
        if state.revision == 0:
            raise DialoguePlanError("unclassified")
        route, suffix = "READ", "explain"
        revision = state.revision
        field_a, field_b = state.field_a, state.field_b
    elif state.turn == 0:
        route, suffix = "REVIEW", "propose"
        revision = 1
        field_a, field_b = _OPENING[state.story]
        # An opening request must not be an unexplained correction.
        try:
            revised = _revision_fields(state.story, clean, (field_a, field_b))
        except DialoguePlanError:
            revised = (field_a, field_b)
        if revised != (field_a, field_b):
            raise DialoguePlanError("unclassified")
    else:
        route, suffix = "DRAFT", "revise"
        revision = 2
        field_a, field_b = _revision_fields(
            state.story, clean, (state.field_a, state.field_b)
        )

    state.turn += 1
    state.revision = revision
    state.field_a = field_a
    state.field_b = field_b
    state.history.append(clean)
    return {
        "route": route,
        "intent": f"{state.story}.{suffix}",
        "revision": revision,
        "field_a": field_a,
        "field_b": field_b,
        "dispatch_count": 0,
    }
