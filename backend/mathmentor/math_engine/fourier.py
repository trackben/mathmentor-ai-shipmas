"""Fourier coefficient helper for supported periodic functions on [-pi, pi]."""

import sympy as sp

from .parser import ExpressionError, parse_expression, x

FOURIER_CONVENTION = "f(x) ~ a0/2 + sum(an*cos(n*x) + bn*sin(n*x)); interval [-pi, pi]"


def fourier_coefficients(expression: str, terms: int = 5) -> dict[str, object]:
    if not 1 <= terms <= 20:
        raise ValueError("terms must be between 1 and 20.")
    function = parse_expression(expression)
    a0 = sp.integrate(function, (x, -sp.pi, sp.pi)) / sp.pi
    an = [
        sp.integrate(function * sp.cos(n * x), (x, -sp.pi, sp.pi)) / sp.pi
        for n in range(1, terms + 1)
    ]
    bn = [
        sp.integrate(function * sp.sin(n * x), (x, -sp.pi, sp.pi)) / sp.pi
        for n in range(1, terms + 1)
    ]
    if any(value.has(sp.Integral) for value in [a0, *an, *bn]):
        raise ExpressionError("This function is outside the current Fourier integration support.")
    return {
        "interval": "[-pi, pi]",
        "convention": FOURIER_CONVENTION,
        "a0": sp.sstr(sp.simplify(a0)),
        "constant_term": sp.sstr(sp.simplify(a0 / 2)),
        "an": [sp.sstr(sp.simplify(v)) for v in an],
        "bn": [sp.sstr(sp.simplify(v)) for v in bn],
        "parity": _parity(function),
    }


def _parity(function: sp.Expr) -> str:
    if sp.simplify(function.subs(x, -x) - function) == 0:
        return "even"
    if sp.simplify(function.subs(x, -x) + function) == 0:
        return "odd"
    return "neither_or_undetermined"


def fourier_series(expression: str, terms: int = 5, samples: int = 41) -> dict[str, object]:
    """Return the canonical partial sum and bounded numeric points for a local plot."""
    if not 3 <= samples <= 201 or samples % 2 == 0:
        raise ValueError("samples must be an odd number between 3 and 201.")
    coefficients = fourier_coefficients(expression, terms)
    a0 = parse_expression(str(coefficients["a0"]))
    an = [parse_expression(item) for item in coefficients["an"]]
    bn = [parse_expression(item) for item in coefficients["bn"]]
    partial = a0 / 2
    for index, (cosine, sine) in enumerate(zip(an, bn), start=1):
        partial += cosine * sp.cos(index * x) + sine * sp.sin(index * x)
    source = parse_expression(expression)
    points = []
    for index in range(samples):
        point = -sp.pi + 2 * sp.pi * index / (samples - 1)
        value = sp.N(partial.subs(x, point), 12)
        original = sp.N(source.subs(x, point), 12)
        points.append(
            {
                "x": float(point),
                "partial_sum": float(value)
                if value.is_finite is True and value.is_real is True
                else None,
                "function": float(original)
                if original.is_finite is True and original.is_real is True
                else None,
            }
        )
    return {
        **coefficients,
        "partial_sum": sp.sstr(sp.trigsimp(partial)),
        "samples": points,
    }


def verify_fourier_series(
    expression: str, submitted_a0: str, submitted_an: list[str], submitted_bn: list[str]
) -> dict[str, object]:
    """Check submitted coefficients against exact supported coefficients."""
    if not 1 <= len(submitted_an) <= 20 or len(submitted_an) != len(submitted_bn):
        raise ValueError("Provide equal a_n and b_n lists with 1 to 20 terms.")
    expected = fourier_coefficients(expression, len(submitted_an))
    submitted = [submitted_a0, *submitted_an, *submitted_bn]
    labels = [
        "a0",
        *[f"a{n}" for n in range(1, len(submitted_an) + 1)],
        *[f"b{n}" for n in range(1, len(submitted_bn) + 1)],
    ]
    expected_values = [expected["a0"], *expected["an"], *expected["bn"]]
    differences: list[sp.Expr] = []
    mismatches: list[str] = []
    inconclusive = False
    for label, got_text, want_text in zip(labels, submitted, expected_values):
        got = parse_expression(got_text)
        want = parse_expression(want_text)
        if got.has(x):
            raise ExpressionError("Fourier coefficients must be constants, not expressions in x.")
        difference = sp.simplify(got - want)
        differences.append(difference)
        if difference == 0 or difference.equals(0) is True:
            continue
        if difference.equals(0) is False:
            mismatches.append(label)
        else:
            inconclusive = True
    verdict = "incorrect" if mismatches else ("inconclusive" if inconclusive else "correct")
    return {
        "verdict": verdict,
        "verified": verdict == "correct",
        "convention": FOURIER_CONVENTION,
        "mismatches": mismatches,
        "terms_checked": len(submitted_an),
        "domain": "Fourier coefficients computed on [-pi, pi]; coefficient equality does not alone imply pointwise convergence everywhere.",
    }
