"""Two windows side by side: what was asked, which windows, and what the person reviews.

The PC reports which windows match as opaque one-use names. Nothing moves until the
person has approved the exact windows and sides. Phrases are matched whole, so a
sentence this module does not fully understand never changes a plan.
"""

from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, ConfigDict, Field, field_validator

from vayu_engine.desktop.actions import _app, parse
from vayu_engine.safety.policy_engine import ActionProposal

LOOK, PLACE, UNPLACE, CHECK = (
    "desktop_look",
    "desktop_place",
    "desktop_unplace",
    "desktop_check",
)
ACTIONS = frozenset({LOOK, PLACE, UNPLACE, CHECK})
SIDES = ("left", "right")
OTHER = {"left": "right", "right": "left"}


class SeenWindow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    window: str = Field(pattern="^[0-9a-f]{32}$")
    target: int = Field(ge=0, le=1)
    app: str = Field(min_length=1, max_length=60)
    where: str = Field(pattern="^(left|right|middle|maximized|minimized)$")
    front: bool = False

    @field_validator("app")
    @classmethod
    def _one_plain_line(cls, app: str) -> str:
        # The name is shown in the approval. Joiners are ordinary letters' glue in Indian scripts.
        if any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") and c not in "\u200c\u200d" for c in app):
            raise ValueError("The app name must be a single line of text.")
        return app


class Seen(BaseModel):
    """What the PC found. Window titles are never included."""

    model_config = ConfigDict(extra="forbid")
    screen: int = Field(ge=1, le=16)
    screens: int = Field(ge=1, le=16)
    windows: list[SeenWindow] = Field(max_length=24)


class Choice(BaseModel):
    window: str
    app: str
    label: str
    where: str = Field(default="", exclude=True)


class Target(BaseModel):
    name: str
    side: str
    chosen: Choice | None = None
    choices: list[Choice] = Field(default_factory=list)


class Layout(BaseModel):
    language: str = "en"
    targets: list[Target]
    screen: int = 1
    screens: int = 1

    def swap(self) -> None:
        for target in self.targets:
            target.side = OTHER[target.side]

    @property
    def open_question(self) -> Target | None:
        return next((t for t in self.targets if t.chosen is None), None)


# --- words ------------------------------------------------------------------

TEXT = {
    "en": {
        "left": "left",
        "right": "right",
        "middle": "middle",
        "maximized": "full screen",
        "minimized": "minimized",
        "front": "in front",
        "depth": "{n} from the front",
        "browser": "browser",
        "notes": "notes",
        "looking": "Looking at your windows. Nothing has moved.",
        "missing": "No {what} window is open on your PC. Open one and ask again. Nothing moved.",
        "choose": "{n} {what} windows are open. Which one?",
        "review": "Move {a} to the {a_side} half and {b} to the {b_side} half{screen}? Other windows stay where they are.",
        "screen": " of screen {n}",
        "answer": "Only {a} and {b} will move. Every other window and your typing position stay where they are.",
        "moved": "Moved {app} to the {side} half.",
        "undoing": "Putting the windows back.",
        "put_back": "Put {app} back where it was.",
        "kept": "You moved {app} after Vayu did. It stays as it is.",
        "replaced": "Replaced by your newer request. Nothing moved.",
        "nothing": "There is no Vayu window move to undo.",
        "not_moved": "{app} was not moved.",
        "stopped": "PC control was turned off on your PC, so the rest didn’t run.",
        "unclear": "That doesn’t point to just one window. Choose one from the list.",
        "asking": "Asking your PC what happened. Nothing will be repeated.",
        "no_answer": "Your PC didn’t answer. {app} may have moved. Check it on the PC.",
        "nothing_yet": "This request hasn’t moved anything. To undo an earlier one, cancel this first.",
    },
    "te": {
        "left": "ఎడమవైపు",
        "right": "కుడివైపు",
        "middle": "మధ్యలో",
        "maximized": "పూర్తి స్క్రీన్",
        "minimized": "మినిమైజ్ అయింది",
        "front": "ముందు ఉంది",
        "depth": "ముందు నుంచి {n}",
        "browser": "బ్రౌజర్",
        "notes": "నోట్స్",
        "looking": "మీ విండోలు చూస్తున్నాను. ఇంకా ఏదీ కదలలేదు.",
        "missing": "మీ PCలో {what} విండో తెరిచి లేదు. తెరిచి మళ్లీ అడగండి. ఏదీ కదలలేదు.",
        "choose": "{n} {what} విండోలు తెరిచి ఉన్నాయి. ఏది కావాలి?",
        "review": "{a}ను {a_side}, {b}ను {b_side} ఉంచాలా{screen}? మిగతా విండోలు అలాగే ఉంటాయి.",
        "screen": " (స్క్రీన్ {n})",
        "answer": "{a}, {b} మాత్రమే కదులుతాయి. మిగతా విండోలు, మీరు టైప్ చేస్తున్న చోటు అలాగే ఉంటాయి.",
        "moved": "{app}ను {side} ఉంచాను.",
        "undoing": "విండోలను మళ్లీ పాత చోట ఉంచుతున్నాను.",
        "put_back": "{app}ను మళ్లీ పాత చోట ఉంచాను.",
        "kept": "తర్వాత మీరే {app}ను కదిపారు. అది అలాగే ఉంటుంది.",
        "replaced": "మీ కొత్త అభ్యర్థన దీని స్థానంలో వచ్చింది. ఏదీ కదలలేదు.",
        "nothing": "వెనక్కి తీసుకోవడానికి Vayu కదిపిన విండోలు లేవు.",
        "not_moved": "{app}ను కదపలేదు.",
        "stopped": "మీ PCలో PC control ఆపారు. అందుకే మిగతాది జరగలేదు.",
        "unclear": "అది ఒకే విండోని సూచించడం లేదు. జాబితా నుంచి ఒకటి ఎంచుకోండి.",
        "asking": "ఏం జరిగిందో మీ PCని అడుగుతున్నాను. ఏదీ మళ్లీ చేయను.",
        "no_answer": "మీ PC నుంచి జవాబు రాలేదు. {app} కదిలి ఉండవచ్చు. PCలో చూడండి.",
        "nothing_yet": "ఈ అభ్యర్థన ఇంకా ఏదీ కదపలేదు. ముందుది వెనక్కి తీసుకోవాలంటే మొదట దీన్ని రద్దు చేయండి.",
    },
    "hi": {
        "left": "बाईं तरफ़",
        "right": "दाईं तरफ़",
        "middle": "बीच में",
        "maximized": "पूरी स्क्रीन",
        "minimized": "मिनिमाइज़",
        "front": "सामने",
        "depth": "आगे से {n}",
        "browser": "ब्राउज़र",
        "notes": "नोट्स",
        "looking": "आपकी विंडो देख रहा हूँ। अभी कुछ नहीं हिला।",
        "missing": "आपके PC पर {what} की कोई विंडो खुली नहीं है। उसे खोलकर फिर कहें। कुछ नहीं हिला।",
        "choose": "{what} की {n} विंडो खुली हैं। कौन सी चाहिए?",
        "review": "{a} को {a_side} और {b} को {b_side} रखूँ{screen}? बाकी विंडो वहीं रहेंगी।",
        "screen": " (स्क्रीन {n})",
        "answer": "सिर्फ़ {a} और {b} हिलेंगी। बाकी विंडो और आपके टाइप करने की जगह वहीं रहेगी।",
        "moved": "{app} को {side} रख दिया।",
        "undoing": "विंडो पहले वाली जगह पर रख रहा हूँ।",
        "put_back": "{app} को पहले वाली जगह पर रख दिया।",
        "kept": "बाद में आपने खुद {app} को हिलाया। वह वहीं रहेगी।",
        "replaced": "आपके नए अनुरोध ने इसकी जगह ले ली। कुछ नहीं हिला।",
        "nothing": "वापस करने के लिए Vayu की हिलाई कोई विंडो नहीं है।",
        "not_moved": "{app} को नहीं हिलाया।",
        "stopped": "आपके PC पर PC control बंद कर दिया गया, इसलिए बाकी काम नहीं हुआ।",
        "unclear": "इससे कोई एक विंडो तय नहीं होती। सूची में से एक चुनें।",
        "asking": "आपके PC से पूछ रहा हूँ कि क्या हुआ। कुछ दोहराया नहीं जाएगा।",
        "no_answer": "आपके PC से जवाब नहीं मिला। {app} हिली हो सकती है। PC पर देखें।",
        "nothing_yet": "इस अनुरोध ने अभी कुछ नहीं हिलाया। पहले वाला वापस करने के लिए पहले इसे रद्द करें।",
    },
}


def language_of(text: str) -> str:
    """The script of the request decides the reply. Romanized speech gets English."""
    for char in text:
        if "\u0c00" <= char <= "\u0c7f":
            return "te"
        if "\u0900" <= char <= "\u097f":
            return "hi"
    return "en"


def say(language: str, key: str, **values: object) -> str:
    return TEXT[language][key].format(**values)


def _plain(text: str) -> str:
    text = re.sub(r"[\u200c\u200d]", "", text)
    text = re.sub(r"[.,!?;:।'’\"“”]+", " ", text.lower())
    return unicodedata.normalize("NFC", " ".join(text.split()))


def _phrases(*patterns: str) -> re.Pattern[str]:
    return re.compile("|".join(unicodedata.normalize("NFC", p) for p in patterns))


_STUDY = _phrases(
    r"(?:please )?(?:set ?up|arrange|prepare) (?:my |a |the )?study (?:space|layout|windows)",
    r"(?:please )?(?:arrange|set ?up) (?:my |the )?windows for (?:my )?stud(?:y|ying)",
    r"(?:చదువు|చదువుకోవడానికి|చదువుకోడానికి|స్టడీ)(?: కోసం)? (?:నా )?విండో(?:లు|లను|స్|స్ని)? (?:సర్దు|సర్దండి|అమర్చు|అమర్చండి|సెట్ (?:చెయ్యి|చేయి|చేయండి))",
    r"(?:study|chaduvu|chaduvukovadaniki)(?: kosam)? (?:naa? )?windows? (?:sardh?u|sardandi|set (?:cheyy?i|chey))",
    r"(?:पढ़ाई|पढ़ने|स्टडी)(?: के लिए)? (?:मेरी )?विंडो(?:ज़|ज|स)? (?:सजाओ|लगाओ|सेट (?:करो|कर दो))",
    r"(?:padhai|padhne|study)(?: ke liye)? (?:meri )?windows? (?:lagao|sajao|set (?:karo|kar do))",
)
_NAMED = re.compile(
    r"(?:put|place|move|keep)\s+(?P<a>.+?)\s+(?:on|to)\s+(?:the\s+)?(?P<side>left|right)(?:\s+(?:side|half))?"
    r"\s*(?:,|and|,\s*and)\s+(?:(?:put|place|move|keep)\s+)?(?P<b>.+?)\s+(?:on|to)\s+(?:the\s+)?(?P<other>left|right)(?:\s+(?:side|half))?",
    re.IGNORECASE,
)
_BESIDE = re.compile(
    r"(?:put|place|arrange|show)\s+(?P<a>.+?)\s+and\s+(?P<b>.+?)\s+side(?:-|\s+)by(?:-|\s+)side", re.IGNORECASE
)
_QUESTION = _phrases(
    r"(?:will|does|do|is) (?:my |the )?(?:editor|essay|document|other windows?|cursor)(?: (?:stay|move|change|stays|moves|safe|moving|staying))(?: (?:where it is|where they are|there|put|the same))?",
    r"what (?:will|is going to|else will) (?:move|change)",
    r"(?:నా )?(?:ఎడిటర్|వ్యాసం|డాక్యుమెంట్|మిగతా విండోలు) (?:అలాగే|అక్కడే) (?:ఉంటుందా|ఉంటాయా)",
    r"(?:naa? )?(?:editor|essay|document) (?:alage|alaage|akkade) untundh?aa?",
    r"(?:मेरा )?(?:एडिटर|निबंध|डॉक्यूमेंट) (?:वहीं|वैसा ही) रहेगा",
    r"(?:mera )?(?:editor|essay|document) (?:wahin?|waisa hi) rahega",
)
_SWAP = _phrases(
    r"(?:please )?(?:swap|switch|flip)(?: (?:them|sides|the sides|the windows|places))?",
    r"(?:రెండూ |రెండింటినీ )?(?:అటూ ఇటూ|అటు ఇటు) మార్చు",
    r"(?:दोनों की )?(?:अदला बदली|जगह बदलो)(?: करो| कर दो)?",
)
_UNDO = _phrases(
    r"(?:please )?(?:undo|undo (?:it|that|this|the layout|the windows)|put (?:them|it|the windows) back)",
    r"(?:undo|అన్డూ|అండూ) (?:cheyy?i|chey|చెయ్యి|చేయి)|(?:మళ్లీ |తిరిగి )?(?:వెనక్కి|పాత చోట) (?:పెట్టు|ఉంచు)",
    r"undo (?:karo|kar do)|अनडू (?:करो|कर दो)|(?:वापस|पहले जैसा) (?:करो|कर दो|रखो)|wapas (?:karo|kar do|rakho)",
)

_TARGET_WORDS = {
    "browser": ("browser", "బ్రౌజర్", "ब्राउज़र", "ब्राउजर"),
    "notes": ("notes", "note", "notepad", "editor", "నోట్స్", "నోట్ప్యాడ్", "नोट्स", "नोटपैड"),
}
_SIDE_WORDS = {
    side: frozenset(unicodedata.normalize("NFC", w) for w in words)
    for side, words in {
    "left": ("left", "edama", "edamavaipu", "ఎడమ", "ఎడమవైపు", "ఎడమపక్క", "बाईं", "बाएं", "बाएँ", "बायीं", "baayi", "bayi", "baayen", "bayen", "baen"),
    "right": ("right", "kudi", "kudivaipu", "కుడి", "కుడివైపు", "కుడిపక్క", "दाईं", "दाएं", "दाएँ", "दायीं", "daayi", "dayi", "daayen", "dayen", "daen"),
    }.items()
}
_NOTES = "|".join(_TARGET_WORDS["notes"])
_BROWSER = "|".join(_TARGET_WORDS["browser"])
_WINDOW = rf"(?:(?:my |the )?(?P<notes>{_NOTES})|(?P<browser>{_BROWSER}))"
# "Choose the one on the right" points at a window. "Notes on the right" says where it should go.
_PICK = {
    side: tuple(
        _phrases(pattern)
        for pattern in (
            rf"(?:please )?(?:choose|select|pick) (?:the )?(?:{_WINDOW} (?:window )?|window |one )(?:that is |that’s )?on the {en}(?: side)?",
            rf"(?:the )?(?:one|window) on the {en}(?: side)?",
            rf"{te}(?:వైపు|పక్క)(?:న్న| ?ఉన్న|లో ఉన్న) (?:{_WINDOW} )?(?:విండో|విండోని|విండోను) (?:ఎంచుకో|ఎంచుకోండి|సెలెక్ట్ (?:చెయ్యి|చేయి|చేయండి))",
            rf"(?:{latin})(?: vaipu| side)?(?: lo)? unna (?:{_WINDOW} )?window (?:ni )?(?:(?:select|choose) (?:cheyy?i|chey)|enchuko)",
            rf"(?:{hi}) (?:तरफ़|तरफ|ओर) (?:की|वाली) (?:{_WINDOW} )?विंडो (?:चुनो|चुनिए|चुनें|सेलेक्ट करो)",
            rf"(?:{latin})(?: side| taraf)? (?:waali|wali|ki) (?:{_WINDOW} )?window (?:chuno|(?:select|choose) karo)",
        )
    )
    for side, en, te, latin, hi in (
        ("left", "left", "ఎడమ", "left|edama|baayi|bayi", "बाईं|बायीं|बाएं|बाएँ"),
        ("right", "right", "కుడి", "right|kudi|daayi|dayi", "दाईं|दायीं|दाएं|दाएँ"),
    )
}
_SELECTED = _phrases(
    r"\bselected\b", r"\bselect chesina\b", r"(?<!\S)ఎంచుకున్న(?!\S)", r"(?<!\S)चुनी हुई(?!\S)", r"\bchuni hui\b"
)
# No word for "not" belongs here. "Not on the right" must stay unrecognized.
_SMALL_WORDS = frozenset(
    unicodedata.normalize(
        "NFC",
        """put place move snap keep make the my on to in at and please instead side half window
        jarupu le jao విండో विंडो ले जाओ
        lo ni nu ki ku pettu unchu vaipu cheyyi chey
        లో ని ను కి కు వైపు పెట్టు పెట్టండి ఉంచు ఉంచండి జరుపు
        mein me ko par pe taraf rakho rakh do karo
        में को पर तरफ़ तरफ रखो रख दो करो""",
    ).split()
)
_ORDINALS = (
    ("1", "one", "first", "the first", "first one", "the first one", "మొదటిది", "ఒకటి", "modatidi", "पहला", "पहली", "एक", "pehla", "pehli"),
    ("2", "two", "second", "the second", "second one", "the second one", "రెండోది", "రెండవది", "రెండు", "rendodi", "दूसरा", "दूसरी", "दो", "doosra", "doosri", "dusra", "dusri"),
    ("3", "three", "third", "the third", "third one", "the third one", "మూడోది", "మూడు", "moododi", "तीसरा", "तीसरी", "तीन", "teesra", "teesri"),
    ("4", "four", "fourth", "the fourth", "fourth one", "నాలుగోది", "నాలుగు", "चौथा", "चौथी", "चार", "chautha", "chauthi"),
)


def _stem(word: str) -> str:
    # Telugu attaches short endings, as in "నోట్స్ని" and "కుడివైపుకు".
    return re.sub(r"(?:ను|ని|కు|కి|లో)$", "", word)


def request(text: str) -> Layout | None:
    """A whole request for two windows, or None."""
    if _STUDY.fullmatch(_plain(text)):
        return Layout(
            language=language_of(text),
            targets=[Target(name="browser", side="right"), Target(name="notes", side="left")],
        )
    line = text.strip().rstrip(".!")
    named = _NAMED.fullmatch(line)
    beside = None if named else _BESIDE.fullmatch(line)
    match = named or beside
    if not match:
        return None
    sides = (
        (named["side"].lower(), named["other"].lower()) if named else SIDES
    )
    names = [_target_name(match["a"]), _target_name(match["b"])]
    if sides[0] == sides[1] or names[0] == names[1]:
        raise ValueError("Name two different windows and give each one its own side.")
    return Layout(targets=[Target(name=n, side=s) for n, s in zip(names, sides, strict=True)])


def _target_name(spoken: str) -> str:
    plain = re.sub(r"^(?:my|the)\s+", "", _plain(spoken))
    # "Notepad" names that app exactly. Only the general words stay general.
    if plain in ("browser", "notes", "editor"):
        return "notes" if plain == "editor" else plain
    return _app(spoken)


def sides_in(text: str, layout: Layout) -> str | None:
    """The side the first target should have after this correction, or None."""
    plain = re.sub(r"^no ", "", _plain(text))
    if _SWAP.fullmatch(plain):
        return OTHER[layout.targets[0].side]
    # A sentence that would move one of these windows on its own changes the plan instead.
    alone = parse(text, {}, text)
    if alone and alone.action_type == "desktop_window" and alone.parameters["op"] in SIDES:
        app, side = alone.parameters["app"], alone.parameters["op"]
        hits = [
            i
            for i, t in enumerate(layout.targets)
            if app in {t.name, *(c.app for c in [t.chosen, *t.choices] if c)}
        ]
        if len(hits) == 1:
            return side if hits[0] == 0 else OTHER[side]
    # "The selected window" means something only once a window was chosen.
    plain, selected = _SELECTED.subn(" ", plain)
    if selected and layout.open_question:
        return None
    names: list[set[str]] = []
    for i, target in enumerate(layout.targets):
        known = {target.name.lower(), *_TARGET_WORDS.get(target.name, ())}
        if target.chosen:
            app = target.chosen.app.lower()
            plain = plain.replace(app, f"#{i}")
            known |= {f"#{i}", app.split()[-1]}
        names.append({unicodedata.normalize("NFC", n) for n in known})
    found: list[tuple[str, int | str]] = []
    for word in plain.split():
        forms = {word, _stem(word)}
        hits = [i for i, known in enumerate(names) if forms & known]
        side = next((s for s, words in _SIDE_WORDS.items() if forms & words), None)
        if len(hits) == 1:
            found.append(("target", hits[0]))
        elif side:
            found.append(("side", side))
        elif not forms & _SMALL_WORDS:
            return None
    kinds = [kind for kind, _ in found]
    if kinds not in (["target", "side"], ["side", "target"], ["target", "side"] * 2, ["side", "target"] * 2):
        return None
    wanted: dict[int, str] = {}
    for pair in zip(found[::2], found[1::2], strict=True):
        values = dict(pair)
        wanted[int(values["target"])] = str(values["side"])
    if len(wanted) == 1:
        [(index, side)] = wanted.items()
        return side if index == 0 else OTHER[side]
    if len(wanted) != len(found) // 2 or wanted[0] == wanted[1]:
        return None
    return wanted[0]


def pick_in(text: str, layout: Layout) -> tuple[bool, Choice | None]:
    """Whether the words point at a window, and which one if exactly one fits."""
    plain = _plain(text)
    asked = layout.open_question
    if asked:
        for words, choice in zip(_ORDINALS, asked.choices, strict=False):
            if plain in {unicodedata.normalize("NFC", w) for w in words}:
                return True, choice
    for side, patterns in _PICK.items():
        match = next((m for p in patterns if (m := p.fullmatch(plain))), None)
        if match is None:
            continue
        said = next((name for name, word in match.groupdict().items() if word), None)
        # Naming no window can only mean the one Vayu is asking about.
        targets = [t for t in layout.targets if t.name == said] if said else [asked] if asked else []
        fits = [
            c for t in targets for c in t.choices if c.where == side and not _taken(layout, t, c.window)
        ]
        return True, fits[0] if len(fits) == 1 else None
    return False, None


def _taken(layout: Layout, target: Target, window: str) -> bool:
    return any(t is not target and t.chosen and t.chosen.window == window for t in layout.targets)


def is_question(text: str) -> bool:
    return bool(_QUESTION.fullmatch(_plain(text)))


def is_undo(text: str) -> bool:
    return bool(_UNDO.fullmatch(_plain(text)))


# --- plan -------------------------------------------------------------------


def look_proposal(layout: Layout, raw: str) -> ActionProposal:
    names = [t.name for t in layout.targets]
    return ActionProposal(
        action_type=LOOK,
        target_app="Windows",
        summary=f"Look for a {names[0]} window and a {names[1]} window on your PC, then show the layout for review",
        raw_utterance=raw,
        parameters={"targets": names},
    )


def place_proposal(target: Target, raw: str, keep: list[str] | None = None) -> ActionProposal:
    assert target.chosen is not None
    parameters = {
        "app": target.chosen.app,
        "window": target.chosen.window,
        "side": target.side,
    }
    if keep:
        parameters["keep"] = keep
    return ActionProposal(
        action_type=PLACE,
        target_app=target.chosen.app,
        summary=f"Move {target.chosen.app} to the {target.side} half on your PC",
        raw_utterance=raw,
        parameters=parameters,
    )


def unplace_proposal(app: str, step_id: str, raw: str) -> ActionProposal:
    return ActionProposal(
        action_type=UNPLACE,
        target_app=app,
        summary=f"Put {app} back where it was on your PC",
        raw_utterance=raw,
        parameters={"app": app, "step": step_id},
    )


def fill(layout: Layout, seen: Seen) -> str | None:
    """Attach what the PC found. Returns the missing target's name if one isn't open."""
    layout.screen, layout.screens = seen.screen, seen.screens
    words = TEXT[layout.language]
    for index, target in enumerate(layout.targets):
        target.chosen = None
        target.choices = [
            Choice(
                window=w.window,
                app=w.app,
                where=w.where,
                label=f"{w.app} · {words[w.where]}" + (f" · {words['front']}" if w.front else ""),
            )
            for w in seen.windows
            if w.target == index
        ]
        # The PC lists windows front to back. Titles stay there, so depth tells twins apart.
        labels = [c.label for c in target.choices]
        for depth, choice in enumerate(target.choices, 1):
            if labels.count(choice.label) > 1:
                choice.label += " · " + say(layout.language, "depth", n=depth)
    return _settle(layout)


def choose(layout: Layout, window: str) -> str | None:
    """Pick one of the windows that were offered. An old list's names no longer match."""
    asked = layout.open_question
    found = next(
        (
            (t, c)
            for t in ([asked] if asked else layout.targets)
            for c in t.choices
            if c.window == window and not _taken(layout, t, window)
        ),
        None,
    )
    if found is None:
        raise ValueError("That choice is no longer available.")
    target, choice = found
    target.chosen = choice
    return _settle(layout)


def _settle(layout: Layout) -> str | None:
    """Take the only window left for a target. One window never fills both sides."""
    for _ in layout.targets:
        taken = {t.chosen.window for t in layout.targets if t.chosen}
        for target in layout.targets:
            if target.chosen is None:
                target.choices = [c for c in target.choices if c.window not in taken]
                if len(target.choices) == 1:
                    target.chosen = target.choices[0]
                    taken.add(target.chosen.window)
    missing = next((t for t in layout.targets if not t.chosen and not t.choices), None)
    return TEXT[layout.language].get(missing.name, missing.name) if missing else None


def prompt(layout: Layout) -> str:
    lang = layout.language
    if target := layout.open_question:
        what = TEXT[lang].get(target.name, target.name)
        return say(lang, "choose", n=len(target.choices), what=what)
    first, second = layout.targets
    assert first.chosen and second.chosen
    return say(
        lang,
        "review",
        a=first.chosen.app,
        a_side=TEXT[lang][first.side],
        b=second.chosen.app,
        b_side=TEXT[lang][second.side],
        screen=say(lang, "screen", n=layout.screen) if layout.screens > 1 else "",
    )


def answer(layout: Layout) -> str:
    names = [t.chosen.app if t.chosen else TEXT[layout.language].get(t.name, t.name) for t in layout.targets]
    return say(layout.language, "answer", a=names[0], b=names[1])
