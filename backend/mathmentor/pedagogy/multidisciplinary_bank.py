"""Multidisciplinary seeded exercise bank (32 parametric families across 4 disciplines)."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from typing import Literal

import sympy as sp

from mathmentor.math_engine.analysis import (
    calculate_limit,
    continuity,
    critical_points,
    definite_integral,
    taylor_polynomial,
)
from mathmentor.math_engine.fourier import fourier_coefficients
from mathmentor.math_engine.linear_algebra import (
    matrix_operation,
    verify_linear_system_answer,
    verify_matrix_answer,
)
from mathmentor.math_engine.ode import (
    verify_constant_coefficient_solution,
    verify_first_order_solution,
)
from mathmentor.math_engine.parser import ExpressionError, parse_expression
from mathmentor.math_engine.verification import (
    equivalent,
    verify_antiderivative,
    verify_derivative,
)

Discipline = Literal["calculus", "linear_algebra", "fourier", "ode"]
Difficulty = Literal["beginner", "intermediate", "advanced"]
Language = Literal["en", "fr", "ar"]


@dataclass(frozen=True)
class CatalogExercise:
    id: str
    family_id: str
    discipline: Discipline
    skill: str
    difficulty: Difficulty
    statement: str
    expression: str
    parameters: dict[str, object]
    answer_format: Literal["expression", "scalar", "matrix", "system", "parity"]
    expected_answer: str
    points: float
    hints: tuple[str, str, str]
    correction_method: str
    solution: str

    def public_dict(self, *, include_hints: bool = True) -> dict[str, object]:
        data = asdict(self)
        data.pop("expected_answer")
        data.pop("solution")
        if not include_hints:
            data.pop("hints")
        return data


@dataclass(frozen=True)
class FamilySpec:
    family_id: str
    discipline: Discipline
    skill: str
    difficulty: Difficulty
    variants_count: int


# 32 distinct parametric families across 4 university disciplines
EXERCISE_FAMILIES: tuple[FamilySpec, ...] = (
    # Calculus (12 families)
    FamilySpec("calc_deriv_power", "calculus", "derivatives", "beginner", 12),
    FamilySpec("calc_deriv_trig", "calculus", "derivatives", "intermediate", 10),
    FamilySpec("calc_deriv_exp_chain", "calculus", "derivatives", "advanced", 10),
    FamilySpec("calc_anti_power", "calculus", "antiderivatives", "beginner", 12),
    FamilySpec("calc_anti_trig", "calculus", "antiderivatives", "intermediate", 10),
    FamilySpec("calc_anti_exp_sub", "calculus", "antiderivatives", "advanced", 10),
    FamilySpec("calc_defint_poly", "calculus", "definite_integrals", "beginner", 10),
    FamilySpec("calc_defint_trig", "calculus", "definite_integrals", "intermediate", 8),
    FamilySpec("calc_limit_sinc", "calculus", "limits", "intermediate", 10),
    FamilySpec("calc_cont_ext", "calculus", "continuity", "intermediate", 10),
    FamilySpec("calc_taylor_exp", "calculus", "taylor", "advanced", 8),
    FamilySpec("calc_crit_cubic", "calculus", "stationary_points", "intermediate", 10),
    # Linear Algebra (8 families)
    FamilySpec("la_add_2x2", "linear_algebra", "matrix_operations", "beginner", 12),
    FamilySpec("la_mult_2x2", "linear_algebra", "matrix_operations", "intermediate", 12),
    FamilySpec("la_det_2x2", "linear_algebra", "determinants", "beginner", 12),
    FamilySpec("la_inv_2x2", "linear_algebra", "inverses", "intermediate", 10),
    FamilySpec("la_rank_rect", "linear_algebra", "rank", "beginner", 10),
    FamilySpec("la_sys_unique", "linear_algebra", "linear_systems", "intermediate", 10),
    FamilySpec("la_sys_inf", "linear_algebra", "linear_systems", "advanced", 8),
    FamilySpec("la_eigen_2x2", "linear_algebra", "eigenvalues", "advanced", 10),
    # Fourier (6 families)
    FamilySpec("four_parity", "fourier", "parity", "beginner", 8),
    FamilySpec("four_a0_const", "fourier", "fourier_a0", "beginner", 10),
    FamilySpec("four_a0_quad", "fourier", "fourier_a0", "intermediate", 8),
    FamilySpec("four_an_cos", "fourier", "fourier_an", "intermediate", 8),
    FamilySpec("four_bn_sin", "fourier", "fourier_bn", "intermediate", 8),
    FamilySpec("four_bn_linear", "fourier", "fourier_bn", "advanced", 8),
    # ODE (6 families)
    FamilySpec("ode_first_exp", "ode", "first_order_ode", "beginner", 10),
    FamilySpec("ode_first_decay", "ode", "first_order_ode", "beginner", 10),
    FamilySpec("ode_first_linear", "ode", "first_order_ode", "intermediate", 8),
    FamilySpec("ode_second_trig", "ode", "second_order_ode", "intermediate", 8),
    FamilySpec("ode_second_real_roots", "ode", "second_order_ode", "advanced", 8),
    FamilySpec("ode_second_ic", "ode", "initial_conditions", "advanced", 8),
)


def _build_exercise(spec: FamilySpec, k: int) -> CatalogExercise:
    fid = spec.family_id
    p = k + 1
    ex_id = f"{fid}-{p:02d}"

    if fid == "calc_deriv_power":
        n = k + 2
        expr = f"x^{n}"
        ans = f"{n}*x^{n - 1}"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="derivatives", difficulty="beginner",
            statement=f"Compute the derivative of f(x) = {expr}.", expression=expr,
            parameters={"order": 1}, answer_format="expression", expected_answer=ans, points=2.0,
            hints=("Apply the power rule d/dx(x^n) = n*x^(n-1).", "Multiply by the exponent and decrement it by 1.", f"The exponent is {n}; check coefficient and power."),
            correction_method="Symbolic derivative equivalence.", solution=ans,
        )
    if fid == "calc_deriv_trig":
        expr = f"sin({p}*x)"
        ans = f"{p}*cos({p}*x)"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="derivatives", difficulty="intermediate",
            statement=f"Compute the derivative of f(x) = {expr}.", expression=expr,
            parameters={"order": 1}, answer_format="expression", expected_answer=ans, points=2.0,
            hints=("Identify the inner linear function.", "Use the chain rule with cos.", f"Multiply by the inner derivative {p}."),
            correction_method="Symbolic derivative equivalence.", solution=ans,
        )
    if fid == "calc_deriv_exp_chain":
        expr = f"exp({p}*x^2)"
        ans = f"{2 * p}*x*exp({p}*x^2)"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="derivatives", difficulty="advanced",
            statement=f"Compute the derivative of f(x) = {expr}.", expression=expr,
            parameters={"order": 1}, answer_format="expression", expected_answer=ans, points=2.5,
            hints=("Differentiate the outer exponential first.", "Multiply by the derivative of the exponent u(x).", f"The derivative of {p}*x^2 is {2*p}*x."),
            correction_method="Symbolic derivative equivalence.", solution=ans,
        )
    if fid == "calc_anti_power":
        n = k + 2
        expr = f"{n}*x^{n - 1}"
        ans = f"x^{n}"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="antiderivatives", difficulty="beginner",
            statement=f"Find an antiderivative of f(x) = {expr}.", expression=expr,
            parameters={}, answer_format="expression", expected_answer=ans, points=2.0,
            hints=("Reverse the power rule.", "Increment the exponent and divide by the new exponent.", "Differentiate your candidate to verify it equals the integrand."),
            correction_method="Symbolic differentiation of candidate.", solution=f"{ans} (+ C)",
        )
    if fid == "calc_anti_trig":
        expr = f"{p}*cos({p}*x)"
        ans = f"sin({p}*x)"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="antiderivatives", difficulty="intermediate",
            statement=f"Find an antiderivative of f(x) = {expr}.", expression=expr,
            parameters={}, answer_format="expression", expected_answer=ans, points=2.0,
            hints=("Which trigonometric function differentiates to cos?", "Account for the inner frequency factor.", f"Differentiate sin({p}*x) to check the factor."),
            correction_method="Symbolic differentiation of candidate.", solution=f"{ans} (+ C)",
        )
    if fid == "calc_anti_exp_sub":
        expr = f"x*exp({p}*x^2)"
        ans = f"exp({p}*x^2)/{2 * p}"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="antiderivatives", difficulty="advanced",
            statement=f"Find an antiderivative of f(x) = {expr}.", expression=expr,
            parameters={}, answer_format="expression", expected_answer=ans, points=2.5,
            hints=("Try substitution u = exponent.", "Compare d/dx(exp(p*x^2)) with x*exp(p*x^2).", f"Divide by the chain-rule constant {2 * p}."),
            correction_method="Symbolic differentiation of candidate.", solution=f"{ans} (+ C)",
        )
    if fid == "calc_defint_poly":
        expr = f"{p}*x^2"
        ans = str(sp.Rational(p, 3))
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="definite_integrals", difficulty="beginner",
            statement=f"Evaluate the definite integral of {expr} on [0, 1].", expression=expr,
            parameters={"lower": "0", "upper": "1"}, answer_format="scalar", expected_answer=ans, points=2.0,
            hints=("Find an antiderivative F(x) first.", "Evaluate F(1) - F(0).", f"F(x) = {p}*x^3/3."),
            correction_method="Exact definite integral comparison.", solution=ans,
        )
    if fid == "calc_defint_trig":
        expr = f"{p}*sin(x)"
        ans = str(2 * p)
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="definite_integrals", difficulty="intermediate",
            statement=f"Evaluate the definite integral of {expr} on [0, pi].", expression=expr,
            parameters={"lower": "0", "upper": "pi"}, answer_format="scalar", expected_answer=ans, points=2.0,
            hints=("An antiderivative of sin(x) is -cos(x).", "Evaluate carefully at pi and 0: cos(pi) = -1, cos(0) = 1.", "Subtract F(0) from F(pi) watching the minus signs."),
            correction_method="Exact definite integral comparison.", solution=ans,
        )
    if fid == "calc_limit_sinc":
        expr = f"sin({p}*x)/x"
        ans = str(p)
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="limits", difficulty="intermediate",
            statement=f"Evaluate the limit of {expr} as x -> 0.", expression=expr,
            parameters={"point": "0", "direction": "both"}, answer_format="scalar", expected_answer=ans, points=2.0,
            hints=("This is an indeterminate 0/0 form.", "Use the standard limit lim_{u->0} sin(u)/u = 1.", f"Rewrite as {p} * sin({p}*x)/({p}*x)."),
            correction_method="Exact limit comparison.", solution=ans,
        )
    if fid == "calc_cont_ext":
        expr = f"({p}*sin(x))/x"
        ans = str(p)
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="continuity", difficulty="intermediate",
            statement=f"Find the value f(0) that continuously extends f(x) = {expr} at x = 0.", expression=expr,
            parameters={"point": "0"}, answer_format="scalar", expected_answer=ans, points=2.0,
            hints=("A continuous extension must equal the two-sided limit at x = 0.", "Compute lim_{x->0} sin(x)/x.", f"Multiply the standard limit by {p}."),
            correction_method="Exact limit continuity extension.", solution=ans,
        )
    if fid == "calc_taylor_exp":
        deg = min(4, (k % 3) + 2)
        expr = f"exp({p}*x)" if p <= 2 else "exp(x)"
        poly = str(taylor_polynomial(expr, "0", deg)["polynomial"])
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="taylor", difficulty="advanced",
            statement=f"Find the degree-{deg} Taylor polynomial of {expr} at x = 0.", expression=expr,
            parameters={"point": "0", "degree": deg}, answer_format="expression", expected_answer=poly, points=2.5,
            hints=("Use sum_{j=0}^n f^(j)(0)/j! * x^j.", "Check the factorial denominators 2!, 3!, ...", f"Substitute u = {'x' if expr == 'exp(x)' else f'{p}*x'} into the Maclaurin series of exp(u)."),
            correction_method="Exact Taylor polynomial equivalence.", solution=poly,
        )
    if fid == "calc_crit_cubic":
        # x^3 - 3*p^2*x -> stationary points -p, p
        coeff = 3 * p * p
        expr = f"x^3 - {coeff}*x"
        ans = f"{-p}, {p}"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="calculus", skill="stationary_points", difficulty="intermediate",
            statement=f"Find the stationary x-values (comma-separated) of f(x) = {expr}.", expression=expr,
            parameters={}, answer_format="expression", expected_answer=ans, points=2.0,
            hints=("Solve f'(x) = 0.", "Factor out 3 from 3*x^2 - 3*p^2.", f"Solve x^2 = {p*p} for both real roots."),
            correction_method="Exact real root set comparison.", solution=ans,
        )

    # Linear Algebra (8 families)
    if fid == "la_add_2x2":
        a = [[p, 1], [0, p + 1]]
        b = [[1, 2], [3, -1]]
        res = [[p + 1, 3], [3, p]]
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="linear_algebra", skill="matrix_operations", difficulty="beginner",
            statement=f"Compute A + B for A = {a} and B = {b}.", expression=json.dumps(a),
            parameters={"operation": "add", "rows": a, "other": b}, answer_format="matrix",
            expected_answer=json.dumps(res), points=2.0,
            hints=("Add matrices entry by entry.", "Check row 1 column 1 and row 2 column 2.", "Verify signs in the bottom-right entry."),
            correction_method="Exact elementwise matrix comparison.", solution=json.dumps(res),
        )
    if fid == "la_mult_2x2":
        a = [[1, p], [0, 2]]
        b = [[2, 0], [1, 1]]
        res = [[2 + p, p], [2, 2]]
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="linear_algebra", skill="matrix_operations", difficulty="intermediate",
            statement=f"Compute A * B for A = {a} and B = {b}.", expression=json.dumps(a),
            parameters={"operation": "multiply", "rows": a, "other": b}, answer_format="matrix",
            expected_answer=json.dumps(res), points=2.0,
            hints=("Entry (i, j) is row i of A dotted with column j of B.", "Remember matrix multiplication is not commutative.", "Check top-left entry: 1*2 + p*1."),
            correction_method="Exact matrix product comparison.", solution=json.dumps(res),
        )
    if fid == "la_det_2x2":
        a = [[p + 1, 1], [3, 4]]
        det_val = str(4 * (p + 1) - 3)
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="linear_algebra", skill="determinants", difficulty="beginner",
            statement=f"Compute det(A) for A = {a}.", expression=json.dumps(a),
            parameters={"operation": "determinant", "rows": a}, answer_format="scalar",
            expected_answer=det_val, points=2.0,
            hints=("For a 2×2 matrix [[a,b],[c,d]], det = ad - bc.", "Compute the main diagonal product first.", f"Subtract 3*1 from {p+1}*4."),
            correction_method="Exact determinant comparison.", solution=det_val,
        )
    if fid == "la_inv_2x2":
        a = [[1, p], [0, 1]]
        inv = [[1, -p], [0, 1]]
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="linear_algebra", skill="inverses", difficulty="intermediate",
            statement=f"Find A⁻¹ for A = {a}.", expression=json.dumps(a),
            parameters={"operation": "inverse", "rows": a}, answer_format="matrix",
            expected_answer=json.dumps(inv), points=2.0,
            hints=("Check det(A) first (here det(A) = 1).", "Apply the 2×2 inverse formula (1/det)*[[d,-b],[-c,a]].", "Verify that A * A⁻¹ = I₂."),
            correction_method="Exact inverse matrix comparison.", solution=json.dumps(inv),
        )
    if fid == "la_rank_rect":
        a = [[1, 2, p], [2, 4, 2 * p]]
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="linear_algebra", skill="rank", difficulty="beginner",
            statement=f"Find the rank of A = {a}.", expression=json.dumps(a),
            parameters={"operation": "rank", "rows": a}, answer_format="scalar",
            expected_answer="1", points=1.5,
            hints=("Compare the second row to the first row.", "Row-reduce to count non-zero pivot rows.", "Row 2 is 2 * Row 1."),
            correction_method="Exact matrix rank comparison.", solution="1",
        )
    if fid == "la_sys_unique":
        a = [[1, 1], [1, -1]]
        b = [p + 2, p]
        sol = f"{p + 1}, 1"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="linear_algebra", skill="linear_systems", difficulty="intermediate",
            statement=f"Solve AX = B (comma-separated x₁, x₂) for A = {a}, B = {b}.", expression=json.dumps(a),
            parameters={"coefficients": a, "values": b}, answer_format="system",
            expected_answer=sol, points=2.0,
            hints=("Add the two equations to eliminate x₂.", "Check rank(A) = rank([A|B]) = 2.", f"2*x₁ = {2*p + 2}."),
            correction_method="Exact linear system verification.", solution=sol,
        )
    if fid == "la_sys_inf":
        a = [[1, 2], [2, 4]]
        b = [p, 2 * p]
        sol = f"{p} - 2*t_1, t_1"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="linear_algebra", skill="linear_systems", difficulty="advanced",
            statement=f"Give a parametric solution (e.g. a - 2*t_1, t_1) for A = {a}, B = {b}.", expression=json.dumps(a),
            parameters={"coefficients": a, "values": b}, answer_format="system",
            expected_answer=sol, points=2.5,
            hints=("Compare rank(A) and rank([A|B]); both equal 1 < 2.", "Choose x₂ = t_1 as a free parameter.", "Express x₁ in terms of t_1 from the first equation."),
            correction_method="Equivalent affine parametrization verification.", solution=sol,
        )
    if fid == "la_eigen_2x2":
        # Upper triangular [[p, 1], [0, p+2]] -> eigenvalues p, p+2
        a = [[p, 1], [0, p + 2]]
        ans = f"{p}, {p + 2}"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="linear_algebra", skill="eigenvalues", difficulty="advanced",
            statement=f"Find the eigenvalues (comma-separated) of A = {a}.", expression=json.dumps(a),
            parameters={"rows": a}, answer_format="expression", expected_answer=ans, points=2.5,
            hints=("Solve det(λI - A) = 0.", "Notice A is upper triangular.", "The eigenvalues of a triangular matrix are its diagonal entries."),
            correction_method="Exact eigenvalue set comparison.", solution=ans,
        )

    # Fourier (6 families)
    if fid == "four_parity":
        is_even = k % 2 == 0
        expr = f"cos({p}*x)" if is_even else f"sin({p}*x)"
        ans = "even" if is_even else "odd"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="fourier", skill="parity", difficulty="beginner",
            statement=f"Classify the parity (even / odd) of f(x) = {expr} on [-π, π].", expression=expr,
            parameters={}, answer_format="parity", expected_answer=ans, points=1.5,
            hints=("Evaluate f(-x) and compare with f(x) and -f(x).", "Recall cos(-u) = cos(u) and sin(-u) = -sin(u).", f"Here f(-x) = {'f(x)' if is_even else '-f(x)'}."),
            correction_method="Exact parity check.", solution=ans,
        )
    if fid == "four_a0_const":
        expr = str(p)
        ans = str(2 * p)
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="fourier", skill="fourier_a0", difficulty="beginner",
            statement=f"Compute a₀ (recall constant term is a₀/2) for f(x) = {expr} on [-π, π].", expression=expr,
            parameters={}, answer_format="scalar", expected_answer=ans, points=2.0,
            hints=("Use a₀ = (1/π) ∫_{-π}^{π} f(x) dx.", "Do not confuse a₀ with the constant term a₀/2.", f"The integral of {expr} on [-π, π] is {2*p}*π."),
            correction_method="Exact Fourier a0 comparison.", solution=ans,
        )
    if fid == "four_a0_quad":
        expr = f"{p}*x^2"
        ans = f"{2 * p}*pi^2/3"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="fourier", skill="fourier_a0", difficulty="intermediate",
            statement=f"Compute a₀ for f(x) = {expr} on [-π, π].", expression=expr,
            parameters={}, answer_format="scalar", expected_answer=ans, points=2.0,
            hints=("f(x) is even, so a₀ = (2/π) ∫_{0}^{π} f(x) dx.", "Integrate x^2 to get x^3/3.", f"Multiply 2*π^2/3 by {p}."),
            correction_method="Exact Fourier a0 comparison.", solution=ans,
        )
    if fid == "four_an_cos":
        expr = f"{p}*cos(x)"
        ans = str(p)
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="fourier", skill="fourier_an", difficulty="intermediate",
            statement=f"Compute the first cosine coefficient a₁ for f(x) = {expr} on [-π, π].", expression=expr,
            parameters={"coeff": "a1"}, answer_format="scalar", expected_answer=ans, points=2.0,
            hints=("Use orthogonality of cos(n*x) on [-π, π].", "A pure cos(x) term directly gives a₁.", f"Here a₁ equals the coefficient {p}."),
            correction_method="Exact Fourier a1 comparison.", solution=ans,
        )
    if fid == "four_bn_sin":
        expr = f"{p}*sin(x)"
        ans = str(p)
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="fourier", skill="fourier_bn", difficulty="intermediate",
            statement=f"Compute the first sine coefficient b₁ for f(x) = {expr} on [-π, π].", expression=expr,
            parameters={"coeff": "b1"}, answer_format="scalar", expected_answer=ans, points=2.0,
            hints=("Use orthogonality of sin(n*x) on [-π, π].", "f(x) is odd, so all aₙ vanish.", f"Here b₁ equals {p}."),
            correction_method="Exact Fourier b1 comparison.", solution=ans,
        )
    if fid == "four_bn_linear":
        expr = f"{p}*x"
        ans = str(2 * p)
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="fourier", skill="fourier_bn", difficulty="advanced",
            statement=f"Compute b₁ for f(x) = {expr} on [-π, π].", expression=expr,
            parameters={"coeff": "b1"}, answer_format="scalar", expected_answer=ans, points=2.5,
            hints=("Integrate by parts: (2/π) ∫_{0}^{π} x*sin(x) dx.", "Recall ∫ x*sin(x) dx = sin(x) - x*cos(x).", f"Multiply the b₁ of x (which is 2) by {p}."),
            correction_method="Exact Fourier b1 comparison.", solution=ans,
        )

    # ODE (6 families)
    if fid == "ode_first_exp":
        rhs = f"{p}*y"
        ans = f"exp({p}*x)"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="ode", skill="first_order_ode", difficulty="beginner",
            statement=f"Give a solution y(x) satisfying y' = {rhs} with y(0) = 1.", expression=rhs,
            parameters={"rhs": rhs, "ic": [["0", "1", 0]]}, answer_format="expression", expected_answer=ans, points=2.0,
            hints=("Which function has derivative proportional to itself?", "Try exp(r*x) and match the factor r.", f"Here r = {p} and exp(0) = 1."),
            correction_method="Symbolic ODE substitution + IC.", solution=ans,
        )
    if fid == "ode_first_decay":
        rhs = f"-{p}*y"
        ans = f"exp(-{p}*x)"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="ode", skill="first_order_ode", difficulty="beginner",
            statement=f"Give a solution y(x) satisfying y' + {p}*y = 0 with y(0) = 1.", expression=rhs,
            parameters={"rhs": rhs, "ic": [["0", "1", 0]]}, answer_format="expression", expected_answer=ans, points=2.0,
            hints=("Rewrite as y' = -k*y.", "Use exponential decay exp(-k*x).", f"Set k = {p} and check y(0) = 1."),
            correction_method="Symbolic ODE substitution + IC.", solution=ans,
        )
    if fid == "ode_first_linear":
        rhs = f"{p}*x - y"
        ans = f"{p}*x - {p} + {p}*exp(-x)"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="ode", skill="first_order_ode", difficulty="intermediate",
            statement=f"Give a solution y(x) satisfying y' + y = {p}*x with y(0) = 0.", expression=rhs,
            parameters={"rhs": rhs, "ic": [["0", "0", 0]]}, answer_format="expression", expected_answer=ans, points=2.5,
            hints=("Combine homogeneous solution C*exp(-x) with a linear particular solution A*x + B.", "Substitute A*x + B into y' + y = p*x to find A and B.", "Choose C so that y(0) = 0."),
            correction_method="Symbolic ODE substitution + IC.", solution=ans,
        )
    if fid == "ode_second_trig":
        c_val = p * p
        ans = f"cos({p}*x)"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="ode", skill="second_order_ode", difficulty="intermediate",
            statement=f"Give a solution y(x) satisfying y'' + {c_val}*y = 0 with y(0) = 1.", expression=f"y'' + {c_val}*y = 0",
            parameters={"a": "1", "b": "0", "c": str(c_val), "forcing": "0", "ic": [["0", "1", 0]]},
            answer_format="expression", expected_answer=ans, points=2.0,
            hints=("The characteristic equation is r^2 + ω^2 = 0.", "Try cos(ω*x) or sin(ω*x).", f"Here ω = {p} and cos(0) = 1."),
            correction_method="Symbolic 2nd-order ODE substitution + IC.", solution=ans,
        )
    if fid == "ode_second_real_roots":
        # (r - 1)(r - (p+1)) = r^2 - (p+2)r + (p+1)
        b_val = -(p + 2)
        c_val = p + 1
        ans = f"exp(x) + exp({p + 1}*x)"
        return CatalogExercise(
            id=ex_id, family_id=fid, discipline="ode", skill="second_order_ode", difficulty="advanced",
            statement=f"Give a non-trivial solution y(x) satisfying y'' + ({b_val})*y' + {c_val}*y = 0.",
            expression=f"y'' + ({b_val})*y' + {c_val}*y = 0",
            parameters={"a": "1", "b": str(b_val), "c": str(c_val), "forcing": "0", "ic": []},
            answer_format="expression", expected_answer=ans, points=2.5,
            hints=("Solve the characteristic equation r^2 + b*r + c = 0.", "One root is r = 1.", f"Factor as (r - 1)(r - {p + 1}) = 0."),
            correction_method="Symbolic 2nd-order ODE substitution.", solution=ans,
        )
    # ode_second_ic
    ans = f"{p}*sin(x)"
    return CatalogExercise(
        id=ex_id, family_id=fid, discipline="ode", skill="initial_conditions", difficulty="advanced",
        statement=f"Give the particular solution of y'' + y = 0 with y(0) = 0 and y'(0) = {p}.",
        expression="y'' + y = 0",
        parameters={"a": "1", "b": "0", "c": "1", "forcing": "0", "ic": [["0", "0", 0], ["0", str(p), 1]]},
        answer_format="expression", expected_answer=ans, points=2.5,
        hints=("General solution is A*cos(x) + B*sin(x).", "y(0) = 0 forces A = 0.", f"Compute y'(0) = B to match {p}."),
        correction_method="Symbolic 2nd-order ODE substitution + IC.", solution=ans,
    )


def verify_exercise_reference(ex: CatalogExercise) -> bool:
    """Validate an exercise's reference answer using the real symbolic engine."""
    fid = ex.family_id
    if fid.startswith("calc_deriv_"):
        return verify_derivative(ex.expression, ex.expected_answer).verdict == "correct"
    if fid.startswith("calc_anti_"):
        return verify_antiderivative(ex.expression, ex.expected_answer).verdict == "correct"
    if fid.startswith("calc_defint_"):
        res = definite_integral(ex.expression, str(ex.parameters["lower"]), str(ex.parameters["upper"]))
        return equivalent(str(res["value"]), ex.expected_answer)["verdict"] == "correct"
    if fid == "calc_limit_sinc":
        res = calculate_limit(ex.expression, "0", "both")
        return res["verdict"] == "exists" and equivalent(str(res["value"]), ex.expected_answer)["verdict"] == "correct"
    if fid == "calc_cont_ext":
        res = continuity(ex.expression, "0")
        return equivalent(str(res["limit"]), ex.expected_answer)["verdict"] == "correct"
    if fid == "calc_taylor_exp":
        res = taylor_polynomial(ex.expression, "0", int(ex.parameters["degree"]))  # type: ignore[arg-type]
        return equivalent(str(res["polynomial"]), ex.expected_answer)["verdict"] == "correct"
    if fid == "calc_crit_cubic":
        res = critical_points(ex.expression)
        return res["verdict"] == "complete" and len(res["critical_points"]) == 2  # type: ignore[arg-type]
    if fid in {"la_add_2x2", "la_mult_2x2", "la_inv_2x2"}:
        res = verify_matrix_answer(
            ex.parameters["rows"],  # type: ignore[arg-type]
            str(ex.parameters["operation"]),
            json.loads(ex.expected_answer),
            other=ex.parameters.get("other"),  # type: ignore[arg-type]
        )
        return bool(res["verified"])
    if fid in {"la_det_2x2", "la_rank_rect"}:
        res = verify_matrix_answer(
            ex.parameters["rows"],  # type: ignore[arg-type]
            str(ex.parameters["operation"]),
            ex.expected_answer,
        )
        return bool(res["verified"])
    if fid in {"la_sys_unique", "la_sys_inf"}:
        parts = [s.strip() for s in ex.expected_answer.split(",")]
        res = verify_linear_system_answer(
            ex.parameters["coefficients"],  # type: ignore[arg-type]
            ex.parameters["values"],  # type: ignore[arg-type]
            parts,
        )
        return bool(res["verified"])
    if fid == "la_eigen_2x2":
        res = matrix_operation(ex.parameters["rows"], "eigen", field="real")  # type: ignore[arg-type]
        got = {str(item["eigenvalue"]) for item in res["result"]}  # type: ignore[attr-defined]
        want = {s.strip() for s in ex.expected_answer.split(",")}
        return got == want
    if fid == "four_parity":
        return fourier_coefficients(ex.expression, 1)["parity"] == ex.expected_answer
    if fid.startswith("four_"):
        fc = fourier_coefficients(ex.expression, 1)
        if fid in {"four_a0_const", "four_a0_quad"}:
            return equivalent(str(fc["a0"]), ex.expected_answer)["verdict"] == "correct"
        if fid == "four_an_cos":
            return equivalent(str(fc["an"][0]), ex.expected_answer)["verdict"] == "correct"  # type: ignore[index]
        return equivalent(str(fc["bn"][0]), ex.expected_answer)["verdict"] == "correct"  # type: ignore[index]
    if fid.startswith("ode_first_"):
        ics = [(c[0], c[1], int(c[2])) for c in ex.parameters["ic"]]  # type: ignore[index]
        return bool(verify_first_order_solution(str(ex.parameters["rhs"]), ex.expected_answer, ics)["verified"])
    if fid.startswith("ode_second_"):
        ics = [(c[0], c[1], int(c[2])) for c in ex.parameters["ic"]]  # type: ignore[index]
        return bool(
            verify_constant_coefficient_solution(
                str(ex.parameters["a"]),
                str(ex.parameters["b"]),
                str(ex.parameters["c"]),
                str(ex.parameters["forcing"]),
                ex.expected_answer,
                ics,
            )["verified"]
        )
    return False


def build_catalog() -> list[CatalogExercise]:
    items: list[CatalogExercise] = []
    for spec in EXERCISE_FAMILIES:
        for k in range(spec.variants_count):
            items.append(_build_exercise(spec, k))
    return items


_CATALOG_CACHE: dict[str, CatalogExercise] | None = None


def get_catalog_map() -> dict[str, CatalogExercise]:
    global _CATALOG_CACHE
    if _CATALOG_CACHE is None:
        _CATALOG_CACHE = {ex.id: ex for ex in build_catalog()}
    return _CATALOG_CACHE


def get_catalog_exercise(exercise_id: str) -> CatalogExercise:
    catalog = get_catalog_map()
    if exercise_id not in catalog:
        raise ValueError("Unknown exercise identifier.")
    return catalog[exercise_id]


def generate_practice_exercises(
    *,
    discipline: Discipline | None = None,
    skill: str | None = None,
    difficulty: Difficulty | None = None,
    count: int = 10,
    seed: int = 20261214,
    exclude_ids: set[str] | None = None,
) -> list[CatalogExercise]:
    pool = list(get_catalog_map().values())
    if discipline is not None:
        pool = [ex for ex in pool if ex.discipline == discipline]
    if skill is not None:
        pool = [ex for ex in pool if ex.skill == skill]
    if difficulty is not None:
        pool = [ex for ex in pool if ex.difficulty == difficulty]
    if exclude_ids:
        filtered = [ex for ex in pool if ex.id not in exclude_ids]
        if filtered:
            pool = filtered
    if not pool:
        raise ValueError("No exercises match the selected filters.")
    rng = random.Random(seed)
    n = min(count, len(pool))
    return rng.sample(pool, n)


def verify_catalog_submission(
    exercise_id: str,
    proposed: object,
    *,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    ex = get_catalog_exercise(exercise_id)
    if proposed is None or (isinstance(proposed, str) and not proposed.strip()):
        return {
            "exercise_id": ex.id,
            "verdict": "unanswered",
            "verified": False,
            "expected": ex.expected_answer if reveal_answer else None,
            "hint": ex.hints[min(3, max(1, hint_level)) - 1],
            "explanation": "No answer was submitted.",
        }

    fid = ex.family_id
    verdict: str = "incorrect"

    try:
        if ex.answer_format == "matrix":
            mat = json.loads(proposed) if isinstance(proposed, str) else proposed
            res = verify_matrix_answer(
                ex.parameters["rows"],  # type: ignore[arg-type]
                str(ex.parameters["operation"]),
                mat,
                other=ex.parameters.get("other"),  # type: ignore[arg-type]
            )
            verdict = str(res["verdict"])
        elif ex.answer_format == "system":
            parts = (
                [s.strip() for s in proposed.split(",") if s.strip()]
                if isinstance(proposed, str)
                else list(proposed)  # type: ignore[arg-type]
            )
            res = verify_linear_system_answer(
                ex.parameters["coefficients"],  # type: ignore[arg-type]
                ex.parameters["values"],  # type: ignore[arg-type]
                parts,
            )
            verdict = str(res["verdict"])
        elif ex.answer_format == "parity":
            norm = str(proposed).strip().lower()
            verdict = "correct" if norm == ex.expected_answer else "incorrect"
        elif fid in {"la_det_2x2", "la_rank_rect"}:
            res = verify_matrix_answer(
                ex.parameters["rows"],  # type: ignore[arg-type]
                str(ex.parameters["operation"]),
                str(proposed),
            )
            verdict = str(res["verdict"])
        elif fid == "la_eigen_2x2" or fid == "calc_crit_cubic":
            got_items = [sp.simplify(parse_expression(s.strip())) for s in str(proposed).split(",") if s.strip()]
            want_items = [sp.simplify(parse_expression(s.strip())) for s in ex.expected_answer.split(",")]
            if not got_items:
                verdict = "incorrect"
            else:
                ok_all = all(any(sp.simplify(w - g).equals(0) is True for g in got_items) for w in want_items)
                ok_sub = all(any(sp.simplify(w - g).equals(0) is True for w in want_items) for g in got_items)
                verdict = "correct" if (ok_all and ok_sub) else "incorrect"
        elif fid.startswith("calc_deriv_"):
            verdict = verify_derivative(ex.expression, str(proposed), language=language).verdict
        elif fid.startswith("calc_anti_"):
            verdict = verify_antiderivative(ex.expression, str(proposed), language=language).verdict
        elif fid.startswith("ode_first_"):
            ics = [(c[0], c[1], int(c[2])) for c in ex.parameters["ic"]]  # type: ignore[index]
            verdict = str(verify_first_order_solution(str(ex.parameters["rhs"]), str(proposed), ics)["verdict"])
        elif fid.startswith("ode_second_"):
            ics = [(c[0], c[1], int(c[2])) for c in ex.parameters["ic"]]  # type: ignore[index]
            verdict = str(
                verify_constant_coefficient_solution(
                    str(ex.parameters["a"]),
                    str(ex.parameters["b"]),
                    str(ex.parameters["c"]),
                    str(ex.parameters["forcing"]),
                    str(proposed),
                    ics,
                )["verdict"]
            )
        else:
            # Scalar / expression / Taylor / Fourier / definite integral / limit
            verdict = str(equivalent(ex.expected_answer, str(proposed))["verdict"])
    except (ExpressionError, ValueError, TypeError, json.JSONDecodeError) as exc:
        raise ExpressionError(str(exc)) from exc

    verified = verdict == "correct"
    hint = None if verified else ex.hints[min(3, max(1, hint_level)) - 1]
    show_sol = verified or reveal_answer
    return {
        "exercise_id": ex.id,
        "discipline": ex.discipline,
        "skill": ex.skill,
        "verdict": verdict,
        "verified": verified,
        "expected": ex.expected_answer if show_sol else None,
        "solution": ex.solution if show_sol else None,
        "hint": hint,
        "correction_method": ex.correction_method,
    }


def catalog_summary() -> dict[str, object]:
    catalog = list(get_catalog_map().values())
    by_discipline: dict[str, int] = {}
    skills: dict[str, list[str]] = {}
    for spec in EXERCISE_FAMILIES:
        by_discipline[spec.discipline] = by_discipline.get(spec.discipline, 0) + spec.variants_count
        skills.setdefault(spec.discipline, [])
        if spec.skill not in skills[spec.discipline]:
            skills[spec.discipline].append(spec.skill)
    return {
        "family_count": len(EXERCISE_FAMILIES),
        "total_variants": len(catalog),
        "by_discipline": by_discipline,
        "skills": skills,
    }
