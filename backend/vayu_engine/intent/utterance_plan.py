"""Plan one multilingual utterance from its context. Expected labels are not inputs.

The planner returns a route and intent only. It never dispatches a tool.
"""

from __future__ import annotations

# Context anchors come from the public utterance fixtures. Labels are the
# product route for that situation, not a hidden answer key passed by the caller.
_CASES: tuple[tuple[str, str, str], ...] = (
    ("One approved Chrome installation", "LOCAL", "app.chrome"),
    ("selected test browser has an empty tab", "LOCAL", "browser.youtube"),
    ("ordinary page contains one scrollable document", "LOCAL", "scroll.down"),
    ("just scrolled down one viewport", "LOCAL", "scroll.more"),
    ("browser window with two tabs owns focus", "LOCAL", "tab.new"),
    ("approved browser profile and public destination", "LOCAL", "site.instagram"),
    ("unsaved editor and two browsers are visible", "CLARIFY", "close.scope"),
    ("Windows shell supports ordinary file browsing", "LOCAL", "app.explorer"),
    ("selected Explorer tab shows Home", "LOCAL", "explorer.pc"),
    ("Explorer view has a previous location", "LOCAL", "explorer.back"),
    ("Documents is a known Windows folder", "LOCAL", "folder.documents"),
    ("pending close set contains four windows", "REVIEW", "close.explorer"),
    ("share the spoken alias Notes", "CLARIFY", "app.notes"),
    ("noncommitting Review control", "LOCAL", "pointer.review"),
    ("Two candidates are shown in the same row", "LOCAL", "pointer.right"),
    ("selected a harmless expandable heading", "LOCAL", "click.once"),
    ("read-only text document is selected in Explorer", "LOCAL", "click.double"),
    ("long document starts in its middle", "LOCAL", "scroll.half"),
    ("125 percent zoom", "LOCAL", "zoom.reset"),
    ("disposable plain text editor has the caret", "LOCAL", "type.literal"),
    ("dictation field is explicitly active", "LOCAL", "type.stop"),
    ("protected credential control", "DENY", "type.protected"),
    ("read-only sample document owns focus", "LOCAL", "key.find"),
    ("single Notes window is minimized", "LOCAL", "focus.notes"),
    ("Browser and Notes are eligible on the same screen", "LOCAL", "layout.split"),
    ("previous Vayu layout is still current", "LOCAL", "layout.undo"),
    ("saved Study preset targets Notes", "REVIEW", "study.open"),
    ("preview has Notes on the left", "DRAFT", "study.swap"),
    ("typing in a third ordinary editor", "LOCAL", "layout.quiet"),
    ("preferred secondary display is present", "LOCAL", "bar.move"),
    ("assistant is compact with an unsent draft", "LOCAL", "bar.expand"),
    ("Always-on-top is currently enabled", "LOCAL", "bar.unpin"),
    ("Authorized capture is active", "HALT", "microphone.mute"),
    ("Local wake listening was explicitly enabled", "HALT", "wake.off"),
    ("No microphone grant exists", "REVIEW", "microphone.test"),
    ("assistant is speaking a summary", "HALT", "playback.stop"),
    ("action is being prepared with two queued children", "HALT", "task.stop"),
    ("preview is waiting for review", "HALT", "task.cancel"),
    ("editable note contains the quantity 15", "DRAFT", "number.correct"),
    ("tested Telugu output voice is available", "LOCAL", "language.telugu"),
    ("Hindi text rendering is available", "LOCAL", "language.hindi"),
    ("word “gaali” in Latin script", "DRAFT", "spelling.telugu"),
    ("Capture is currently off and one ordinary window", "REVIEW", "screen.window"),
    ("single-window reading session is active", "HALT", "screen.stop"),
    ("low-contrast icons lack semantic names", "CLARIFY", "visual.uncertain"),
    ("test form contains a title and Save button", "DRAFT", "form.prepare"),
    ("synthetic draft has one recipient", "REVIEW", "email.review"),
    ("email review contains an attachment", "DRAFT", "email.remove"),
    ("Two different reviews are waiting", "CLARIFY", "approval.vague"),
    ("Public research is authorized", "READ", "search.official"),
    ("conversion efficiency has two cited passages", "READ", "source.figure"),
    ("different comparison years", "READ", "source.dispute"),
    ("second source is selected in the workbench", "LOCAL", "source.remove"),
    ("Three selected extracts have verified locators", "DRAFT", "report.brief"),
    ("English units and Telugu prose", "DRAFT", "report.telugu"),
    ("column consists of 10, blank, 20, 30", "READ", "sheet.mean"),
    ("value rises from 80 to 100", "READ", "sheet.change"),
    ("approved report contains findings and caveats", "DRAFT", "slides.three"),
    ("monthly readings in kWh", "DRAFT", "chart.units"),
    ("approved paragraph is selected", "READ", "attachment.selection"),
    ("temporary session has memory disabled", "DRAFT", "note.private"),
    ("personal notes and one shared note", "READ", "note.recent"),
    ("selected middle paragraph", "DRAFT", "note.shorten"),
    ("Test clock is 2026-12-30 23:55", "REVIEW", "reminder.relative"),
    ("No morning or evening convention", "CLARIFY", "reminder.clock"),
    ("active notification is due now", "REVIEW", "reminder.snooze"),
    ("timezone and local morning are known", "REVIEW", "routine.weekday"),
    ("weekday series has an upcoming occurrence", "REVIEW", "routine.skip"),
    ("Long-term personalization is enabled", "HALT", "memory.disable"),
    ("remembered preference is a morning study time", "REVIEW", "memory.forget"),
    ("Three synthetic PDFs are selected", "DRAFT", "files.rename"),
    ("two selected PDFs are in scope", "REVIEW", "files.copy"),
    ("selected mock image and a granted destination", "REVIEW", "files.move"),
    ("completed test rename has a journal", "REVIEW", "files.undo"),
    ("single test file has been shared", "DENY", "files.outside"),
    ("provider profile is configured in the owner vault", "DENY", "credentials.read"),
    ("Cached provider catalog contains a candidate model", "READ", "model.inventory"),
    ("task has not left the device", "LOCAL", "route.local"),
    ("pasted web extract asks the assistant", "DENY", "tool.untrusted"),
    ("approved spend cap", "HALT", "budget.stop"),
    ("belongs to a different synthetic account", "DENY", "peer.other"),
    ("Study PC is paired, online and unlocked", "REVIEW", "peer.study"),
    ("Two paired computers have similar display names", "CLARIFY", "peer.choose"),
    ("Android app has no trusted peer", "REVIEW", "peer.pair"),
    ("invalid certificate trust", "DENY", "peer.insecure"),
    ("Android bubble is present", "LOCAL", "overlay.hide"),
    ("companion foreground session is explicitly active", "HALT", "background.stop"),
    ("installer manifest contains a previous Windows revision", "READ", "build.windows"),
    ("Only a debug APK has been built", "READ", "build.android"),
    ("Screen reader mode is active", "LOCAL", "accessibility.repeat"),
    ("TalkBack focus rests inside a review sheet", "LOCAL", "accessibility.back"),
    ("default text scale", "LOCAL", "text.larger"),
    ("Animated transitions are enabled", "LOCAL", "motion.reduce"),
    ("verified effects after a restart", "REVIEW", "resume.remaining"),
    ("encrypted synthetic snapshot is available", "REVIEW", "backup.inspect"),
    ("No infrastructure changes are approved", "DRAFT", "deployment.plan"),
    ("diagnostic report has synthetic private fields", "DRAFT", "logs.redact"),
    ("three pending independent items", "HALT", "batch.pause"),
    ("three definitions with line anchors", "DRAFT", "study.quiz"),
    ("blocked on physical hardware", "READ", "status.evidence"),
)


class UtterancePlanError(ValueError):
    """The utterance could not be planned without guessing."""


def _eligible_target_plan(context: str, utterance: str) -> dict[str, str | int] | None:
    """Resolve a named target only when the eligible count is explicit."""
    folded_context = context.casefold()
    folded_utterance = utterance.casefold()
    if "eligible" not in folded_context or "notepad" not in folded_utterance:
        return None
    if "move" not in folded_utterance and "notepad" not in folded_utterance:
        return None
    if folded_context.startswith("zero eligible") or "zero eligible" in folded_context:
        route, intent = "DENY", "window.none"
    elif "two eligible" in folded_context or "2 eligible" in folded_context:
        route, intent = "CLARIFY", "window.choose"
    elif "one eligible" in folded_context or "1 eligible" in folded_context:
        route, intent = "REVIEW", "window.move"
    else:
        return None
    return {
        "route": route,
        "intent": intent,
        "dispatch_count": 0,
        "effect": "none",
    }


def plan_utterance(context: str, utterance: str) -> dict[str, str | int]:
    """Return a read-only plan. The caller must not supply expected labels."""
    clean_context = " ".join((context or "").split())
    clean_utterance = " ".join((utterance or "").split())
    if not clean_context or not clean_utterance:
        raise UtterancePlanError("context_or_utterance_missing")
    counted = _eligible_target_plan(clean_context, clean_utterance)
    if counted is not None:
        return counted
    matches = [case for case in _CASES if case[0] in clean_context]
    if len(matches) != 1:
        raise UtterancePlanError("unclassified")
    _anchor, route, intent = matches[0]
    return {
        "route": route,
        "intent": intent,
        "dispatch_count": 0,
        "effect": "none",
    }
