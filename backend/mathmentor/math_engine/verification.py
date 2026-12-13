"""Calculus answer verification with conservative conclusions and domain notes."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

import sympy as sp

from .parser import (
    parse_expression,
    source_domain_restrictions,
    source_expression_defined_at,
    x,
)

Verdict = Literal["correct", "incorrect", "inconclusive"]
_RATIONAL_CHECK_POINTS = (
    sp.Integer(0),
    sp.Integer(1),
    sp.Integer(-1),
    sp.Integer(2),
    sp.Integer(-2),
    sp.Rational(1, 2),
    sp.Rational(-1, 2),
)


def _symbolic_verdict(residual: sp.Expr, sources: tuple[str, ...]) -> Verdict:
    """Use symbolic equality first; exact in-domain counterexamples can prove inequality."""
    if residual == 0 or residual.equals(0) is True:
        return "correct"
    # Every real logarithm argument in the supported expressions is positive on
    # the reported common domain, so real log identities are valid there.
    if residual.has(sp.log) and sp.simplify(sp.logcombine(residual, force=True)) == 0:
        return "correct"
    if residual.equals(0) is False:
        return "incorrect"
    for point in _RATIONAL_CHECK_POINTS:
        if any(source_expression_defined_at(source, point) is False for source in sources):
            continue
        value = residual.subs(x, point)
        if value.is_finite is True and value.equals(0) is False:
            return "incorrect"
    return "inconclusive"


@dataclass
class Verification:
    verdict: Verdict
    task: str
    verified: bool
    expected: str | None
    submitted: str
    derivative: str | None
    difference: str | None
    explanation: str
    hint: str | None
    domain: str

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def verify_antiderivative(
    integrand: str,
    proposed: str,
    *,
    reveal_answer: bool = False,
    language: Literal["en", "fr", "ar"] = "en",
) -> Verification:
    """Differentiate the proposal and compare it with the requested integrand."""
    target = parse_expression(integrand)
    candidate = parse_expression(proposed)
    expected = sp.integrate(target, x) if reveal_answer else None
    derivative = sp.diff(candidate, x)
    residual = derivative - target
    try:
        simplified = sp.simplify(residual)
        verdict: Verdict
        verdict = _symbolic_verdict(simplified, (integrand, proposed))
    except (TypeError, ValueError, NotImplementedError, RecursionError):
        simplified = residual
        verdict = "inconclusive"

    candidate_text = sp.sstr(candidate)
    derivative_text = sp.sstr(derivative)
    messages = {
        "en": {
            "correct": f"Differentiating your proposal gives {derivative_text}, which matches the integrand.",
            "incorrect": f"Differentiating your proposal gives {derivative_text}; compare it with the integrand.",
            "inconclusive": "The symbolic system could not establish equivalence, so this is inconclusive.",
            "hint": "Check the constant factor introduced by the chain rule.",
            "uncertain": "Try simplifying your expression or state the domain where it should hold.",
        },
        "fr": {
            "correct": f"La dérivée de votre proposition est {derivative_text}, ce qui correspond à l’intégrande.",
            "incorrect": f"La dérivée de votre proposition est {derivative_text} ; comparez-la à l’intégrande.",
            "inconclusive": "Le calcul symbolique n’a pas pu établir l’équivalence ; le résultat est indéterminé.",
            "hint": "Vérifiez le facteur constant introduit par la règle de la chaîne.",
            "uncertain": "Simplifiez votre expression ou précisez le domaine où elle doit être valable.",
        },
        "ar": {
            "correct": f"مشتقة إجابتك هي {derivative_text}، وهي تطابق الدالة تحت التكامل.",
            "incorrect": f"مشتقة إجابتك هي {derivative_text}؛ قارنها بالدالة تحت التكامل.",
            "inconclusive": "لم يتمكن النظام الرمزي من إثبات التكافؤ، لذا فالنتيجة غير حاسمة.",
            "hint": "تحقق من العامل الثابت الناتج عن قاعدة السلسلة.",
            "uncertain": "حاول تبسيط التعبير أو حدد المجال الذي تريد التحقق فيه.",
        },
    }[language]
    explanation = messages[verdict]
    hint = (
        None
        if verdict == "correct"
        else (messages["hint"] if verdict == "incorrect" else messages["uncertain"])
    )

    domain = common_domain(
        target, candidate, language=language, source_expressions=(integrand, proposed)
    )
    constants_note = {
        "en": "Constants of integration are omitted and may differ on disconnected domain components.",
        "fr": "Les constantes d’intégration sont omises et peuvent différer sur des composantes connexes distinctes.",
        "ar": "ثوابت التكامل محذوفة وقد تختلف بين مكونات المجال المنفصلة.",
    }[language]
    return Verification(
        verdict=verdict,
        task="antiderivative_verification",
        verified=verdict == "correct",
        expected=(
            sp.sstr(expected)
            if expected is not None and expected.has(sp.Integral) is False
            else None
        ),
        submitted=candidate_text,
        derivative=derivative_text,
        difference=sp.sstr(simplified),
        explanation=explanation,
        hint=hint,
        domain=f"{domain}. {constants_note}",
    )


def verify_derivative(
    expression: str,
    proposed: str,
    *,
    language: Literal["en", "fr", "ar"] = "en",
) -> Verification:
    """Compare a submitted derivative with the deterministic derivative of an expression."""
    source = parse_expression(expression)
    candidate = parse_expression(proposed)
    actual = sp.diff(source, x)
    residual = actual - candidate
    try:
        simplified = sp.simplify(residual)
        verdict: Verdict = _symbolic_verdict(simplified, (expression, proposed))
    except (TypeError, ValueError, NotImplementedError, RecursionError):
        simplified = residual
        verdict = "inconclusive"

    actual_text = sp.sstr(actual)
    messages = {
        "en": {
            "correct": f"Differentiating the expression gives {actual_text}, which matches your proposal.",
            "incorrect": "The symbolic comparison found a mismatch. Revisit the differentiation rule you used.",
            "inconclusive": "The symbolic system could not establish equivalence, so this is inconclusive.",
            "hint": "Apply the chain rule to the inner expression, then simplify.",
            "uncertain": "Try simplifying your expression or state the domain where it should hold.",
        },
        "fr": {
            "correct": f"La dérivée est {actual_text}, ce qui correspond à votre proposition.",
            "incorrect": "La comparaison symbolique révèle un écart. Revoyez la règle de dérivation utilisée.",
            "inconclusive": "Le calcul symbolique n’a pas pu établir l’équivalence ; le résultat est indéterminé.",
            "hint": "Appliquez la règle de la chaîne à l’expression intérieure, puis simplifiez.",
            "uncertain": "Simplifiez votre expression ou précisez le domaine où elle doit être valable.",
        },
        "ar": {
            "correct": f"المشتقة هي {actual_text}، وهي تطابق اقتراحك.",
            "incorrect": "أظهر التحقق الرمزي وجود اختلاف. راجع قاعدة الاشتقاق التي استخدمتها.",
            "inconclusive": "لم يتمكن النظام الرمزي من إثبات التكافؤ، لذا فالنتيجة غير حاسمة.",
            "hint": "طبق قاعدة السلسلة على التعبير الداخلي ثم بسّط.",
            "uncertain": "حاول تبسيط التعبير أو حدد المجال الذي تريد التحقق فيه.",
        },
    }[language]
    domain = common_domain(
        source, candidate, language=language, source_expressions=(expression, proposed)
    )
    return Verification(
        verdict=verdict,
        task="derivative_verification",
        verified=verdict == "correct",
        expected=None,
        submitted=sp.sstr(candidate),
        derivative=actual_text if verdict == "correct" else None,
        difference=sp.sstr(simplified) if verdict == "correct" else None,
        explanation=messages[verdict],
        hint=None
        if verdict == "correct"
        else messages["hint" if verdict == "incorrect" else "uncertain"],
        domain=domain,
    )


def derivative(expression: str) -> dict[str, str]:
    expr = parse_expression(expression)
    return {"expression": sp.sstr(sp.diff(expr, x)), "variable": "x"}


def equivalent(left: str, right: str) -> dict[str, object]:
    a, b = parse_expression(left), parse_expression(right)
    difference = sp.simplify(a - b)
    verdict: Verdict = _symbolic_verdict(difference, (left, right))
    return {
        "verdict": verdict,
        "verified": verdict == "correct",
        "difference": sp.sstr(difference),
        "domain": common_domain(a, b, source_expressions=(left, right)),
    }


def common_domain(
    *expressions: sp.Expr,
    language: Literal["en", "fr", "ar"] = "en",
    source_expressions: tuple[str, ...] = (),
) -> str:
    """Describe restrictions detectable in the supported one-variable grammar."""
    restrictions: list[str] = []
    for source in source_expressions:
        for item in source_domain_restrictions(source):
            if item not in restrictions:
                restrictions.append(item)
    for expression in expressions:
        denominator = sp.denom(sp.together(expression))
        if denominator != 1:
            for factor in sp.factor_list(denominator)[1]:
                base = factor[0]
                item = f"{sp.sstr(base)} != 0"
                if item not in restrictions:
                    restrictions.append(item)
        for logarithm in expression.atoms(sp.log):
            item = f"{sp.sstr(logarithm.args[0])} > 0"
            if item not in restrictions:
                restrictions.append(item)
        for root in expression.atoms(sp.Pow):
            if root.exp == sp.Rational(1, 2):
                item = f"{sp.sstr(root.base)} >= 0"
                if item not in restrictions:
                    restrictions.append(item)
        for tangent in expression.atoms(sp.tan):
            item = f"cos({sp.sstr(tangent.args[0])}) != 0"
            if item not in restrictions:
                restrictions.append(item)
    if language == "fr":
        if not restrictions:
            return "Tous les réels x où les expressions sont définies ; égalité point par point"
        return "Domaine réel commun avec " + " et ".join(restrictions) + "; égalité point par point"
    if language == "ar":
        if not restrictions:
            return "كل قيم x الحقيقية التي تكون فيها التعبيرات معرفة؛ تكافؤ نقطي"
        return "المجال الحقيقي المشترك مع " + " و ".join(restrictions) + "; تكافؤ نقطي"
    if not restrictions:
        return "All real x where the expressions are defined; pointwise equivalence"
    return "Common real domain with " + " and ".join(restrictions) + "; pointwise equivalence"
