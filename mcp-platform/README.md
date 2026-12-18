# MCP Platform

Model Context Protocol tool interface for approved AI capabilities.

Example tools:
- get_inventory_valuation
- get_trial_balance
- investigate_finance_discrepancy
- get_job_queue_status
- get_worker_health

Flow:
AI Agent -> MCP Tool -> Authorization -> ERP Adapter -> ERP API.

MCP does not replace REST APIs, ERP authentication or authorization.
Financial write operations require explicit approval.

Status: Architecture defined; ERP-connected tools pending.
