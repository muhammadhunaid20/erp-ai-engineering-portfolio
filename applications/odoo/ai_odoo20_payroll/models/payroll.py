from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from ..engine.calculator import calculate_rules


class PayrollCategory(models.Model):
    _name = "ai.payroll.category"
    _description = "Payroll Category"
    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, index=True)
    company_id = fields.Many2one("res.company")


class PayrollRule(models.Model):
    _name = "ai.payroll.rule"
    _description = "Payroll Salary Rule"
    _order = "sequence, id"
    name = fields.Char(required=True)
    code = fields.Char(required=True, index=True)
    sequence = fields.Integer(default=10)
    category_id = fields.Many2one("ai.payroll.category", required=True, ondelete="restrict")
    amount_type = fields.Selection([("fixed", "Fixed"), ("percentage", "Percentage"), ("formula", "Safe Formula")], required=True, default="fixed")
    amount = fields.Float(default=0)
    percentage = fields.Float(default=0)
    percentage_base = fields.Selection([("wage", "Contract Wage"), ("gross", "Gross So Far")], default="wage", required=True)
    formula = fields.Char(help="Allowed variables: wage, gross, net, worked_days. Functions: min, max, abs, round.")
    active = fields.Boolean(default=True)
    company_id = fields.Many2one("res.company")

    @api.constrains("amount_type", "formula")
    def _check_formula(self):
        for rec in self:
            if rec.amount_type == "formula" and not rec.formula:
                raise ValidationError(_("A formula is required."))


class PayrollStructure(models.Model):
    _name = "ai.payroll.structure"
    _description = "Payroll Salary Structure"
    name = fields.Char(required=True)
    code = fields.Char(required=True)
    country_code = fields.Char(size=2, help="ISO country code, e.g. PK.")
    currency_id = fields.Many2one("res.currency", required=True, default=lambda self: self.env.company.currency_id)
    rule_ids = fields.Many2many("ai.payroll.rule")
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    active = fields.Boolean(default=True)


class PayrollContract(models.Model):
    _name = "ai.payroll.contract"
    _description = "Payroll Employment Agreement"
    _order = "date_start desc"
    name = fields.Char(compute="_compute_name", store=True)
    employee_id = fields.Many2one("hr.employee", required=True, ondelete="restrict")
    structure_id = fields.Many2one("ai.payroll.structure", required=True, ondelete="restrict")
    date_start = fields.Date(required=True, default=fields.Date.context_today)
    date_end = fields.Date()
    wage = fields.Monetary(required=True, currency_field="currency_id")
    currency_id = fields.Many2one(related="structure_id.currency_id", store=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    state = fields.Selection([("draft", "Draft"), ("active", "Active"), ("closed", "Closed")], default="draft")

    @api.depends("employee_id", "date_start")
    def _compute_name(self):
        for rec in self:
            rec.name = "%s - %s" % (rec.employee_id.name or _("Employee"), rec.date_start or "")

    @api.constrains("date_start", "date_end", "wage")
    def _check_values(self):
        for rec in self:
            if rec.date_end and rec.date_end < rec.date_start:
                raise ValidationError(_("End date cannot precede start date."))
            if rec.wage < 0:
                raise ValidationError(_("Wage cannot be negative."))

    def action_activate(self):
        for rec in self:
            overlap = self.search([("id", "!=", rec.id), ("employee_id", "=", rec.employee_id.id),
                ("state", "=", "active"), ("date_start", "<=", rec.date_end or "9999-12-31"),
                "|", ("date_end", "=", False), ("date_end", ">=", rec.date_start)], limit=1)
            if overlap:
                raise ValidationError(_("An active agreement already overlaps this period."))
            rec.state = "active"

    def action_close(self):
        self.write({"state": "closed"})


class PayrollRun(models.Model):
    _name = "ai.payroll.run"
    _description = "Payroll Run"
    _order = "date_to desc"
    name = fields.Char(required=True, default=lambda self: _("New"))
    date_from = fields.Date(required=True, default=lambda self: fields.Date.today().replace(day=1))
    date_to = fields.Date(required=True, default=fields.Date.context_today)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    employee_ids = fields.Many2many("hr.employee")
    slip_ids = fields.One2many("ai.payroll.slip", "run_id")
    state = fields.Selection([("draft", "Draft"), ("computed", "Computed"), ("approved", "Approved"), ("validated", "Validated"), ("cancelled", "Cancelled")], default="draft")

    @api.constrains("date_from", "date_to")
    def _check_period(self):
        for rec in self:
            if rec.date_to < rec.date_from:
                raise ValidationError(_("End date must not precede start date."))

    def action_generate_payslips(self):
        for run in self:
            if run.state != "draft":
                raise UserError(_("Only draft runs can generate payslips."))
            employees = run.employee_ids or self.env["hr.employee"].search([("company_id", "=", run.company_id.id), ("active", "=", True)])
            contracts = self.env["ai.payroll.contract"].search([
                ("employee_id", "in", employees.ids), ("company_id", "=", run.company_id.id),
                ("state", "=", "active"), ("date_start", "<=", run.date_to),
                "|", ("date_end", "=", False), ("date_end", ">=", run.date_from)])
            existing = run.slip_ids.mapped("employee_id").ids
            vals = [{"name": "%s / %s" % (c.employee_id.name, run.date_to), "run_id": run.id,
                "employee_id": c.employee_id.id, "contract_id": c.id, "date_from": run.date_from,
                "date_to": run.date_to, "company_id": run.company_id.id}
                for c in contracts if c.employee_id.id not in existing]
            if not vals:
                raise UserError(_("No eligible active payroll agreements found."))
            self.env["ai.payroll.slip"].create(vals)
            run.state = "computed"

    def action_compute_payslips(self):
        for run in self:
            if not run.slip_ids:
                raise UserError(_("Generate payslips first."))
            run.slip_ids.filtered(lambda s: s.state == "draft").action_compute()
            run.state = "computed"

    def action_approve(self):
        for run in self:
            if not run.slip_ids or any(s.state != "computed" for s in run.slip_ids):
                raise UserError(_("Compute every payslip before approval."))
            run.slip_ids.action_approve()
            run.state = "approved"

    def action_validate(self):
        for run in self:
            if run.state != "approved":
                raise UserError(_("Approve the run first."))
            run.slip_ids.action_validate()
            run.state = "validated"


class PayrollSlip(models.Model):
    _name = "ai.payroll.slip"
    _description = "Payroll Payslip"
    _order = "date_from desc"
    name = fields.Char(required=True)
    run_id = fields.Many2one("ai.payroll.run", required=True, ondelete="cascade")
    employee_id = fields.Many2one("hr.employee", required=True, ondelete="restrict")
    contract_id = fields.Many2one("ai.payroll.contract", required=True, ondelete="restrict")
    structure_id = fields.Many2one(related="contract_id.structure_id", store=True)
    date_from = fields.Date(required=True)
    date_to = fields.Date(required=True)
    company_id = fields.Many2one("res.company", required=True)
    currency_id = fields.Many2one(related="contract_id.currency_id", store=True)
    worked_days = fields.Float(default=30)
    line_ids = fields.One2many("ai.payroll.slip.line", "slip_id")
    gross = fields.Monetary(currency_field="currency_id", compute="_compute_totals", store=True)
    deductions = fields.Monetary(currency_field="currency_id", compute="_compute_totals", store=True)
    net = fields.Monetary(currency_field="currency_id", compute="_compute_totals", store=True)
    employer_cost = fields.Monetary(currency_field="currency_id", compute="_compute_totals", store=True)
    state = fields.Selection([("draft", "Draft"), ("computed", "Computed"), ("approved", "Approved"), ("validated", "Validated"), ("paid", "Paid")], default="draft")

    @api.depends("line_ids.total", "line_ids.category_code")
    def _compute_totals(self):
        for slip in self:
            gross = deductions = employer = 0.0
            for line in slip.line_ids:
                code = line.category_code.upper()
                if code in ("DEDUCTION", "DEDUCTIONS", "TAX"):
                    deductions += line.total
                elif code in ("EMPLOYER", "EMPLOYER_COST"):
                    employer += line.total
                else:
                    gross += line.total
            slip.gross, slip.deductions, slip.net, slip.employer_cost = gross, deductions, gross - deductions, employer

    def action_compute(self):
        for slip in self:
            if slip.state not in ("draft", "computed"):
                raise UserError(_("Only draft payslips can be computed."))
            result = calculate_rules(slip.contract_id.structure_id, slip.contract_id.wage, slip.worked_days)
            slip.line_ids.unlink()
            self.env["ai.payroll.slip.line"].create([{"slip_id": slip.id, "rule_id": rule.id,
                "name": rule.name, "code": rule.code, "category_code": rule.category_id.code,
                "sequence": rule.sequence, "total": amount} for rule, amount in result["lines"]])
            slip.state = "computed"

    def action_approve(self):
        for slip in self:
            if slip.state != "computed":
                raise UserError(_("Compute the payslip first."))
            slip.state = "approved"

    def action_validate(self):
        for slip in self:
            if slip.state != "approved":
                raise UserError(_("Approve the payslip first."))
            if slip.net < 0:
                raise ValidationError(_("Net salary cannot be negative."))
            slip.state = "validated"


class PayrollSlipLine(models.Model):
    _name = "ai.payroll.slip.line"
    _description = "Payslip Calculation Line"
    _order = "sequence, id"
    slip_id = fields.Many2one("ai.payroll.slip", required=True, ondelete="cascade")
    rule_id = fields.Many2one("ai.payroll.rule", ondelete="restrict")
    name = fields.Char(required=True)
    code = fields.Char(required=True)
    category_code = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    total = fields.Monetary(currency_field="currency_id", required=True)
    currency_id = fields.Many2one(related="slip_id.currency_id", store=True)
