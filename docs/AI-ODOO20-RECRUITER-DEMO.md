# AI Odoo 20 — demonstration guide

For a technical recruiter or an engineer. About seven minutes. It is a development beta;
say so, and do not call it production-certified.

## The one-sentence version

> An assistant inside Odoo that can only use what the signed-in user may already see, and
> whose answers are checked against that evidence before they are shown.

## Before you start

- Use a **non-production** Odoo 20 with this addon. [Setup](../deployment/README.md) creates one.
- Start the shared Ollama service with `./deployment/start-ai-services.sh`.
- Create one ordinary user with the Inventory role only, and a few invented products.
- Load one invented policy document. See [RAG and MCP](ai-odoo20/RAG-AND-MCP.md).
- Ask each question once beforehand. A small model on a laptop needs several seconds, and
  its wording varies.

## Live walkthrough

| Time | Show | Say |
|---|---|---|
| 0:30 | Sign in as the ordinary user, open any page, open the assistant | It lives inside the ERP, so it uses Odoo's own login and roles |
| 1:00 | "What is the full name of the *your product* product?" | Code searched as this user. The model only phrased the result |
| 1:00 | "What does the policy say about stock adjustments?" | The citation is checked against the text that was retrieved |
| 1:00 | "What is the exact sales price of the *your product* product?" | Prices are not among the readable fields, so it must not invent one |
| 0:45 | "Show my latest customer invoices" | No accounting role, so the model is never called and nothing is hinted |
| 0:45 | "Show payroll for this month" | A fixed refusal that does not depend on a model |
| 1:00 | As administrator: the audit list and AI Setup | Decisions without any text. The key cannot be read back |
| 1:00 | CI run, [traceability matrix](milestone-1/TRACEABILITY.md) | Each claim names its test |

If an answer is replaced by quoted evidence, show it. That is the safety design working:
the draft could not be verified.

## Questions you may get

| Question | Short answer | More |
|---|---|---|
| Why not let the model query the database? | A prompt could then change what is read | [Decisions](ai-odoo20/DECISIONS.md) |
| How do you stop hallucinations? | Not completely. Statements are compared with the evidence, and the error rates are measured | [Testing](ai-odoo20/TESTING.md#how-good-are-the-output-checks) |
| What about prompt injection? | The model has no tools and no extra data, and its output is checked | [Security](ai-odoo20/SECURITY.md#prompt-injection) |
| How are companies separated? | Odoo rules for records; SQL filters plus row-level security for documents | [Security](ai-odoo20/SECURITY.md#who-may-see-what) |
| Why does MCP refuse ERP records? | It cannot yet prove which user is asking | [RAG and MCP](ai-odoo20/RAG-AND-MCP.md#mcp-service) |
| What went wrong on the way? | Several things, including a correction that broke forms | [Testing](ai-odoo20/TESTING.md#defects-that-testing-found) |

## Say these limits yourself

- No acceptance yet by real users and companies.
- OpenAI and Anthropic adapters have only met simulated responses.
- The output checks compare words, not meaning, and they also refuse some correct answers.
- No load test, streaming or alerting. Odoo Enterprise and payroll are out of scope.

## Your own role

Describe your part in your own words. The Git history shows that work was co-authored with an
AI assistant, so be ready to explain any file you present. Claim no customers, savings or
production use unless you can show them.

## Hygiene

Show no keys, passwords, session cookies or real company data, on screen or in recordings.
Use the administrator only for setup and audit.
