# AI Odoo 20 Payroll

Independent payroll addon for Odoo 20 Community. It does not depend on Enterprise payroll modules or modify Odoo core.

## Foundation release 20.0.1.0.0

Implemented: salary categories, salary rules, structures, employment agreements, overlap validation, payroll runs, batch payslip generation, fixed/percentage/restricted-formula calculations, payslip review/approval/validation states, and payroll officer/manager groups.

Not yet implemented: accounting posting, payment reconciliation, attendance/leave/work-entry integration, Pakistan statutory tax and contributions, other country localizations, employee self-service, PDF delivery, advanced dashboard, AI assistant, and production certification.

## Installation

Add applications/odoo to Odoo's addons_path, restart Odoo, update the Apps List, install AI Odoo 20 Payroll, and assign authorized users to Payroll Officer or Payroll Manager. Dependencies are Odoo 20 Community modules base, hr and account. Test on a disposable database first.

## Initial workflow

Create categories BASIC, ALLOWANCE, DEDUCTION and EMPLOYER; define rules; add rules to a structure; create and activate an employment agreement; create a payroll run; generate, compute, review, approve and validate payslips.

Formula variables: wage, gross, net, worked_days. Functions: min, max, abs, round. Operators: +, -, *, /, %. Arbitrary Python execution is not supported.

Pakistan is the first planned localization. Tax, EOBI and provincial contribution calculations must be validated against current official rules before production use. This is an early development foundation, not statutory payroll software.
