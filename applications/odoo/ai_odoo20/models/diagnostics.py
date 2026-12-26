"""Read-only, bounded Odoo 20 operational diagnostics.

Every query uses the caller's Odoo environment. Results are review candidates,
not automated accounting conclusions or complete reconciliations.
"""


from datetime import datetime, timedelta, timezone


def diagnose_queue_jobs(env, limit=30, stuck_after_hours=1):
    """Find failed or long-running queue jobs when the optional queue_job addon exists."""
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
        raise ValueError("Queue diagnostic sample limit must be between 1 and 50")
    if not env.user.has_group("base.group_system"):
        return {
            "status": "restricted",
            "diagnostic": "queue_job_health",
            "items": [],
            "limitations": ["Queue-job diagnostics require the system administrator role."],
        }
    if "queue.job" not in env:
        return {
            "status": "unavailable",
            "diagnostic": "queue_job_health",
            "items": [],
            "limitations": ["The optional OCA queue_job module is not installed."],
        }

    model = env["queue.job"]
    available = model.fields_get()
    if not {"company_id", "state"}.issubset(available):
        return {
            "status": "unavailable",
            "diagnostic": "queue_job_health",
            "items": [],
            "limitations": ["The queue-job model does not expose company-scoped state fields."],
        }
    fields_to_read = [
        name for name in ("name", "state", "date_started", "date_created")
        if name in available
    ]
    try:
        rows = model.search_read(
            [
                ("company_id", "=", env.company.id),
                ("state", "in", ["failed", "started"]),
            ],
            fields=fields_to_read,
            limit=limit + 1,
            order="date_started asc, id asc" if "date_started" in available else "id asc",
        )
    except Exception:
        return {
            "status": "restricted",
            "diagnostic": "queue_job_health",
            "items": [],
            "limitations": ["The current user could not read company-scoped queue jobs."],
        }

    truncated = len(rows) > limit
    rows = rows[:limit]
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=stuck_after_hours)
    items = []
    for row in rows:
        state = row.get("state")
        started = row.get("date_started")
        is_stuck = False
        if state == "started" and started:
            if isinstance(started, str):
                try:
                    started = datetime.strptime(started, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    started = None
            is_stuck = bool(started and started < cutoff)
        if state == "failed" or is_stuck:
            items.append({
                "job_id": row["id"],
                "name": (row.get("name") or "")[:120],
                "state": state,
                "date_started": row.get("date_started"),
                "review_reason": "failed" if state == "failed" else "started_for_over_one_hour",
            })

    limitations = [
        "Queue-job findings are review candidates; this check does not retry, cancel, or modify jobs.",
        "Only jobs visible to the current system administrator in the active company were inspected.",
    ]
    if truncated:
        limitations.append(
            "The queue-job sample is truncated at %s records; results do not represent a complete queue count."
            % limit
        )
    return {
        "status": "review" if items else "clear_in_sample",
        "diagnostic": "queue_job_health",
        "company_id": env.company.id,
        "sampled_jobs": len(rows),
        "sample_truncated": truncated,
        "items": items,
        "limitations": limitations,
    }

def diagnose_inventory_valuation(env, limit=30):
    """Find potentially unlinked/unposted stock valuation moves for the active company."""
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
        raise ValueError("Diagnostic sample limit must be between 1 and 50")

    if "stock.valuation.layer" not in env:
        return {
            "status": "unavailable",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": ["The optional Stock Accounting module is not installed."],
        }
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
                "product": (row.get("product_id", [False, ""])[1] or "")[:120] if row.get("product_id") else None,
                "stock_move": (row.get("stock_move_id", [False, ""])[1] or "")[:120] if row.get("stock_move_id") else None,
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
                {"account_move_id": move["id"], "name": (move.get("name") or "")[:120], "state": move.get("state")}
                for move in moves
            ]
            if len(moves) < len(set(linked_move_ids)):
                limitations.append(
                    "Some linked journal entries were not visible under the current user's record rules and were not assessed."
                )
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
        "status": "review" if unlinked or not_posted else "clear_in_sample",
        "diagnostic": "inventory_valuation_linkage",
        "company_id": company_id,
        "sampled_layers": len(rows),
        "sample_truncated": truncated,
        "potential_unlinked_layers": unlinked,
        "linked_moves_not_posted": not_posted,
        "items": unlinked + not_posted,
        "limitations": limitations,
    }
