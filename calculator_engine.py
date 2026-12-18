"""Pure-Python safe expression parser and scientific calculator engine."""

from __future__ import annotations

import ast
import math
import operator
import re
from dataclasses import dataclass
from typing import Callable


class CalculationError(ValueError):
    """Raised when an expression cannot be evaluated."""


_BINARY_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_CONSTANTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

_MAX_FACTORIAL_N = 170
_MAX_EXPONENT = 10000
_TRIG_ZERO_EPS = 1e-12

_TOKEN_RE = re.compile(
    r"""
    (?P<NUMBER>(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)
    |(?P<IDENT>[a-zA-Z_][a-zA-Z0-9_]*)
    |(?P<OP>[+\-*/^()%!])
    |(?P<WS>\s+)
    |(?P<UNKNOWN>.)
    """,
    re.VERBOSE,
)

_VALUE_END_KINDS = {"NUMBER", "CONST", "RPAREN", "POSTFIX"}
_VALUE_START_KINDS = {"NUMBER", "CONST", "FUNC", "LPAREN"}


@dataclass(frozen=True)
class _Token:
    kind: str
    value: str


def _normalize_symbols(expr: str) -> str:
    """Normalize display symbols to ASCII parser tokens."""
    return (
        expr.replace("×", "*")
        .replace("÷", "/")
        .replace("−", "-")
        .replace("π", "pi")
        .replace("√", "sqrt")
        .strip()
    )


def _tokenize(expr: str) -> list[_Token]:
    """Tokenize a normalized mathematical expression."""
    tokens: list[_Token] = []
    for match in _TOKEN_RE.finditer(expr):
        kind = match.lastgroup
        value = match.group()
        if kind == "WS":
            continue
        if kind == "UNKNOWN":
            raise CalculationError(f"Unsupported character: {value}")
        if kind == "IDENT":
            lower = value.lower()
            if lower in _CONSTANTS:
                tokens.append(_Token("CONST", lower))
            elif lower in {"sin", "cos", "tan", "asin", "acos", "atan", "log", "ln", "sqrt", "abs"}:
                tokens.append(_Token("FUNC", lower))
            else:
                raise CalculationError(f"Unknown symbol: {value}")
        elif kind == "OP":
            if value == "(":
                tokens.append(_Token("LPAREN", value))
            elif value == ")":
                tokens.append(_Token("RPAREN", value))
            elif value in {"%", "!"}:
                tokens.append(_Token("POSTFIX", value))
            else:
                tokens.append(_Token("OP", value))
        else:
            tokens.append(_Token("NUMBER", value))
    return tokens


def _insert_implicit_multiplication(tokens: list[_Token]) -> list[_Token]:
    """Insert '*' where multiplication is implied (e.g., 2pi, 2(3+4), (2)(3))."""
    if not tokens:
        return []
    result: list[_Token] = [tokens[0]]
    for tok in tokens[1:]:
        prev = result[-1]
        if prev.kind in _VALUE_END_KINDS and tok.kind in _VALUE_START_KINDS:
            result.append(_Token("OP", "*"))
        result.append(tok)
    return result


def _rewrite_postfix_and_power(tokens: list[_Token]) -> str:
    """Convert postfix '%' / '!' and '^' into valid Python AST syntax."""
    # Rewrite tokens using a stack of subexpression strings so postfix ops bind tightly.
    out: list[str] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok.kind == "OP" and tok.value == "^":
            out.append("**")
        elif tok.kind == "POSTFIX":
            if not out:
                raise CalculationError(f"Unexpected '{tok.value}'")
            operand = _pop_last_operand(out)
            if tok.value == "%":
                out.append(f"(({operand})*0.01)")
            else:
                out.append(f"fact({operand})")
        else:
            out.append(tok.value)
        i += 1
    return " ".join(out)


def _pop_last_operand(parts: list[str]) -> str:
    """Pop the immediately preceding operand (atom, parenthesized group, or function call)."""
    last = parts.pop()
    if last != ")":
        return last

    depth = 1
    collected = [")"]
    while parts and depth > 0:
        item = parts.pop()
        collected.append(item)
        if item == ")":
            depth += 1
        elif item == "(":
            depth -= 1
    if depth != 0:
        raise CalculationError("Mismatched parentheses")
    # Include function name if this parenthesized group was a function call.
    if parts and re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", parts[-1]):
        collected.append(parts.pop())
    collected.reverse()
    return " ".join(collected)


def _auto_close_parens(tokens: list[_Token]) -> list[_Token]:
    """Append missing closing parentheses at the end of an expression."""
    balance = 0
    for tok in tokens:
        if tok.kind == "LPAREN":
            balance += 1
        elif tok.kind == "RPAREN":
            balance -= 1
            if balance < 0:
                raise CalculationError("Mismatched parentheses")
    if balance > 0:
        tokens = tokens + [_Token("RPAREN", ")")] * balance
    return tokens


def _factorial(value: float) -> float:
    """Compute factorial for non-negative integers within safe float bounds."""
    if not math.isfinite(value) or value < 0 or abs(value - round(value)) > 1e-12:
        raise CalculationError("Factorial requires a non-negative integer")
    n = int(round(value))
    if n > _MAX_FACTORIAL_N:
        raise CalculationError("Value too large")
    return float(math.factorial(n))


def _build_functions(angle_mode: str) -> dict[str, Callable[[float], float]]:
    """Build scientific math functions configured for DEG or RAD mode."""
    mode = angle_mode.upper()
    if mode not in {"DEG", "RAD"}:
        raise ValueError(f"Unsupported angle mode: {angle_mode}")
    is_deg = mode == "DEG"

    def _sin(x: float) -> float:
        rad = math.radians(x) if is_deg else x
        res = math.sin(rad)
        return 0.0 if abs(res) < _TRIG_ZERO_EPS else res

    def _cos(x: float) -> float:
        rad = math.radians(x) if is_deg else x
        res = math.cos(rad)
        return 0.0 if abs(res) < _TRIG_ZERO_EPS else res

    def _tan(x: float) -> float:
        rad = math.radians(x) if is_deg else x
        if abs(math.cos(rad)) < _TRIG_ZERO_EPS:
            raise CalculationError("Undefined")
        res = math.tan(rad)
        return 0.0 if abs(res) < _TRIG_ZERO_EPS else res

    def _asin(x: float) -> float:
        if x < -1.0 or x > 1.0:
            raise CalculationError("Domain error")
        res = math.asin(x)
        return math.degrees(res) if is_deg else res

    def _acos(x: float) -> float:
        if x < -1.0 or x > 1.0:
            raise CalculationError("Domain error")
        res = math.acos(x)
        return math.degrees(res) if is_deg else res

    def _atan(x: float) -> float:
        res = math.atan(x)
        return math.degrees(res) if is_deg else res

    def _log10(x: float) -> float:
        if x <= 0:
            raise CalculationError("Domain error")
        return math.log10(x)

    def _ln(x: float) -> float:
        if x <= 0:
            raise CalculationError("Domain error")
        return math.log(x)

    def _sqrt(x: float) -> float:
        if x < 0:
            raise CalculationError("Domain error")
        return math.sqrt(x)

    return {
        "sin": _sin,
        "cos": _cos,
        "tan": _tan,
        "asin": _asin,
        "acos": _acos,
        "atan": _atan,
        "log": _log10,
        "ln": _ln,
        "sqrt": _sqrt,
        "abs": abs,
        "fact": _factorial,
    }


def _eval_ast(node: ast.AST, funcs: dict[str, Callable[[float], float]]) -> float:
    """Recursively evaluate a whitelisted Python AST expression."""
    if isinstance(node, ast.Expression):
        return _eval_ast(node.body, funcs)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        raise CalculationError("Invalid constant")

    if isinstance(node, ast.Name):
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise CalculationError(f"Unknown symbol: {node.id}")

    if isinstance(node, ast.UnaryOp):
        op_fn = _UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise CalculationError("Unsupported unary operator")
        return op_fn(_eval_ast(node.operand, funcs))

    if isinstance(node, ast.BinOp):
        op_fn = _BINARY_OPS.get(type(node.op))
        if op_fn is None:
            raise CalculationError("Unsupported operator")
        left = _eval_ast(node.left, funcs)
        right = _eval_ast(node.right, funcs)
        if isinstance(node.op, ast.Div) and right == 0:
            raise CalculationError("Cannot divide by zero")
        if isinstance(node.op, ast.Pow):
            if abs(right) > _MAX_EXPONENT and abs(left) > 1:
                raise CalculationError("Overflow")
            if left < 0 and abs(right - round(right)) > 1e-12:
                raise CalculationError("Domain error")
        try:
            result = op_fn(left, right)
        except OverflowError as exc:
            raise CalculationError("Overflow") from exc
        if isinstance(result, complex):
            raise CalculationError("Domain error")
        if not math.isfinite(result):
            raise CalculationError("Overflow")
        return float(result)

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords or len(node.args) != 1:
            raise CalculationError("Invalid function call")
        fn = funcs.get(node.func.id)
        if fn is None:
            raise CalculationError(f"Unknown function: {node.func.id}")
        arg_val = _eval_ast(node.args[0], funcs)
        result = fn(arg_val)
        if not math.isfinite(result):
            raise CalculationError("Overflow")
        return float(result)

    raise CalculationError("Invalid expression")


def evaluate(expr: str, angle_mode: str = "DEG", *, auto_close: bool = True) -> float:
    """Safely parse and evaluate a calculator expression string."""
    normalized = _normalize_symbols(expr)
    if not normalized:
        raise CalculationError("Empty expression")

    tokens = _tokenize(normalized)
    if auto_close:
        tokens = _auto_close_parens(tokens)
    tokens = _insert_implicit_multiplication(tokens)
    python_expr = _rewrite_postfix_and_power(tokens)

    try:
        tree = ast.parse(python_expr, mode="eval")
    except SyntaxError as exc:
        raise CalculationError("Syntax error") from exc

    funcs = _build_functions(angle_mode)
    return _eval_ast(tree, funcs)


def format_result(value: float) -> str:
    """Format a float cleanly for a mobile calculator display."""
    if not math.isfinite(value):
        raise CalculationError("Overflow")
    if abs(value) < 1e-15:
        return "0"

    # Snap values that are essentially exact integers (within float rounding).
    rounded_int = round(value)
    if abs(value) < 1e12 and abs(value - rounded_int) <= 1e-11 * max(1.0, abs(value)):
        return str(int(rounded_int))

    abs_val = abs(value)
    if abs_val >= 1e12 or abs_val < 1e-9:
        formatted = f"{value:.8e}"
        mantissa, exp = formatted.split("e")
        mantissa = mantissa.rstrip("0").rstrip(".")
        exp_int = int(exp)
        return f"{mantissa}e{exp_int}"

    formatted = f"{value:.10g}"
    if "e" in formatted:
        # Avoid scientific notation for mid-range numbers by using fixed decimals.
        formatted = f"{value:.10f}".rstrip("0").rstrip(".")
    return "0" if formatted in {"-0", "-0.0"} else formatted


def try_preview(expr: str, angle_mode: str = "DEG") -> str:
    """Return a formatted live preview result, or '' if incomplete/redundant."""
    stripped = expr.strip()
    if not stripped:
        return ""
    try:
        value = evaluate(stripped, angle_mode=angle_mode, auto_close=True)
        formatted = format_result(value)
    except CalculationError:
        return ""

    normalized_input = _normalize_symbols(stripped)
    if normalized_input == formatted or normalized_input == f"-{formatted}" and formatted == "0":
        return ""
    return formatted
