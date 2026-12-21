# Case Study: ERP Finance and Inventory Reconciliation

## Summary

This simulated engineering scenario explores how an ERP team can investigate differences between the General Ledger / Trial Balance and inventory valuation without allowing an AI model to calculate or alter accounting balances.

**Business domain:** Finance, Inventory, Audit and ERP Operations  
**Platforms in scope:** ERPNext 15/16 and Odoo 19/20 adapter roadmap  
**Data:** Synthetic demonstration data only

## Business problem

Finance and inventory teams need a repeatable way to investigate apparent differences between accounting balances and stock valuation. A useful workflow must preserve the ERP as the system of record, make its evidence traceable and avoid presenting an AI-generated explanation as an accounting fact.

Related operational questions include:
- Which accounts and inventory valuation records contribute to the difference?
- Are there timing, posting, configuration or data-quality exceptions to investigate?
- Are background jobs or workers preventing expected updates from completing?
- Which evidence can the current user's ERP role access?

## Proposed workflow

1. **Authorize:** authenticate through the ERP and apply the user's native permissions before retrieving business records.
2. **Collect:** read the relevant ledger, stock valuation and operational evidence through version-specific ERP adapters.
3. **Reconcile deterministically:** calculate totals and differences using application logic, not an LLM.
4. **Explain with evidence:** use AI to summarize retrieved evidence, identify likely investigation paths and cite the records used.
5. **Protect:** keep the workflow read-only by default; do not execute AI-generated SQL or post accounting entries.
6. **Audit:** record the request context and evidence references while respecting project-level data boundaries.

## Architecture

- **Native ERP adapter:** ERP-specific authentication, record access, permission checks and UI.
- **Reconciliation domain logic:** deterministic calculations and discrepancy classification.
- **AI services:** optional LLM explanation and retrieval over authorized context.
- **Controls:** role-aware access, project isolation, guardrails and audit events.

## Evidence and current maturity

The portfolio's AI ERP Application documentation records local ERPNext 15 and ERPNext 16 test history, including authenticated chat API responses from a local Ollama provider and read-only Demo-company stock / GL reconciliation results marked `MATCH`.

This is a limited local demonstration result—not evidence of production deployment, comprehensive exception coverage or independent audit certification. The current ERPNext 15 AI user experience is being rechecked in the local runtime. Odoo 19 and Odoo 20 still require live runtime installation and feature validation.

## Acceptance criteria for a stronger demonstration

- Install the adapter on a clean supported ERP version.
- Demonstrate a known-match dataset and at least one seeded discrepancy.
- Show source records and deterministic calculation outputs.
- Verify a restricted role cannot retrieve unauthorized records.
- Demonstrate AI explanations grounded in retrieved evidence.
- Verify that no write or posting action occurs.
- Capture reproducible test steps, sanitized logs and screenshots.

## What this demonstrates

The engineering objective is not simply to add a chatbot to an ERP. It is to connect business-process understanding with deterministic controls, native ERP security, evidence-based AI assistance and version-aware application packaging.

## Related documentation

- [AI ERP Application](../../products/ai-erp-application/README.md)
- [Adapter contract](../../products/ai-erp-application/ADAPTER-CONTRACT.md)
- [Product catalogue](../../PRODUCTS.md)
- [Engineering portfolio](../../PORTFOLIO.md)
