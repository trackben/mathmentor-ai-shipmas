"""Bounded real-variable analysis tools for the supported one-variable grammar."""

from __future__ import annotations

from typing import Literal

import sympy as sp

from .parser import ExpressionError, parse_expression, source_expression_defined_at, x
from .verification import common_domain, equivalent

MAX_DERIVATIVE_ORDER = 8
MAX_TAYLOR_DEGREE = 12


def higher_derivative(expression: str, order: int = 2) -> dict[str, object]:
    if not 1 <= order <= MAX_DERIVATIVE_ORDER:
        raise ValueError(f"Derivative order must be between 1 and {MAX_DERIVATIVE_ORDER}.")
    value = parse_expression(expression)
    result = sp.diff(value, x, order)
    return {
        "expression": sp.sstr(result),
        "order": order,
        "domain": common_domain(value, result, source_expressions=(expression,)),
    }


def _finite_real(source: str, field: str) -> sp.Expr:
    value = parse_expression(source)
    if value.has(x) or value.is_real is False or value.is_finite is False:
        raise ExpressionError(f"{field} must be a finite real constant.")
    if value.is_real is None or value.is_finite is None:
        raise ExpressionError(f"Could not establish that {field} is finite and real.")
    return value


def definite_integral(expression: str, lower: str, upper: str) -> dict[str, object]:
    value = parse_expression(expression)
    a, b = _finite_real(lower, "Lower bound"), _finite_real(upper, "Upper bound")
    result = sp.integrate(value, (x, a, b))
    if result.has(sp.Integral) or result.is_finite is False:
        raise ExpressionError(
            "The definite integral is outside the current exact integration support."
        )
    return {"value": sp.sstr(sp.simplify(result)), "interval": [sp.sstr(a), sp.sstr(b)]}


def calculate_limit(
    expression: str, point: str, direction: Literal["both", "left", "right"] = "both"
) -> dict[str, object]:
    if direction not in {"both", "left", "right"}:
        raise ValueError("Direction must be both, left, or right.")
    value = parse_expression(expression)
    at = _finite_real(point, "Limit point")
    left = sp.limit(value, x, at, dir="-") if direction in {"both", "left"} else None
    right = sp.limit(value, x, at, dir="+") if direction in {"both", "right"} else None
    if direction == "both" and left != right:
        verdict = "does_not_exist"
        result = None
    else:
        result = left if direction == "left" else right if direction == "right" else left
        verdict = "inconclusive" if result.has(sp.Limit) else "exists"
    return {
        "verdict": verdict,
        "value": sp.sstr(result) if result is not None else None,
        "left_limit": sp.sstr(left) if left is not None else None,
        "right_limit": sp.sstr(right) if right is not None else None,
        "direction": direction,
        "domain": common_domain(value, source_expressions=(expression,)),
    }


def continuity(expression: str, point: str) -> dict[str, object]:
    value = parse_expression(expression)
    at = _finite_real(point, "Continuity point")
    source_defined = source_expression_defined_at(expression, at)
    left, right = sp.limit(value, x, at, dir="-"), sp.limit(value, x, at, dir="+")
    try:
        point_value = value.subs(x, at)
        defined = point_value.is_finite is not False
    except (TypeError, ValueError, ZeroDivisionError):
        point_value, defined = sp.nan, False
    if (
        source_defined is False
        or not defined
        or point_value in (sp.nan, sp.zoo, sp.oo, -sp.oo)
        or left != right
    ):
        verdict = "discontinuous"
    elif (left - point_value).equals(0) is True:
        verdict = "continuous"
    elif (left - point_value).equals(0) is False:
        verdict = "discontinuous"
    else:
        verdict = "inconclusive"
    return {
        "verdict": verdict,
        "point": sp.sstr(at),
        "value": sp.sstr(point_value),
        "limit": sp.sstr(left) if left == right else None,
        "left_limit": sp.sstr(left),
        "right_limit": sp.sstr(right),
        "domain": common_domain(value, source_expressions=(expression,)),
    }


def taylor_polynomial(expression: str, point: str = "0", degree: int = 5) -> dict[str, object]:
    if not 0 <= degree <= MAX_TAYLOR_DEGREE:
        raise ValueError(f"Taylor degree must be between 0 and {MAX_TAYLOR_DEGREE}.")
    value = parse_expression(expression)
    at = _finite_real(point, "Taylor point")
    polynomial = sp.series(value, x, at, degree + 1).removeO().expand()
    return {
        "polynomial": sp.sstr(polynomial),
        "point": sp.sstr(at),
        "degree": degree,
        "remainder_order": degree + 1,
        "domain": common_domain(value, source_expressions=(expression,)),
    }


def verify_taylor_polynomial(
    expression: str, proposed: str, point: str = "0", degree: int = 5
) -> dict[str, object]:
    expected = taylor_polynomial(expression, point, degree)
    comparison = equivalent(str(expected["polynomial"]), proposed)
    return {
        **comparison,
        "task": "taylor_polynomial_verification",
        "degree": degree,
        "point": expected["point"],
        "remainder_order": expected["remainder_order"],
    }


def critical_points(expression: str) -> dict[str, object]:
    value = parse_expression(expression)
    first, second = sp.diff(value, x), sp.diff(value, x, 2)
    try:
        solutions = sp.solveset(first, x, domain=sp.S.Reals)
    except (NotImplementedError, ValueError, TypeError, RecursionError):
        solutions = sp.ConditionSet(x, sp.Eq(first, 0), sp.S.Reals)
    if not isinstance(solutions, sp.FiniteSet):
        return {
            "verdict": "inconclusive",
            "critical_points": [],
            "description": sp.sstr(solutions),
            "domain": common_domain(value, source_expressions=(expression,)),
        }
    points = []
    for point in sorted(solutions, key=sp.default_sort_key):
        curvature = second.subs(x, point)
        classification = (
            "local_minimum"
            if curvature.is_positive
            else "local_maximum"
            if curvature.is_negative
            else "inconclusive"
        )
        points.append(
            {
                "x": sp.sstr(point),
                "value": sp.sstr(value.subs(x, point)),
                "classification": classification,
            }
        )
    return {
        "verdict": "complete",
        "critical_points": points,
        "domain": common_domain(value, source_expressions=(expression,)),
        "method": "Real roots of the first derivative; second-derivative test where decisive.",
    }
