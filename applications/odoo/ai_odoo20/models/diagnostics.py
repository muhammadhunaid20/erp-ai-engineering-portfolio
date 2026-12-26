"""Read-only, bounded Odoo 20 operational diagnostics.

Every query uses the caller's Odoo environment. Results are review candidates,
not automated accounting conclusions or complete reconciliations.
"""


def diagnose_inventory_valuation(env, limit=100):
    """Find potentially unlinked/unposted stock valuation moves for the active company."""
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("Diagnostic sample limit must be between 1 and 100")

    if not env.user.has_group("stock.group_stock_manager"):
        return {
            "status": "restricted",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": ["Stock valuation diagnostics require the stock manager role."],
        }
    if not env.user.has_group("account.group_account_user"):
        return {
            "status": "restricted",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": ["Stock valuation diagnostics require accounting read access."],
        }
    if "stock.valuation.layer" not in env:
        return {
            "status": "unavailable",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": ["The optional Stock Accounting module is not installed."],
        }

    valuation_model = env["stock.valuation.layer"]
    available_fields = valuation_model.fields_get()
    required_fields = {"company_id", "account_move_id"}
    if not required_fields.issubset(available_fields):
        return {
            "status": "unavailable",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": ["The installed stock valuation model does not expose the required linkage fields."],
        }

    fields_to_read = [
        name for name in ("product_id", "stock_move_id", "account_move_id", "create_date")
        if name in available_fields
    ]
    company_id = env.company.id
    try:
        rows = valuation_model.search_read(
            [("company_id", "=", company_id)],
            fields=fields_to_read,
            limit=limit + 1,
            order="create_date asc, id asc",
        )
    except Exception:
        return {
            "status": "restricted",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": ["The current user could not read stock valuation layers; no diagnostic data was returned."],
        }

    truncated = len(rows) > limit
    rows = rows[:limit]
    unlinked = []
    linked_move_ids = []
    for row in rows:
        relation = row.get("account_move_id")
        if relation:
            linked_move_ids.append(relation[0])
        else:
            unlinked.append({
                "valuation_layer_id": row["id"],
                "product": row.get("product_id", [False, ""])[1] if row.get("product_id") else None,
                "stock_move": row.get("stock_move_id", [False, ""])[1] if row.get("stock_move_id") else None,
                "created_at": row.get("create_date"),
            })

    not_posted = []
    limitations = [
        "These are review candidates from the active company, not proof of an accounting discrepancy.",
        "Unlinked valuation layers can be expected under manual valuation; verify product-category valuation settings.",
        "No balances or financial totals were calculated and no records were changed.",
    ]
    if linked_move_ids and "account.move" in env:
        try:
            moves = env["account.move"].search_read(
                [
                    ("id", "in", list(set(linked_move_ids))),
                    ("company_id", "=", company_id),
                    ("state", "!=", "posted"),
                ],
                fields=["name", "state", "date"],
                limit=limit,
                order="id asc",
            )
            not_posted = [
                {"account_move_id": move["id"], "name": move.get("name"), "state": move.get("state")}
                for move in moves
            ]
        except Exception:
            limitations.append("Some linked journal entries could not be checked with the current user's accounting permissions.")
    elif linked_move_ids:
        limitations.append("The Accounting move model is unavailable; linked entry states were not checked.")

    if truncated:
        limitations.append(
            "The valuation-layer sample is truncated at %s records; counts describe only this sample and cannot support a complete reconciliation."
            % limit
        )

    return {
        "status": "review",
        "diagnostic": "inventory_valuation_linkage",
        "company_id": company_id,
        "sampled_layers": len(rows),
        "sample_truncated": truncated,
        "potential_unlinked_layers": unlinked,
        "linked_moves_not_posted": not_posted,
        "items": unlinked + not_posted,
        "limitations": limitations,
    }
