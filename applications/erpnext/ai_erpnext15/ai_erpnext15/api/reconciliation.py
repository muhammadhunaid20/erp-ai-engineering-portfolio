import frappe
from frappe import _
from frappe.utils import getdate, today


def _resolve_fiscal_year(company, fiscal_year, target_date):
    if fiscal_year:
        return fiscal_year

    fiscal_years = frappe.get_list(
        "Fiscal Year",
        filters={
            "year_start_date": ["<=", target_date],
            "year_end_date": [">=", target_date],
        },
        fields=["name"],
        limit_page_length=1,
    )
    if not fiscal_years:
        frappe.throw(_("No Fiscal Year covers {0}").format(target_date))
    return fiscal_years[0].name


@frappe.whitelist()
def reconcile(company=None, from_date=None, to_date=None, fiscal_year=None):
    if frappe.session.user == "Guest":
        frappe.throw(_("Login required"), frappe.PermissionError)

    company = company or frappe.defaults.get_user_default("Company")

    if not company:
        companies = frappe.get_list(
            "Company", fields=["name"], limit_page_length=2
        )
        if len(companies) != 1:
            frappe.throw(_("Select a default Company in your user settings"))
        company = companies[0].name

    target_date = getdate(from_date or to_date or today())
    fiscal_year = _resolve_fiscal_year(company, fiscal_year, target_date)
    fy = frappe.get_doc("Fiscal Year", fiscal_year)
    fiscal_start = getdate(fy.year_start_date)
    fiscal_end = getdate(fy.year_end_date)
    from_date = getdate(from_date or fiscal_start)
    to_date = getdate(to_date or fiscal_end)

    if from_date > to_date:
        frappe.throw(_("From Date cannot be after To Date"))
    if from_date < fiscal_start or to_date > fiscal_end:
        frappe.throw(_("Date range must fall within Fiscal Year {0}").format(fiscal_year))

    company_doc = frappe.get_doc("Company", company)
    if not frappe.has_permission("Company", "read", doc=company_doc):
        frappe.throw(_("You are not permitted to read this Company"),
                     frappe.PermissionError)

    for report_name in ("Trial Balance", "Stock Balance"):
        report = frappe.get_doc("Report", report_name)
        if not report.has_permission("read"):
            frappe.throw(
                _("You are not permitted to access {0}").format(report_name),
                frappe.PermissionError,
            )

    tb_execute = frappe.get_attr(
        "erpnext.accounts.report.trial_balance.trial_balance.execute"
    )
    stock_execute = frappe.get_attr(
        "erpnext.stock.report.stock_balance.stock_balance.execute"
    )

    tb_filters = frappe._dict({
        "company": company,
        "fiscal_year": fiscal_year,
        "from_date": from_date,
        "to_date": to_date,
        "show_zero_values": 0,
        "show_unclosed_fy": 0,
        "include_default_book_entries": 1,
    })
    stock_filters = frappe._dict({
        "company": company,
        "from_date": from_date,
        "to_date": to_date,
    })

    _tb_columns, tb_rows = tb_execute(tb_filters)
    _stock_columns, stock_rows = stock_execute(stock_filters)

    stock_accounts = {
        row.name for row in frappe.get_list(
            "Account",
            filters={"company": company, "account_type": "Stock"},
            fields=["name"],
            limit_page_length=0,
        )
    }

    if not stock_accounts:
        frappe.throw(
            _("No Stock account is configured for company {0}").format(company)
        )

    gl_value = 0.0
    for row in tb_rows:
        account = row.get("account")
        if account in stock_accounts:
            gl_value += (
                float(row.get("closing_debit") or 0)
                - float(row.get("closing_credit") or 0)
            )

    stock_value = sum(
        float(row.get("bal_val") or 0)
        for row in stock_rows
        if row.get("item_code")
    )

    difference = gl_value - stock_value
    currency = frappe.get_cached_value("Company", company, "default_currency")

    result = {
        "company": company,
        "from_date": str(from_date),
        "to_date": str(to_date),
        "currency": currency,
        "stock_gl_balance": round(gl_value, 2),
        "stock_report_value": round(stock_value, 2),
        "difference": round(difference, 2),
        "status": "MATCH" if abs(difference) < 0.01 else "DIFFERENCE",
        "stock_accounts": sorted(stock_accounts),
        "message": (
            "The two report totals match within 0.01."
            if abs(difference) < 0.01
            else "A difference exists. Review stock ledger entries, "
                 "GL postings, backdated transactions, and valuation settings."
        ),
    }
    frappe.logger("ai_erpnext15").info(
        "reconciliation user=%s outcome=%s", frappe.session.user, result["status"]
    )
    return result
