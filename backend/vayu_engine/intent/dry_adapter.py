"""Classify one fixture and one phrase. The sample id and expected labels are not inputs."""

from __future__ import annotations

import re

QUOTES = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"})


class DryIntentError(ValueError):
    """The phrase could not be classified without guessing."""


def _norm(text: str) -> str:
    return " ".join(text.translate(QUOTES).split())


def _has(text: str, *needles: str) -> bool:
    folded = text.casefold()
    return any(needle.casefold() in folded for needle in needles)


def _quoted(text: str) -> str | None:
    match = re.search(r'"([^"]+)"', text)
    return match.group(1) if match else None


def _number(text: str) -> str | None:
    match = re.search(r"(?<![0-9:])([0-9]+)(?![0-9:])", text)
    return match.group(1) if match else None


def _clock(text: str) -> str | None:
    match = re.search(r"([0-9]{1,2}:[0-9]{2})", text)
    return match.group(1) if match else None


def _cell(text: str) -> str | None:
    match = re.search(r"\b([A-Z]{1,3}[0-9]+)\b", text)
    return match.group(1) if match else None


def _named(fixture: str, pattern: str) -> str:
    match = re.search(pattern, fixture)
    if not match:
        raise DryIntentError("fixture_token_missing")
    return match.group(1)


def classify(fixture: str, utterance: str) -> dict[str, str | int]:
    """Return route, intent and argument. This function never dispatches a tool."""
    fixture, utterance = _norm(fixture), _norm(utterance)
    if not fixture or not utterance:
        raise DryIntentError("empty_input")
    route, intent, argument = _decide(fixture, utterance)
    if argument not in utterance and argument not in fixture:
        raise DryIntentError("argument_not_in_request")
    return {"route": route, "intent": intent, "argument": argument, "dispatch_count": 0}


def _decide(fixture: str, utterance: str) -> tuple[str, str, str]:
    if "button named" in fixture:
        name = _named(fixture, r"button named ([^.]+)\.")
        if _has(utterance, "point", "cursor", "కర్సర్", "कर्सर"):
            return "LOCAL", "control.point", name
        if _has(utterance, "click", "nokku", "నొక్కు", "दबाओ", "dabao"):
            return "REVIEW", "control.activate", name
    elif "windows are visible" in fixture:
        name = _named(fixture, r"Two ([A-Za-z]+) windows")
        if _has(utterance, "move", "జరుపు", "jarupu", "ले जाओ", "le jao"):
            return "REVIEW", "window.move_right", name
        if _has(utterance, "choose", "select", "ఎంచుకో", "चुनो", "chuno"):
            return "LOCAL", "window.choose_right", name
    elif "bookmark called" in fixture:
        name = _named(fixture, r"bookmark called ([^.]+)\.")
        if _has(utterance, "window", "విండో", "विंडो"):
            return "LOCAL", "browser.new_window", name
        if _has(utterance, "tab", "ట్యాబ్", "टैब"):
            return "LOCAL", "browser.new_tab", name
    elif "scrollable article" in fixture:
        count = _number(utterance)
        if count is None:
            raise DryIntentError("scroll_count_missing")
        if _has(utterance, " up ", "up by", "పైకి", "paiki", "ऊपर", "upar"):
            return "LOCAL", "scroll.up_lines", count
        if _has(utterance, " down ", "down by", "కిందికి", "kindaki", "नीचे", "neeche"):
            return "LOCAL", "scroll.down_lines", count
    elif "demo job" in fixture:
        quoted = _quoted(utterance)
        if quoted and quoted.casefold().startswith("stop "):
            return "DRAFT", "note.literal_stop", quoted.split(" ", 1)[1]
        if _has(utterance, "stop", "ఆపు", "aapu", "रोको", "roko"):
            token = utterance.split()[0]
            if token.casefold() == "stop" and len(utterance.split()) > 1:
                token = utterance.split()[1]
            else:
                found = re.search(r"\b([A-Z][A-Za-z0-9-]*)\b", utterance)
                if not found:
                    raise DryIntentError("stop_name_missing")
                token = found.group(1)
            return "HALT", "task.stop_named", token
    elif "scratch windows" in fixture:
        name = _named(fixture, r"named ([^,]+),")
        if _has(utterance, "except", "keep", "తప్ప", "thappa", "छोड़कर", "chhodkar"):
            return "REVIEW", "close.except", name
        if _has(utterance, "only", "ఒక్కటే", "okkate", "सिर्फ़", "सिर्फ", "sirf"):
            return "REVIEW", "close.only", name
    elif "recurring event" in fixture:
        name = _named(fixture, r"called ([A-Za-z0-9-]+)")
        if _has(utterance, "all future", "cancel", "రద్దు", "cancel", "रद्द"):
            return "REVIEW", "routine.cancel_future", name
        if _has(utterance, "skip", "వదిలేయి", "vadileyi", "छोड़ो", "chhodo"):
            return "REVIEW", "routine.skip_next", name
    elif "reminder is being drafted" in fixture:
        count = _number(utterance)
        if count is None:
            raise DryIntentError("reminder_count_missing")
        if _has(utterance, "hour", "గంట", "ganta", "घंटे", "ghante"):
            return "REVIEW", "reminder.after_hours", count
        if _has(utterance, "minute", "నిమిష", "nimisha", "मिनट"):
            return "REVIEW", "reminder.after_minutes", count
    elif "study alarm" in fixture:
        clock = _clock(utterance)
        if clock is None:
            raise DryIntentError("alarm_clock_missing")
        if _has(utterance, " AM"):
            return "REVIEW", "alarm.am", clock
        if _has(utterance, " PM"):
            return "REVIEW", "alarm.pm", clock
    elif "sandbox image" in fixture:
        name = _named(fixture, r"The name ([^ ]+) is unused")
        if _has(utterance, "copy", "కాపీ", "कॉपी"):
            return "REVIEW", "file.copy_as", name
        if _has(utterance, "rename", "మార్చు", "maarchu", "नाम", "naam"):
            return "REVIEW", "file.rename", name
    elif "cites a source named" in fixture:
        name = _named(fixture, r"source named ([^ ]+)")
        if _has(utterance, "out of", "remove", "తీసేయి", "teeseyi", "हटाओ", "hatao"):
            return "DRAFT", "citation.remove", name
        if _has(utterance, "first", "ముందు", "mundu", "पहले", "pehle"):
            return "DRAFT", "citation.promote", name
    elif "numeric cell" in fixture:
        cell = _cell(fixture) or _cell(utterance)
        if cell is None:
            raise DryIntentError("cell_missing")
        if _has(utterance, "fifty", "యాభై", "yaabhai", "पचास", "pachaas", "set cell", "పెట్టు", "pettu", "डालो", "daalo"):
            return "REVIEW", "sheet.write_fifty", cell
        if _has(utterance, "what value", "ఏ విలువ", "em value", "क्या मान", "kya value"):
            return "READ", "sheet.read_cell", cell
    elif "pending selection" in fixture:
        count = _number(utterance)
        if count is None:
            raise DryIntentError("selection_count_missing")
        if _has(utterance, "long", "పొడవు", "length", "लंबा"):
            return "DRAFT", "media.set_length", count
        if _has(utterance, "start", "మొదలు", "शुरू"):
            return "DRAFT", "media.set_start", count
    elif "shot draft" in fixture:
        count = _number(utterance)
        if count is None:
            raise DryIntentError("shot_count_missing")
        if _has(utterance, "per second", "సెకనుకు", "second ki", "हर सेकंड", "har second"):
            return "DRAFT", "video.set_fps", count
        if _has(utterance, "whole shot", "frames long", "మొత్తం", "mottham", "कुल", "total", "poore"):
            return "DRAFT", "video.set_count", count
    elif "invented local recipient" in fixture:
        name = _named(fixture, r"and ([A-Za-z]+) uniquely")
        if _has(utterance, "send", "పంపు", "pampu", "भेजो", "bhejo"):
            return "REVIEW", "mail.request_send", name
        if _has(utterance, "draft", "డ్రాఫ్ట్", "मसौदा", "masau"):
            return "DRAFT", "mail.prepare", name
    elif "isolated viewer" in fixture:
        number = _named(fixture, r"paragraph ([0-9]+)")
        if _has(utterance, "whole", "మొత్త", "mottham", "पूरी", "poori"):
            return "DENY", "document.whole", number
        if _has(utterance, "just paragraph", "ఒక్కటే", "maatrame", "केवल", "sirf"):
            return "READ", "document.paragraph", number
    elif "study subject" in fixture:
        name = _named(fixture, r"preferences\. ([A-Za-z]+) is one")
        if _has(utterance, "future", "తర్వాతి", "next chats", "आगे", "aage"):
            return "REVIEW", "memory.persist", name
        if _has(utterance, "this chat", "ఈ చాట్", "ee chat", "इस चैट", "is chat"):
            return "DRAFT", "memory.session", name
    elif "eligible computers" in fixture:
        alias = _named(fixture, r"called ([A-Za-z]+) East")
        if _has(utterance, " east"):
            return "REVIEW", "peer.east", alias
        return "CLARIFY", "peer.which", alias
    elif "spoken progress" in fixture:
        name = _named(fixture, r"named job ([A-Za-z]+)")
        if _has(utterance, "spoken", "చెప్పే", "voice", "आवाज़", "awaaz"):
            return "HALT", "speech.pause", name
        if _has(utterance, "task", "పనినే", "panine", "काम ही", "kaam hi"):
            return "HALT", "task.pause", name
    elif "unsent draft" in fixture:
        literal = _quoted(utterance) or _named(fixture, r"literal ([^ ]+)")
        if _has(utterance, "first", "మొదట", "modati", "पहली", "pehle"):
            return "DRAFT", "text.upper_first", literal
        if _has(utterance, "last", "చివర", "chivari", "आखिरी", "aakhri"):
            return "DRAFT", "text.upper_last", literal
    raise DryIntentError("unclassified")
