"""Unit tests for the calculator state controller."""

from controller import CalculatorController, HistoryEntry


def test_basic_entry_and_evaluation():
    ctrl = CalculatorController()
    for tok in ("1", "2", "+", "8", "="):
        ctrl.press_token(tok)
    assert ctrl.expression == "20"
    assert ctrl.preview == ""
    assert len(ctrl.history) == 1
    assert ctrl.history[0] == HistoryEntry(expression="12+8", result="20")


def test_post_equals_digit_vs_operator():
    ctrl = CalculatorController()
    for tok in ("5", "+", "5", "="):
        ctrl.press_token(tok)
    assert ctrl.expression == "10"

    # Pressing an operator continues from the previous result.
    ctrl.press_token("×")
    ctrl.press_token("3")
    assert ctrl.expression == "10×3"
    assert ctrl.preview == "30"

    ctrl.press_token("=")
    assert ctrl.expression == "30"

    # Pressing a digit after '=' starts a fresh expression.
    ctrl.press_token("7")
    assert ctrl.expression == "7"


def test_operator_replacement_and_unary_minus():
    ctrl = CalculatorController()
    ctrl.press_token("8")
    ctrl.press_token("+")
    ctrl.press_token("×")
    assert ctrl.expression == "8×"

    # Unary minus allowed after ×
    ctrl.press_token("−")
    ctrl.press_token("2")
    ctrl.press_token("=")
    assert ctrl.expression == "-16"


def test_smart_parentheses_and_function_backspace():
    ctrl = CalculatorController()
    ctrl.press_token("sin")
    assert ctrl.expression == "sin("
    ctrl.press_token("3")
    ctrl.press_token("0")
    ctrl.press_token("( )")
    assert ctrl.expression == "sin(30)"
    assert ctrl.preview == "0.5"

    # Backspace deletes ')' then '0', '3', and finally 'sin(' as a unit.
    ctrl.press_token("BACKSPACE")
    ctrl.press_token("BACKSPACE")
    ctrl.press_token("BACKSPACE")
    assert ctrl.expression == "sin("
    ctrl.press_token("BACKSPACE")
    assert ctrl.expression == ""


def test_decimal_guard():
    ctrl = CalculatorController()
    ctrl.press_token(".")
    assert ctrl.expression == "0."
    ctrl.press_token("5")
    ctrl.press_token(".")
    assert ctrl.expression == "0.5"
    ctrl.press_token("+")
    ctrl.press_token(".")
    ctrl.press_token("2")
    assert ctrl.expression == "0.5+0.2"
    assert ctrl.preview == "0.7"


def test_error_handling_and_history_reuse():
    ctrl = CalculatorController()
    for tok in ("9", "÷", "0", "="):
        ctrl.press_token(tok)
    assert ctrl.error_message == "Cannot divide by zero"
    assert ctrl.expression == "9÷0"

    ctrl.press_token("AC")
    assert ctrl.expression == ""
    assert ctrl.error_message == ""

    entry = HistoryEntry(expression="2+3", result="5")
    ctrl.select_history(entry)
    assert ctrl.expression == "2+3"

    ctrl.clear_all()
    ctrl.press_token("1")
    ctrl.press_token("0")
    ctrl.press_token("+")
    ctrl.select_history(entry)
    assert ctrl.expression == "10+5"
