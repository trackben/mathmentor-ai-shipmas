"""FastAPI surface for the local MathMentor demonstration."""

from __future__ import annotations

import asyncio
import math
import os
from pathlib import Path
from typing import Annotated, Literal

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
    verify_taylor_polynomial,
)
from mathmentor.math_engine.fourier import (
    fourier_coefficients,
    fourier_series,
    verify_fourier_series,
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
    verify_matrix_answer,
)
from mathmentor.math_engine.ode import (
    verify_constant_coefficient_solution,
    verify_first_order_solution,
)
from mathmentor.math_engine.parser import ExpressionError
from mathmentor.math_engine.verification import derivative, equivalent
from mathmentor.pedagogy.exercise_bank import generate_exercises, get_exercise
from mathmentor.pedagogy.workflow import analyze_antiderivative

app = FastAPI(title="MathMentor AI", version="0.1.0")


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


MatrixRow = Annotated[
    list[Annotated[FiniteFloat, Field(ge=-1e12, le=1e12)]],
    Field(min_length=1, max_length=8),
]
Matrix = Annotated[list[MatrixRow], Field(min_length=1, max_length=8)]
MathExpression = Annotated[str, Field(min_length=1, max_length=240)]


class MatrixRequest(BaseModel):
    rows: list[
        Annotated[
            list[Annotated[FiniteFloat, Field(ge=-1e12, le=1e12)]],
            Field(min_length=1, max_length=8),
        ]
    ] = Field(min_length=1, max_length=8)
    operation: str
    other: Matrix | None = None


class LinearSystemRequest(BaseModel):
    coefficients: list[
        Annotated[
            list[Annotated[FiniteFloat, Field(ge=-1e12, le=1e12)]],
            Field(min_length=1, max_length=8),
        ]
    ] = Field(min_length=1, max_length=8)
    values: list[Annotated[FiniteFloat, Field(ge=-1e12, le=1e12)]] = Field(
        min_length=1, max_length=8
    )


class FourierRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    terms: int = Field(default=5, ge=1, le=20)
    samples: int = Field(default=41, ge=3, le=201)


class FourierVerifyRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    a0: str = Field(min_length=1, max_length=240)
    an: list[MathExpression] = Field(min_length=1, max_length=20)
    bn: list[MathExpression] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def equal_coefficients(self):
        if len(self.an) != len(self.bn):
            raise ValueError("Coefficient lists must have equal length.")
        return self


class HigherDerivativeRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    order: int = Field(default=2, ge=1, le=8)


class DefiniteIntegralRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    lower: str = Field(min_length=1, max_length=240)
    upper: str = Field(min_length=1, max_length=240)


class LimitRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    point: str = Field(min_length=1, max_length=240)
    direction: Literal["both", "left", "right"] = "both"


class ContinuityRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    point: str = Field(min_length=1, max_length=240)


class TaylorRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)
    point: str = Field(default="0", min_length=1, max_length=240)
    degree: int = Field(default=5, ge=0, le=12)
    proposed: str | None = Field(default=None, max_length=240)


class CriticalPointRequest(BaseModel):
    expression: str = Field(min_length=1, max_length=240)


class InitialCondition(BaseModel):
    point: str = Field(min_length=1, max_length=240)
    value: str = Field(min_length=1, max_length=240)
    order: int = Field(default=0, ge=0, le=1)


class FirstOrderODERequest(BaseModel):
    rhs: str = Field(min_length=1, max_length=240)
    proposed: str = Field(min_length=1, max_length=240)
    initial_conditions: list[InitialCondition] = Field(default_factory=list, max_length=4)


class ConstantCoefficientODERequest(BaseModel):
    a: str = Field(min_length=1, max_length=240)
    b: str = Field(min_length=1, max_length=240)
    c: str = Field(min_length=1, max_length=240)
    forcing: str = Field(min_length=1, max_length=240)
    proposed: str = Field(min_length=1, max_length=240)
    initial_conditions: list[InitialCondition] = Field(default_factory=list, max_length=4)


class MatrixAnswerRequest(BaseModel):
    rows: Matrix
    proposed: Matrix
    other: Matrix | None = None
    operation: Literal["add", "multiply", "transpose", "inverse"]


class ExerciseRequest(BaseModel):
    seed: int = Field(default=20261212, ge=0, le=2**31 - 1)
    count: int = Field(default=60, ge=1, le=180)
    difficulty: Literal["beginner", "intermediate", "advanced"] | None = None
    reveal_solution: bool = False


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


@app.post("/api/linear/matrix")
async def matrix(request: MatrixRequest):
    return await bounded(matrix_operation, request.rows, request.operation, request.other)


@app.post("/api/linear/solve")
async def solve(request: LinearSystemRequest):
    return await bounded(solve_linear_system, request.coefficients, request.values)


@app.post("/api/fourier/coefficients")
async def fourier(request: FourierRequest):
    return await bounded(fourier_coefficients, request.expression, request.terms)


@app.post("/api/fourier/series")
async def series(request: FourierRequest):
    return await bounded(fourier_series, request.expression, request.terms, request.samples)


@app.post("/api/fourier/verify-series")
async def verify_fourier(request: FourierVerifyRequest):
    return await bounded(
        verify_fourier_series, request.expression, request.a0, request.an, request.bn
    )


@app.post("/api/calculus/higher-derivative")
async def calculate_higher_derivative(request: HigherDerivativeRequest):
    return await bounded(higher_derivative, request.expression, request.order)


@app.post("/api/calculus/definite-integral")
async def integrate_definite(request: DefiniteIntegralRequest):
    return await bounded(definite_integral, request.expression, request.lower, request.upper)


@app.post("/api/calculus/limit")
async def evaluate_limit(request: LimitRequest):
    return await bounded(calculate_limit, request.expression, request.point, request.direction)


@app.post("/api/calculus/continuity")
async def check_continuity(request: ContinuityRequest):
    return await bounded(continuity, request.expression, request.point)


@app.post("/api/calculus/taylor")
async def calculate_taylor(request: TaylorRequest):
    if request.proposed is None:
        return await bounded(taylor_polynomial, request.expression, request.point, request.degree)
    return await bounded(
        verify_taylor_polynomial,
        request.expression,
        request.proposed,
        request.point,
        request.degree,
    )


@app.post("/api/calculus/critical-points")
async def analyze_critical_points(request: CriticalPointRequest):
    return await bounded(critical_points, request.expression)


@app.post("/api/linear/verify-matrix")
async def verify_matrix(request: MatrixAnswerRequest):
    return await bounded(
        verify_matrix_answer,
        request.rows,
        request.operation,
        request.proposed,
        request.other,
    )


@app.post("/api/ode/verify-first-order")
async def verify_first_order_ode(request: FirstOrderODERequest):
    conditions = [(item.point, item.value, item.order) for item in request.initial_conditions]
    return await bounded(verify_first_order_solution, request.rhs, request.proposed, conditions)


@app.post("/api/ode/verify-constant-coefficients")
async def verify_constant_coefficient_ode(request: ConstantCoefficientODERequest):
    conditions = [(item.point, item.value, item.order) for item in request.initial_conditions]
    return await bounded(
        verify_constant_coefficient_solution,
        request.a,
        request.b,
        request.c,
        request.forcing,
        request.proposed,
        conditions,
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


frontend_dist = Path(__file__).resolve().parents[3] / "frontend" / "dist"
if frontend_dist.exists():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
