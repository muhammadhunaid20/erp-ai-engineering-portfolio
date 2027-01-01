# Decisions and known limitations

| Decision | Alternative | Why | Cost |
|---|---|---|---|
| Odoo addon | Separate web application | Reuses Odoo login, roles, rules and companies | Tied to one Odoo version |
| Code selects the data | Model writes queries or calls tools | The readable set is short and reviewable; a prompt cannot extend it | Fewer kinds of question |
| Small samples, no totals | Let the model add up rows | Ten rows cannot support a company total | Users are sent to Odoo reports for totals |
| Fixed replies for payroll and statements | Ask the model to refuse | The result does not depend on a model | Recognised by wording |
| Check answers with code | A second model as judge | Repeatable, testable, no extra cost or data transfer | Compares words, not meaning; refuses some correct answers |
| Show the evidence when a check fails | Show an error | Still useful, and unchanged from the source | Less fluent |
| Wait for the full answer | Stream words as they arrive | Streaming would show text before it is checked | The user waits |
| pgvector in PostgreSQL | Dedicated vector database | One system to secure and back up; row-level security | Not tested at large scale |
| Local small model by default | Cloud model | Free, private, runs on a laptop | Weaker wording, slower on a CPU |
| Administrators cannot read chats | Administrator access for support | Private questions stay private | Support needs the user's help |
| MCP refuses ERP records | One technical account for all | That account would ignore user rights | No ERP access through MCP yet |

## Known limitations

- **Correctness:** see [what output validation cannot do](SECURITY.md#what-it-cannot-do).
- **Language:** questions are routed, and answers checked, in English only.
- **Providers:** OpenAI and Anthropic were tested with simulated responses, never live.
- **Storage:** the provider key and conversations are plain text in PostgreSQL.
- **Retention:** conversations stay until their owner deletes them.
- **Operations:** no alerting, dashboard or per-user rate limit.
- **Scale:** no load test. No claim about number of users or documents.
- **Diagnostics:** queue-job checks were tested with mocks; the OCA module was not installed.
- **Scope:** Odoo Community only. Enterprise, payroll, statements and full reconciliation are excluded.

## What would come next

1. Acceptance with real users and companies.
2. Verified user identity for MCP, then read-only ERP tools.
3. Encrypted credential storage and automatic retention.
4. A larger evaluation with several models and independently written cases.
