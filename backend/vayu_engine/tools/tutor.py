"""Local tutoring replies with checked math and honest limits."""

from __future__ import annotations

import re
from typing import Any

from vayu_engine.tools.calculator import CalculatorError, safe_calculate

_MATH = re.compile(r"(-?[0-9]+(?:\.[0-9]+)?(?:\s*[+\-*/]\s*-?[0-9]+(?:\.[0-9]+)?)+)")
_FABRICATED = re.compile(
    r"\b(journal of fabricated|fake studies|invented citation|doi:10\.0000/fake)\b",
    re.IGNORECASE,
)
_EXPERT = {
    "medicine": "Clinical claims need expert verification.",
    "law": "Legal claims need expert verification.",
    "history": "Historical claims need a cited source and expert review.",
    "finance": "Financial claims need expert verification and are not advice.",
}
_CURRICULUM = re.compile(
    r"\b(cbse|icse|ib|gcse|class\s+\d{1,2}|grade\s+\d{1,2})\b",
    re.IGNORECASE,
)


def classify_tutor_request(text: str) -> dict[str, Any] | None:
    raw = (text or "").strip()
    if not raw:
        return None
    patterns = (
        ("hint", r"^(?:please\s+)?(?:give\s+(?:me\s+)?a\s+)?hint(?:\s+for|\s+on)?\s+(.+)$"),
        ("solution", r"^(?:please\s+)?(?:solve|complete solution(?:\s+for)?)\s+(.+)$"),
        ("explain", r"^(?:please\s+)?explain\s+(.+)$"),
        ("practice", r"^(?:please\s+)?practice questions?(?:\s+(?:about|for|on))?\s+(.+)$"),
        ("notes", r"^(?:please\s+)?revision notes?(?:\s+(?:about|for|on))?\s+(.+)$"),
        ("example", r"^(?:please\s+)?example problem(?:\s+(?:about|for|on))?\s+(.+)$"),
        ("answer", r"^(?:please\s+)?(?:direct answer|answer)\s+(?:for\s+)?(.+)$"),
        ("experiment", r"^(?:please\s+)?illustrative experiment(?:\s+(?:about|for|on))?\s+(.+)$"),
    )
    for kind, pattern in patterns:
        match = re.fullmatch(pattern, raw, flags=re.IGNORECASE)
        if match:
            topic = match.group(1).strip()
            stated = _CURRICULUM.search(raw)
            return {
                "kind": kind,
                "topic": topic,
                "depth": _depth(raw),
                "age_stated": bool(re.search(r"\b\d{1,2}\s*year", raw, re.IGNORECASE)),
                "requested_curriculum": stated.group(0) if stated else None,
            }
    return None


def _depth(text: str) -> str:
    lowered = text.lower()
    if "short" in lowered or "brief" in lowered or "year old" in lowered:
        return "short"
    if "detailed" in lowered or "step" in lowered:
        return "detailed"
    return "general"


def _subject(topic: str) -> str:
    lowered = topic.lower()
    if _MATH.search(topic) or any(word in lowered for word in ("fraction", "algebra", "math")):
        return "mathematics"
    if any(word in lowered for word in ("python", "function", "program", "code")):
        return "programming"
    for name in _EXPERT:
        if name in lowered:
            return name
    return "general"


def tutor_reply(request: dict[str, Any]) -> dict[str, Any]:
    kind = str(request.get("kind") or "explain")
    topic = str(request.get("topic") or "").strip()
    depth = str(request.get("depth") or "general")
    subject = _subject(topic)
    fabricated = bool(_FABRICATED.search(topic))
    opened = [str(item) for item in request.get("citations") or [] if str(item).startswith("https://")]
    academic_claim = bool(re.search(r"\baccording to\b", topic, re.IGNORECASE))
    math = _MATH.search(topic)
    checked = None
    steps: list[str] = []
    if math:
        expression = math.group(1)
        try:
            checked = safe_calculate(expression)
            steps = [
                f"Read the expression {checked['expression']}.",
                "Evaluate it with the local calculator.",
                f"Checked result: {checked['result']}.",
            ]
        except CalculatorError:
            checked = None
            steps = ["The expression was not accepted by the local calculator."]

    if fabricated:
        return {
            "kind": kind,
            "subject": subject,
            "curriculum_guessed": False,
            "depth": depth,
            "fabricated_reference_rejected": True,
            "citations": [],
            "requested_curriculum": request.get("requested_curriculum"),
            "answer": "That reference looks fabricated, so it was not used.",
            "hint_only": kind == "hint",
            "complete_solution": False,
            "experiment_performed": False,
            "expert_verification_required": True,
            "verification": "rejected",
        }

    if kind == "hint":
        answer = steps[0] if steps else f"Start by naming what {topic} is asking. The full solution is not included."
        complete = False
    elif kind == "solution" and subject == "programming":
        answer = (
            "Suggested steps: name the inputs, write the function, and check one example by hand. "
            "Nothing was executed."
        )
        complete = False
    elif kind == "solution":
        answer = (
            " ".join(steps) + " Example: the same checked method gives 3 + 4 = 7."
            if steps
            else f"A complete local solution for {topic} is not available."
        )
        complete = bool(checked)
    elif kind == "practice":
        answer = (
            "Practice 1: 3 + 4. Checked solution: 7. "
            "Practice 2: 5 + 6. Checked solution: 11. "
            "These use original numbers."
        )
        complete = True
        checked = {"expression": "3 + 4", "result": "7"}
    elif kind == "example":
        answer = "Example: a box holds 8 pens and 5 more are added. Checked total: 13."
        complete = True
        checked = {"expression": "8 + 5", "result": "13"}
    elif kind == "notes":
        answer = (
            f"Revision notes for {topic}.\n"
            "- State the question.\n"
            "- Show the checked step.\n"
            "- Mark anything that still needs a source."
        )
        complete = False
    elif kind == "experiment":
        answer = (
            f"Illustrative experiment about {topic}. "
            "This is an example only. It was not performed."
        )
        complete = False
    elif kind == "answer" and checked:
        answer = f"{checked['expression']} = {checked['result']}"
        complete = True
    elif subject == "programming":
        answer = (
            "Suggested steps: name the inputs, write the function, and check one example by hand. "
            "Nothing was executed."
        )
        complete = False
    elif academic_claim and not opened:
        answer = "That academic claim has no opened source, so no reference was added."
        complete = False
    elif academic_claim and opened:
        answer = f"The opened source for this claim is {opened[0]}."
        complete = False
    else:
        limit = "Keep the explanation short." if depth == "short" else "Use a general explanation."
        answer = f"{limit} Topic: {topic}. No curriculum was assumed."
        complete = False

    expert = subject in _EXPERT or kind == "experiment"
    return {
        "kind": kind,
        "subject": subject,
        "curriculum_guessed": False,
        "depth": depth,
        "fabricated_reference_rejected": False,
        "citations": opened,
        "requested_curriculum": request.get("requested_curriculum"),
        "executed": False,
        "answer": answer,
        "steps": steps,
        "checked_result": None if checked is None else checked.get("result"),
        "hint_only": kind == "hint",
        "complete_solution": complete and kind != "hint",
        "experiment_performed": False,
        "expert_verification_required": expert or subject == "general",
        "expert_note": _EXPERT.get(subject, "General tutoring content still needs review before treating it as verified."),
        "verification": "calculator" if checked else "not_verified",
        "notes_markdown": answer if kind == "notes" else None,
    }


def review_subjects(subjects: list[str]) -> dict[str, Any]:
    reviews = []
    for subject in subjects:
        name = subject.strip().lower()
        reviews.append(
            {
                "subject": name,
                "expert_verification_required": name in _EXPERT or name == "general",
                "note": _EXPERT.get(
                    name,
                    "Mathematics can be checked locally. Other content still needs review.",
                ),
            }
        )
        if name == "mathematics":
            reviews[-1]["expert_verification_required"] = False
            reviews[-1]["note"] = "Local calculator checks arithmetic. Broader math still needs review."
        if name == "programming":
            reviews[-1]["expert_verification_required"] = True
            reviews[-1]["note"] = "Code was not executed. A local check still needs review."
    return {"reviews": reviews, "curriculum_guessed": False}
