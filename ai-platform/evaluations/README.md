# AI Evaluations

Starter cases: `datasets/erp_ai_smoke.jsonl` (retrieval, authorization,
cross-project isolation, tool safety and prompt injection).

Measure retrieval relevance/source attribution, permission denial correctness,
cross-tenant leakage, tool schema failures, timeout rate, unsupported claims,
and prompt-injection resistance. Permission violations and cross-project
leakage have a zero-tolerance release threshold.

The JSONL file is a dataset, not evidence that an evaluation runner or quality
threshold has passed. Build per-ERP integration fixtures and execute the suite
against disposable ERP databases before release.
