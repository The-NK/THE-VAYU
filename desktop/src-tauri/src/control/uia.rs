//! Finds and operates controls through Windows UI Automation.
//!
//! Screen contents read here are only compared in memory. They are never
//! logged, returned or sent anywhere.

use super::win::{
    in_front, left_click, modifier_held, on_user_desktop, type_units, wait_until, Com,
};
use super::{control_blocked, control_label, fail, Direction, Outcome, Report, Step, Stop};
use std::collections::hash_map::DefaultHasher;
use std::hash::{Hash, Hasher};
use std::sync::mpsc;
use std::time::Duration;
use windows::core::Interface;
use windows::Win32::Foundation::{HWND, POINT};
use windows::Win32::System::Com::{CoCreateInstance, CLSCTX_INPROC_SERVER};
use windows::Win32::UI::Accessibility::*;
use windows::Win32::UI::Input::KeyboardAndMouse::IsWindowEnabled;
use windows::Win32::UI::WindowsAndMessaging::{
    GetAncestor, GetLastActivePopup, IsWindow, WindowFromPoint, GA_ROOT,
};

const MAX_CONTROLS: i32 = 4000;

type Win<T> = windows::core::Result<T>;

fn lost<T>(app: &str, result: Win<T>) -> Step<T> {
    result.or_else(|_| {
        fail(format!(
            "{app} stopped responding to accessibility requests."
        ))
    })
}

fn automation(app: &str) -> Step<IUIAutomation> {
    lost(app, unsafe {
        CoCreateInstance(&CUIAutomation8, None, CLSCTX_INPROC_SERVER)
    })
}

fn descendants(
    ui: &IUIAutomation,
    root: &IUIAutomationElement,
    kinds: &[UIA_CONTROLTYPE_ID],
) -> Win<Vec<IUIAutomationElement>> {
    unsafe {
        let conditions = kinds
            .iter()
            .map(|k| {
                ui.CreatePropertyCondition(UIA_ControlTypePropertyId, &(k.0).into())
                    .map(Some)
            })
            .collect::<Win<Vec<_>>>()?;
        let any = ui.CreateOrConditionFromNativeArray(&conditions)?;
        let found = root.FindAll(TreeScope_Descendants, &any)?;
        (0..found.Length()?.min(MAX_CONTROLS))
            .map(|i| found.GetElement(i))
            .collect()
    }
}

fn pattern<T: Interface>(element: &IUIAutomationElement, id: UIA_PATTERN_ID) -> Option<T> {
    unsafe { element.GetCurrentPatternAs(id) }.ok()
}

fn usable(element: &IUIAutomationElement) -> bool {
    unsafe {
        element.CurrentIsEnabled().is_ok_and(|v| v.as_bool())
            && !element.CurrentIsOffscreen().is_ok_and(|v| v.as_bool())
    }
}

fn is_password(element: &IUIAutomationElement) -> bool {
    // If the app won't say, assume the field is secret.
    unsafe { element.CurrentIsPassword() }.map_or(true, |v| v.as_bool())
}

const CLICKABLE: &[UIA_CONTROLTYPE_ID] = &[
    UIA_ButtonControlTypeId,
    UIA_CheckBoxControlTypeId,
    UIA_HyperlinkControlTypeId,
    UIA_ListItemControlTypeId,
    UIA_MenuItemControlTypeId,
    UIA_RadioButtonControlTypeId,
    UIA_SplitButtonControlTypeId,
    UIA_TabItemControlTypeId,
    UIA_TreeItemControlTypeId,
];
const EDITABLE: &[UIA_CONTROLTYPE_ID] = &[UIA_DocumentControlTypeId, UIA_EditControlTypeId];

/// A fingerprint of what the window shows, used only to notice that it changed.
fn fingerprint(ui: &IUIAutomation, hwnd: HWND) -> u64 {
    let mut hash = DefaultHasher::new();
    unsafe {
        let top = GetLastActivePopup(hwnd);
        (
            top.0 as isize,
            IsWindow(Some(hwnd)).as_bool(),
            IsWindowEnabled(hwnd).as_bool(),
        )
            .hash(&mut hash);
        if let Ok(root) = ui.ElementFromHandle(top) {
            if let Ok(all) = ui
                .CreateTrueCondition()
                .and_then(|c| root.FindAll(TreeScope_Subtree, &c))
            {
                for i in 0..all.Length().unwrap_or(0).min(MAX_CONTROLS) {
                    let Ok(e) = all.GetElement(i) else { continue };
                    e.CurrentControlType()
                        .map(|c| c.0)
                        .unwrap_or(0)
                        .hash(&mut hash);
                    e.CurrentName()
                        .map(|n| n.to_string())
                        .unwrap_or_default()
                        .hash(&mut hash);
                    e.CurrentIsEnabled()
                        .map(|v| v.as_bool())
                        .unwrap_or(false)
                        .hash(&mut hash);
                    if let Some(p) = pattern::<IUIAutomationTogglePattern>(&e, UIA_TogglePatternId)
                    {
                        p.CurrentToggleState()
                            .map(|s| s.0)
                            .unwrap_or(0)
                            .hash(&mut hash);
                    }
                }
            }
        }
    }
    hash.finish()
}

struct Shared<T>(T);
// UI Automation client objects are free-threaded inside the multithreaded apartment.
unsafe impl<T> Send for Shared<T> {}

/// Some apps don't return from Invoke until a dialog they opened is closed.
fn with_timeout(work: impl FnOnce() -> Win<()> + 'static) -> Option<Win<()>> {
    let (tx, rx) = mpsc::channel();
    let work = Shared(work);
    std::thread::spawn(move || {
        let work = work;
        let _com = Com::new(false);
        let _ = tx.send((work.0)());
    });
    rx.recv_timeout(Duration::from_secs(3)).ok()
}

pub fn click(app: &str, hwnd: HWND, wanted: &str, stop: &Stop) -> Step<Report> {
    if control_blocked(wanted) {
        return fail("Vayu doesn’t press payment or credential controls.");
    }
    let ui = automation(app)?;
    let label = control_label(wanted);
    // When a dialog is open, only the dialog can be answered.
    let surface = unsafe { GetLastActivePopup(hwnd) };
    let root = lost(app, unsafe { ui.ElementFromHandle(surface) })?;
    let mut matches: Vec<IUIAutomationElement> = lost(app, descendants(&ui, &root, CLICKABLE))?
        .into_iter()
        .filter(|e| {
            unsafe { e.CurrentName() }.is_ok_and(|n| control_label(&n.to_string()) == label)
        })
        .filter(usable)
        .collect();
    let target = match matches.len() {
        0 => return fail(format!("{app} has no visible control named “{wanted}”.")),
        1 => matches.remove(0),
        n => {
            return fail(format!(
                "{app} shows {n} controls named “{wanted}”. Nothing was clicked."
            ))
        }
    };
    let before = fingerprint(&ui, hwnd);
    stop.check("Stopped before clicking.")?;
    if !on_user_desktop() || !in_front(hwnd) {
        return fail(format!("{app} lost focus. Nothing was clicked."));
    }

    let toggle = pattern::<IUIAutomationTogglePattern>(&target, UIA_TogglePatternId);
    let select = pattern::<IUIAutomationSelectionItemPattern>(&target, UIA_SelectionItemPatternId);
    let invoke = pattern::<IUIAutomationInvokePattern>(&target, UIA_InvokePatternId);
    let expand =
        pattern::<IUIAutomationExpandCollapsePattern>(&target, UIA_ExpandCollapsePatternId);
    let clicked = || {
        Ok(Report::new(
            Outcome::Done,
            format!("Clicked “{wanted}” in {app}."),
        ))
    };

    let mut at = POINT::default();
    let on_target = unsafe {
        target.GetClickablePoint(&mut at).is_ok_and(|v| v.as_bool())
            && GetAncestor(WindowFromPoint(at), GA_ROOT) == surface
    };
    let sent = if let Some(p) = toggle {
        let old = unsafe { p.CurrentToggleState() }.ok();
        let ok = unsafe { p.Toggle() }.is_ok();
        if ok
            && wait_until(Duration::from_secs(2), || {
                unsafe { p.CurrentToggleState() }.ok() != old
            })
        {
            return clicked();
        }
        ok
    } else if let Some(p) = select {
        let ok = unsafe { p.Select() }.is_ok();
        let chosen = || unsafe { p.CurrentIsSelected() }.is_ok_and(|v| v.as_bool());
        if ok && wait_until(Duration::from_secs(2), chosen) {
            return clicked();
        }
        ok
    } else if on_target {
        // Preferred over Invoke, which can hang the app's accessibility
        // provider for as long as a dialog opened by the button stays up.
        left_click(at.x, at.y)
    } else if let Some(p) = invoke {
        let p = Shared(p);
        with_timeout(move || {
            let p = p;
            unsafe { p.0.Invoke() }
        })
        .is_none_or(|r| r.is_ok())
    } else if let Some(p) = expand {
        unsafe { p.Expand() }.is_ok()
    } else {
        return fail(format!(
            "“{wanted}” is covered by something else. Nothing was clicked."
        ));
    };
    if !sent {
        return fail(format!("{app} didn’t accept the click on “{wanted}”."));
    }
    if wait_until(Duration::from_secs(3), || fingerprint(&ui, hwnd) != before) {
        return clicked();
    }
    Ok(Report::new(
        Outcome::Unverified,
        format!("Clicked “{wanted}” in {app}, but nothing visible changed."),
    ))
}

pub fn scroll(
    app: &str,
    hwnd: HWND,
    direction: Direction,
    amount: u8,
    stop: &Stop,
) -> Step<Report> {
    let ui = automation(app)?;
    let root = lost(app, unsafe { ui.ElementFromHandle(hwnd) })?;
    let size = |e: &IUIAutomationElement| {
        unsafe { e.CurrentBoundingRectangle() }.map_or(0, |r| {
            i64::from(r.right - r.left) * i64::from(r.bottom - r.top)
        })
    };
    let area = unsafe {
        let scrollable = lost(
            app,
            ui.CreatePropertyCondition(UIA_ScrollVerticallyScrollablePropertyId, &true.into()),
        )?;
        let all = lost(app, root.FindAll(TreeScope_Subtree, &scrollable))?;
        (0..all.Length().unwrap_or(0).min(MAX_CONTROLS))
            .filter_map(|i| all.GetElement(i).ok())
            .filter(usable)
            .max_by_key(size)
    };
    let Some(p) = area.and_then(|e| pattern::<IUIAutomationScrollPattern>(&e, UIA_ScrollPatternId))
    else {
        return fail(format!("{app} has nothing to scroll."));
    };
    let position = || unsafe { p.CurrentVerticalScrollPercent() }.ok();
    let Some(before) = position() else {
        return fail(format!("{app} doesn’t report its scroll position."));
    };
    let (word, edge, at_edge) = match direction {
        Direction::Up => ("up", "top", before <= 0.01),
        Direction::Down => ("down", "bottom", before >= 99.99),
    };
    if at_edge {
        return Ok(Report::new(
            Outcome::Done,
            format!("{app} is already at the {edge}."),
        ));
    }
    let by = match direction {
        Direction::Up => ScrollAmount_SmallDecrement,
        Direction::Down => ScrollAmount_SmallIncrement,
    };
    // One step is three lines, like one notch of a mouse wheel.
    for step in 0..amount {
        stop.check(&format!(
            "Stopped scrolling {app} after {step} of {amount} steps."
        ))?;
        for _ in 0..3 {
            if unsafe { p.Scroll(ScrollAmount_NoAmount, by) }.is_err() {
                break;
            }
        }
        std::thread::sleep(Duration::from_millis(30));
    }
    let moved = wait_until(Duration::from_secs(2), || {
        position().is_some_and(|now| match direction {
            Direction::Up => now < before,
            Direction::Down => now > before,
        })
    });
    if moved {
        return Ok(Report::new(
            Outcome::Done,
            format!("Scrolled {word} in {app}."),
        ));
    }
    fail(format!("{app} didn’t scroll."))
}

fn content(element: &IUIAutomationElement) -> Option<String> {
    unsafe {
        if let Some(p) = pattern::<IUIAutomationValuePattern>(element, UIA_ValuePatternId) {
            if let Ok(value) = p.CurrentValue() {
                return Some(value.to_string());
            }
        }
        pattern::<IUIAutomationTextPattern>(element, UIA_TextPatternId)
            .and_then(|p| p.DocumentRange().and_then(|r| r.GetText(-1)).ok())
            .map(|t| t.to_string())
    }
}

fn read_only(element: &IUIAutomationElement) -> bool {
    pattern::<IUIAutomationValuePattern>(element, UIA_ValuePatternId)
        .is_some_and(|p| unsafe { p.CurrentIsReadOnly() }.is_ok_and(|v| v.as_bool()))
}

pub fn type_text(app: &str, hwnd: HWND, text: &str, stop: &Stop) -> Step<Report> {
    if text.is_empty() || text.chars().count() > 1000 || text.chars().any(char::is_control) {
        return fail("The text must be one line of up to 1000 characters.");
    }
    let ui = automation(app)?;
    if !unsafe { IsWindowEnabled(hwnd) }.as_bool() {
        return fail(format!("{app} is waiting for an answer in a dialog."));
    }
    let root = lost(app, unsafe { ui.ElementFromHandle(hwnd) })?;
    let fields: Vec<IUIAutomationElement> = lost(app, descendants(&ui, &root, EDITABLE))?
        .into_iter()
        .filter(usable)
        .collect();
    let focused = |e: &IUIAutomationElement| {
        unsafe { e.CurrentHasKeyboardFocus() }.is_ok_and(|v| v.as_bool())
    };
    let field = match (fields.iter().find(|e| focused(e)), fields.as_slice()) {
        (Some(field), _) => field,
        (None, [only]) => only,
        (None, []) => return fail(format!("{app} has no text field to type in.")),
        _ => {
            return fail(format!(
                "{app} has several text fields. Click the one you want first."
            ))
        }
    };
    if is_password(field) {
        return fail("Vayu never types into password fields.");
    }
    if read_only(field) {
        return fail(format!("That field in {app} is read-only."));
    }
    if !focused(field) {
        let _ = unsafe { field.SetFocus() };
        if !wait_until(Duration::from_secs(1), || focused(field)) {
            return fail(format!("{app} didn’t accept focus in its text field."));
        }
    }
    let before = content(field).map(|t| t.matches(text).count());

    let units: Vec<u16> = text.encode_utf16().collect();
    let mut sent = 0;
    while sent < units.len() {
        let progress = format!("after {sent} of {} characters", units.len());
        stop.check(&format!("Stopped typing in {app} {progress}."))?;
        if !on_user_desktop() || !in_front(hwnd) || !focused(field) || modifier_held() {
            return Err(Report::new(
                if sent == 0 {
                    Outcome::Failed
                } else {
                    Outcome::Unverified
                },
                format!("Typing in {app} was interrupted {progress}."),
            ));
        }
        let mut end = (sent + 16).min(units.len());
        // Keep surrogate pairs together.
        if end < units.len() && (0xDC00..0xE000).contains(&units[end]) {
            end += 1;
        }
        if !type_units(&units[sent..end]) {
            return Err(Report::new(
                Outcome::Unverified,
                format!("Windows blocked typing in {app} {progress}."),
            ));
        }
        sent = end;
        std::thread::sleep(Duration::from_millis(25));
    }
    let Some(before) = before else {
        return Ok(Report::new(
            Outcome::Unverified,
            format!("Typed in {app}, but it doesn’t let Vayu read the field back."),
        ));
    };
    let arrived = wait_until(Duration::from_secs(3), || {
        content(field).is_some_and(|t| t.matches(text).count() > before)
    });
    if arrived {
        return Ok(Report::new(
            Outcome::Done,
            format!("Typed {} characters in {app}.", text.chars().count()),
        ));
    }
    Ok(Report::new(
        Outcome::Unverified,
        format!("Typed in {app}, but the text there doesn’t match."),
    ))
}
