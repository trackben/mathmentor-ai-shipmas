import pytest
import sympy as sp
from mathmentor.math_engine.analysis import (
    calculate_limit,
    continuity,
    critical_points,
    definite_integral,
    higher_derivative,
    taylor_polynomial,
    verify_taylor_polynomial,
)
from mathmentor.math_engine.linear_algebra import matrix_operation, verify_matrix_answer
from mathmentor.math_engine.ode import (
    verify_constant_coefficient_solution,
    verify_first_order_solution,
)
from mathmentor.math_engine.parser import ExpressionError, parse_expression
from mathmentor.pedagogy.exercise_bank import generate_exercises, get_exercise
from mathmentor.pedagogy.workflow import analyze_derivative


def test_higher_derivative_and_order_bound():
    assert higher_derivative("x^4", 3)["expression"] == "24*x"
    with pytest.raises(ValueError):
        higher_derivative("x", 9)


def test_incorrect_derivative_hides_expected_expression_at_hint_level_three():
    result = analyze_derivative("sin(x^2)", "cos(x^2)", hint_level=3)
    assert result.verdict == "incorrect"
    assert result.derivative is None
    assert result.difference is None
    assert "2*x*cos" not in result.hint


def test_exact_definite_integral_and_finite_bounds():
    assert definite_integral("sin(x)", "0", "pi")["value"] == "2"
    with pytest.raises(ExpressionError):
        definite_integral("x", "x", "1")


def test_one_sided_limits_keep_disagreement_explicit():
    result = calculate_limit("x/sqrt(x^2)", "0")
    assert result["verdict"] == "does_not_exist"
    assert result["left_limit"] == "-1"
    assert result["right_limit"] == "1"


def test_continuity_detects_cancelled_source_singularity():
    assert continuity("(x^2-1)/(x-1)", "1")["verdict"] == "discontinuous"
    assert continuity("x^2", "1")["verdict"] == "continuous"


def test_taylor_generation_and_verification():
    result = taylor_polynomial("exp(x)", "0", 3)
    assert result["polynomial"] == "x**3/6 + x**2/2 + x + 1"
    assert verify_taylor_polynomial("exp(x)", "1+x+x^2/2+x^3/6", "0", 3)["verified"]


def test_critical_point_classification_and_inconclusive_set():
    result = critical_points("x^2")
    assert result["verdict"] == "complete"
    assert result["critical_points"] == [
        {"x": "0", "value": "0", "classification": "local_minimum"}
    ]
    assert critical_points("sin(x)")["verdict"] == "inconclusive"


@pytest.mark.parametrize(
    ("source", "proposal", "verdict"),
    [
        ("sqrt(x^2)", "x", "incorrect"),
        ("x/x", "1", "correct"),
        ("log(x^2)", "2*log(x)", "correct"),
        ("(x^2-1)/(x-1)", "x+1", "correct"),
    ],
)
def test_domain_sensitive_reference_equivalence(source, proposal, verdict):
    from mathmentor.math_engine.verification import equivalent

    result = equivalent(source, proposal)
    assert result["verdict"] == verdict
    if source in {"x/x", "(x^2-1)/(x-1)"}:
        assert "!=" in result["domain"]
    if source == "log(x^2)":
        assert "x > 0" in result["domain"]


def test_first_order_ode_solution_and_initial_condition():
    result = verify_first_order_solution("x", "x^2/2", [("0", "0", 0)])
    assert result["verified"] is True
    assert verify_first_order_solution("x", "x^2/2", [("0", "1", 0)])["verdict"] == "incorrect"


def test_first_order_ode_rejects_unsafe_rhs():
    with pytest.raises(ExpressionError):
        verify_first_order_solution("__import__('os').system('whoami')", "x")


def test_second_order_constant_coefficient_ode_verification():
    result = verify_constant_coefficient_solution("1", "0", "1", "0", "cos(x)", [("0", "1", 0)])
    assert result["verified"] is True
    assert (
        verify_constant_coefficient_solution("1", "0", "1", "0", "exp(x)")["verdict"] == "incorrect"
    )


def test_extended_matrix_operations_and_answer_check():
    assert matrix_operation([[1, 2]], "add", [[3, 4]])["result"] == [[4, 6]]
    assert matrix_operation([[1, 2]], "multiply", [[3], [4]])["result"] == [[11]]
    assert matrix_operation([[1, 2], [3, 4]], "rank")["result"] == 2
    assert matrix_operation([[2, 0], [0, 2]], "inverse")["result"] == [
        [sp.Rational(1, 2), 0],
        [0, sp.Rational(1, 2)],
    ]
    assert verify_matrix_answer([[1, 2]], "transpose", [[1], [2]])["verified"]


def test_reproducible_60_exercises_are_verified_and_answers_hidden():
    first = generate_exercises(seed=41, count=60)
    second = generate_exercises(seed=41, count=60)
    assert first == second
    assert len(first) == 60
    assert len({(item.task, item.expression) for item in first}) == 60
    assert {item.difficulty for item in first} == {"beginner", "intermediate", "advanced"}
    assert all(
        item.expected_answer and item.verification_strategy and len(item.hints) == 3
        for item in first
    )
    assert "expected_answer" not in first[0].public_dict()
    assert get_exercise(first[0].id)["expected_answer"] == first[0].expected_answer


def test_parser_rejects_unsafe_calls_and_matrix_like_payloads():
    with pytest.raises(ExpressionError):
        parse_expression("open('secret').read()")
