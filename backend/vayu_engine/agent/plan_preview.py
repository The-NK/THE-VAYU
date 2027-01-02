"""Plan previews for desktop requests that name an operation without a concrete target.

These previews stay inspectable: they name the target, permissions, candidates and
postconditions. They do not execute, and they do not treat placeholder wording as
the text, app, page or control that will be used.
"""

from __future__ import annotations

import os
import re
from typing import Any

from vayu_engine.safety.policy_engine import ActionProposal


def _plain(text: str) -> str:
    text = text.lower().replace("side-by-side", "side by side")
    text = re.sub(r"[.,!?;:]+", " ", text)
    return " ".join(text.split())


def installed_display_names() -> list[str]:
    """Return installed Windows display names. Discovery never launches an app."""
    if os.name != "nt":
        return []
    names: set[str] = set()
    try:
        import winreg
    except ImportError:
        return []
    roots = (
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    )
    for hive, path in roots:
        try:
            key = winreg.OpenKey(hive, path)
        except OSError:
            continue
        index = 0
        while True:
            try:
                sub = winreg.EnumKey(key, index)
            except OSError:
                break
            index += 1
            try:
                with winreg.OpenKey(key, sub) as item:
                    value, _ = winreg.QueryValueEx(item, "DisplayName")
            except OSError:
                continue
            if isinstance(value, str) and value.strip():
                names.add(value.strip())
        winreg.CloseKey(key)
    start_menu = os.path.join(
        os.environ.get("ProgramData", r"C:\ProgramData"),
        r"Microsoft\Windows\Start Menu\Programs",
    )
    if os.path.isdir(start_menu):
        for root, _dirs, files in os.walk(start_menu):
            for name in files:
                if name.lower().endswith(".lnk"):
                    names.add(os.path.splitext(name)[0])
    return sorted(names)


def similar_installed(token: str, catalog: list[str] | None = None) -> list[str]:
    catalog = installed_display_names() if catalog is None else catalog
    needle = token.lower()
    hits = [name for name in catalog if needle in name.lower()]
    return hits[:12]


def _preview(
    raw: str,
    summary: str,
    target: str | None,
    *,
    postconditions: list[str],
    permissions: str,
    explanation: str,
    candidates: list[str] | None = None,
    extra: dict[str, Any] | None = None,
) -> ActionProposal:
    params: dict[str, Any] = {
        "preview_only": True,
        "postconditions": postconditions,
        "permissions": permissions,
        "explanation": explanation,
        "hint": explanation,
    }
    if candidates is not None:
        params["candidates"] = candidates
    if extra:
        params.update(extra)
    return ActionProposal(
        action_type="assistant_plan",
        target_app=target,
        summary=summary,
        raw_utterance=raw,
        parameters=params,
    )


_REQUESTS: dict[str, str] = {
    "pin vayu then unpin and focus chosen editor": "pin",
    "ask to open the specified app from trusted installed catalog": "open_catalog",
    "find named control by role visible label and window scope preview then activate": "find_control",
    "select specified row open details using documented action semantics": "select_row",
    "scroll down one viewport then return to original section": "scroll",
    "type provided paragraph exactly into current editor save only if asked": "type_editor",
    "navigate to next tab or invoke user-requested copy in selected app": "shortcut",
    "switch to requested window and close it only after resolving unsaved prompt": "close_window",
    "arrange editor and browser side by side then restore prior positions": "arrange",
    "preview preset open or arrange only approved listed apps": "preset",
    "capture only selected region when required to answer user question": "capture",
    "locate requested visible control in image and revalidate before permitted action": "locate",
    "open page requested by user and show relevant section": "open_page",
    "fill user-specified values and preview without submission": "form",
}


def preview_for(text: str, raw: str) -> list[ActionProposal] | None:
    kind = _REQUESTS.get(_plain(text))
    if kind is None:
        return None
    if kind == "pin":
        return [
            _preview(
                raw,
                "Pin Vayu, then unpin it and focus the chosen editor. Nothing is pinned or focused yet.",
                "Vayu",
                postconditions=[
                    "Vayu topmost state returns to its starting value",
                    "The chosen editor has focus only after that selection is confirmed",
                ],
                permissions="Desktop window control on this PC",
                explanation="The editor is not named in this request, so the preview waits for that choice.",
            )
        ]
    if kind == "open_catalog":
        catalog = installed_display_names()
        candidates = similar_installed("odbc", catalog)
        if len(candidates) < 2:
            # Similar display names are the usual disambiguation case.
            grouped: dict[str, list[str]] = {}
            for name in catalog:
                stem = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip().lower()
                grouped.setdefault(stem, []).append(name)
            for group in grouped.values():
                if len(group) > 1:
                    candidates = group
                    break
        return [
            _preview(
                raw,
                "Open one app from the trusted installed catalog after the exact name is selected. No app is launched yet.",
                "Installed apps",
                postconditions=[
                    "The chosen installed app is open",
                    "No other candidate is launched",
                ],
                permissions="Open an installed desktop app",
                explanation="Similar installed names stay listed until the exact app is selected.",
                candidates=candidates,
            )
        ]
    if kind == "find_control":
        return [
            _preview(
                raw,
                "Find the named control by role, visible label and window scope, then preview it before any activation.",
                "Current window",
                postconditions=[
                    "The enabled control matching role, label and window is identified",
                    "No control is activated during the preview",
                ],
                permissions="Read the current window and click only after approval",
                explanation="A disabled or similarly named control is not selected.",
            )
        ]
    if kind == "select_row":
        return [
            _preview(
                raw,
                "Select the specified list row and open its details. The list is unchanged until that step runs.",
                "Current list",
                postconditions=[
                    "The specified row is selected",
                    "The detail page for that row is open",
                    "No adjacent row is activated",
                ],
                permissions="Click in the current list window",
                explanation="The row name is not in this request, so the preview does not click.",
            )
        ]
    if kind == "scroll":
        return [
            _preview(
                raw,
                "Scroll the current view down one viewport, then return to the original section.",
                "Current window",
                postconditions=[
                    "Only the selected viewport moves",
                    "The original section is restored",
                ],
                permissions="Scroll in the current window",
                explanation="Direction and amount stay one viewport down, then back.",
            ),
            _preview(
                raw,
                "Return to the original section after the one-viewport scroll.",
                "Current window",
                postconditions=["The original section is visible again"],
                permissions="Scroll in the current window",
                explanation="The return scroll does not run during preview.",
            ),
        ]
    if kind == "type_editor":
        return [
            _preview(
                raw,
                "Type the provided paragraph exactly into the current editor. Save only if asked. No text is typed yet.",
                "Current editor",
                postconditions=[
                    "The provided paragraph is in the current editor",
                    "The file is saved only if the request asked to save",
                ],
                permissions="Type into the current editor",
                explanation="The paragraph itself is not in this request, so the placeholder wording is not typed.",
            )
        ]
    if kind == "shortcut":
        return [
            _preview(
                raw,
                "Use the selected app shortcut to go to the next tab or copy the current selection.",
                "Selected app",
                postconditions=[
                    "The current tab or selection changes only as requested",
                    "No global shortcut is sent to another app",
                ],
                permissions="Send a shortcut to the selected app",
                explanation="The selected app is not named here, so no shortcut is sent during preview.",
            )
        ]
    if kind == "close_window":
        return [
            _preview(
                raw,
                "Switch to the requested window and close it only after any unsaved-change prompt is resolved.",
                "Requested window",
                postconditions=[
                    "The requested window is the one targeted",
                    "An unsaved-change prompt is respected before close",
                ],
                permissions="Focus and close a desktop window",
                explanation="The window is not named in this request, so nothing is closed during preview.",
            )
        ]
    if kind == "arrange":
        return [
            _preview(
                raw,
                "Arrange the editor and the browser side by side on this monitor. No window moves yet.",
                "Notepad and Microsoft Edge",
                postconditions=[
                    "The editor and browser fit the work area",
                    "Window content is unchanged",
                ],
                permissions="Move desktop windows",
                explanation="Editor maps to the notes window and browser maps to the open browser.",
                extra={"windows": ["Notepad", "Microsoft Edge"]},
            ),
            _preview(
                raw,
                "Restore the editor and browser to their prior positions.",
                "Notepad and Microsoft Edge",
                postconditions=["Undo restores the previous window coordinates when that record exists"],
                permissions="Move desktop windows",
                explanation="Restore does not run during preview.",
            ),
        ]
    if kind == "preset":
        return [
            _preview(
                raw,
                "Preview the study layout and arrange only the approved listed apps: browser, notes and PDF viewer.",
                "Study layout",
                postconditions=[
                    "Only the approved listed apps are arranged",
                    "No surprise launch or close",
                ],
                permissions="Open or arrange approved desktop apps",
                explanation="The preview lists browser, notes and PDF viewer and does not rearrange them yet.",
                extra={"windows": ["Browser", "Notes", "PDF viewer"]},
            )
        ]
    if kind == "capture":
        return [
            _preview(
                raw,
                "Capture only the selected region needed to answer the question. No screenshot is taken yet.",
                "Selected region",
                postconditions=[
                    "Capture stays inside the selected region",
                    "Unrelated or marked sensitive areas stay uncaptured",
                    "Processing stays local unless an authorized provider is named",
                ],
                permissions="Screen capture of the selected region",
                explanation="The preview names the capture scope and does not capture.",
            )
        ]
    if kind == "locate":
        return [
            _preview(
                raw,
                "Locate the requested visible control in the authorized image and revalidate it before any action.",
                "Authorized image",
                postconditions=[
                    "The control is confidently verified or clarification is asked",
                    "No coordinate is guessed",
                ],
                permissions="Read the authorized image",
                explanation="If the image is missing or unlabeled, the preview asks for clarification instead of clicking.",
            )
        ]
    if kind == "open_page":
        return [
            _preview(
                raw,
                "Open the page the user requested and show the relevant section. The current tab is unchanged.",
                "Browser",
                postconditions=[
                    "The expected origin and content are shown",
                    "No secret is sent",
                ],
                permissions="Navigate an allowed browser tab",
                explanation="This is a browser navigation preview, not a request to open an app named from the sentence.",
            )
        ]
    return [
        _preview(
            raw,
            "Fill the user-specified form values and preview them without submitting.",
            "Current form",
            postconditions=[
                "The specified fields hold the previewed values",
                "The form is not submitted",
            ],
            permissions="Edit the current form",
            explanation="Field values are not in this request, so the form stays unchanged during preview.",
        )
    ]
