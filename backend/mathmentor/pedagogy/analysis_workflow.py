"""Pedagogical verification and 3-level progressive hints for extended calculus modes."""

from __future__ import annotations

from typing import Literal

import sympy as sp

from mathmentor.math_engine.analysis import (
    MAX_DERIVATIVE_ORDER,
    MAX_TAYLOR_DEGREE,
    calculate_limit,
    continuity,
    critical_points,
    definite_integral,
    higher_derivative,
    taylor_polynomial,
)
from mathmentor.math_engine.parser import ExpressionError, parse_expression, x
from mathmentor.math_engine.verification import Verdict, common_domain, equivalent

Language = Literal["en", "fr", "ar"]


def _localized(language: Language, en: str, fr: str, ar: str) -> str:
    return {"en": en, "fr": fr, "ar": ar}[language]


def _pick_hint(
    verdict: Verdict,
    level: int,
    language: Language,
    hints: tuple[tuple[str, str, str], tuple[str, str, str], tuple[str, str, str]],
) -> str | None:
    if verdict == "correct":
        return None
    idx = min(3, max(1, level)) - 1
    return _localized(language, *hints[idx])


def _compare_expressions(expected_str: str, proposed_str: str) -> Verdict:
    comp = equivalent(expected_str, proposed_str)
    return comp["verdict"]  # type: ignore[return-value]


def analyze_higher_derivative(
    expression: str,
    order: int = 2,
    proposed: str | None = None,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    if not 1 <= order <= MAX_DERIVATIVE_ORDER:
        raise ValueError(f"Derivative order must be between 1 and {MAX_DERIVATIVE_ORDER}.")
    computed = higher_derivative(expression, order)
    expected_str = str(computed["expression"])
    if proposed is None:
        return computed

    verdict = _compare_expressions(expected_str, proposed)
    candidate_str = sp.sstr(parse_expression(proposed))
    first_deriv = sp.sstr(sp.diff(parse_expression(expression), x))

    if verdict == "correct":
        explanation = _localized(
            language,
            f"Your order-{order} derivative matches {candidate_str} symbolically.",
            f"Votre dérivée d’ordre {order} correspond symboliquement à {candidate_str}.",
            f"مشتقتك من الرتبة {order} تطابق رمزياً {candidate_str}.",
        )
    elif verdict == "incorrect":
        explanation = _localized(
            language,
            f"Your proposal {candidate_str} does not match the order-{order} derivative of {expression}.",
            f"Votre proposition {candidate_str} ne correspond pas à la dérivée d’ordre {order} de {expression}.",
            f"اقتراحك {candidate_str} لا يطابق المشتقة من الرتبة {order} للتعبير {expression}.",
        )
    else:
        explanation = _localized(
            language,
            f"Symbolic equivalence could not be established for {candidate_str}.",
            f"L’équivalence symbolique n’a pas pu être établie pour {candidate_str}.",
            f"تعذر إثبات التكافؤ الرمزي للتعبير {candidate_str}.",
        )

    hint = _pick_hint(
        verdict,
        hint_level,
        language,
        (
            (
                f"Differentiate step by step {order} times, applying the chain and product rules at each stage.",
                f"Dérivez étape par étape {order} fois en appliquant les règles de la chaîne et du produit.",
                f"اشتق خطوة بخطوة {order} مرات مع تطبيق قاعدتي السلسلة والضرب في كل مرحلة.",
            ),
            (
                "Check each derivative factor carefully—differentiating a product often introduces extra terms on the second pass.",
                "Vérifiez chaque facteur à chaque dérivation : dériver un produit fait apparaître de nouveaux termes au rang suivant.",
                "تحقق من كل عامل بعناية؛ فاشتقاق الجداء يولّد حدوداً إضافية في الرتبة التالية.",
            ),
            (
                f"The first derivative is {first_deriv}. Differentiate this intermediate expression {order - 1} more time(s)."
                if order > 1
                else f"Compare your result term by term with the derivative of {expression}.",
                f"La dérivée première est {first_deriv}. Dérivez cette expression encore {order - 1} fois."
                if order > 1
                else f"Comparez votre résultat terme à terme avec la dérivée de {expression}.",
                f"المشتقة الأولى هي {first_deriv}. اشتق هذا التعبير الوسيط {order - 1} مرة إضافية."
                if order > 1
                else f"قارن نتيجتك حداً بحد مع مشتقة {expression}.",
            ),
        ),
    )

    return {
        "verdict": verdict,
        "verified": verdict == "correct",
        "order": order,
        "submitted": candidate_str,
        "expected": expected_str if (reveal_answer or verdict == "correct") else None,
        "explanation": explanation,
        "hint": hint,
        "domain": computed["domain"],
    }


def analyze_definite_integral(
    expression: str,
    lower: str,
    upper: str,
    proposed: str | None = None,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    computed = definite_integral(expression, lower, upper)
    expected_str = str(computed["value"])
    if proposed is None:
        return computed

    candidate = parse_expression(proposed)
    if candidate.has(x):
        raise ExpressionError("A definite integral result must be a constant expression without x.")
    verdict = _compare_expressions(expected_str, proposed)
    candidate_str = sp.sstr(candidate)
    parsed_expr = parse_expression(expression)
    domain = common_domain(parsed_expr, source_expressions=(expression,))

    if verdict == "correct":
        explanation = _localized(
            language,
            f"The definite integral on [{lower}, {upper}] evaluates to {candidate_str}.",
            f"L’intégrale définie sur [{lower}, {upper}] vaut bien {candidate_str}.",
            f"التكامل المحدد على [{lower}, {upper}] يساوي رمزياً {candidate_str}.",
        )
    elif verdict == "incorrect":
        explanation = _localized(
            language,
            f"Your value {candidate_str} does not match the definite integral on [{lower}, {upper}].",
            f"Votre valeur {candidate_str} ne correspond pas à l’intégrale définie sur [{lower}, {upper}].",
            f"القيمة {candidate_str} لا تطابق التكامل المحدد على [{lower}, {upper}].",
        )
    else:
        explanation = _localized(
            language,
            f"Symbolic equivalence could not be established for {candidate_str}.",
            f"L’équivalence symbolique n’a pas pu être établie pour {candidate_str}.",
            f"تعذر إثبات التكافؤ الرمزي للقيمة {candidate_str}.",
        )

    antideriv_str = sp.sstr(sp.integrate(parsed_expr, x))
    hint = _pick_hint(
        verdict,
        hint_level,
        language,
        (
            (
                "Find an antiderivative F(x) first, then evaluate F(upper) - F(lower).",
                "Cherchez d’abord une primitive F(x), puis calculez F(borne supérieure) − F(borne inférieure).",
                "أوجد أولاً دالة أصلية F(x) ثم احسب F(الحد الأعلى) − F(الحد الأدنى).",
            ),
            (
                f"Verify both the antiderivative power/coefficient and the sign when subtracting F({lower}) from F({upper}).",
                f"Vérifiez le coefficient de la primitive ainsi que le signe lors de la soustraction F({upper}) − F({lower}).",
                f"تحقق من معامل الدالة الأصلية ومن الإشارة عند طرح F({lower}) من F({upper}).",
            ),
            (
                f"An antiderivative is {antideriv_str}. Evaluate it at {upper} and subtract its value at {lower}.",
                f"Une primitive est {antideriv_str}. Évaluez-la en {upper} puis soustrayez sa valeur en {lower}.",
                f"إحدى الدوال الأصلية هي {antideriv_str}. احسب قيمتها عند {upper} واطرح قيمتها عند {lower}.",
            ),
        ),
    )

    return {
        "verdict": verdict,
        "verified": verdict == "correct",
        "interval": computed["interval"],
        "submitted": candidate_str,
        "expected": expected_str if (reveal_answer or verdict == "correct") else None,
        "explanation": explanation,
        "hint": hint,
        "domain": domain,
    }


def analyze_limit(
    expression: str,
    point: str,
    direction: Literal["both", "left", "right"] = "both",
    proposed: str | None = None,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    computed = calculate_limit(expression, point, direction)
    if proposed is None:
        return computed

    raw_status = computed["verdict"]
    expected_str = computed["value"]
    normalized = proposed.strip().lower()
    claims_dne = normalized in {"dne", "does_not_exist", "none", "undefined", "n'existe pas"}

    if raw_status == "inconclusive":
        verdict: Verdict = "inconclusive"
        candidate_str = proposed.strip()
        explanation = _localized(
            language,
            "The symbolic engine could not conclusively determine this limit.",
            "Le moteur symbolique n’a pas pu déterminer cette limite de manière concluante.",
            "لم يتمكن المحرك الرمزي من حسم هذه النهاية بشكل قاطع.",
        )
    elif raw_status == "does_not_exist":
        verdict = "correct" if claims_dne else "incorrect"
        candidate_str = proposed.strip()
        explanation = _localized(
            language,
            f"Left limit ({computed['left_limit']}) and right limit ({computed['right_limit']}) differ, so the two-sided limit does not exist.",
            f"La limite à gauche ({computed['left_limit']}) et la limite à droite ({computed['right_limit']}) diffèrent : la limite bilatérale n’existe pas.",
            f"النهاية من اليسار ({computed['left_limit']}) تختلف عن النهاية من اليمين ({computed['right_limit']})، لذا النهاية غير موجودة.",
        )
    else:
        assert expected_str is not None
        if claims_dne:
            verdict = "incorrect"
            candidate_str = proposed.strip()
        else:
            verdict = _compare_expressions(str(expected_str), proposed)
            candidate_str = sp.sstr(parse_expression(proposed))
        if verdict == "correct":
            explanation = _localized(
                language,
                f"The {direction} limit at x = {point} equals {candidate_str}.",
                f"La limite ({direction}) en x = {point} est bien {candidate_str}.",
                f"النهاية عند x = {point} تساوي {candidate_str}.",
            )
        elif verdict == "incorrect":
            explanation = _localized(
                language,
                f"Your proposal {candidate_str} does not match the limit at x = {point}.",
                f"Votre proposition {candidate_str} ne correspond pas à la limite en x = {point}.",
                f"اقتراحك {candidate_str} لا يطابق النهاية عند x = {point}.",
            )
        else:
            explanation = _localized(
                language,
                f"Symbolic equivalence could not be established for {candidate_str}.",
                f"L’équivalence symbolique n’a pas pu être établie pour {candidate_str}.",
                f"تعذر إثبات التكافؤ الرمزي للتعبير {candidate_str}.",
            )

    hint = _pick_hint(
        verdict,
        hint_level,
        language,
        (
            (
                f"Examine the behavior of {expression} as x approaches {point} (check for indeterminate forms like 0/0).",
                f"Étudiez le comportement de {expression} quand x tend vers {point} (repérez les formes indéterminées comme 0/0).",
                f"ادرس سلوك {expression} عندما يقترب x من {point} (تحقق من الصيغ غير المعينة مثل 0/0).",
            ),
            (
                "Compare one-sided limits from the left and right, or apply standard trigonometric/L'Hôpital limits.",
                "Comparez les limites à gauche et à droite, ou utilisez les limites usuelles / la règle de L’Hôpital.",
                "قارن النهايتين من اليسار واليمين، أو استعمل النهايات الشهيرة أو قاعدة لوبيتال.",
            ),
            (
                f"Left limit: {computed['left_limit']}, right limit: {computed['right_limit']}. Compare them carefully.",
                f"Limite à gauche : {computed['left_limit']}, limite à droite : {computed['right_limit']}. Comparez-les attentivement.",
                f"النهاية من اليسار: {computed['left_limit']}، النهاية من اليمين: {computed['right_limit']}. قارنهما بعناية.",
            ),
        ),
    )

    return {
        **computed,
        "limit_status": raw_status,
        "verdict": verdict,
        "verified": verdict == "correct",
        "submitted": candidate_str,
        "expected": expected_str if (reveal_answer or verdict == "correct") else None,
        "left_limit": computed["left_limit"] if (reveal_answer or verdict == "correct" or raw_status == "does_not_exist") else None,
        "right_limit": computed["right_limit"] if (reveal_answer or verdict == "correct" or raw_status == "does_not_exist") else None,
        "explanation": explanation,
        "hint": hint,
    }


def analyze_continuity(
    expression: str,
    point: str,
    extension_value: str | None = None,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    computed = continuity(expression, point)
    if extension_value is None:
        return computed

    limit_str = computed["limit"]
    if computed["verdict"] == "inconclusive":
        verdict: Verdict = "inconclusive"
        candidate_str = extension_value.strip()
        explanation = _localized(
            language,
            "Continuity at this point could not be conclusively established.",
            "La continuité en ce point n’a pas pu être établie de manière concluante.",
            "تعذر حسم الاتصال عند هذه النقطة بشكل قاطع.",
        )
    elif limit_str is None or limit_str in {"oo", "-oo", "zoo", "nan"}:
        verdict = "incorrect"
        candidate_str = extension_value.strip()
        explanation = _localized(
            language,
            f"No finite two-sided limit exists at x = {point}, so {expression} cannot be continuously extended there.",
            f"Il n’existe pas de limite finie en x = {point} : {expression} ne peut pas être prolongée par continuité.",
            f"لا توجد نهاية منتهية عند x = {point}، لذا لا يمكن تمديد {expression} بالاتصال.",
        )
    else:
        candidate = parse_expression(extension_value)
        if candidate.has(x):
            raise ExpressionError("The continuous extension value at a point must be constant.")
        verdict = _compare_expressions(str(limit_str), extension_value)
        candidate_str = sp.sstr(candidate)
        if verdict == "correct":
            explanation = _localized(
                language,
                f"Setting f({point}) = {candidate_str} matches the two-sided limit and continuously extends {expression} at x = {point}.",
                f"Poser f({point}) = {candidate_str} égale la limite et prolonge par continuité {expression} en x = {point}.",
                f"تعيين f({point}) = {candidate_str} يطابق النهاية ويمدّد {expression} بالاتصال عند x = {point}.",
            )
        elif verdict == "incorrect":
            explanation = _localized(
                language,
                f"Setting f({point}) = {candidate_str} does not match the limit at x = {point}.",
                f"Poser f({point}) = {candidate_str} ne correspond pas à la limite en x = {point}.",
                f"تعيين f({point}) = {candidate_str} لا يطابق النهاية عند x = {point}.",
            )
        else:
            explanation = _localized(
                language,
                f"Symbolic equivalence could not be established for {candidate_str}.",
                f"L’équivalence symbolique n’a pas pu être établie pour {candidate_str}.",
                f"تعذر إثبات التكافؤ الرمزي للقيمة {candidate_str}.",
            )

    hint = _pick_hint(
        verdict,
        hint_level,
        language,
        (
            (
                f"For a continuous extension at x = {point}, the assigned value must equal the two-sided limit as x -> {point}.",
                f"Pour un prolongement par continuité en x = {point}, la valeur choisie doit égaler la limite quand x -> {point}.",
                f"للتمديد بالاتصال عند x = {point}، يجب أن تساوي القيمة المفروضة النهاية عندما يقترب x من {point}.",
            ),
            (
                f"Compute the left and right limits of {expression} at x = {point} before choosing f({point}).",
                f"Calculez les limites à gauche et à droite de {expression} en x = {point} avant de fixer f({point}).",
                f"احسب النهايتين من اليسار واليمين للتعبير {expression} عند x = {point} قبل تحديد f({point}).",
            ),
            (
                f"Left limit: {computed['left_limit']}, right limit: {computed['right_limit']}. Match that common finite value.",
                f"Limite à gauche : {computed['left_limit']}, limite à droite : {computed['right_limit']}. Faites correspondre cette valeur.",
                f"النهاية من اليسار: {computed['left_limit']}، النهاية من اليمين: {computed['right_limit']}. طابق هذه القيمة.",
            ),
        ),
    )

    return {
        **computed,
        "continuity_status": computed["verdict"],
        "verdict": verdict,
        "verified": verdict == "correct",
        "submitted": candidate_str,
        "expected": limit_str if (reveal_answer or verdict == "correct") else None,
        "limit": limit_str if (reveal_answer or verdict == "correct") else None,
        "explanation": explanation,
        "hint": hint,
    }


def analyze_taylor(
    expression: str,
    point: str = "0",
    degree: int = 5,
    proposed: str | None = None,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    if not 0 <= degree <= MAX_TAYLOR_DEGREE:
        raise ValueError(f"Taylor degree must be between 0 and {MAX_TAYLOR_DEGREE}.")
    computed = taylor_polynomial(expression, point, degree)
    expected_str = str(computed["polynomial"])
    if proposed is None:
        return computed

    verdict = _compare_expressions(expected_str, proposed)
    candidate_str = sp.sstr(parse_expression(proposed))

    if verdict == "correct":
        explanation = _localized(
            language,
            f"Your degree-{degree} Taylor polynomial around x = {point} matches {candidate_str}.",
            f"Votre polynôme de Taylor de degré {degree} en x = {point} correspond à {candidate_str}.",
            f"كثير حدود تايلور من الدرجة {degree} حول x = {point} يطابق {candidate_str}.",
        )
    elif verdict == "incorrect":
        explanation = _localized(
            language,
            f"Your proposal {candidate_str} does not match the degree-{degree} Taylor polynomial around x = {point}.",
            f"Votre proposition {candidate_str} ne correspond pas au polynôme de Taylor de degré {degree} en x = {point}.",
            f"اقتراحك {candidate_str} لا يطابق كثير حدود تايلور من الدرجة {degree} حول x = {point}.",
        )
    else:
        explanation = _localized(
            language,
            f"Symbolic equivalence could not be established for {candidate_str}.",
            f"L’équivalence symbolique n’a pas pu être établie pour {candidate_str}.",
            f"تعذر إثبات التكافؤ الرمزي للتعبير {candidate_str}.",
        )

    low_order = taylor_polynomial(expression, point, min(2, degree))["polynomial"]
    hint = _pick_hint(
        verdict,
        hint_level,
        language,
        (
            (
                f"Use the Taylor formula sum_{{k=0}}^{{{degree}}} f^(k)({point}) / k! * (x - {point})^k.",
                f"Utilisez la formule de Taylor : somme_{{k=0}}^{{{degree}}} f^(k)({point}) / k! * (x − {point})^k.",
                f"استعمل صيغة تايلور: مجموع من k=0 إلى {degree} لـ f^(k)({point})/k! * (x - {point})^k.",
            ),
            (
                "Check each factorial denominator k! (2!, 3!, 4!, ...) and verify the highest-degree term <= degree.",
                "Vérifiez chaque factorielle k! au dénominateur (2!, 3!, 4!, …) et le terme de degré maximal.",
                "تحقق من كل مضروب k! في المقام (2!, 3!, 4!, ...) ومن حد الدرجة القصوى.",
            ),
            (
                f"Up to degree {min(2, degree)}, the polynomial starts with {low_order}. Compute the remaining derivatives at {point}.",
                f"Jusqu’au degré {min(2, degree)}, le développement commence par {low_order}. Calculez les termes suivants en {point}.",
                f"حتى الدرجة {min(2, degree)}، يبدأ النشر بـ {low_order}. احسب الحدود المتبقية عند {point}.",
            ),
        ),
    )

    return {
        "verdict": verdict,
        "verified": verdict == "correct",
        "task": "taylor_polynomial_verification",
        "degree": degree,
        "point": computed["point"],
        "remainder_order": computed["remainder_order"],
        "submitted": candidate_str,
        "expected": expected_str if (reveal_answer or verdict == "correct") else None,
        "explanation": explanation,
        "hint": hint,
        "domain": computed["domain"],
    }


def analyze_critical_points(
    expression: str,
    proposed: str | None = None,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    computed = critical_points(expression)
    if proposed is None:
        return computed

    raw_items = [item.strip() for item in proposed.replace(";", ",").split(",") if item.strip()]
    if not raw_items:
        raise ExpressionError("Provide at least one stationary-point coordinate separated by commas.")

    submitted_exprs: list[sp.Expr] = []
    for item in raw_items:
        val = parse_expression(item)
        if val.has(x) or val.is_real is False or val.is_finite is False:
            raise ExpressionError("Stationary-point coordinates must be finite real constants.")
        submitted_exprs.append(sp.simplify(val))
    submitted_text = ", ".join(sp.sstr(v) for v in submitted_exprs)

    if computed["verdict"] != "complete":
        return {
            "verdict": "inconclusive",
            "verified": False,
            "submitted": submitted_text,
            "critical_points": [],
            "expected": None,
            "explanation": _localized(
                language,
                "The symbolic engine could not isolate a finite real set of stationary points for this expression.",
                "Le moteur symbolique n’a pas pu isoler un ensemble fini de points stationnaires réels.",
                "لم يتمكن المحرك الرمزي من حصر مجموعة منتهية من النقاط الحرجة الحقيقية.",
            ),
            "hint": _pick_hint(
                "inconclusive",
                hint_level,
                language,
                (
                    ("Solve f'(x) = 0 on the real domain.", "Résolvez f'(x) = 0 sur le domaine réel.", "حل المعادلة f'(x) = 0 على المجال الحقيقي."),
                    ("Check if trigonometric or transcendental factors yield infinitely many roots.", "Vérifiez si l’équation admet une infinité de racines.", "تحقق مما إذا كانت المعادلة تملك عدداً لا نهائياً من الحلول."),
                    ("Try restricting to a simpler algebraic expression.", "Essayez une expression algébrique plus simple.", "جرّب تعبيراً جبرياً أبسط."),
                ),
            ),
            "domain": computed["domain"],
            "method": computed.get("description", ""),
        }

    expected_items = computed["critical_points"]  # type: ignore[assignment]
    expected_exprs = [sp.simplify(parse_expression(str(pt["x"]))) for pt in expected_items]

    # Exact set equality up to symbolic equivalence
    all_expected_matched = all(
        any(sp.simplify(exp_v - sub_v).equals(0) is True for sub_v in submitted_exprs)
        for exp_v in expected_exprs
    )
    all_submitted_valid = all(
        any(sp.simplify(exp_v - sub_v).equals(0) is True for exp_v in expected_exprs)
        for sub_v in submitted_exprs
    )
    verdict: Verdict = "correct" if (all_expected_matched and all_submitted_valid) else "incorrect"

    if verdict == "correct":
        explanation = _localized(
            language,
            f"All stationary points ({submitted_text}) satisfy f'(x) = 0.",
            f"Tous les points stationnaires ({submitted_text}) vérifient bien f'(x) = 0.",
            f"جميع النقاط الحرجة ({submitted_text}) تحقق f'(x) = 0.",
        )
    else:
        explanation = _localized(
            language,
            f"Your set ({submitted_text}) does not match all real solutions of f'(x) = 0.",
            f"Votre ensemble ({submitted_text}) ne correspond pas à toutes les solutions réelles de f'(x) = 0.",
            f"مجموعتك ({submitted_text}) لا تطابق جميع الحلول الحقيقية للمعادلة f'(x) = 0.",
        )

    first_deriv_str = sp.sstr(sp.factor(sp.diff(parse_expression(expression), x)))
    hint = _pick_hint(
        verdict,
        hint_level,
        language,
        (
            (
                "Compute the first derivative f'(x) and find all real values where f'(x) = 0.",
                "Calculez la dérivée première f'(x) et cherchez toutes les solutions réelles de f'(x) = 0.",
                "احسب المشتقة الأولى f'(x) وأوجد جميع الحلول الحقيقية للمعادلة f'(x) = 0.",
            ),
            (
                "Make sure you did not miss a negative root or include a point outside the domain.",
                "Vérifiez que vous n’avez oublié aucune racine négative ni inclus un point hors domaine.",
                "تأكد من عدم نسيان جذر سالب أو إدراج نقطة خارج المجال.",
            ),
            (
                f"Factoring the first derivative gives f'(x) = {first_deriv_str}. Solve f'(x) = 0.",
                f"La dérivée première factorisée est f'(x) = {first_deriv_str}. Résolvez f'(x) = 0.",
                f"تحليل المشتقة الأولى يعطي f'(x) = {first_deriv_str}. حل f'(x) = 0.",
            ),
        ),
    )

    expected_summary = ", ".join(str(pt["x"]) for pt in expected_items)
    return {
        "verdict": verdict,
        "verified": verdict == "correct",
        "submitted": submitted_text,
        "expected": expected_summary if (reveal_answer or verdict == "correct") else None,
        "critical_points": expected_items if (reveal_answer or verdict == "correct") else [],
        "explanation": explanation,
        "hint": hint,
        "domain": computed["domain"],
        "method": computed["method"],
    }
