"""Evidence-first error classification and progressive hint selection."""

from typing import Literal

import sympy as sp

from mathmentor.math_engine.parser import parse_expression, x
from mathmentor.math_engine.verification import (
    Verification,
    verify_antiderivative,
    verify_derivative,
)

Language = Literal["en", "fr", "ar"]


def classify_calculus_error(expression: str, proposed: str, task: str) -> str | None:
    """Return only error classes established by exact symbolic comparison."""
    source, candidate = parse_expression(expression), parse_expression(proposed)
    if task == "antiderivative":
        expected, submitted = source, sp.diff(candidate, x)
    elif task == "derivative":
        expected, submitted = sp.diff(source, x), candidate
    else:
        return None
    residual = sp.simplify(submitted - expected)
    if residual.equals(0) is True:
        return None
    if sp.simplify(submitted + expected).equals(0) is True:
        return "incorrect_sign"
    if expected != 0:
        ratio = sp.simplify(submitted / expected)
        if ratio.is_number and ratio.equals(1) is False:
            return "missing_coefficient"
    if isinstance(source, sp.Mul) and len(source.args) == 2:
        left, right = source.args
        partial_terms = (sp.diff(left, x) * right, left * sp.diff(right, x))
        if any(sp.simplify(submitted - term).equals(0) is True for term in partial_terms):
            return "product_rule"
    return None


def _progressive_hint(
    expression: str, proposed: str, task: str, level: int, language: Language, result: Verification
) -> str | None:
    if result.verdict == "correct":
        return None
    level = min(3, max(1, level))
    category = classify_calculus_error(expression, proposed, task)
    prompts = {
        "en": {
            1: "What does the chain rule contribute from the inner expression?",
            2: {
                "missing_coefficient": "Check the constant factor from the chain rule.",
                "incorrect_sign": "Check the sign introduced by the derivative rule.",
                "product_rule": "Both factors vary with x; account for both product-rule terms.",
            },
            3: (
                "Write both terms from the product rule separately."
                if category == "product_rule"
                else "Keep the derivative of the inner expression as a separate factor before simplifying."
            ) if task == "derivative" else f"The symbolic check gives {result.derivative}. Compare that intermediate result with the requested expression.",
            "generic": "Try a simpler equivalent form and compare its derivative with the target.",
        },
        "fr": {
            1: "Quel rôle joue la règle de la chaîne pour l’expression intérieure ?",
            2: {
                "missing_coefficient": "Vérifiez le facteur constant fourni par la règle de la chaîne.",
                "incorrect_sign": "Vérifiez le signe donné par la règle de dérivation.",
                "product_rule": "Les deux facteurs dépendent de x ; utilisez les deux termes de la règle du produit.",
            },
            3: (
                "Écrivez séparément les deux termes de la règle du produit."
                if category == "product_rule"
                else "Gardez la dérivée de la fonction intérieure comme facteur avant de simplifier."
            ) if task == "derivative" else f"Le calcul symbolique donne {result.derivative}. Comparez ce résultat intermédiaire à l’expression demandée.",
            "generic": "Essayez une forme équivalente plus simple et comparez sa dérivée à la cible.",
        },
        "ar": {
            1: "ما أثر قاعدة السلسلة عند اشتقاق التعبير الداخلي؟",
            2: {
                "missing_coefficient": "تحقق من العامل الثابت الذي تضيفه قاعدة السلسلة.",
                "incorrect_sign": "تحقق من الإشارة الناتجة عن قاعدة الاشتقاق.",
                "product_rule": "كلا العاملين يعتمدان على x؛ استخدم حدّي قاعدة الضرب.",
            },
            3: (
                "اكتب حدّي قاعدة الضرب كلّاً على حدة."
                if category == "product_rule"
                else "أبقِ مشتقة التعبير الداخلي عاملاً منفصلاً قبل التبسيط."
            ) if task == "derivative" else f"يعطي التحقق الرمزي {result.derivative}. قارن هذه الخطوة الوسيطة بالتعبير المطلوب.",
            "generic": "جرّب صيغة أبسط مكافئة وقارن مشتقتها بالتعبير المطلوب.",
        },
    }[language]
    if level == 1:
        return prompts[1]
    if level == 2:
        return prompts[2].get(category, prompts["generic"])
    return prompts[3]


def analyze_antiderivative(
    integrand: str,
    proposed: str,
    reveal_answer: bool = False,
    language: Language = "en",
    hint_level: int = 1,
) -> Verification:
    if not 1 <= hint_level <= 3:
        raise ValueError("Hint level must be between 1 and 3.")
    result = verify_antiderivative(
        integrand, proposed, reveal_answer=reveal_answer, language=language
    )
    result.hint = _progressive_hint(
        integrand, proposed, "antiderivative", hint_level, language, result
    )
    return result


def analyze_derivative(
    expression: str,
    proposed: str,
    language: Language = "en",
    hint_level: int = 1,
) -> Verification:
    if not 1 <= hint_level <= 3:
        raise ValueError("Hint level must be between 1 and 3.")
    result = verify_derivative(expression, proposed, language=language)
    result.hint = _progressive_hint(
        expression, proposed, "derivative", hint_level, language, result
    )
    return result
