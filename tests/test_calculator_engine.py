"""Unit tests for the pure-Python calculator engine."""

import math
import pytest

from calculator_engine import CalculationError, evaluate, format_result, try_preview


def test_basic_arithmetic():
    assert evaluate("2 + 3 * 4") == 14
    assert evaluate("(2 + 3) * 4") == 20
    assert evaluate("10 ÷ 4") == 2.5
    assert evaluate("7 × 8 − 6") == 50
    assert evaluate("-5 + 12") == 7


def test_exponents_and_precedence():
    assert evaluate("2^3") == 8
    assert evaluate("2^3^2") == 512
    assert evaluate("-2^2") == -4
    assert evaluate("(-2)^2") == 4


def test_implicit_multiplication():
    assert evaluate("2(3 + 4)") == 14
    assert evaluate("(2 + 3)(4 + 5)") == 45
    assert evaluate("2π") == pytest.approx(2 * math.pi)
    assert evaluate("2sin(30)", angle_mode="DEG") == pytest.approx(1.0)
    assert evaluate("3!2") == 12


def test_postfix_percent_and_factorial():
    assert evaluate("50%") == pytest.approx(0.5)
    assert evaluate("200 × 15%") == pytest.approx(30.0)
    assert evaluate("(40 + 10)%") == pytest.approx(0.5)
    assert evaluate("5!") == 120
    assert evaluate("0!") == 1
    assert evaluate("(2 + 3)!") == 120


def test_scientific_functions_deg_and_rad():
    assert evaluate("sin(30)", angle_mode="DEG") == pytest.approx(0.5)
    assert evaluate("cos(90)", angle_mode="DEG") == 0.0
    assert evaluate("sin(π ÷ 2)", angle_mode="RAD") == pytest.approx(1.0)
    assert evaluate("asin(0.5)", angle_mode="DEG") == pytest.approx(30.0)
    assert evaluate("log(1000)") == pytest.approx(3.0)
    assert evaluate("ln(e)") == pytest.approx(1.0)
    assert evaluate("√(144)") == pytest.approx(12.0)


def test_auto_close_parentheses():
    assert evaluate("sin(30", angle_mode="DEG", auto_close=True) == pytest.approx(0.5)
    assert evaluate("2 × (3 + 4", auto_close=True) == 14
    with pytest.raises(CalculationError):
        evaluate("2 × (3 + 4", auto_close=False)


def test_error_cases():
    with pytest.raises(CalculationError, match="divide by zero"):
        evaluate("10 / 0")
    with pytest.raises(CalculationError, match="Undefined"):
        evaluate("tan(90)", angle_mode="DEG")
    with pytest.raises(CalculationError, match="Domain"):
        evaluate("sqrt(-9)")
    with pytest.raises(CalculationError, match="Domain"):
        evaluate("log(0)")
    with pytest.raises(CalculationError, match="Factorial"):
        evaluate("(-3)!")
    with pytest.raises(CalculationError, match="Factorial"):
        evaluate("2.5!")
    with pytest.raises(CalculationError):
        evaluate("5 +")


def test_formatting_and_preview():
    assert format_result(4.0) == "4"
    assert format_result(0.1 + 0.2) == "0.3"
    assert format_result(-0.0) == "0"
    assert format_result(1e13) == "1e13"
    assert try_preview("123") == ""
    assert try_preview("12 + 8") == "20"
    assert try_preview("12 +") == ""
