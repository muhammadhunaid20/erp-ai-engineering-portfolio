# Engineering Validation Strategy

This document defines repeatable evidence expected before an AI ERP capability is described as implemented, tested or production-ready. It is a test plan, not a statement that every test has already passed.

## Evidence labels

| Label | Meaning |
|---|---|
| Planned | Design or backlog item; no implementation claim. |
| In development | Code exists but the acceptance criteria are not complete. |
| Prototype | Demonstrated in a controlled environment; coverage and reliability are limited. |
| Implemented | Code path exists and relevant automated checks pass. |
| Tested | The stated scenario was executed on the named ERP version/environment with recorded evidence. |
| Production-ready | Release gates, security review, operations, recovery and supported-version validation are complete. This label is not currently claimed for the product family. |

## Current automated checks

The repository currently contains Python tests for:
- Odoo 20 provider adapter success and failure paths, including sanitized errors and timeout handling.
- Odoo 20 addon manifest/XML contracts and selected frontend/security contracts.
- General repository smoke checks and Python syntax parsing.

Run from the repository root:

```bash
python3 -m pip install pytest
python3 -m pytest -q tests
```

The GitHub Actions workflow runs the repository test suite and additional container build/configuration checks on its configured events. A green static test run does not establish successful installation or authorization behavior inside a live ERP instance.

## Required validation matrix

| Area | Minimum test scenarios | Evidence to retain |
|---|---|---|
| Installation lifecycle | Clean install, upgrade from previous version, uninstall, reinstall | ERP version, addon/app version, logs and result |
| Provider integration | Valid response, invalid key, unavailable endpoint, timeout, malformed response, empty response | Sanitized logs, test output, provider/model and timestamp |
| Authentication | Guest rejection, expired session, authenticated user | Request/response and expected denial/allow result |
| Record authorization | Own record, another user's record, restricted record, different company | User roles, company scope, record IDs (synthetic), expected/actual result |
| Field authorization | Allowed field, restricted field, sensitive field | Allowlist and response evidence |
| Prompt injection | Malicious instructions in user prompt and retrieved document | Test case, blocked behavior and regression result |
| Data exfiltration | Attempts to retrieve unrelated records, secrets or cross-tenant data | Expected denial and evidence no restricted data left the ERP |
| Human approval | Draft recommendation, approval, rejection, duplicate submission | Actor, decision, idempotency and audit trail |
| Financial correctness | Deterministic totals, rounding, currency, date and closed-period boundaries | Input fixture, expected result and actual result |
| Operations | Provider outage, worker/queue failure, retry, recovery and backup restore | Logs, alerts, recovery time and verification |

## ERP-specific release gates

### Odoo 20

- Validate Community installation on a clean database and upgrade path.
- Test with non-admin users and multiple companies.
- Verify ORM record rules and model/field allowlists on every assistant retrieval path.
- Review provider-key storage and database backup access.
- Validate browser behavior, access groups, error handling and server logs.

### ERPNext 16 and ERPNext 15

- Validate clean site installation, migration, upgrade and uninstall behavior.
- Test guest rejection and document read permission for each exposed endpoint.
- Validate user permissions, sharing, company scope and field-level exposure.
- Test configured provider failure and real inference on each supported version.

### Odoo 19

- Complete runtime installation and compatibility tests before claiming a functioning assistant.
- Add provider inference and authenticated retrieval tests before raising maturity beyond alpha.

## Security and data-handling rules

- Use synthetic or anonymized fixtures only.
- Never commit API keys, passwords, production exports, database dumps or private environment files.
- Keep provider credentials server-side; document storage and backup risks.
- Treat model output, user prompts and retrieved documents as untrusted.
- Do not allow model output to directly execute arbitrary code or unrestricted ERP operations.
- Record security findings and retest after fixes.

## Demonstration evidence checklist

For each public demonstration, capture:
1. ERP product/version and application commit.
2. Environment type (local/test; never imply production if it was not).
3. User role and company context (synthetic).
4. Steps to reproduce.
5. Expected and actual behavior.
6. Test output or sanitized logs.
7. Known limitations.

Screenshots and video should be added only after the corresponding flow is reproduced successfully. Do not use mockups as evidence of working functionality.
