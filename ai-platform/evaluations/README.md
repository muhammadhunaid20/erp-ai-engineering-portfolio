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

## Runner

The repository includes an adapter-driven CLI runner:

```bash
python ai-platform/evaluations/run.py --adapter your_package.odoo_adapter --output eval-report.json
```

The adapter module must expose `evaluate_case(case)` and return a mapping with
a boolean `passed` field. Implementations should create disposable ERP fixtures,
exercise the real authenticated application path, and verify both expected
behavior and every `must_not` condition. Adapter exceptions count as failures.
The runner rejects malformed/duplicate datasets, reports per-category results,
and fails the release gate on any failed case; authorization, isolation,
tool-safety and prompt-injection failures are explicitly zero-tolerance.

The included unit tests use deterministic fake adapters to verify runner
behavior. They do **not** claim that a real model, Odoo database, or RAG
deployment passed the smoke suite. A production adapter and real integration
results are still required before the evaluation gate can be called complete.
