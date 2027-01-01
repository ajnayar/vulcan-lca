"""Safe AST mathematical formula evaluator with hierarchical LCA parameter scopes."""

from __future__ import annotations

import ast
import math
import operator
from typing import Mapping


_BINARY_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SAFE_FUNCS = {
    "abs": abs,
    "min": min,
    "max": max,
    "round": round,
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "pow": pow,
    "sin": math.sin,
    "cos": math.cos,
    "ceil": math.ceil,
    "floor": math.floor,
}

_SAFE_CONSTS = {
    "pi": math.pi,
    "e": math.e,
}


class FormulaError(ValueError):
    """Raised when an LCA parameter or exchange formula is invalid."""


def evaluate_formula(expression: str, variables: Mapping[str, float]) -> float:
    """Safely evaluate a mathematical expression against a variable scope."""
    expr = (expression or "").strip()
    if not expr:
        raise FormulaError("Empty formula")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise FormulaError(f"Syntax error in formula '{expr}': {exc}") from exc

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                return float(node.value)
            raise FormulaError(f"Unsupported constant: {node.value!r}")
        if isinstance(node, ast.Name):
            if node.id in variables:
                return float(variables[node.id])
            if node.id in _SAFE_CONSTS:
                return float(_SAFE_CONSTS[node.id])
            raise FormulaError(f"Unknown parameter '{node.id}' in formula '{expr}'")
        if isinstance(node, ast.BinOp):
            op = _BINARY_OPS.get(type(node.op))
            if op is None:
                raise FormulaError(f"Unsupported binary operator: {type(node.op).__name__}")
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise FormulaError("Exponent out of safe bounds")
            return float(op(left, right))
        if isinstance(node, ast.UnaryOp):
            op = _UNARY_OPS.get(type(node.op))
            if op is None:
                raise FormulaError(f"Unsupported unary operator: {type(node.op).__name__}")
            return float(op(_eval(node.operand)))
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _SAFE_FUNCS:
                raise FormulaError("Disallowed function call in formula")
            fn = _SAFE_FUNCS[node.func.id]
            args = [_eval(a) for a in node.args]
            return float(fn(*args))
        if isinstance(node, ast.IfExp):
            cond = _eval_bool(node.test)
            return _eval(node.body if cond else node.orelse)
        raise FormulaError(f"Unsupported AST construct: {type(node).__name__}")

    def _eval_bool(node: ast.AST) -> bool:
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and len(node.comparators) == 1:
            left = _eval(node.left)
            right = _eval(node.comparators[0])
            op = node.ops[0]
            if isinstance(op, ast.Lt):
                return left < right
            if isinstance(op, ast.LtE):
                return left <= right
            if isinstance(op, ast.Gt):
                return left > right
            if isinstance(op, ast.GtE):
                return left >= right
            if isinstance(op, ast.Eq):
                return left == right
            if isinstance(op, ast.NotEq):
                return left != right
        raise FormulaError("Unsupported conditional expression")

    return _eval(tree)


def resolve_parameter_hierarchy(
    global_params: list[dict],
    project_params: list[dict],
    process_params: list[dict] | None = None,
    overrides: Mapping[str, float] | None = None,
) -> dict[str, float]:
    """Resolve layered parameters (GLOBAL -> PROJECT -> PROCESS -> OVERRIDES) iteratively."""
    merged: dict[str, tuple[float, str]] = {}
    for layer in (global_params, project_params, process_params or []):
        for p in layer:
            merged[p["name"]] = (float(p.get("value", 0.0)), str(p.get("formula", "") or ""))

    resolved: dict[str, float] = {k: v[0] for k, v in merged.items()}
    if overrides:
        for k, v in overrides.items():
            resolved[k] = float(v)

    # Fixed-point evaluation for dependent formulas (up to 6 passes)
    override_keys = set(overrides.keys()) if overrides else set()
    for _ in range(6):
        changed = False
        for name, (base_val, formula) in merged.items():
            if name in override_keys:
                continue
            if formula.strip():
                try:
                    new_val = evaluate_formula(formula, resolved)
                    if abs(new_val - resolved.get(name, base_val)) > 1e-12:
                        resolved[name] = new_val
                        changed = True
                except FormulaError:
                    pass
        if not changed:
            break
    return resolved
