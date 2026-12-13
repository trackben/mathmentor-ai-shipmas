"""Safe verification for bounded first- and second-order ordinary differential equations."""

from __future__ import annotations

import ast
from collections.abc import Sequence

import sympy as sp

from .parser import _CONSTANTS, _FUNCTIONS, ExpressionError, parse_expression, x

y = sp.Symbol("y", real=True)
MAX_ODE_SOURCE_LENGTH = 240
MAX_ODE_NODES = 64


def _parse_rhs(source: str) -> sp.Expr:
    if not isinstance(source, str) or not source.strip() or len(source) > MAX_ODE_SOURCE_LENGTH:
        raise ExpressionError(
            "ODE right-hand side must be a non-empty expression under 240 characters."
        )
    try:
        tree = ast.parse(source.strip().replace("^", "**"), mode="eval")
    except (SyntaxError, ValueError) as exc:
        raise ExpressionError("ODE expression syntax is not supported.") from exc
    if len(list(ast.walk(tree))) > MAX_ODE_NODES:
        raise ExpressionError("ODE expression is too complex.")
    return _convert(tree.body)


def _convert(node: ast.AST) -> sp.Expr:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return sp.Rational(str(node.value))
    if isinstance(node, ast.Name):
        if node.id == "x":
            return x
        if node.id == "y":
            return y
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise ExpressionError("ODE expressions may use only x, y, pi, and e.")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _convert(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp):
        left, right = _convert(node.left), _convert(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ExpressionError("Division by zero is not supported in an ODE.")
            return left / right
        if isinstance(node.op, ast.Pow):
            if right.is_number is not True or (right.is_real is not True):
                raise ExpressionError("ODE powers must be real numeric constants.")
            if abs(float(right)) > 16:
                raise ExpressionError("ODE powers are limited to magnitude 16.")
            return left**right
        raise ExpressionError("ODE expressions support only +, -, *, /, and powers.")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        function = _FUNCTIONS.get(node.func.id)
        if function is None or node.keywords or len(node.args) != 1:
            raise ExpressionError("ODE functions are limited to exp, sin, cos, tan, log, and sqrt.")
        return function(_convert(node.args[0]))
    raise ExpressionError("Unsupported syntax in ODE expression.")


def _initial_conditions(
    proposed: sp.Expr, conditions: Sequence[tuple[str, str, int]]
) -> list[dict[str, object]]:
    results = []
    for point_text, value_text, order in conditions:
        if order not in (0, 1):
            raise ValueError("Initial-condition derivative order must be 0 or 1.")
        point, submitted = parse_expression(point_text), parse_expression(value_text)
        if point.has(x) or submitted.has(x):
            raise ExpressionError("Initial-condition point and value must be constants.")
        actual = sp.diff(proposed, x, order).subs(x, point)
        residual = sp.simplify(actual - submitted)
        if residual.equals(0) is True:
            verdict = "correct"
        elif residual.equals(0) is False:
            verdict = "incorrect"
        else:
            verdict = "inconclusive"
        results.append({"order": order, "point": sp.sstr(point), "verdict": verdict})
    return results


def verify_first_order_solution(
    rhs: str, proposed: str, initial_conditions: Sequence[tuple[str, str, int]] = ()
) -> dict[str, object]:
    """Verify y' = f(x,y) by substitution; no general-purpose solver is invoked."""
    right = _parse_rhs(rhs)
    candidate = parse_expression(proposed)
    residual = sp.simplify(sp.diff(candidate, x) - right.subs(y, candidate))
    equation = (
        "correct"
        if residual.equals(0) is True
        else "incorrect"
        if residual.equals(0) is False
        else "inconclusive"
    )
    conditions = _initial_conditions(candidate, initial_conditions)
    overall = equation
    if overall == "correct" and any(item["verdict"] == "incorrect" for item in conditions):
        overall = "incorrect"
    elif overall == "correct" and any(item["verdict"] == "inconclusive" for item in conditions):
        overall = "inconclusive"
    return {
        "task": "first_order_ode_solution_verification",
        "verdict": overall,
        "verified": overall == "correct",
        "residual": sp.sstr(residual),
        "initial_conditions": conditions,
        "method": "Substitution into y' = f(x,y), followed by exact initial-condition checks.",
    }


def verify_constant_coefficient_solution(
    a: str,
    b: str,
    c: str,
    forcing: str,
    proposed: str,
    initial_conditions: Sequence[tuple[str, str, int]] = (),
) -> dict[str, object]:
    """Verify a*y'' + b*y' + c*y = forcing for bounded real constant coefficients."""
    coefficients = [parse_expression(item) for item in (a, b, c)]
    if any(item.has(x) or item.is_real is not True for item in coefficients):
        raise ExpressionError("ODE coefficients a, b, and c must be real constants.")
    if any(item.is_finite is not True or abs(float(item)) > 1000 for item in coefficients):
        raise ExpressionError("ODE coefficients must be finite and have magnitude at most 1000.")
    if all(item == 0 for item in coefficients):
        raise ValueError("At least one ODE coefficient must be non-zero.")
    target, candidate = parse_expression(forcing), parse_expression(proposed)
    expression = (
        coefficients[0] * sp.diff(candidate, x, 2)
        + coefficients[1] * sp.diff(candidate, x)
        + coefficients[2] * candidate
    )
    residual = sp.simplify(expression - target)
    equation = (
        "correct"
        if residual.equals(0) is True
        else "incorrect"
        if residual.equals(0) is False
        else "inconclusive"
    )
    conditions = _initial_conditions(candidate, initial_conditions)
    overall = equation
    if overall == "correct" and any(item["verdict"] == "incorrect" for item in conditions):
        overall = "incorrect"
    elif overall == "correct" and any(item["verdict"] == "inconclusive" for item in conditions):
        overall = "inconclusive"
    return {
        "task": "constant_coefficient_ode_solution_verification",
        "verdict": overall,
        "verified": overall == "correct",
        "residual": sp.sstr(residual),
        "initial_conditions": conditions,
        "method": "Substitution into a*y'' + b*y' + c*y = forcing, then exact initial-condition checks.",
    }
