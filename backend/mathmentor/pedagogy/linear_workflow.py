"""Pedagogical verification and 3-level progressive hints for university linear algebra."""

from __future__ import annotations

from typing import Literal

from mathmentor.math_engine.linear_algebra import (
    matrix_operation,
    solve_linear_system,
    verify_linear_system_answer,
    verify_matrix_answer,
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


def analyze_matrix_task(
    rows: list[list[int | float | str]],
    operation: str,
    proposed: list[list[int | float | str]] | float | str,
    other: list[list[int | float | str]] | None = None,
    scalar: float | str | None = None,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    check = verify_matrix_answer(rows, operation, proposed, other=other, scalar=scalar)
    verified = bool(check["verified"])
    expected_full = matrix_operation(rows, operation, other=other, scalar=scalar)

    if verified:
        explanation = _loc(
            language,
            f"Your result for '{operation}' matches the exact symbolic computation.",
            f"Votre résultat pour « {operation} » correspond exactement au calcul symbolique.",
            f"نتيجتك للعملية « {operation} » تطابق الحساب الرمزي الدقيق.",
        )
    else:
        explanation = _loc(
            language,
            f"Your answer for '{operation}' differs from the exact symbolic matrix/value.",
            f"Votre réponse pour « {operation} » diffère du résultat symbolique exact.",
            f"إجابتك للعملية « {operation} » تختلف عن النتيجة الرمزية الدقيقة.",
        )

    hints_by_op: dict[str, tuple[tuple[str, str, str], tuple[str, str, str], tuple[str, str, str]]] = {
        "determinant": (
            (
                "Use cofactor expansion or row-reduction to triangular form (swapping two rows flips the sign).",
                "Utilisez le développement par cofacteurs ou le pivot de Gauss (un échange de lignes change le signe).",
                "استعمل النشر حسب العوامل المرافقة أو الاختزال الصفّي (تبديل صفين يعكس الإشارة).",
            ),
            (
                "Check the alternating signs (+, -, +, ...) and exact rational fractions without rounding.",
                "Vérifiez l’alternance des signes (+, -, +, …) et gardez les fractions exactes sans arrondir.",
                "تحقق من تناوب الإشارات (+, -, +, ...) وحافظ على الكسور الدقيقة دون تقريب.",
            ),
            (
                f"For a {len(rows)}×{len(rows[0])} matrix, row-reduce carefully while tracking row-scaling factors.",
                f"Pour une matrice {len(rows)}×{len(rows[0])}, échelonnez en suivant les facteurs multiplicatifs des lignes.",
                f"لمصفوفة {len(rows)}×{len(rows[0])}، اختزل الصفوف مع تتبع معاملات الضرب.",
            ),
        ),
        "inverse": (
            (
                "Verify first that det(A) ≠ 0, then apply Gauss-Jordan to [A | I] until the left block becomes I.",
                "Vérifiez d’abord que det(A) ≠ 0, puis appliquez Gauss-Jordan à [A | I] jusqu’à obtenir I à gauche.",
                "تأكد أولاً من أن det(A) ≠ 0، ثم طبّق غاوس-جوردان على [A | I] حتى تصبح الجهة اليسرى I.",
            ),
            (
                "Check the product A · A⁻¹: every diagonal entry must equal 1 and off-diagonal entries 0.",
                "Testez le produit A · A⁻¹ : la diagonale doit valoir 1 et les autres coefficients 0.",
                "اختبر الجداء A · A⁻¹: يجب أن تساوي عناصر القطر 1 وبقية العناصر 0.",
            ),
            (
                "Keep exact rational fractions (1/det(A)) instead of rounded decimals.",
                "Conservez les fractions rationnelles exactes (1/det(A)) plutôt que des décimales arrondies.",
                "احتفظ بالكسور النسبية الدقيقة (1/det(A)) بدلاً من الأعداد العشرية المقرّبة.",
            ),
        ),
        "multiply": (
            (
                "Entry (i, j) of A·B is the dot product of row i of A with column j of B.",
                "Le coefficient (i, j) de A·B est le produit scalaire de la ligne i de A par la colonne j de B.",
                "العنصر (i, j) من A·B هو الجداء السلمي للصف i من A مع العمود j من B.",
            ),
            (
                "Check dimensions: (m×n) · (n×p) produces an (m×p) matrix.",
                "Vérifiez les dimensions : (m×n) · (n×p) donne une matrice (m×p).",
                "تحقق من الأبعاد: (m×n) · (n×p) يعطي مصفوفة (m×p).",
            ),
            (
                "Recompute row 1 × column 1 and row 1 × column 2 term by term.",
                "Recalculez ligne 1 × colonne 1 et ligne 1 × colonne 2 terme à terme.",
                "أعد حساب الصف 1 × العمود 1 والصف 1 × العمود 2 حداً بحد.",
            ),
        ),
    }

    default_hints = (
        (
            "Review the matrix operation definition and apply exact rational arithmetic.",
            "Revoyez la définition de l’opération matricielle avec des calculs rationnels exacts.",
            "راجع تعريف العملية المصفوفية باستخدام الحساب النسبي الدقيق.",
        ),
        (
            "Check dimensions and signs entry by entry.",
            "Vérifiez les dimensions et les signes coefficient par coefficient.",
            "تحقق من الأبعاد والإشارات عنصراً بعنصر.",
        ),
        (
            "Apply elementary row operations or verify each row independently.",
            "Appliquez les opérations élémentaires ou vérifiez chaque ligne séparément.",
            "طبّق العمليات الصفية الأولية أو تحقق من كل صف على حدة.",
        ),
    )

    hint = _pick_hint(verified, hint_level, language, hints_by_op.get(operation, default_hints))
    show_solution = verified or reveal_answer
    return {
        **check,
        "expected": expected_full["result"] if show_solution else None,
        "steps": expected_full.get("steps") if show_solution else None,
        "explanation": explanation,
        "hint": hint,
    }


def analyze_system_task(
    coefficients: list[list[int | float | str]],
    values: list[int | float | str],
    proposed: list[str] | str,
    language: Language = "en",
    hint_level: int = 1,
    reveal_answer: bool = False,
) -> dict[str, object]:
    check = verify_linear_system_answer(coefficients, values, proposed)
    verified = bool(check["verified"])
    full = solve_linear_system(coefficients, values)
    status = str(full["status"])

    if verified:
        explanation = _loc(
            language,
            f"Your answer is verified for this {status.replace('_', ' ')} system (rank(A)={full['rank_a']}, rank([A|B])={full['rank_augmented']}).",
            f"Votre réponse est vérifiée pour ce système ({status}) avec rang(A)={full['rank_a']} et rang([A|B])={full['rank_augmented']}.",
            f"إجابتك صحيحة لهذا النظام ({status}) حيث رتبة A = {full['rank_a']} ورتبة [A|B] = {full['rank_augmented']}.",
        )
    else:
        explanation = _loc(
            language,
            "Your proposed solution does not satisfy AX = B or does not match the solution space dimension.",
            "Votre solution ne vérifie pas AX = B ou ne couvre pas la dimension exacte de l’espace des solutions.",
            "الحل المقترح لا يحقق AX = B أو لا يطابق بُعد فضاء الحلول.",
        )

    hint = _pick_hint(
        verified,
        hint_level,
        language,
        (
            (
                "Form the augmented matrix [A | B] and reduce it to row echelon form to compare rank(A) and rank([A | B]).",
                "Formez la matrice augmentée [A | B] et échelonnez-la pour comparer rang(A) et rang([A | B]).",
                "كوّن المصفوفة الموسعة [A | B] واختزلها لمقارنة رتبة A ورتبة [A | B].",
            ),
            (
                f"Here rank(A) = {full['rank_a']} and rank([A | B]) = {full['rank_augmented']} with {full['num_variables']} unknowns.",
                f"Ici rang(A) = {full['rank_a']} et rang([A | B]) = {full['rank_augmented']} pour {full['num_variables']} inconnues.",
                f"هنا رتبة A = {full['rank_a']} ورتبة [A | B] = {full['rank_augmented']} لعدد {full['num_variables']} مجاهيل.",
            ),
            (
                "If rank(A) < rank([A | B]), the system is inconsistent. If rank(A) < n, express pivot variables in terms of free parameters (e.g. t_1).",
                "Si rang(A) < rang([A | B]), le système est incompatible. Si rang(A) < n, exprimez les variables principales en fonction des paramètres libres (ex. t_1).",
                "إذا كانت رتبة A < رتبة [A | B] فالنظام غير متسق. وإذا كانت رتبة A < n فعبّر عن المتغيرات الأساسية بدلالة المعاملات الحرة (مثل t_1).",
            ),
        ),
    )

    show_solution = verified or reveal_answer
    return {
        **check,
        "rank_a": full["rank_a"],
        "rank_augmented": full["rank_augmented"],
        "num_variables": full["num_variables"],
        "free_variables": full["free_variables"] if show_solution else [],
        "expected": full["solution"] if show_solution else None,
        "parametric_solution": full["parametric_solution"] if show_solution else None,
        "steps": full["steps"] if show_solution else None,
        "explanation": explanation,
        "hint": hint,
    }
