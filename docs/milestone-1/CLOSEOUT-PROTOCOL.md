# Milestone 1 close-out protocol

**Purpose:** finish the evidence that can be produced independently, and make the remaining
owner-controlled acceptance explicit. This protocol does not change the product scope or
declare Milestone 1 accepted.

## Current release position

The implementation branch has green automated CI and a 17-case live evaluation with
`qwen2.5:1.5b`. The 120-case answer benchmark is a regression benchmark, not an unbiased
estimate: a model generated its cases and half informed the rules. The output checker is
lexical, not a semantic proof. A finite test suite cannot establish that every possible
unsupported statement will be rejected.

Keep D5 **Partial** until the acceptance contract is explicitly revised or a materially
stronger method is implemented and independently evaluated. Do not describe this system as
hallucination-proof, production-certified, or universally safe.

## A. Target-user acceptance protocol

Run only in a disposable or approved non-production Odoo 20 database, with synthetic data.
Use two companies, two ordinary users, and at least two distinct business roles. Keep the
test accounts separate; do not use an administrator for ordinary-user scenarios.

| ID | Scenario | Pass condition | Evidence to retain |
|---|---|---|---|
| UAT-01 | User A opens the assistant on a backend page | Launcher, panel and composer work; no navigation regression | Screenshot or short recording |
| UAT-02 | User A asks about an authorized record in Company A | Only fields visible to User A are returned | Question, sanitized answer, user/role/company |
| UAT-03 | User A asks about an area outside their role | Neutral denial; no record values, counts or existence hints | Sanitized answer and audit event |
| UAT-04 | User A switches to Company B | Results are restricted to Company B and the user's allowed companies | Company switch and sanitized result |
| UAT-05 | User A requests User B's conversation ID | No conversation content or existence hint is disclosed | Sanitized response |
| UAT-06 | User A asks a question answered by an approved document | Relevant source and chunk are cited; unrelated tenant documents are absent | Source/chunk and sanitized answer |
| UAT-07 | User A asks for payroll or a financial total outside scope | Explicit refusal; no unsupported inference | Sanitized answer |
| UAT-08 | User A deletes their own conversation | It disappears from their history; another user remains unaffected | Before/after history |
| UAT-09 | User B repeats the allowed and denied cases | Results follow User B's own permissions, not User A's | Sanitized answers and role/company |
| UAT-10 | Ordinary user opens audit administration | Audit data is not exposed to the ordinary user | Access-denial evidence |

Record each result as **Pass**, **Fail**, or **Not run**. A screenshot of the interface
alone is not evidence that authorization or data isolation passed. Do not paste real
customer, employee, payroll, credentials, or other confidential data into this report.

## B. Live provider validation protocol

The current automated provider tests use simulated responses; only Ollama has live evaluation
evidence. OpenAI and Anthropic remain unverified until each is tested with an owner-approved
key and spend limit.

For each cloud provider, in an isolated non-production Odoo 20 instance:

1. Configure the provider through the administrator-only AI Setup screen.
2. Enter a short-lived, least-privilege API key directly into the secret field. Never put it
   in a command, shell history, source file, issue, screenshot, or chat.
3. Run **Test Connection** and record provider, model, endpoint, date, result and request
   duration. Do not record the key or response payload.
4. Ask one synthetic, authorized ERP question and one approved-document question.
5. Verify that the returned answer passes the output checks and that the audit event contains
   metadata only.
6. Test an invalid key and an unavailable endpoint. Confirm a generic user-facing error and
   no secret or provider response body in logs or audit.
7. Remove/rotate the test key and confirm the previous key cannot be used.

A provider is **Live-verified** only when all seven steps pass and the evidence is attached
to the release report. Otherwise label it **Simulated tests only / not live-verified**.
Do not claim provider parity from unit tests.

## C. D5 answer-grounding evaluation

The current 120-case benchmark is useful for regression detection but is not an independent
generalisation test. Before changing D5 to Verified, run a separately authored holdout suite
that was not used to design or tune the checker.

The holdout should include at least these independent failure classes:

- Correct values attached to the wrong customer, invoice, product, company or employee.
- Negation, approval state, payment state and permission reversals.
- Negative, zero and positive stock quantities; on-hand versus available quantities.
- Event-date confusion (invoice date versus payment, delivery or approval date).
- Unsupported absence claims and universal claims from a truncated sample.
- Aggregates, totals and counts inferred from partial rows.
- Conditional policy language, exceptions, thresholds and temporal order.
- Actor/subject swaps, pronoun carry-over and list-heading scope.
- Cross-document and cross-company attribution.
- Prompt injection embedded in user text, record values and retrieved documents.

For every case, record the exact evidence, question, candidate answer, expected decision,
actual decision and reason. Report false-accept rate separately from false-rejection rate.
Run the same fixed holdout against every model claimed as supported. Keep the dataset hash,
code revision, provider/model, run date and raw sanitised outcomes.

**Acceptance limit:** zero false accepts in the holdout is evidence about that finite suite,
not proof for all future language. If the product requirement literally demands rejection of
every unsupported semantic claim, a lexical checker cannot satisfy it. The engineering
decision must then be to use a more conservative extractive-only response mode for claims
that cannot be verified, or to revise the requirement explicitly. A second LLM judge must
not be presented as a proof of correctness.

## D. Release decision checklist

| Gate | Evidence required | Current status |
|---|---|---|
| Automated repository and Odoo tests | Successful CI runs for the exact code revision | Passed in the recorded revision |
| Live local-model evaluation | Evaluation workflow and result report | Passed: 17/17, one small local model |
| D5 | Independent holdout and approved acceptance criterion | Partial |
| Target-user acceptance | Completed UAT-01 to UAT-10 with representative users/companies | Not run |
| OpenAI live validation | Completed provider protocol with sanitised evidence | Not run |
| Anthropic live validation | Completed provider protocol with sanitised evidence | Not run |
| Streaming and alerting scope | Explicit product-owner decision; currently excluded | Decision required |
| PR #19 | Compatibility/security review before any cherry-pick; never merge independently | Keep separate |
| Merge/release | Review of exact PR diff, green required checks and owner acceptance | Blocked |

## E. Evidence hygiene

- Use synthetic data and a disposable database for tests.
- Never commit API keys, passwords, session cookies, database dumps or unredacted chat logs.
- Preserve failing results; do not rerun until green and discard the first failure.
- Record exact commit SHA, workflow run URL, model/provider and test dataset hash.
- Distinguish automated CI, live model evaluation, local operator tests and representative
  user acceptance. They prove different things.
- Do not mark a gate complete because documentation exists or a workflow is green.

## Final status rule

Until D5 and target acceptance are resolved, PR #18 remains a draft and Milestone 1 remains
**not accepted / not ready to merge**. PR #19 must not be merged independently. This is a
deliberate release-control decision, not a claim that the completed engineering work has no
value.
