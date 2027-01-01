# Milestone 1 — requirement, code, test and evidence matrix

Gates are those of [the completion contract](../milestone-1-completion-contract.md), in its
order. Results, commits and CI runs are in [the evidence report](../milestone-1-evidence.md).

**Status:** *Verified* means an automated test or recorded run exercises the behaviour.
*Partial* means a known part is not covered. *Blocked* needs the owner.

**Short names.** Code is in `applications/odoo/ai_odoo20/` unless a path is given.

| Name | Meaning |
|---|---|
| `T:` | Odoo framework test in `applications/odoo/ai_odoo20/tests/` |
| `R:` | Repository test in `tests/` |
| Harness | `scripts/test_odoo_runtime.sh`, run in CI |
| Browser | `scripts/test_odoo20_browser.py`, run by the harness |
| Live evaluation | `scripts/run_odoo20_evaluation.sh`, its own workflow |

## A. Installation and operations

| Gate | Code | Test and evidence | Status |
|---|---|---|---|
| A1 Clean install | `__manifest__.py` | Harness | Verified |
| A2 Upgrade without data loss | `migrations/`, `init()` in `models/ai_odoo20_workspace.py` | Harness, from `20.0.1.7.0` on `develop` | Verified |
| A3 Uninstall, reinstall, rollback | `docs/OPERATIONS-RUNBOOK.md` | Harness; runbook commands executed on 2026-12-30 | Verified |
| A4 Administrator-only setup, no exposed secrets | `models/ai_odoo20_credential.py`, `models/ai_provider_settings.py` | `T:test_provider_secret`, `T:test_access`; `R:test_llm_provider` (errors, redirects) | Verified. Plain text in PostgreSQL |
| A5 Provider failure tests | `models/llm_provider.py` | `R:test_ai_odoo20`, `R:test_llm_provider` with simulated endpoints; live Ollama in the evaluation | Verified. No live OpenAI or Anthropic call |
| A6 Shared services only | `deployment/` | `R:test_runtime_harness`, `R:test_deployment_stack` | Verified |

## B. User experience

| Gate | Code | Test and evidence | Status |
|---|---|---|---|
| B1 Available throughout the backend | `static/src/components/chatbot/` | Browser: home, list, form, two reports | Verified |
| B2 UI states | same | Browser: open, close, loading, answer, empty, error, keyboard, focus, 375px | Verified |
| B3 Private, retained, deletable conversations | `controllers/chatbot.py`, `security/ir.access.csv` | `T:test_http_routes`, `T:test_access`. Kept until deleted; no automatic expiry | Verified |
| B4 Screen context is untrusted | `_answer_question` | `T:test_screen_context_is_bounded_and_cannot_change_scope` | Verified |

## C. Authorization and data boundaries

| Gate | Code | Test and evidence | Status |
|---|---|---|---|
| C1 ERP reads as the user | `_get_authorized_erp_context` | `T:test_erp_boundaries` | Verified |
| C2 Models, fields, rules, companies, switching | same; `_enter_scope` | `T:test_erp_boundaries`, `T:test_http_routes`; Browser company switch | Verified |
| C3 No existence hints | `_AREA_UNAVAILABLE` | `T:test_record_rules_are_enforced_without_existence_hints`, `T:test_missing_role_and_missing_module_are_indistinguishable`, `T:test_valuation_diagnostics` | Verified |
| C4 Two users, roles and companies | — | `T:common` fixtures, used by the HTTP and boundary tests | Verified |
| C5 Restricted PostgreSQL login | `deployment/provision-odoo-runtime-role.sh`, knowledge migration | `deployment/tests/verify_rag_rls.sql`; operator run on 2026-12-30 | Verified |
| C6 RAG project and company scope | `models/knowledge_rag.py` | `T:test_rag_returns_only_the_active_project_and_company`, RLS script, live `tenant-*` cases | Verified |
| C7 RAG is not a source of live balances | `is_live_balance_question` | `R:test_odoo20_assistant_policy`, `T:test_documents_never_support_a_live_balance`, live `rag-live-001` and `erp-001` | Verified. Recognised by wording |
| C8 MCP ERP tools disabled | `ai-platform/mcp/server.py` | `R:test_mcp_server_tools`, `deployment/tests/verify_mcp_tools.py` | Verified |

## D. Security and guardrails

| Gate | Code | Test and evidence | Status |
|---|---|---|---|
| D1 Inputs treated as untrusted | `SYSTEM_PROMPT`, JSON-encoded context | `T:test_hostile_record_name_is_sent_only_as_encoded_data` | Verified |
| D2 Prompt injection | same | Live `prompt-*` cases: direct, document, record | Verified for these cases and one model |
| D3 Tool safety | `ai-platform/mcp/server.py` | `R:test_mcp_server_tools`, `deployment/tests/verify_mcp_tools.py` | Verified |
| D4 Sensitive fields excluded | `MODEL_ROUTES` allowlist | `T:test_unapproved_sensitive_fields_are_never_read`, audit tests | Verified |
| D5 Output validation | `models/response_guardrails.py`, `models/claim_grounding.py`, `_evidence_answer` | `R:test_odoo20_response_guardrails`, `R:test_odoo20_claim_grounding`, `R:test_odoo20_answer_benchmark`, `T:test_erp_boundaries` | **Partial.** 0 of 70 false benchmark answers are shown as written. The check compares words, so some false sentences can still pass, and many correct ones are replaced by evidence |
| D6 Safe errors | `controllers/chatbot.py`, `models/llm_provider.py` | `T:test_provider_failures_are_generic_and_audited`, provider and MCP tests | Verified |
| D7 Payload-free audit | `models/ai_odoo20_audit.py`, `ai_tool_audit` | `T:test_audit_*`, `R:test_mcp_server_tools`, `deployment/tests/verify_mcp_tools.py` | Verified |

## E. RAG, MCP, diagnostics and evaluation

| Gate | Code | Test and evidence | Status |
|---|---|---|---|
| E1 Embedding and migration compatibility | `models/knowledge_rag.py`, `ai-platform/mcp/` | `R:test_rag_knowledge`; Harness: migration re-applied, dimension changed | Verified |
| E2 Sources, relevance, isolation | same | `R:test_rag_knowledge`, `T:test_access`, live `rag-*` cases | Verified |
| E3 MCP bounds, scope, ingestion, audit | `ai-platform/mcp/server.py` | `R:test_mcp_server_tools`, `deployment/tests/verify_mcp_tools.py` | Verified |
| E4 Permission-checked, labelled diagnostics | `models/diagnostics.py` | `T:test_valuation_diagnostics` on real stock moves, `R:test_odoo20_diagnostics` | Verified. Queue jobs with mocks only: the OCA module is not installed |
| E5 Runner executes the cases | `ai-platform/evaluations/run.py` | `R:test_evaluation_runner`, live evaluation | Verified |
| E6 Required categories | `datasets/erp_ai_smoke.jsonl` | `R:test_odoo20_evaluation_adapter` checks that each case reaches its target | Verified |
| E7 Explicit thresholds | `run.py` | Every case must pass; four zero-tolerance categories | Verified |

## F. Verification and release evidence

| Gate | Evidence | Status |
|---|---|---|
| F1 Tests on supported Python | Complete suite in CI on 3.10, 3.11 and 3.12 | Verified |
| F2 Disposable runtime | Harness in CI and locally | Verified |
| F3 Critical-flow integration tests | `T:test_http_routes` on all four routes | Verified |
| F4 Compose and MCP image | CI `deployment-validation` | Verified |
| F5 Evidence report | [Evidence report](../milestone-1-evidence.md) | Verified |
| F6 Nothing complete on CI alone | This matrix names the behaviour tested | Verified |
| F7 Other adapters excluded | `R:test_milestone1_scope` | Verified |

## Issue #17

Most items repeat a gate above. These need a decision or go further:

| Item | Position |
|---|---|
| Streaming, "if included in the agreed product behavior" | **Not included.** An answer is validated before it is shown; streaming would show unvalidated text |
| Community and Enterprise claims | Community only. Enterprise was not tested and is not claimed |
| Retries and health | One retry when the provider did not process the request; Test Connection; provider errors and duration in the audit view |
| Prompt versions | `PROMPT_VERSION` is recorded with every chat audit event |
| Accounting diagnostics | Inventory valuation entries only. Financial statements and totals are refused |
| Workflow exceptions, stuck jobs, monitoring | Failing or overdue scheduled actions, and OCA queue jobs when installed; administrators only. **No alerting or dashboard** |
| Delegated identity for MCP ERP tools | **Not implemented.** The tools stay disabled, as the issue allows |
| Fresh-environment verification | `deployment/setup-odoo20-dev.sh` completed from a clean clone in an isolated stack on 2026-12-30 and 2027-01-01; not run on a separate machine |

## Not verified

| Item | Needs |
|---|---|
| Acceptance by representative users in the target Odoo (`CLAUDE.md`, definition of done) | The owner's users and companies |
| D5 for every possible claim | Not achievable with word comparison. The owner to accept [the limit](../ai-odoo20/SECURITY.md#what-it-cannot-do), or ask for a different method |
| Live OpenAI and Anthropic calls | Approved keys and spending, or a decision to ship them as unverified |
