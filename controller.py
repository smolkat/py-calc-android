"""Pure-Python state controller for the calculator UI (framework-independent)."""

from __future__ import annotations

from dataclasses import dataclass, field

from calculator_engine import CalculationError, evaluate, format_result, try_preview

_OPERATORS = {"+", "−", "×", "÷", "^"}
_FUNC_PREFIXES = ("asin(", "acos(", "atan(", "sqrt(", "sin(", "cos(", "tan(", "log(", "ln(", "√(")
_VALUE_END_CHARS = set("0123456789.)πe%!")


@dataclass
class HistoryEntry:
    expression: str
    result: str


@dataclass
class CalculatorController:
    """Manages calculator expression input, evaluation, history, and modes."""

    angle_mode: str = "DEG"
    theme_name: str = "dark"
    sci_open: bool = False
    history_open: bool = False
    expression: str = ""
    preview: str = ""
    error_message: str = ""
    just_evaluated: bool = False
    history: list[HistoryEntry] = field(default_factory=list)
    max_history: int = 50

    def press_token(self, token: str) -> None:
        """Handle a keypad button press."""
        self.error_message = ""

        if token == "AC":
            self.clear_all()
            return
        if token == "BACKSPACE":
            self.backspace()
            return
        if token == "=":
            self.evaluate_current()
            return
        if token == "( )":
            self._insert_smart_paren()
            self._update_preview()
            return
        if token in {"sin", "cos", "tan", "asin", "acos", "atan", "log", "ln", "√"}:
            self._insert_function(f"{token}(")
            self._update_preview()
            return
        if token in _OPERATORS:
            self._insert_operator(token)
            self._update_preview()
            return
        if token == ".":
            self._insert_decimal()
            self._update_preview()
            return
        if token in {"%", "!"}:
            self._insert_postfix(token)
            self._update_preview()
            return

        # Digits, constants (π, e), explicit '(' or ')'
        if self.just_evaluated and token not in {")"}:
            self.expression = ""
        self.just_evaluated = False
        self.expression += token
        self._update_preview()

    def clear_all(self) -> None:
        self.expression = ""
        self.preview = ""
        self.error_message = ""
        self.just_evaluated = False

    def backspace(self) -> None:
        self.error_message = ""
        if not self.expression:
            return
        self.just_evaluated = False
        for prefix in _FUNC_PREFIXES:
            if self.expression.endswith(prefix):
                self.expression = self.expression[: -len(prefix)]
                self._update_preview()
                return
        self.expression = self.expression[:-1]
        self._update_preview()

    def evaluate_current(self) -> None:
        if not self.expression.strip():
            return
        try:
            value = evaluate(self.expression, angle_mode=self.angle_mode, auto_close=True)
            formatted = format_result(value)
        except CalculationError as exc:
            self.error_message = str(exc)
            self.preview = ""
            return

        raw_expr = self.expression
        if raw_expr != formatted:
            self.history.insert(0, HistoryEntry(expression=raw_expr, result=formatted))
            if len(self.history) > self.max_history:
                del self.history[self.max_history :]

        self.expression = formatted
        self.preview = ""
        self.error_message = ""
        self.just_evaluated = True

    def toggle_angle_mode(self) -> str:
        self.angle_mode = "RAD" if self.angle_mode == "DEG" else "DEG"
        self._update_preview()
        return self.angle_mode

    def toggle_theme(self) -> str:
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        return self.theme_name

    def select_history(self, entry: HistoryEntry) -> None:
        """Restore a previous result (when mid-expression) or full expression."""
        self.error_message = ""
        self.just_evaluated = False
        if self.expression and (
            self.expression[-1] in _OPERATORS or self.expression[-1] == "("
        ):
            self.expression += entry.result
        else:
            self.expression = entry.expression
        self.history_open = False
        self._update_preview()

    def clear_history(self) -> None:
        self.history.clear()

    def _insert_function(self, func_call: str) -> None:
        if self.just_evaluated:
            self.expression = ""
        self.just_evaluated = False
        self.expression += func_call

    def _insert_operator(self, op: str) -> None:
        self.just_evaluated = False
        if not self.expression:
            if op == "−":
                self.expression = "−"
            return

        last = self.expression[-1]
        if last == "(":
            if op == "−":
                self.expression += "−"
            return

        if last in _OPERATORS:
            # Allow unary minus after ×, ÷, or ^ (e.g. 5 × -2, 2^-3).
            if op == "−" and last in {"×", "÷", "^"}:
                self.expression += "−"
                return
            # Avoid replacing a unary minus right after another operator or at start.
            if len(self.expression) == 1 and last == "−":
                return
            if len(self.expression) >= 2 and last == "−" and self.expression[-2] in {"×", "÷", "^", "("}:
                return
            self.expression = self.expression[:-1] + op
            return

        self.expression += op

    def _insert_decimal(self) -> None:
        if self.just_evaluated:
            self.expression = ""
        self.just_evaluated = False

        # Check current numeric segment to avoid two decimal points in one number.
        i = len(self.expression) - 1
        has_dot = False
        while i >= 0 and (self.expression[i].isdigit() or self.expression[i] == "."):
            if self.expression[i] == ".":
                has_dot = True
                break
            i -= 1
        if has_dot:
            return

        if not self.expression or not self.expression[-1].isdigit():
            self.expression += "0."
        else:
            self.expression += "."

    def _insert_postfix(self, op: str) -> None:
        self.just_evaluated = False
        if self.expression and self.expression[-1] in _VALUE_END_CHARS:
            self.expression += op

    def _insert_smart_paren(self) -> None:
        if self.just_evaluated:
            self.expression = ""
        self.just_evaluated = False

        open_count = self.expression.count("(")
        close_count = self.expression.count(")")
        unmatched = open_count - close_count

        if unmatched > 0 and self.expression and self.expression[-1] in _VALUE_END_CHARS:
            self.expression += ")"
        else:
            self.expression += "("

    def _update_preview(self) -> None:
        self.preview = try_preview(self.expression, angle_mode=self.angle_mode)
