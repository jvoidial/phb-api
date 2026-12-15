"""Arithmetic-only expression evaluator.

`eval(expr, {"__builtins__": {}})` is not a sandbox: object traversal such as
``().__class__.__bases__[0].__subclasses__()`` reaches arbitrary classes without
any builtins. This module walks the AST instead and permits only numeric
literals, parentheses, unary signs and the basic arithmetic operators, with a
bounded node count and exponent.
"""

import ast
import operator

_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}

MAX_EXPRESSION_LENGTH = 256
MAX_NODES = 64
MAX_EXPONENT = 1000
MAX_BASE = 1e6


class UnsafeExpression(ValueError):
    pass


def evaluate(expr):
    """Return the numeric value of ``expr`` or raise UnsafeExpression."""
    if not isinstance(expr, str) or len(expr) > MAX_EXPRESSION_LENGTH:
        raise UnsafeExpression("expression is missing or too long")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise UnsafeExpression("invalid syntax") from exc
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise UnsafeExpression("expression is too complex")
    return _eval(tree.body)


def _eval(node):
    if isinstance(node, ast.Constant):
        value = node.value
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise UnsafeExpression("only numbers are allowed")
        return value

    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left = _eval(node.left)
        right = _eval(node.right)
        if isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT or abs(left) > MAX_BASE:
                raise UnsafeExpression("exponent is too large")
        return _BINOPS[type(node.op)](left, right)

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand))

    raise UnsafeExpression("unsupported expression")
