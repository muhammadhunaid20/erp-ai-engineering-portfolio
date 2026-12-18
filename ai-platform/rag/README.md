# Retrieval-Augmented Generation

Knowledge retrieval for approved ERP documentation, policies and procedures.

Pipeline:
1. Ingest approved documents.
2. Extract and chunk content.
3. Generate embeddings.
4. Store embeddings in pgvector.
5. Retrieve only authorized project knowledge.
6. Supply relevant evidence to the AI agent.

Financial balances and transaction calculations must come from authoritative
ERP records, not semantic similarity search.

Status: Design; implementation pending.
