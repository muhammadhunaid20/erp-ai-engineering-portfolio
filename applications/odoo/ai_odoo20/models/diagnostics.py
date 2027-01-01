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


def diagnose_scheduled_actions(env, limit=30, overdue_after_hours=24):
    """Find Odoo scheduled actions that keep failing or have not run when due."""
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
        raise ValueError("Scheduled-action diagnostic limit must be between 1 and 50")
    result = {"status": "restricted", "diagnostic": "scheduled_action_health", "items": []}
    if not env.user.has_group("base.group_system"):
        return {**result, "limitations": [
            "Scheduled-action diagnostics require the system administrator role."]}
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=overdue_after_hours)
    try:
        crons = env["ir.cron"].search_read(
            [("active", "=", True), "|", ("failure_count", ">", 0), ("nextcall", "<", cutoff)],
            fields=["cron_name", "failure_count", "first_failure_date", "nextcall"],
            limit=limit + 1, order="failure_count desc, nextcall asc, id asc",
        )
    except Exception:
        return {**result, "limitations": ["The current user could not read scheduled actions."]}
    truncated = len(crons) > limit
    items = [{
        "name": (cron["cron_name"] or "")[:120],
        "consecutive_failures": cron["failure_count"],
        "failing_since": str(cron["first_failure_date"]) if cron["first_failure_date"] else None,
        "next_run": str(cron["nextcall"]),
        "review_reason": "failing" if cron["failure_count"] else "overdue_by_more_than_%s_hours" % overdue_after_hours,
    } for cron in crons[:limit]]
    limitations = [
        "Scheduled actions are database-wide, not company-scoped. Findings are review candidates; "
        "nothing was run, retried or changed.",
    ]
    if truncated:
        limitations.append("Only the first %s findings are listed." % limit)
    return {
        **result, "status": "review" if items else "clear", "items": items,
        "sample_truncated": truncated, "limitations": limitations,
    }


def diagnose_inventory_valuation(env, limit=30):
    """Find Odoo 20 move-based valuation entries that may need accounting review."""
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 50:
        raise ValueError("Diagnostic sample limit must be between 1 and 50")

    if "stock.move" not in env:
        return {
            "status": "unavailable",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": ["The Inventory module is not installed."],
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

    move_model = env["stock.move"]
    available_fields = move_model.fields_get()
    required_fields = {
        "company_id", "state", "product_id", "account_move_id",
        "value", "quantity",
    }
    if not required_fields.issubset(available_fields) or not hasattr(
        move_model, "_should_create_account_move"
    ):
        return {
            "status": "unavailable",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": [
                "The installed Odoo 20 Stock Accounting module does not expose move-based valuation linkage."
            ],
        }

    company_id = env.company.id
    try:
        moves = move_model.search(
            [
                ("company_id", "=", company_id),
                ("state", "=", "done"),
                ("product_id.valuation", "=", "real_time"),
            ],
            limit=limit + 1,
            order="date asc, id asc",
        )
    except Exception:
        return {
            "status": "restricted",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": [
                "The current user could not read company-scoped stock moves; no diagnostic data was returned."
            ],
        }

    truncated = len(moves) > limit
    moves = moves[:limit]
    missing_entries = []
    unposted_entries = []
    limitations = [
        "Only completed stock moves with real-time product valuation, visible to the current user in the active company, were inspected.",
        "A missing journal entry is flagged only when Odoo's own valuation-accounting eligibility check says one should exist.",
        "No monetary amounts or totals were calculated, no accounting reconciliation was inferred, and no records were changed.",
    ]

    try:
        for move in moves:
            reference = (move.reference or move.name or "")[:120]
            product_name = (move.product_id.display_name or "")[:120]
            if move.account_move_id:
                if move.account_move_id.state != "posted":
                    unposted_entries.append({
                        "stock_move_id": move.id,
                        "reference": reference,
                        "product": product_name,
                        "account_move_id": move.account_move_id.id,
                        "account_move_name": (move.account_move_id.display_name or "")[:120],
                        "account_move_state": move.account_move_id.state,
                        "reason": "linked_journal_entry_not_posted",
                    })
            elif move._should_create_account_move():
                missing_entries.append({
                    "stock_move_id": move.id,
                    "reference": reference,
                    "product": product_name,
                    "date": str(move.date) if move.date else None,
                    "reason": "expected_journal_entry_missing",
                })
    except Exception:
        return {
            "status": "restricted",
            "diagnostic": "inventory_valuation_linkage",
            "items": [],
            "limitations": [
                "The current user could not inspect stock-move valuation links or related journal-entry states."
            ],
        }

    if truncated:
        limitations.append(
            "The stock-move sample is truncated at %s records; this is not a complete valuation or accounting reconciliation."
            % limit
        )

    items = missing_entries + unposted_entries
    return {
        "status": "review" if items else "clear_in_sample",
        "diagnostic": "inventory_valuation_linkage",
        "company_id": company_id,
        "sampled_moves": len(moves),
        "sample_truncated": truncated,
        "potential_missing_journal_entries": missing_entries,
        "linked_moves_not_posted": unposted_entries,
        "items": items,
        "limitations": limitations,
    }
