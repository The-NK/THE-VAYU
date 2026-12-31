"""Safe AST-based Decimal calculator — zero eval/exec, exact arithmetic."""

from __future__ import annotations

import ast
import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

MAX_EXPR_LEN = 200
MAX_EXPONENT = 100


class CalculatorError(ValueError):
    """Raised when an expression is unsafe or invalid."""


def _to_decimal(val: float | str) -> Decimal:
    try:
        return Decimal(str(val))
    except InvalidOperation as exc:
        raise CalculatorError("invalid_number") from exc


def _eval_node(node: ast.AST) -> Decimal:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise CalculatorError("unsupported_literal")
        return _to_decimal(node.value)
    if isinstance(node, ast.UnaryOp):
        operand = _eval_node(node.operand)
        if isinstance(node.op, ast.UAdd):
            return operand
        if isinstance(node.op, ast.USub):
            return -operand
        raise CalculatorError("unsupported_unary_operator")
    if isinstance(node, ast.BinOp):
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise CalculatorError("division_by_zero")
            return left / right
        if isinstance(node.op, ast.FloorDiv):
            if right == 0:
                raise CalculatorError("division_by_zero")
            return left // right
        if isinstance(node.op, ast.Mod):
            if right == 0:
                raise CalculatorError("division_by_zero")
            return left % right
        if isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT:
                raise CalculatorError("exponent_too_large")
            return left**right
        raise CalculatorError("unsupported_operator")
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            raise CalculatorError("unsupported_function_call")
        fn = node.func.id.lower()
        args = [_eval_node(a) for a in node.args]
        if fn == "abs" and len(args) == 1:
            return abs(args[0])
        if fn == "sqrt" and len(args) == 1:
            if args[0] < 0:
                raise CalculatorError("sqrt_negative")
            return args[0].sqrt()
        if fn == "round" and len(args) in (1, 2):
            places = int(args[1]) if len(args) == 2 else 0
            q = Decimal(1) if places <= 0 else Decimal("1." + "0" * places)
            return args[0].quantize(q, rounding=ROUND_HALF_UP)
        if fn == "sum" and args:
            return sum(args, Decimal(0))
        if fn == "min" and args:
            return min(args)
        if fn == "max" and args:
            return max(args)
        raise CalculatorError(f"unsupported_function:{fn}")
    raise CalculatorError("unsupported_syntax")


_CONVERSIONS = {
    ("km", "m"): lambda value: value * Decimal(1000),
    ("m", "km"): lambda value: value / Decimal(1000),
    ("c", "f"): lambda value: (value * Decimal(9) / Decimal(5)) + Decimal(32),
    ("f", "c"): lambda value: (value - Decimal(32)) * Decimal(5) / Decimal(9),
}


def convert_units(prompt: str) -> dict[str, str] | None:
    """Convert one supported unit pair. Return None when the prompt is not a conversion."""
    text = (prompt or "").strip()
    if not re.match(r"convert\b", text, flags=re.IGNORECASE):
        return None
    match = re.fullmatch(
        r"convert\s+(-?[0-9]+(?:\.[0-9]+)?)\s*([a-z]+)\s+to\s+([a-z]+)",
        text,
        flags=re.IGNORECASE,
    )
    if not match:
        raise CalculatorError("missing_conversion_inputs")
    value = _to_decimal(match.group(1))
    source = match.group(2).lower()
    target = match.group(3).lower()
    fn = _CONVERSIONS.get((source, target))
    if fn is None:
        raise CalculatorError("unsupported_conversion")
    result = fn(value)
    normalized = format(result.normalize(), "f") if result != 0 else "0"
    if "." in normalized:
        normalized = normalized.rstrip("0").rstrip(".")
    return {
        "expression": text,
        "result": normalized,
        "engine": "unit_conversion",
        "from_unit": source,
        "to_unit": target,
    }


def safe_calculate(expression: str) -> dict[str, str]:
    """Evaluate a pure mathematical expression using exact Decimal arithmetic."""
    expr = (expression or "").strip()
    if not expr or len(expr) > MAX_EXPR_LEN:
        raise CalculatorError("invalid_expression_length")
    phrase = re.fullmatch(
        r"(?:what\s+is|calculate|compute|calc)\s+(.+?)\??",
        expr,
        flags=re.IGNORECASE,
    )
    if phrase:
        expr = phrase.group(1).strip()
    percent = re.fullmatch(
        r"([0-9]+(?:\.[0-9]+)?)\s*(?:%|percent)\s+of\s+([0-9]+(?:\.[0-9]+)?)",
        expr,
        flags=re.IGNORECASE,
    )
    shown = (expression or "").strip()
    if percent:
        expr = f"({percent.group(1)}/100)*{percent.group(2)}"
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise CalculatorError("syntax_error") from exc
    result = _eval_node(tree)
    normalized = format(result.normalize(), "f") if result != 0 else "0"
    if "." in normalized:
        normalized = normalized.rstrip("0").rstrip(".")
    return {"expression": shown, "result": normalized, "engine": "ast_decimal"}
