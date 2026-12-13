"""Seeded, distinct calculus exercises validated before they are returned."""

from __future__ import annotations

import random
from dataclasses import asdict, dataclass

from mathmentor.math_engine.verification import verify_antiderivative, verify_derivative

MAX_VARIANTS_PER_LEVEL = 40
MAX_CATALOG_SIZE = 120


@dataclass(frozen=True)
class Exercise:
    id: str
    task: str
    topic: str
    difficulty: str
    statement: str
    expression: str
    expected_answer: str
    verification_strategy: str
    hints: tuple[str, str, str]
    solution: str

    def public_dict(self) -> dict[str, object]:
        """Return the exercise without leaking its answer or full solution."""
        result = asdict(self)
        result.pop("expected_answer")
        result.pop("solution")
        return result


def _variant(level: str, variant: int) -> tuple[str, str, str, str, tuple[str, str, str]]:
    if not 0 <= variant < MAX_VARIANTS_PER_LEVEL:
        raise ValueError("Unknown exercise variant.")
    if variant < 20:
        number = variant + 2
        if level == "beginner":
            task = "derivative"
            expression = f"x^{number}"
            answer = f"{number}*x^{number - 1}"
            statement = f"Find the derivative of {expression}."
            hints = (
                "Which power rule applies?",
                "Multiply by the exponent, then reduce the power by one.",
                f"The power rule gives {answer}; compare it with your proposal.",
            )
        elif level == "intermediate":
            frequency = variant + 1
            task = "derivative"
            expression = f"sin({frequency}*x)"
            answer = f"{frequency}*cos({frequency}*x)"
            statement = f"Find the derivative of {expression}."
            hints = (
                "What is the inner function?",
                "Apply the chain rule to the sine.",
                f"The chain rule contributes a factor of {frequency}; compare the derivative with your proposal.",
            )
        else:
            frequency = variant + 1
            task = "derivative"
            expression = f"exp({frequency}*x^2)"
            answer = f"{2 * frequency}*x*exp({frequency}*x^2)"
            statement = f"Find the derivative of {expression}."
            hints = (
                "Identify the exponent as the inner function.",
                "Use the chain rule for the exponential.",
                f"Differentiate the inner expression {frequency}*x^2, then compare the intermediate result.",
            )
    else:
        number = variant - 18
        if level == "beginner":
            task = "antiderivative"
            expression = f"{number}*x^{number - 1}"
            answer = f"x^{number}"
            statement = f"Find an antiderivative of {expression}."
            hints = (
                "Reverse the power rule.",
                "Increase the exponent by one and divide by the new exponent.",
                "Differentiate your proposal and compare it with the integrand.",
            )
        elif level == "intermediate":
            frequency = number - 1
            task = "antiderivative"
            expression = f"{frequency}*cos({frequency}*x)"
            answer = f"sin({frequency}*x)"
            statement = f"Find an antiderivative of {expression}."
            hints = (
                "Look for a composite trigonometric function.",
                "The inner derivative supplies the frequency factor.",
                "Differentiate your proposed sine and compare it with the integrand.",
            )
        else:
            frequency = number - 1
            task = "antiderivative"
            expression = f"x*exp({frequency}*x^2)"
            answer = f"exp({frequency}*x^2)/{2 * frequency}"
            statement = f"Find an antiderivative of {expression}."
            hints = (
                "Look for a substitution suggested by the exponent.",
                "The derivative of the exponent is a constant multiple of x.",
                "Differentiate your proposal; compare the chain-rule factor with the integrand.",
            )
    return task, expression, answer, statement, hints


def _all_variants(level: str) -> list[Exercise]:
    items = []
    for variant in range(MAX_VARIANTS_PER_LEVEL):
        task, expression, answer, statement, hints = _variant(level, variant)
        if task == "derivative":
            result = verify_derivative(expression, answer)
            strategy = "Differentiate the proposed answer and compare exactly with the expression."
        else:
            result = verify_antiderivative(expression, answer)
            strategy = (
                "Differentiate the proposed primitive and compare exactly on the real domain."
            )
        if result.verdict != "correct":
            raise RuntimeError(
                f"Exercise template failed symbolic validation: {level}-{variant + 1}."
            )
        items.append(
            Exercise(
                id=f"calc-{level}-{variant + 1:02d}",
                task=task,
                topic="calculus",
                difficulty=level,
                statement=statement,
                expression=expression,
                expected_answer=answer,
                verification_strategy=strategy,
                hints=hints,
                solution=f"A verified answer is {answer}.",
            )
        )
    return items


def generate_exercises(
    seed: int = 20261212, count: int = 60, difficulty: str | None = None
) -> list[Exercise]:
    """Return repeatable distinct items; each answer is checked before publication."""
    levels = [difficulty] if difficulty is not None else ["beginner", "intermediate", "advanced"]
    if difficulty is not None and difficulty not in {"beginner", "intermediate", "advanced"}:
        raise ValueError("Difficulty must be beginner, intermediate, or advanced.")
    maximum = MAX_VARIANTS_PER_LEVEL if difficulty else MAX_CATALOG_SIZE
    if not 1 <= count <= maximum:
        raise ValueError(f"Exercise count must be between 1 and {maximum} for this selection.")
    rng = random.Random(seed)
    catalogs = {level: _all_variants(level) for level in levels}
    if difficulty:
        return rng.sample(catalogs[difficulty], count)
    per_level = [
        count // len(levels) + (1 if index < count % len(levels) else 0)
        for index in range(len(levels))
    ]
    selected = {
        level: rng.sample(catalogs[level], amount) for level, amount in zip(levels, per_level)
    }
    output = []
    for index in range(max(per_level, default=0)):
        for level in levels:
            if index < len(selected[level]):
                output.append(selected[level][index])
    return output


def get_exercise(exercise_id: str) -> dict[str, object]:
    parts = exercise_id.split("-")
    if (
        len(parts) != 3
        or parts[0] != "calc"
        or parts[1] not in {"beginner", "intermediate", "advanced"}
    ):
        raise ValueError("Unknown exercise id.")
    try:
        variant = int(parts[2]) - 1
        if not 0 <= variant < MAX_VARIANTS_PER_LEVEL:
            raise ValueError("Unknown exercise id.")
        exercise = _all_variants(parts[1])[variant]
    except (ValueError, IndexError) as exc:
        raise ValueError("Unknown exercise id.") from exc
    return asdict(exercise)
