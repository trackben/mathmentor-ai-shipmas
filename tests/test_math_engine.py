import pytest
import sympy as sp
from mathmentor.math_engine.fourier import fourier_coefficients, verify_fourier_series
from mathmentor.math_engine.linear_algebra import matrix_operation, solve_linear_system
from mathmentor.math_engine.parser import ExpressionError, parse_expression, x
from mathmentor.math_engine.verification import (
    equivalent,
    verify_antiderivative,
    verify_derivative,
)


def test_requested_incorrect_antiderivative_gets_progressive_hint_without_answer():
    result = verify_antiderivative("x*exp(x^2)", "exp(x^2)")
    assert result.verdict == "incorrect"
    assert result.expected is None
    assert "2*x*exp(x**2)" == result.derivative
    assert "x*exp(x**2)" == result.difference
    assert "chain rule" in result.hint


def test_corrected_answer_is_symbolically_verified():
    result = verify_antiderivative("x*exp(x^2)", "1/2*exp(x^2)")
    assert result.verdict == "correct"
    assert result.verified is True


def test_proposed_derivative_is_symbolically_verified_with_domain():
    result = verify_derivative("sin(x^2)", "2*x*cos(x^2)")
    assert result.task == "derivative_verification"
    assert result.verdict == "correct"
    assert result.verified is True
    assert result.derivative == "2*x*cos(x**2)"
    assert "All real x" in result.domain


def test_answer_is_returned_only_when_client_requests_it():
    hidden = verify_antiderivative("x*exp(x^2)", "1/2*exp(x^2)")
    shown = verify_antiderivative("x*exp(x^2)", "1/2*exp(x^2)", reveal_answer=True)
    assert hidden.expected is None
    assert shown.expected == "exp(x**2)/2"


def test_progressive_hint_is_localized():
    assert (
        "règle de la chaîne" in verify_antiderivative("x*exp(x^2)", "exp(x^2)", language="fr").hint
    )
    assert "قاعدة السلسلة" in verify_antiderivative("x*exp(x^2)", "exp(x^2)", language="ar").hint


def test_changed_input_is_compared_with_new_integrand():
    result = verify_antiderivative("2*x*exp(x^2)", "exp(x^2)")
    assert result.verdict == "correct"


def test_invalid_syntax_and_unsupported_task_rejected():
    with pytest.raises(ExpressionError):
        parse_expression("x + )")
    with pytest.raises(ExpressionError):
        parse_expression("x + y")
    with pytest.raises(ExpressionError):
        parse_expression("x^999999999999999999999999999999999999")


def test_singular_domain_is_reported():
    result = verify_antiderivative("-1/x^2", "1/x")
    assert result.verdict == "correct"
    assert "x != 0" in result.domain
    tangent = verify_antiderivative("tan(x)", "-log(cos(x))")
    assert tangent.verdict == "correct"
    assert "cos(x) > 0" in tangent.domain
    assert "cos(x) != 0" in tangent.domain


def test_equivalence_reports_domain_and_does_not_hide_expression_poles():
    result = equivalent("1/x", "x/x^2")
    assert result["verdict"] == "correct"
    assert "x != 0" in result["domain"]
    cancelled = equivalent("x/x", "1")
    assert cancelled["verdict"] == "correct"
    assert "x != 0" in cancelled["domain"]


def test_symbolic_inconclusive_is_not_reported_as_verified(monkeypatch):
    monkeypatch.setattr(sp, "simplify", lambda value: value)
    monkeypatch.setattr(sp.Expr, "equals", lambda self, other: None)
    # A supported expression whose residual is undecidable under this forced symbolic result.
    result = verify_antiderivative("sin(x)", "cos(x)")
    assert result.verdict == "inconclusive"
    assert result.verified is False


def test_unsafe_python_expression_is_rejected_without_execution(tmp_path):
    target = tmp_path / "should_not_exist"
    code = f"__import__('pathlib').Path('{target}').touch()"
    with pytest.raises(ExpressionError):
        parse_expression(code)
    assert not target.exists()


def test_calculus_derivative():
    assert sp.simplify(sp.diff(parse_expression("x^3"), x) - parse_expression("3*x^2")) == 0


def test_matrix_determinant_and_linear_system():
    assert matrix_operation([[1, 2], [3, 4]], "determinant")["result"] == "-2"
    assert solve_linear_system([[1, 1], [1, -1]], [4, 2])["solution"] == ["3", "1"]
    with pytest.raises(ValueError):
        matrix_operation([[float("inf")]], "transpose")
    with pytest.raises(ValueError):
        solve_linear_system([[1]], [1e20])


def test_supported_fourier_coefficients():
    result = fourier_coefficients("x", 2)
    assert result["a0"] == "0"
    assert result["an"] == ["0", "0"]
    assert result["bn"] == ["2", "-1"]


def test_fourier_series_coefficients_verified_and_mismatches_reported():
    correct = verify_fourier_series("x", "0", ["0", "0"], ["2", "-1"])
    wrong = verify_fourier_series("x", "0", ["0", "0"], ["0", "-1"])
    assert correct["verified"] is True
    assert wrong["verdict"] == "incorrect"
    assert wrong["mismatches"] == ["b1"]
