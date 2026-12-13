"""Bounded linear algebra helpers."""

import math

import sympy as sp


def _matrix(rows: list[list[int | float]]) -> sp.Matrix:
    if not rows or len(rows) > 8 or any(not row or len(row) > 8 for row in rows):
        raise ValueError("Matrices must have between 1 and 8 rows and columns.")
    if len({len(row) for row in rows}) != 1:
        raise ValueError("Matrix rows must have equal length.")
    if any(
        not math.isfinite(float(value)) or abs(float(value)) > 1e12 for row in rows for value in row
    ):
        raise ValueError("Matrix entries must be finite and have magnitude at most 10^12.")
    return sp.Matrix([[sp.Rational(str(value)) for value in row] for row in rows])


def matrix_operation(
    rows: list[list[int | float]], operation: str, other: list[list[int | float]] | None = None
) -> dict[str, object]:
    matrix = _matrix(rows)
    if operation in {"add", "multiply"}:
        if other is None:
            raise ValueError(f"Matrix {operation} requires a second matrix.")
        second = _matrix(other)
        if operation == "add":
            if matrix.shape != second.shape:
                raise ValueError("Matrix addition requires matrices with equal dimensions.")
            result = matrix + second
        else:
            if matrix.cols != second.rows:
                raise ValueError("Matrix multiplication requires matching inner dimensions.")
            result = matrix * second
        return {"operation": operation, "result": result.tolist()}
    if operation == "determinant":
        if not matrix.is_square:
            raise ValueError("Determinants require a square matrix.")
        return {"operation": operation, "result": str(matrix.det())}
    if operation == "transpose":
        return {"operation": operation, "result": matrix.T.tolist()}
    if operation == "rref":
        reduced, pivots = matrix.rref()
        return {"operation": operation, "result": reduced.tolist(), "pivots": list(pivots)}
    if operation == "rank":
        return {"operation": operation, "result": matrix.rank()}
    if operation == "inverse":
        if not matrix.is_square:
            raise ValueError("Matrix inverse requires a square matrix.")
        if matrix.det() == 0:
            raise ValueError("Singular matrices do not have an inverse.")
        return {"operation": operation, "result": matrix.inv().tolist()}
    if operation == "eigen":
        if not matrix.is_square:
            raise ValueError("Eigenvalues require a square matrix.")
        eigen = matrix.eigenvects()
        return {
            "operation": operation,
            "result": [
                {
                    "eigenvalue": sp.sstr(value),
                    "multiplicity": multiplicity,
                    "eigenvectors": [[sp.sstr(v) for v in vector] for vector in vectors],
                }
                for value, multiplicity, vectors in eigen
            ],
        }
    raise ValueError(
        "Supported operations: add, multiply, determinant, transpose, rref, rank, inverse, eigen."
    )


def verify_matrix_answer(
    rows: list[list[int | float]],
    operation: str,
    proposed: list[list[int | float]],
    other: list[list[int | float]] | None = None,
) -> dict[str, object]:
    """Verify a proposed matrix result by exact elementwise comparison."""
    if operation not in {"add", "multiply", "transpose", "inverse"}:
        raise ValueError("Answer verification supports add, multiply, transpose, and inverse.")
    expected = matrix_operation(rows, operation, other)
    actual = _matrix(proposed)
    target = sp.Matrix(expected["result"])
    if actual.shape != target.shape:
        verdict = "incorrect"
    else:
        verdict = "correct" if actual == target else "incorrect"
    return {"verdict": verdict, "verified": verdict == "correct", "operation": operation}


def solve_linear_system(
    coefficients: list[list[int | float]], values: list[int | float]
) -> dict[str, object]:
    matrix = _matrix(coefficients)
    if len(values) != matrix.rows:
        raise ValueError("The values list must have one entry per equation.")
    if any(not math.isfinite(float(value)) or abs(float(value)) > 1e12 for value in values):
        raise ValueError("System values must be finite and have magnitude at most 10^12.")
    solution = sp.linsolve((matrix, sp.Matrix(values)))
    return {"solution": [sp.sstr(v) for v in next(iter(solution))] if solution else None}
