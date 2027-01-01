# RAG and MCP

**RAG** (retrieval-augmented generation) means finding relevant text first and letting the
model answer from it. **MCP** (Model Context Protocol) is a standard way to offer tools to
AI clients.

## From document to answer

```mermaid
flowchart LR
    D[Approved text] --> C[Split into chunks<br/>1,200 characters, 150 overlap]
    C --> E[Embed<br/>nomic-embed-text, 768 numbers]
    E --> S[(pgvector table<br/>project, company, source, position)]
    Q[Question] --> QE[Embed] --> N[Nearest 4 chunks<br/>in scope]
    S --> N --> A[Answer with citation]
```

| Step | Choice | Reason |
|---|---|---|
| Chunking | 1,200 characters, cut at a space, 150 overlap | Small enough to cite precisely; the overlap keeps a rule that crosses a boundary |
| Embedding | `nomic-embed-text` on the shared Ollama | Runs locally, so documents do not leave the network |
| Storage | pgvector in the existing PostgreSQL | One database to secure, back up and restore |
| Search | Cosine distance, HNSW index | Standard for text embeddings |
| Replacement | Ingesting a source again deletes its old chunks in the same transaction | No mixture of old and new text |
| Citation | `[source: file; chunk_index: n]` | Checked against the chunks that were retrieved |

Both sides check the vector size, type and finite values. Changing the model or its dimension
needs the re-embedding procedure in [the runbook](../OPERATIONS-RUNBOOK.md).

### When documents are searched

Only for questions about policies, procedures or documentation. Live balances never use them.
Similarity ranks text; it does not prove that the text answers the question. That is why the
answer is checked afterwards.

### Isolation

Each chunk belongs to a project and either one company or the approved shared set. The query
filters on both. PostgreSQL row-level security applies the same rule again, so a mistake in
the query does not expose another company. The tables belong to a role that cannot log in;
Odoo can only read them.

## MCP service

A separate process in `ai-platform/mcp/server.py` for AI clients outside Odoo.

| Tool | State | Limits |
|---|---|---|
| `knowledge_search` | On | 4,000 characters, 10 results, approved shared documents only |
| `knowledge_ingest` | Off by default | Needs two server settings; 50,000 characters |
| `pgvector_status` | On | Versions and table names |
| `odoo_read_records` | **Always refuses** | See below |

- The project is fixed by the server, so a caller cannot choose another one.
- The service has its own database login, not Odoo's.
- Calls and refusals are audited without their text. Errors hide hosts and logins.
- It uses stdio and opens no network port. The image runs as a non-root user from a
  hash-locked dependency file.

**Why ERP records are refused:** the service runs as one technical account. It cannot tell
which Odoo user is asking, so it could not apply that user's rights. Until a caller's identity
can be verified and passed to Odoo, refusing is the only safe answer. The tool stays listed
so that the refusal is explicit, tested and audited.
