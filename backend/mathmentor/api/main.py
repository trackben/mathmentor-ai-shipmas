"""FastAPI surface for the local MathMentor demonstration."""

from __future__ import annotations

import asyncio
import math
import os
from pathlib import Path
from typing import Annotated, Literal

import sympy as sp
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, FiniteFloat, model_validator
from starlette.responses import JSONResponse

from mathmentor.capabilities import CAPABILITIES
from mathmentor.math_engine.analysis import (
    calculate_limit,
    continuity,
    critical_points,
    definite_integral,
    higher_derivative,
    taylor_polynomial,
)
from mathmentor.math_engine.fourier import (
    fourier_coefficients,
    fourier_series,
)
from mathmentor.math_engine.isolated import (
    CalculationTimeout,
    WorkerFailure,
    WorkerResourceError,
    run_isolated,
)
from mathmentor.math_engine.linear_algebra import (
    matrix_operation,
    solve_linear_system,
)
from mathmentor.math_engine.parser import ExpressionError
from mathmentor.math_engine.verification import derivative, equivalent
from mathmentor.pedagogy.analysis_workflow import (
    analyze_continuity,
    analyze_critical_points,
    analyze_definite_integral,
    analyze_higher_derivative,
    analyze_limit,
    analyze_taylor,
)
from mathmentor.pedagogy.exam_sessions import (
    ExamCapacityError,
    ExamNotFoundError,
    ExamSessionExpiredError,
    ExamTimeExpiredError,
    create_exam_session,
    get_exam_session_status,
    submit_exam_session,
)
from mathmentor.pedagogy.exercise_bank import generate_exercises, get_exercise
from mathmentor.pedagogy.fourier_ode_workflow import (
    analyze_constant_coeff_ode,
    analyze_first_order_ode,
    analyze_fourier_verification,
)
from mathmentor.pedagogy.linear_workflow import analyze_matrix_task, analyze_system_task
from mathmentor.pedagogy.multidisciplinary_bank import (
    Difficulty,
    Discipline,
    catalog_summary,
    generate_practice_exercises,
    verify_catalog_submission,
)
from mathmentor.pedagogy.workflow import analyze_antiderivative

app = FastAPI(title="MathMentor AI", version="0.2.0-rc1")


class ApiGuard:
    """Bound request buffering and admit at most one API mutation per process."""

    def __init__(self, app):
        self.app = app
        self.active = False

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or not scope["path"].startswith("/api/")
            or scope["method"] not in {"POST", "PUT", "PATCH"}
        ):
            return await self.app(scope, receive, send)
        if self.active:
            return await JSONResponse({"detail": "Service busy; please retry."}, status_code=503)(
                scope, receive, send
            )
        self.active = True
        try:
            body = bytearray()
            while True:
                event = await receive()
                if event["type"] == "http.disconnect":
                    return
                body.extend(event.get("body", b""))
                if len(body) > 65536:
                    return await JSONResponse({"detail": "Request too large."}, status_code=413)(
                        scope, receive, send
                    )
                if not event.get("more_body", False):
                    break
            delivered = False

            async def buffered_receive():
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {"type": "http.request", "body": bytes(body), "more_body": False}
                return await receive()

            await self.app(scope, buffered_receive, send)
        finally:
            self.active = False


app.add_middleware(ApiGuard)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
try:
    _configured_timeout = float(os.getenv("MATHMENTOR_COMPUTE_TIMEOUT_SECONDS", "3"))
except ValueError:
    _configured_timeout = 3.0
TIMEOUT = min(5.0, max(0.1, _configured_timeout)) if math.isfinite(_configured_timeout) else 3.0


class VerifyIntegral(BaseModel):
    integrand: str = Field(min_length=1, max_length=240)
    proposed: str = Field(min_length=1, max_length=240)
    reveal_answer: bool = False
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)


class DerivativeRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    proposed: str | None = Field(default=None, max_length=240)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)


class EquivalenceRequest(BaseModel):
    left: str = Field(min_length=1, max_length=240)
    right: str = Field(min_length=1, max_length=240)


MatrixScalar = Annotated[FiniteFloat, Field(ge=-1e12, le=1e12)] | Annotated[
    str, Field(min_length=1, max_length=60)
]
MatrixRow = Annotated[
    list[MatrixScalar],
    Field(min_length=1, max_length=8),
]
Matrix = Annotated[list[MatrixRow], Field(min_length=1, max_length=8)]
MathExpression = Annotated[str, Field(min_length=1, max_length=240)]


class MatrixRequest(BaseModel):
    rows: Matrix
    operation: str
    other: Matrix | None = None
    scalar: MatrixScalar | None = None
    field: Literal["real", "complex"] = "real"


class LinearSystemRequest(BaseModel):
    coefficients: Matrix
    values: list[MatrixScalar] = Field(min_length=1, max_length=8)
    proposed: list[Annotated[str, Field(min_length=1, max_length=120)]] | Annotated[
        str, Field(min_length=1, max_length=60)
    ] | None = None
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class FourierRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    terms: int = Field(default=5, ge=1, le=20)
    samples: int = Field(default=41, ge=3, le=201)


class FourierVerifyRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    a0: str = Field(min_length=1, max_length=240)
    an: list[MathExpression] = Field(min_length=1, max_length=20)
    bn: list[MathExpression] = Field(min_length=1, max_length=20)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False

    @model_validator(mode="after")
    def equal_coefficients(self):
        if len(self.an) != len(self.bn):
            raise ValueError("Coefficient lists must have equal length.")
        return self


class HigherDerivativeRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    order: int = Field(default=2, ge=1, le=8)
    proposed: str | None = Field(default=None, max_length=240)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class DefiniteIntegralRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    lower: str = Field(min_length=1, max_length=240)
    upper: str = Field(min_length=1, max_length=240)
    proposed: str | None = Field(default=None, max_length=240)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class LimitRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    point: str = Field(min_length=1, max_length=240)
    direction: Literal["both", "left", "right"] = "both"
    proposed: str | None = Field(default=None, max_length=240)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class ContinuityRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    point: str = Field(min_length=1, max_length=240)
    extension_value: str | None = Field(default=None, max_length=240)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class TaylorRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    point: str = Field(default="0", min_length=1, max_length=240)
    degree: int = Field(default=5, ge=0, le=12)
    proposed: str | None = Field(default=None, max_length=240)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class CriticalPointRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    proposed: str | None = Field(default=None, max_length=240)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class InitialCondition(BaseModel):
    point: str = Field(min_length=1, max_length=240)
    value: str = Field(min_length=1, max_length=240)
    order: int = Field(default=0, ge=0, le=1)


class FirstOrderODERequest(BaseModel):
    rhs: str = Field(min_length=1, max_length=240)
    proposed: str = Field(min_length=1, max_length=240)
    initial_conditions: list[InitialCondition] = Field(default_factory=list, max_length=4)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)


class ConstantCoefficientODERequest(BaseModel):
    a: str = Field(min_length=1, max_length=240)
    b: str = Field(min_length=1, max_length=240)
    c: str = Field(min_length=1, max_length=240)
    forcing: str = Field(min_length=1, max_length=240)
    proposed: str = Field(min_length=1, max_length=240)
    initial_conditions: list[InitialCondition] = Field(default_factory=list, max_length=4)
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)


class MatrixAnswerRequest(BaseModel):
    rows: Matrix
    proposed: Matrix | MatrixScalar
    other: Matrix | None = None
    scalar: MatrixScalar | None = None
    operation: Literal[
        "add",
        "subtract",
        "multiply",
        "scalar_multiply",
        "transpose",
        "inverse",
        "determinant",
        "rank",
        "rref",
    ]
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class ExerciseRequest(BaseModel):
    seed: int = Field(default=20261212, ge=0, le=2**31 - 1)
    count: int = Field(default=60, ge=1, le=180)
    difficulty: Literal["beginner", "intermediate", "advanced"] | None = None
    reveal_solution: bool = False


class PracticeGenerateRequest(BaseModel):
    discipline: Discipline | None = None
    skill: str | None = Field(default=None, max_length=60)
    difficulty: Difficulty | None = None
    count: int = Field(default=5, ge=1, le=30)
    seed: int | None = Field(default=None, ge=0, le=2**31 - 1)
    exclude_ids: list[str] = Field(default_factory=list, max_length=60)


class PracticeVerifyRequest(BaseModel):
    exercise_id: str = Field(min_length=1, max_length=80)
    proposed: object = None
    language: Literal["en", "fr", "ar"] = "en"
    hint_level: int = Field(default=1, ge=1, le=3)
    reveal_answer: bool = False


class ExamStartRequest(BaseModel):
    discipline: Discipline | None = None
    count: Literal[5, 10, 15, 20] = 10
    difficulty: Difficulty | None = None
    duration_minutes: int | None = Field(default=20, ge=1, le=120)
    seed: int | None = Field(default=None, ge=0, le=2**31 - 1)


class ExamSubmitRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=80)
    answers: dict[str, object] = Field(default_factory=dict)
    language: Literal["en", "fr", "ar"] = "en"


async def bounded(call, *args):
    try:
        return await asyncio.to_thread(run_isolated, call, args, timeout=TIMEOUT)
    except CalculationTimeout as exc:
        raise HTTPException(
            status_code=408, detail="Computation timed out; simplify the expression and try again."
        ) from exc
    except (ExpressionError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except WorkerResourceError as exc:
        raise HTTPException(
            status_code=503, detail="A bounded math worker is unavailable."
        ) from exc
    except WorkerFailure as exc:
        raise HTTPException(
            status_code=500, detail="The isolated math worker could not complete."
        ) from exc


@app.get("/api/health")
async def health():
    return {"status": "ok", "symbolic_core": "sympy", "llm_required": False}


@app.get("/api/capabilities")
async def capabilities():
    return CAPABILITIES


@app.post("/api/calculus/verify-antiderivative")
async def verify_integral(request: VerifyIntegral):
    result = await bounded(
        analyze_antiderivative,
        request.integrand,
        request.proposed,
        request.reveal_answer,
        request.language,
        request.hint_level,
    )
    return result.as_dict()


@app.post("/api/calculus/derivative")
async def calculate_derivative(request: DerivativeRequest):
    if request.proposed is not None:
        from mathmentor.pedagogy.workflow import analyze_derivative

        return await bounded(
            analyze_derivative,
            request.expression,
            request.proposed,
            request.language,
            request.hint_level,
        )
    return await bounded(derivative, request.expression)


@app.post("/api/calculus/equivalent")
async def check_equivalent(request: EquivalenceRequest):
    return await bounded(equivalent, request.left, request.right)


def _json_safe(value: object) -> object:
    if isinstance(value, sp.Basic):
        return int(value) if value.is_Integer else sp.sstr(value)
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    return value


@app.post("/api/linear/matrix")
async def matrix(request: MatrixRequest):
    result = await bounded(
        matrix_operation,
        request.rows,
        request.operation,
        request.other,
        request.scalar,
        request.field,
    )
    return _json_safe(result)


@app.post("/api/linear/solve")
async def solve(request: LinearSystemRequest):
    if request.proposed is None:
        return await bounded(solve_linear_system, request.coefficients, request.values)
    return await bounded(
        analyze_system_task,
        request.coefficients,
        request.values,
        request.proposed,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/fourier/coefficients")
async def fourier(request: FourierRequest):
    return await bounded(fourier_coefficients, request.expression, request.terms)


@app.post("/api/fourier/series")
async def series(request: FourierRequest):
    return await bounded(fourier_series, request.expression, request.terms, request.samples)


@app.post("/api/fourier/verify-series")
async def verify_fourier(request: FourierVerifyRequest):
    return await bounded(
        analyze_fourier_verification,
        request.expression,
        request.a0,
        request.an,
        request.bn,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/calculus/higher-derivative")
async def calculate_higher_derivative(request: HigherDerivativeRequest):
    if request.proposed is None:
        return await bounded(higher_derivative, request.expression, request.order)
    return await bounded(
        analyze_higher_derivative,
        request.expression,
        request.order,
        request.proposed,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/calculus/definite-integral")
async def integrate_definite(request: DefiniteIntegralRequest):
    if request.proposed is None:
        return await bounded(definite_integral, request.expression, request.lower, request.upper)
    return await bounded(
        analyze_definite_integral,
        request.expression,
        request.lower,
        request.upper,
        request.proposed,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/calculus/limit")
async def evaluate_limit(request: LimitRequest):
    if request.proposed is None:
        return await bounded(calculate_limit, request.expression, request.point, request.direction)
    return await bounded(
        analyze_limit,
        request.expression,
        request.point,
        request.direction,
        request.proposed,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/calculus/continuity")
async def check_continuity(request: ContinuityRequest):
    if request.extension_value is None:
        return await bounded(continuity, request.expression, request.point)
    return await bounded(
        analyze_continuity,
        request.expression,
        request.point,
        request.extension_value,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/calculus/taylor")
async def calculate_taylor(request: TaylorRequest):
    if request.proposed is None:
        return await bounded(taylor_polynomial, request.expression, request.point, request.degree)
    return await bounded(
        analyze_taylor,
        request.expression,
        request.point,
        request.degree,
        request.proposed,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/calculus/critical-points")
async def analyze_critical_points_route(request: CriticalPointRequest):
    if request.proposed is None:
        return await bounded(critical_points, request.expression)
    return await bounded(
        analyze_critical_points,
        request.expression,
        request.proposed,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/linear/verify-matrix")
async def verify_matrix(request: MatrixAnswerRequest):
    result = await bounded(
        analyze_matrix_task,
        request.rows,
        request.operation,
        request.proposed,
        request.other,
        request.scalar,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )
    return _json_safe(result)


@app.post("/api/ode/verify-first-order")
async def verify_first_order_ode(request: FirstOrderODERequest):
    conditions = [(item.point, item.value, item.order) for item in request.initial_conditions]
    return await bounded(
        analyze_first_order_ode,
        request.rhs,
        request.proposed,
        conditions,
        request.language,
        request.hint_level,
    )


@app.post("/api/ode/verify-constant-coefficients")
async def verify_constant_coefficient_ode(request: ConstantCoefficientODERequest):
    conditions = [(item.point, item.value, item.order) for item in request.initial_conditions]
    return await bounded(
        analyze_constant_coeff_ode,
        request.a,
        request.b,
        request.c,
        request.forcing,
        request.proposed,
        conditions,
        request.language,
        request.hint_level,
    )


@app.post("/api/exercises/generate")
async def exercise_catalog(request: ExerciseRequest):
    exercises = await bounded(generate_exercises, request.seed, request.count, request.difficulty)
    return {
        "seed": request.seed,
        "count": len(exercises),
        "exercises": [
            item.public_dict() if not request.reveal_solution else item.__dict__
            for item in exercises
        ],
    }


@app.get("/api/exercises/{exercise_id}")
async def exercise_detail(exercise_id: str, reveal_solution: bool = False):
    exercise = await bounded(get_exercise, exercise_id)
    if not reveal_solution:
        exercise.pop("expected_answer", None)
        exercise.pop("solution", None)
    return exercise


def _practice_generate_task(
    discipline: Discipline | None,
    skill: str | None,
    difficulty: Difficulty | None,
    count: int,
    seed: int,
    exclude_ids: list[str],
) -> dict[str, object]:
    items = generate_practice_exercises(
        discipline=discipline,
        skill=skill,
        difficulty=difficulty,
        count=count,
        seed=seed,
        exclude_ids=set(exclude_ids) if exclude_ids else None,
    )
    return {
        "seed": seed,
        "count": len(items),
        "exercises": [item.public_dict(include_hints=True) for item in items],
    }


def _practice_verify_task(
    exercise_id: str,
    proposed: object,
    language: Literal["en", "fr", "ar"],
    hint_level: int,
    reveal_answer: bool,
) -> dict[str, object]:
    return verify_catalog_submission(
        exercise_id,
        proposed,
        language=language,
        hint_level=hint_level,
        reveal_answer=reveal_answer,
    )


@app.get("/api/practice/catalog")
async def practice_catalog():
    return catalog_summary()


@app.post("/api/practice/generate")
async def practice_generate(request: PracticeGenerateRequest):
    import secrets

    used_seed = request.seed if request.seed is not None else secrets.randbelow(2**31 - 1)
    return await bounded(
        _practice_generate_task,
        request.discipline,
        request.skill,
        request.difficulty,
        request.count,
        used_seed,
        request.exclude_ids,
    )


@app.post("/api/practice/verify")
async def practice_verify(request: PracticeVerifyRequest):
    return await bounded(
        _practice_verify_task,
        request.exercise_id,
        request.proposed,
        request.language,
        request.hint_level,
        request.reveal_answer,
    )


@app.post("/api/exam/start")
async def exam_start(request: ExamStartRequest):
    try:
        return await asyncio.to_thread(
            create_exam_session,
            discipline=request.discipline,
            count=request.count,
            difficulty=request.difficulty,
            duration_minutes=request.duration_minutes,
            seed=request.seed,
        )
    except ExamCapacityError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except (ExpressionError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/exam/{session_id}/status")
async def exam_status(session_id: str):
    try:
        return await asyncio.to_thread(get_exam_session_status, session_id)
    except ExamNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/exam/submit")
async def exam_submit(request: ExamSubmitRequest):
    try:
        return await asyncio.to_thread(
            submit_exam_session,
            request.session_id,
            request.answers,
            language=request.language,
        )
    except ExamNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ExamSessionExpiredError as exc:
        raise HTTPException(status_code=410, detail=str(exc)) from exc
    except ExamTimeExpiredError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ExpressionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


frontend_dist = Path(__file__).resolve().parents[3] / "frontend" / "dist"
if frontend_dist.exists():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
