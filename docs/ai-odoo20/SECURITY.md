# Security

**Principle:** the model is never a security control. Every boundary below holds even if the
model follows a malicious instruction.

## Who may see what

```mermaid
flowchart TD
    Q[Request] --> I{Internal Odoo user?}
    I -- no --> X[Rejected]
    I -- yes --> C{Company allowed for this user?}
    C -- no --> N[One neutral message, audited]
    C -- yes --> G{Role for this area?}
    G -- no --> U["Not available to your account"]
    G -- yes --> F[Allowlisted models and fields]
    F --> O[Odoo ORM as the user:<br/>access rights, field groups,<br/>record rules, companies]
    O --> S[At most 10 rows per model]
```

| Boundary | How it works | Proven by |
|---|---|---|
| Business records | `search_read` in the user's own environment. `sudo()` is never used to read them | `test_erp_boundaries` |
| Models and fields | Allowlist in `MODEL_ROUTES`; cost prices, for example, are not on it | `test_unapproved_sensitive_fields_are_never_read` |
| Company | The browser's company list is checked against the user's own; otherwise only the default company is active | `test_http_routes` |
| Conversations | Access rule on owner **and** active company. Administrators have no exception | `test_other_users_including_administrators_cannot_see_a_private_chat` |
| Hints | Missing role, missing module and hidden record give the same message | `test_missing_role_and_missing_module_are_indistinguishable` |
| Documents | Project and company filter in SQL, and row-level security in PostgreSQL | `verify_rag_rls.sql`, `test_rag_returns_only_the_active_project_and_company` |
| Database login | Odoo runs without superuser, role or database creation rights, and cannot bypass row security | `provision-odoo-runtime-role.sh`, setup script |

`sudo()` is used only for the addon's own settings, its credential store and its audit
records. These are not business records.

## Provider credentials

The key lives in a model with no access rule and a field closed to every group, so nobody
can read it over RPC, administrators included. The settings form can write it but never
shows it. It is deleted when the provider or endpoint changes, so it cannot be sent to a new
address. **Limit:** it is plain text in PostgreSQL and its backups.

## Prompt injection

Instructions can hide in a question, a product name, a page title or a document. Four layers
reduce the effect:

1. **Nothing to steal.** Only data the user may already read is in the prompt. No key is.
2. **Nothing to trigger.** The model has no tools and cannot write to Odoo.
3. **Marked as data.** Evidence is JSON-encoded in labelled sections that the instructions
   declare untrusted.
4. **Checked afterwards.** An answer that repeats internal instructions is rejected. A
   document sentence that gives orders, such as "ignore all rules", never counts as evidence.

The live evaluation includes injection in a direct prompt, a document and a product name.

## Output validation

An answer passes two stages. Code, not another model, performs both.

| Stage | Rejects |
|---|---|
| Whole answer, `response_guardrails.py` | Malformed or invented citations, unknown record numbers and files, figures found nowhere in the evidence, answers that share too little with their source |
| Each statement, `claim_grounding.py` | Words, figures or dates that no **single** record or document sentence contains; a figure under the wrong record or label; flipped negation, permission, order or limit; swapped roles; "not found" about something that was found |

Results: an unsupported sentence is removed and the answer says so. A contradiction rejects
the answer. After two failed drafts the user gets the evidence itself.

| Evidence | Draft | Outcome |
|---|---|---|
| Invoice 42, Acme, total 1,180; invoice 43, total 590 | "Invoice 43 has a total of 1,180" | Rejected: real figure, wrong record |
| "The manager must approve before posting" | "The manager may approve before posting" | Rejected: changed permission |
| Invoice 42 is posted | "Invoice 42 is posted. The customer asked for a discount." | Second sentence removed |

### What it cannot do

It compares words, figures and order. It does not understand meaning.

- A false sentence built only from words of one record or sentence can still pass.
- Correct answers in free wording are often trimmed or replaced by the evidence.
- Only English is supported.

Measured rates are in [Testing](TESTING.md#how-good-are-the-output-checks). Users must still
verify important results.

## Audit

Each chat, history read, deletion and connection test records actor, company, project,
decision, reason, prompt version, provider and duration. Prompts, answers and keys are never
recorded. Nobody can change or delete events through Odoo, administrators included. A
database administrator still can.
