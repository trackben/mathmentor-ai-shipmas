"""Pedagogical verification and 3-level progressive hints for Fourier analysis and ODEs."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from mathmentor.math_engine.fourier import (
    fourier_coefficients,
    verify_fourier_series,
)
from mathmentor.math_engine.ode import (
    verify_constant_coefficient_solution,
    verify_first_order_solution,
)

Language = Literal["en", "fr", "ar"]


def _loc(language: Language, en: str, fr: str, ar: str) -> str:
    return {"en": en, "fr": fr, "ar": ar}[language]


def _pick_hint(
    verified: bool,
    level: int,
    language: Language,
    hints: tuple[tuple[str, str, str], tuple[str, str, str], tuple[str, str, str]],
) -> str | None:
    if verified:
        return None
    idx = min(3, max(1, level)) - 1
    return _loc(language, *hints[idx])


def analyze_fourier_verification(
    expression: str,
    submitted_a0: str,
    submitted_an: list[str],
    submitted_bn: list[str],
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    check = verify_fourier_series(expression, submitted_a0, submitted_an, submitted_bn)
    verified = bool(check["verified"])
    mismatches = list(check["mismatches"])  # type: ignore[arg-type]
    expected_full = fourier_coefficients(expression, len(submitted_an))
    parity = str(expected_full["parity"])

    if verified:
        explanation = _loc(
            language,
            f"All {check['terms_checked']} harmonic(s) and a0 match the exact Fourier coefficients on [-pi, pi].",
            f"Tous les coefficients (a0 et {check['terms_checked']} harmonique(s)) correspondent exactement sur [-pi, pi].",
            f"جميع المعاملات (a0 و {check['terms_checked']} توافقية) تطابق الحساب الدقيق على [-pi, pi].",
        )
    else:
        mismatch_str = ", ".join(mismatches) if mismatches else "undetermined"
        explanation = _loc(
            language,
            f"Mismatch detected in coefficient(s): {mismatch_str}. Note: a0 is twice the constant term a0/2.",
            f"Écart détecté sur le(s) coefficient(s) : {mismatch_str}. Rappel : le terme constant de la série est a0/2.",
            f"تم رصد اختلاف في المعاملات: {mismatch_str}. تذكير: الحد الثابت في المتسلسلة هو a0/2.",
        )

    parity_note = (
        "even (all bn = 0)"
        if parity == "even"
        else "odd (a0 = 0 and all an = 0)"
        if parity == "odd"
        else "neither even nor odd"
    )
    hint = _pick_hint(
        verified,
        hint_level,
        language,
        (
            (
                "Use the convention f(x) ~ a0/2 + sum(an*cos(n*x) + bn*sin(n*x)) on [-pi, pi]; check parity first.",
                "Utilisez la convention f(x) ~ a0/2 + somme(an*cos(n*x) + bn*sin(n*x)) sur [-pi, pi] et vérifiez d’abord la parité.",
                "استعمل الاصطلاح f(x) ~ a0/2 + sum(an*cos(n*x) + bn*sin(n*x)) على [-pi, pi] وتحقق من الزوجية/الفردية أولاً.",
            ),
            (
                f"Parity of {expression} on [-pi, pi] is {parity_note}. Recompute a0 = (1/pi)*int f(x) dx.",
                f"La parité de {expression} sur [-pi, pi] est : {parity_note}. Recalculez a0 = (1/pi)*int f(x) dx.",
                f"تكافؤ {expression} على [-pi, pi] هو {parity_note}. أعد حساب a0 = (1/pi)*int f(x) dx.",
            ),
            (
                f"Focus on: {', '.join(mismatches[:4])}. Integrate by parts when x multiplies sin(n*x) or cos(n*x).",
                f"Concentrez-vous sur : {', '.join(mismatches[:4])}. Utilisez une intégration par parties si x multiplie sin(n*x) ou cos(n*x).",
                f"ركّز على: {', '.join(mismatches[:4])}. استعمل المكاملة بالتجزئة عند وجود x مضروباً في sin(n*x) أو cos(n*x).",
            ),
        ),
    )

    show_solution = verified or reveal_answer
    return {
        **check,
        "parity": parity,
        "expected": (
            {
                "a0": expected_full["a0"],
                "constant_term": expected_full["constant_term"],
                "an": expected_full["an"],
                "bn": expected_full["bn"],
            }
            if show_solution
            else None
        ),
        "explanation": explanation,
        "hint": hint,
    }


def analyze_first_order_ode(
    rhs: str,
    proposed: str,
    initial_conditions: Sequence[tuple[str, str, int]] = (),
    language: Language = "en",
    hint_level: int = 1,
) -> dict[str, object]:
    res = verify_first_order_solution(rhs, proposed, initial_conditions)
    verified = bool(res["verified"])
    ic_list = list(res["initial_conditions"])  # type: ignore[arg-type]
    ic_failed = any(item["verdict"] == "incorrect" for item in ic_list)

    if verified:
        explanation = _loc(
            language,
            "Exact symbolic substitution satisfies y' = f(x, y) and any provided initial conditions.",
            "La substitution symbolique vérifie exactement y' = f(x, y) et les conditions initiales fournies.",
            "التعويض الرمزي يحقق المعادلة y' = f(x, y) والشروط الابتدائية المعطاة بدقة.",
        )
    elif ic_failed and res["residual"] == "0":
        explanation = _loc(
            language,
            "Your candidate satisfies the differential equation (residual = 0), but fails at least one initial condition.",
            "Votre fonction vérifie l’équation différentielle (résidu = 0), mais échoue sur au moins une condition initiale.",
            "الدالة المقترحة تحقق المعادلة التفاضلية (الباقي = 0)، لكنها تخالف شرطاً ابتدائياً واحداً على الأقل.",
        )
    else:
        explanation = _loc(
            language,
            f"Substituting y(x) = {proposed} leaves a non-zero residual: {res['residual']}.",
            f"La substitution de y(x) = {proposed} laisse un résidu non nul : {res['residual']}.",
            f"تعويض y(x) = {proposed} يترك باقياً غير صفري: {res['residual']}.",
        )

    hint = _pick_hint(
        verified,
        hint_level,
        language,
        (
            (
                "Differentiate your candidate y(x) with respect to x and compare with f(x, y(x)).",
                "Dérivez votre fonction candidate y(x) par rapport à x et comparez à f(x, y(x)).",
                "اشتق الدالة المقترحة y(x) بالنسبة إلى x وقارنها مع f(x, y(x)).",
            ),
            (
                "Check exponential/linear coefficients and verify any initial condition y(x0) = y0.",
                "Vérifiez les coefficients exponentiels/linéaires ainsi que la condition initiale y(x0) = y0.",
                "تحقق من المعاملات الأسية/الخطية ومن الشرط الابتدائي y(x0) = y0.",
            ),
            (
                f"After substitution, y'(x) - f(x, y(x)) simplifies to {res['residual']}. Adjust your candidate to cancel this residual.",
                f"Après substitution, y'(x) − f(x, y(x)) vaut {res['residual']}. Ajustez votre candidate pour annuler ce résidu.",
                f"بعد التعويض، يساوي y'(x) - f(x, y(x)) المقدار {res['residual']}. عدّل الدالة لإلغاء هذا الباقي.",
            ),
        ),
    )

    return {
        **res,
        "solution_kind": "particular_solution" if ic_list else "candidate_without_ic",
        "explanation": explanation,
        "hint": hint,
    }


def analyze_constant_coeff_ode(
    a: str,
    b: str,
    c: str,
    forcing: str,
    proposed: str,
    initial_conditions: Sequence[tuple[str, str, int]] = (),
    language: Language = "en",
    hint_level: int = 1,
) -> dict[str, object]:
    res = verify_constant_coefficient_solution(a, b, c, forcing, proposed, initial_conditions)
    verified = bool(res["verified"])
    ic_list = list(res["initial_conditions"])  # type: ignore[arg-type]
    ic_failed = any(item["verdict"] == "incorrect" for item in ic_list)

    if verified:
        explanation = _loc(
            language,
            "Exact substitution satisfies a*y'' + b*y' + c*y = g(x) and any provided initial conditions.",
            "La substitution exacte vérifie a*y'' + b*y' + c*y = g(x) et les conditions initiales fournies.",
            "التعويض الدقيق يحقق المعادلة a*y'' + b*y' + c*y = g(x) والشروط الابتدائية المعطاة.",
        )
    elif ic_failed and res["residual"] == "0":
        explanation = _loc(
            language,
            "The differential equation is satisfied (residual = 0), but an initial condition failed.",
            "L’équation différentielle est vérifiée (résidu = 0), mais une condition initiale échoue.",
            "المعادلة التفاضلية محققة (الباقي = 0)، لكن الشرط الابتدائي غير محقق.",
        )
    else:
        explanation = _loc(
            language,
            f"Substitution leaves a non-zero residual: {res['residual']}.",
            f"La substitution laisse un résidu non nul : {res['residual']}.",
            f"التعويض يترك باقياً غير صفري: {res['residual']}.",
        )

    hint = _pick_hint(
        verified,
        hint_level,
        language,
        (
            (
                "Compute y'(x) and y''(x), then form the linear combination a*y'' + b*y' + c*y.",
                "Calculez y'(x) et y''(x), puis formez la combinaison a*y'' + b*y' + c*y.",
                "احسب y'(x) و y''(x)، ثم كوّن التركيب الخطي a*y'' + b*y' + c*y.",
            ),
            (
                "Check the characteristic equation a*r^2 + b*r + c = 0 (and particular solution if g(x) != 0).",
                "Vérifiez l’équation caractéristique a*r^2 + b*r + c = 0 (et la solution particulière si g(x) != 0).",
                "تحقق من المعادلة المميزة a*r^2 + b*r + c = 0 (والحل الخاص إذا كان g(x) != 0).",
            ),
            (
                f"The substitution residual is {res['residual']}. Adjust coefficients or initial-condition constants.",
                f"Le résidu de substitution vaut {res['residual']}. Ajustez les coefficients ou les constantes des conditions initiales.",
                f"باقي التعويض هو {res['residual']}. عدّل المعاملات أو ثوابت الشروط الابتدائية.",
            ),
        ),
    )

    return {
        **res,
        "solution_kind": "particular_solution" if ic_list else "candidate_without_ic",
        "explanation": explanation,
        "hint": hint,
    }
