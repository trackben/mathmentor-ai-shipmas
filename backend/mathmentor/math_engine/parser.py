"""Small allow-listed mathematical expression parser; never evaluates Python code."""

from __future__ import annotations

import ast

import sympy as sp


class ExpressionError(ValueError):
    """Raised when input is invalid or outside the deliberately small grammar."""


x = sp.Symbol("x", real=True)
_FUNCTIONS = {
    "exp": sp.exp,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "log": sp.log,
    "sqrt": sp.sqrt,
    "abs": sp.Abs,
}
_CONSTANTS = {"pi": sp.pi, "e": sp.E}
MAX_SOURCE_LENGTH = 240
MAX_AST_NODES = 64
MAX_POWER = 32


def parse_expression(source: str) -> sp.Expr:
    """Parse arithmetic and selected real functions with strict size limits."""
    if not isinstance(source, str) or not source.strip():
        raise ExpressionError("Enter a mathematical expression.")
    if len(source) > MAX_SOURCE_LENGTH:
        raise ExpressionError("Expression is too long (maximum 240 characters).")
    try:
        tree = ast.parse(source.strip().replace("^", "**"), mode="eval")
    except (SyntaxError, ValueError) as exc:
        raise ExpressionError("Expression syntax is not supported.") from exc
    nodes = list(ast.walk(tree))
    if len(nodes) > MAX_AST_NODES:
        raise ExpressionError("Expression is too complex (maximum 64 syntax nodes).")
    return _convert(tree.body)


def source_domain_restrictions(source: str) -> list[str]:
    """Preserve denominator exclusions that SymPy may simplify out of the expression."""
    if not isinstance(source, str) or not source.strip() or len(source) > MAX_SOURCE_LENGTH:
        return []
    try:
        tree = ast.parse(source.strip().replace("^", "**"), mode="eval")
    except (SyntaxError, ValueError):
        return []
    restrictions: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            try:
                denominator = _convert(node.right)
                for factor, _power in sp.factor_list(denominator)[1]:
                    if factor.is_number:
                        continue
                    item = f"{sp.sstr(factor)} != 0"
                    if item not in restrictions:
                        restrictions.append(item)
            except (ExpressionError, TypeError, ValueError):
                continue
    return restrictions


def source_expression_defined_at(source: str, point: sp.Expr) -> bool | None:
    """Check visible source-level denominator, log, root and tangent restrictions."""
    if not isinstance(source, str) or not source.strip() or len(source) > MAX_SOURCE_LENGTH:
        return None
    try:
        tree = ast.parse(source.strip().replace("^", "**"), mode="eval")
    except (SyntaxError, ValueError):
        return None
    for node in ast.walk(tree):
        try:
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                value = _convert(node.right).subs(x, point)
                if value.equals(0) is True:
                    return False
                if value.equals(0) is None:
                    return None
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and len(node.args) == 1
            ):
                argument = _convert(node.args[0]).subs(x, point)
                if node.func.id == "log":
                    if argument.is_positive is False or argument.equals(0) is True:
                        return False
                    if argument.is_positive is not True:
                        return None
                elif node.func.id == "sqrt" and argument.is_nonnegative is False:
                    return False
                elif node.func.id == "sqrt" and argument.is_nonnegative is not True:
                    return None
                elif node.func.id == "tan":
                    cosine = sp.cos(argument)
                    if cosine.equals(0) is True:
                        return False
                    if cosine.equals(0) is None:
                        return None
        except (ExpressionError, TypeError, ValueError, RecursionError):
            return None
    return True


def _convert(node: ast.AST) -> sp.Expr:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        if isinstance(node.value, float):
            return sp.Rational(str(node.value))
        return sp.Integer(node.value)
    if isinstance(node, ast.Name):
        if node.id == "x":
            return x
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise ExpressionError(f"'{node.id}' is not an allowed variable or constant.")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _convert(node.operand)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp):
        left, right = _convert(node.left), _convert(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ExpressionError("Division by zero is not supported.")
            return left / right
        if isinstance(node.op, ast.Pow):
            if right.is_number and bool(sp.Abs(right) > MAX_POWER):
                raise ExpressionError("Powers are limited to magnitude 32.")
            if right.is_number is False:
                raise ExpressionError("Variable exponents are not supported.")
            return left**right
        raise ExpressionError("Only +, -, *, /, and powers are supported.")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        function = _FUNCTIONS.get(node.func.id)
        if function is None or node.keywords or len(node.args) != 1:
            raise ExpressionError(
                "Only exp, sin, cos, tan, log, and sqrt with one argument are supported."
            )
        return function(_convert(node.args[0]))
    raise ExpressionError("This mathematical syntax is not supported.")
