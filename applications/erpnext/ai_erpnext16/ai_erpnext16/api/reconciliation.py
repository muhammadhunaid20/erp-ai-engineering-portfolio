import frappe
from frappe import _
from frappe.utils import getdate, today


@frappe.whitelist()
def reconcile(company=None, from_date=None, to_date=None, fiscal_year=None):
    if frappe.session.user == "Guest":
        frappe.throw(_("Login required"), frappe.PermissionError)

    fiscal_year = fiscal_year or "2026-2027"
    fy = frappe.get_doc("Fiscal Year", fiscal_year)
    from_date = getdate(from_date or fy.year_start_date)
    to_date = getdate(to_date or fy.year_end_date)

    if from_date > to_date:
        frappe.throw(_("From Date cannot be after To Date"))

    company = company or frappe.defaults.get_user_default("Company")

    if not company:
        companies = frappe.get_list(
            "Company", fields=["name"], limit_page_length=2
        )
        if len(companies) != 1:
            frappe.throw(_("Select a default Company in your user settings"))
        company = companies[0].name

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

    _, tb_rows = tb_execute(tb_filters)
    _, stock_rows = stock_execute(stock_filters)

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
        float(row.get("stock_value") or 0)
        for row in stock_rows
        if row.get("item_code")
    )

    difference = gl_value - stock_value
    currency = frappe.get_cached_value("Company", company, "default_currency")

    return {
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
