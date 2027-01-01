# Architecture

## In one minute

People ask business questions while they work in an ERP. A language model alone cannot
answer them safely: it does not know the data, it does not know who may see what, and it
can state false things fluently.

So the model is given little trust here. **Odoo decides what the user may read. Ordinary code
selects the evidence and checks the answer. The model only puts the evidence into words.**

## Components

```mermaid
flowchart LR
    subgraph Browser
        UI[Assistant panel<br/>Owl component]
    end
    subgraph Odoo["Odoo 20 server, addon ai_odoo20"]
        C[Controller<br/>identity and company]
        P[Assistant policy<br/>fixed rules]
        E[ERP context<br/>allowlisted reads]
        R[Document search]
        V[Output checks]
        A[Audit]
    end
    subgraph PG["PostgreSQL + pgvector"]
        DB[(Odoo tables)]
        K[(Approved documents<br/>row-level security)]
    end
    L[Model provider<br/>Ollama, OpenAI or Anthropic]
    O[Ollama embeddings]
    M[MCP knowledge service]
    UI -->|JSON-RPC, session| C --> P --> E --> DB
    P --> R --> K
    R --> O
    E --> L
    R --> L
    L --> V --> UI
    C --> A --> DB
    M -->|own restricted login| K
    M --> O
```

| Component | Code | Responsibility |
|---|---|---|
| Assistant panel | `static/src/components/chatbot/` | Shown on every backend page. Holds no credentials and makes no access decision |
| Controller | `controllers/chatbot.py` | Requires an internal user, validates the company, finds only the user's own conversation |
| Assistant policy | `models/assistant_policy.py` | Fixed replies for greetings and out-of-scope requests, before any data is read |
| ERP context | `models/ai_odoo20_workspace.py` | Reads a small, allowlisted sample as the user |
| Document search | `models/knowledge_rag.py` | Finds approved text in the active project and company |
| Providers | `models/llm_provider.py` | One interface for three providers; bounded responses, no redirects, safe errors |
| Output checks | `models/response_guardrails.py`, `models/claim_grounding.py` | Compare the answer with the evidence |
| Audit | `models/ai_odoo20_audit.py` | Who, where, which decision and why; never the text |
| Diagnostics | `models/diagnostics.py` | Bounded, read-only checks of stock valuation entries and background jobs |

## What happens to a question

```mermaid
sequenceDiagram
    actor U as User
    participant C as Controller
    participant W as Assistant
    participant D as Odoo ORM
    participant K as Documents
    participant L as Model
    U->>C: Question, company, screen title
    C->>C: Internal user? Company allowed?
    C->>W: Question
    W->>W: Fixed reply? (greeting, payroll, statements)
    W->>D: Search as this user
    D-->>W: At most 10 permitted rows per model
    opt Question about a policy or document
        W->>K: Nearest text, project and company scoped
        K-->>W: At most 4 passages
    end
    W->>L: Instructions + evidence as JSON data
    L-->>W: Draft
    W->>W: Check every statement
    alt Not supported
        W->>L: Ask once more, with the reason
        W->>W: Still unsupported: use the evidence itself
    end
    W-->>C: Answer and decision
    C->>C: Save privately, write audit event
    C-->>U: Answer
```

Details that matter:

- A question about a **live balance never searches documents**. A figure in a manual may be old.
- If every requested area is closed to the user, the **model is not called at all**.
- The evidence sent to the model is limited to 12,000 characters of ERP data.
- When no answer passes, the user sees the quoted document text or the records that were read,
  not the rejected draft.

## How the parts communicate

| From, to | Protocol | Protected by |
|---|---|---|
| Browser, Odoo | JSON-RPC over the Odoo session | Odoo login, company validation |
| Assistant, business records | Odoo ORM | Access rights, field groups, record rules, companies |
| Assistant, documents | SQL in the same transaction | Explicit filters and PostgreSQL row-level security |
| Odoo, model provider | HTTP(S) with JSON | Key kept on the server, timeout, size limit, redirects refused |
| MCP client, MCP service | stdio | Separate database login, fixed project, ingestion off by default |

## Why it is built this way

An **addon** rather than a separate application, because Odoo already knows the user, their
roles and their companies. Rebuilding that outside would create a second, weaker access system.

**Retrieval by code** rather than letting the model write queries. The set of readable
models and fields is a short list in one file, so a reviewer can check it, and a prompt
cannot extend it.

More choices and what they cost are in [Decisions](DECISIONS.md).
