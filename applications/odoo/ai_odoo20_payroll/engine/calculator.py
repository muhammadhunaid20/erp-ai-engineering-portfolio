"""Restricted formula evaluator. Arbitrary Python code is never executed."""
import ast
import operator
from odoo.exceptions import ValidationError

BINOPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Mod: operator.mod}
UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
FUNCS = {"min": min, "max": max, "abs": abs, "round": round}
VARS = {"wage", "gross", "net", "worked_days"}


def _read(node, values):
    if isinstance(node, ast.Expression):
        return _read(node.body, values)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name) and node.id in VARS:
        return float(values.get(node.id, 0))
    if isinstance(node, ast.BinOp) and type(node.op) in BINOPS:
        right = _read(node.right, values)
        if isinstance(node.op, (ast.Div, ast.Mod)) and right == 0:
            raise ValidationError("Division by zero in payroll formula.")
        return BINOPS[type(node.op)](_read(node.left, values), right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY:
        return UNARY[type(node.op)](_read(node.operand, values))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCS and not node.keywords:
        return FUNCS[node.func.id](*[_read(arg, values) for arg in node.args])
    raise ValidationError("Unsupported expression in payroll formula.")


def safe_formula(expression, values):
    try:
        tree = ast.parse(expression or "0", mode="eval")
        if len(list(ast.walk(tree))) > 80:
            raise ValidationError("Payroll formula is too complex.")
        return float(_read(tree, values))
    except (SyntaxError, TypeError, ValueError, OverflowError) as exc:
        raise ValidationError("Invalid payroll formula: %s" % exc) from exc


def calculate_rules(structure, wage, worked_days=0):
    lines, gross, deductions, employer = [], 0.0, 0.0, 0.0
    context = {"wage": wage, "gross": 0.0, "net": 0.0, "worked_days": worked_days}
    for rule in structure.rule_ids.filtered("active").sorted(lambda r: (r.sequence, r.id)):
        if rule.amount_type == "fixed":
            amount = rule.amount
        elif rule.amount_type == "percentage":
            base = wage if rule.percentage_base == "wage" else gross
            amount = base * rule.percentage / 100.0
        else:
            context.update({"gross": gross, "net": gross - deductions})
            amount = safe_formula(rule.formula, context)
        code = rule.category_id.code.upper()
        if code in ("DEDUCTION", "DEDUCTIONS", "TAX"):
            deductions += amount
        elif code in ("EMPLOYER", "EMPLOYER_COST"):
            employer += amount
        else:
            gross += amount
        lines.append((rule, amount))
    return {"lines": lines, "gross": gross, "deductions": deductions, "net": gross - deductions, "employer_cost": employer}
