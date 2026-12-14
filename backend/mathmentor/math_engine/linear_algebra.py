"""Bounded exact linear algebra helpers with rational arithmetic and system classification."""

from __future__ import annotations

import ast
import math
from typing import Literal

import sympy as sp

from .parser import ExpressionError, parse_expression, x

MAX_MATRIX_DIM = 8
MAX_EIGEN_DIM = 4


def _parse_scalar(value: float | str) -> sp.Expr:
    if isinstance(value, sp.Expr):
        return value
    if not isinstance(value, bool) and isinstance(value, (int, float)):
        if not math.isfinite(float(value)) or abs(float(value)) > 1e12:
            raise ValueError("Matrix entries must be finite and have magnitude at most 10^12.")
        return sp.Rational(str(value))
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ExpressionError("Matrix entry cannot be empty.")
        expr = parse_expression(text)
        if expr.has(x) or expr.is_real is False or expr.is_finite is False:
            raise ExpressionError("Matrix entries must be finite real constants or fractions.")
        numeric = sp.N(expr, 15)
        if numeric.is_real is False or numeric.is_finite is False or abs(float(numeric)) > 1e12:
            raise ValueError("Matrix entries must be finite and have magnitude at most 10^12.")
        return sp.nsimplify(expr, rational=True) if expr.is_Rational else expr
    raise ValueError("Unsupported matrix entry type.")


def _matrix(rows: list[list[int | float | str]]) -> sp.Matrix:
    if (
        not rows
        or len(rows) > MAX_MATRIX_DIM
        or any(not row or len(row) > MAX_MATRIX_DIM for row in rows)
    ):
        raise ValueError("Matrices must have between 1 and 8 rows and columns.")
    if len({len(row) for row in rows}) != 1:
        raise ValueError("Matrix rows must have equal length.")
    return sp.Matrix([[_parse_scalar(value) for value in row] for row in rows])


def _format_matrix(matrix: sp.Matrix) -> list[list[int | str]]:
    return [
        [int(val) if val.is_Integer else sp.sstr(val) for val in matrix.row(i)]
        for i in range(matrix.rows)
    ]


def _gaussian_steps(matrix: sp.Matrix, *, jordan: bool = False) -> list[dict[str, object]]:
    """Produce exact row-reduction steps on a bounded matrix."""
    m = matrix.copy()
    rows, cols = m.rows, m.cols
    steps: list[dict[str, object]] = []
    pivot_row = 0
    for col in range(cols):
        if pivot_row >= rows:
            break
        sel = None
        for r in range(pivot_row, rows):
            if m[r, col] != 0:
                sel = r
                break
        if sel is None:
            continue
        if sel != pivot_row:
            m.row_swap(pivot_row, sel)
            steps.append(
                {
                    "op": f"R{pivot_row + 1} <-> R{sel + 1}",
                    "matrix": _format_matrix(m),
                }
            )
        pivot_val = m[pivot_row, col]
        if jordan and pivot_val != 1:
            m.row_op(pivot_row, lambda v, _, pv=pivot_val: sp.simplify(v / pv))
            steps.append(
                {
                    "op": f"R{pivot_row + 1} <- ({sp.sstr(1 / pivot_val)}) * R{pivot_row + 1}",
                    "matrix": _format_matrix(m),
                }
            )
        target_rows = range(rows) if jordan else range(pivot_row + 1, rows)
        for r in target_rows:
            if r == pivot_row or m[r, col] == 0:
                continue
            factor = sp.simplify(m[r, col] / m[pivot_row, col])
            m.row_op(r, lambda v, j, pr=pivot_row, f=factor: sp.simplify(v - f * m[pr, j]))
            steps.append(
                {
                    "op": f"R{r + 1} <- R{r + 1} - ({sp.sstr(factor)}) * R{pivot_row + 1}",
                    "matrix": _format_matrix(m),
                }
            )
        pivot_row += 1
    return steps


def matrix_operation(
    rows: list[list[int | float | str]],
    operation: str,
    other: list[list[int | float | str]] | None = None,
    scalar: float | str | None = None,
    field: Literal["real", "complex"] = "real",
) -> dict[str, object]:
    matrix = _matrix(rows)
    if operation in {"add", "subtract", "multiply"}:
        if other is None:
            raise ValueError(f"Matrix {operation} requires a second matrix.")
        second = _matrix(other)
        if operation in {"add", "subtract"}:
            if matrix.shape != second.shape:
                raise ValueError(f"Matrix {operation} requires matrices with equal dimensions.")
            result = matrix + second if operation == "add" else matrix - second
        else:
            if matrix.cols != second.rows:
                raise ValueError("Matrix multiplication requires matching inner dimensions.")
            result = matrix * second
        return {"operation": operation, "result": result.tolist()}

    if operation == "scalar_multiply":
        if scalar is None:
            raise ValueError("Scalar multiplication requires a scalar value.")
        k = _parse_scalar(scalar)
        return {"operation": operation, "scalar": sp.sstr(k), "result": (k * matrix).tolist()}

    if operation == "determinant":
        if not matrix.is_square:
            raise ValueError("Determinants require a square matrix.")
        return {"operation": operation, "result": sp.sstr(sp.simplify(matrix.det()))}

    if operation == "transpose":
        return {"operation": operation, "result": matrix.T.tolist()}

    if operation == "ref":
        steps = _gaussian_steps(matrix, jordan=False)
        final_mat = steps[-1]["matrix"] if steps else _format_matrix(matrix)
        return {"operation": operation, "result": final_mat, "steps": steps}

    if operation == "rref":
        reduced, pivots = matrix.rref()
        steps = _gaussian_steps(matrix, jordan=True)
        return {
            "operation": operation,
            "result": reduced.tolist(),
            "pivots": list(pivots),
            "steps": steps,
        }

    if operation == "rank":
        return {"operation": operation, "result": int(matrix.rank())}

    if operation == "inverse":
        if not matrix.is_square:
            raise ValueError("Matrix inverse requires a square matrix.")
        if matrix.det() == 0:
            raise ValueError("Singular matrices do not have an inverse.")
        return {"operation": operation, "result": matrix.inv().tolist()}

    if operation == "eigen":
        if not matrix.is_square:
            raise ValueError("Eigenvalues require a square matrix.")
        if matrix.rows > MAX_EIGEN_DIM:
            raise ValueError(
                f"Eigenvalue and characteristic-polynomial analysis is bounded to at most {MAX_EIGEN_DIM}x{MAX_EIGEN_DIM}."
            )
        lam = sp.Symbol("lambda")
        charpoly = sp.factor(matrix.charpoly(lam).as_expr())
        eigen = matrix.eigenvects()
        entries = []
        geom_total = 0
        for value, alg_mult, vectors in eigen:
            is_real_ev = value.is_real is True
            if field == "real" and not is_real_ev:
                continue
            geom_mult = len(vectors)
            geom_total += geom_mult
            entries.append(
                {
                    "eigenvalue": sp.sstr(sp.simplify(value)),
                    "is_real": is_real_ev,
                    "algebraic_multiplicity": int(alg_mult),
                    "multiplicity": int(alg_mult),
                    "geometric_multiplicity": int(geom_mult),
                    "eigenvectors": [[sp.sstr(sp.simplify(v)) for v in vec] for vec in vectors],
                }
            )
        diagonalizable = geom_total == matrix.rows
        return {
            "operation": operation,
            "field": field,
            "characteristic_polynomial": sp.sstr(charpoly),
            "diagonalizable": diagonalizable,
            "result": entries,
        }

    raise ValueError(
        "Supported operations: add, subtract, multiply, scalar_multiply, determinant, transpose, ref, rref, rank, inverse, eigen."
    )


def verify_matrix_answer(
    rows: list[list[int | float | str]],
    operation: str,
    proposed: list[list[int | float | str]] | float | str,
    other: list[list[int | float | str]] | None = None,
    scalar: float | str | None = None,
) -> dict[str, object]:
    """Verify a proposed matrix or scalar result by exact symbolic comparison."""
    if operation not in {
        "add",
        "subtract",
        "multiply",
        "scalar_multiply",
        "transpose",
        "inverse",
        "determinant",
        "rank",
        "rref",
    }:
        raise ValueError(
            "Answer verification supports add, subtract, multiply, scalar_multiply, transpose, inverse, determinant, rank, and rref."
        )
    expected = matrix_operation(rows, operation, other=other, scalar=scalar)
    if operation in {"determinant", "rank"}:
        if isinstance(proposed, list):
            verdict = "incorrect"
        else:
            want = _parse_scalar(str(expected["result"]))
            got = _parse_scalar(proposed)
            verdict = "correct" if sp.simplify(got - want).equals(0) is True else "incorrect"
        return {"verdict": verdict, "verified": verdict == "correct", "operation": operation}

    if not isinstance(proposed, list):
        return {"verdict": "incorrect", "verified": False, "operation": operation}
    actual = _matrix(proposed)
    target = _matrix(expected["result"])  # type: ignore[arg-type]
    if actual.shape != target.shape:
        verdict = "incorrect"
    else:
        verdict = "correct" if actual == target else "incorrect"
    return {"verdict": verdict, "verified": verdict == "correct", "operation": operation}


def solve_linear_system(
    coefficients: list[list[int | float | str]], values: list[int | float | str]
) -> dict[str, object]:
    matrix = _matrix(coefficients)
    if len(values) != matrix.rows:
        raise ValueError("The values list must have one entry per equation.")
    rhs = sp.Matrix([_parse_scalar(v) for v in values])
    augmented = matrix.row_join(rhs)

    rank_a = int(matrix.rank())
    rank_aug = int(augmented.rank())
    num_vars = matrix.cols
    rref_aug, pivots = augmented.rref()
    steps = _gaussian_steps(augmented, jordan=True)

    if rank_a < rank_aug:
        return {
            "status": "inconsistent",
            "rank_a": rank_a,
            "rank_augmented": rank_aug,
            "num_variables": num_vars,
            "free_variables": [],
            "solution": None,
            "parametric_solution": None,
            "steps": steps,
        }

    pivot_set = set(pivots)
    free_cols = [c for c in range(num_vars) if c not in pivot_set]
    free_vars = [f"x_{c + 1}" for c in free_cols]

    params = [sp.Symbol(f"t_{i + 1}", real=True) for i in range(len(free_cols))]
    param_map = {col: params[i] for i, col in enumerate(free_cols)}

    sol_exprs = [sp.Integer(0)] * num_vars
    for col, sym in param_map.items():
        sol_exprs[col] = sym

    for row_idx, pcol in enumerate(pivots):
        if pcol >= num_vars:
            continue
        expr = rref_aug[row_idx, num_vars]
        for fcol, sym in param_map.items():
            expr -= rref_aug[row_idx, fcol] * sym
        sol_exprs[pcol] = sp.simplify(expr)

    formatted = [sp.sstr(expr) for expr in sol_exprs]
    status = "unique_solution" if not free_cols else "infinite_solutions"
    return {
        "status": status,
        "rank_a": rank_a,
        "rank_augmented": rank_aug,
        "num_variables": num_vars,
        "free_variables": free_vars,
        "solution": formatted,
        "parametric_solution": formatted if free_cols else None,
        "steps": steps,
    }


def _convert_param_ast(node: ast.AST, allowed_syms: dict[str, sp.Symbol]) -> sp.Expr:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return sp.Rational(str(node.value))
    if isinstance(node, ast.Name):
        if node.id in allowed_syms:
            return allowed_syms[node.id]
        raise ExpressionError(f"Unsupported symbol '{node.id}' in linear system solution.")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        val = _convert_param_ast(node.operand, allowed_syms)
        return val if isinstance(node.op, ast.UAdd) else -val
    if isinstance(node, ast.BinOp):
        left = _convert_param_ast(node.left, allowed_syms)
        right = _convert_param_ast(node.right, allowed_syms)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ExpressionError("Division by zero in solution.")
            return left / right
    raise ExpressionError("Unsupported syntax in linear system solution.")


def _parse_parametric_entry(text: str) -> sp.Expr:
    cleaned = text.strip()
    if not cleaned or len(cleaned) > 120:
        raise ExpressionError("Solution entry must be non-empty and under 120 characters.")
    try:
        tree = ast.parse(cleaned, mode="eval")
    except (SyntaxError, ValueError) as exc:
        raise ExpressionError("Invalid syntax in linear system solution.") from exc
    if len(list(ast.walk(tree))) > 64:
        raise ExpressionError("Solution entry is too complex.")
    allowed_syms = {f"t_{i}": sp.Symbol(f"t_{i}", real=True) for i in range(1, 9)}
    allowed_syms.update({f"t{i}": sp.Symbol(f"t_{i}", real=True) for i in range(1, 9)})
    allowed_syms.update({f"x_{i}": sp.Symbol(f"t_{i}", real=True) for i in range(1, 9)})
    for ch in ("s", "u", "v", "k", "t"):
        allowed_syms[ch] = sp.Symbol(ch, real=True)
    return sp.nsimplify(_convert_param_ast(tree.body, allowed_syms), rational=True)


def verify_linear_system_answer(
    coefficients: list[list[int | float | str]],
    values: list[int | float | str],
    proposed: list[str] | str,
) -> dict[str, object]:
    """Verify student system answer, supporting equivalent parametrizations."""
    system_info = solve_linear_system(coefficients, values)
    status = system_info["status"]

    if isinstance(proposed, str):
        norm = proposed.strip().lower()
        claims_inconsistent = norm in {"inconsistent", "none", "no_solution", "incompatible"}
        verdict = "correct" if (status == "inconsistent" and claims_inconsistent) else "incorrect"
        return {"verdict": verdict, "verified": verdict == "correct", "status": status}

    if status == "inconsistent":
        return {"verdict": "incorrect", "verified": False, "status": status}

    matrix = _matrix(coefficients)
    rhs = sp.Matrix([_parse_scalar(v) for v in values])
    if len(proposed) != matrix.cols:
        return {"verdict": "incorrect", "verified": False, "status": status}

    cand_vec = sp.Matrix([_parse_parametric_entry(item) for item in proposed])
    residual = sp.simplify(matrix * cand_vec - rhs)
    if any(sp.simplify(residual[i]).equals(0) is not True for i in range(residual.rows)):
        return {"verdict": "incorrect", "verified": False, "status": status}

    free_dim = int(system_info["num_variables"]) - int(system_info["rank_a"])  # type: ignore[arg-type]
    free_syms = sorted(cand_vec.free_symbols, key=lambda s: s.name)
    if free_dim == 0:
        verdict = "correct" if not free_syms else "incorrect"
    else:
        # Check affine dimension of the student's parametrization equals free_dim
        jacobian = cand_vec.jacobian(free_syms) if free_syms else sp.zeros(matrix.cols, 1)
        verdict = "correct" if int(jacobian.rank()) == free_dim else "incorrect"
    return {"verdict": verdict, "verified": verdict == "correct", "status": status}
