"""Odoo-side retrieval from the shared pgvector knowledge index."""
import http.client
import json
import logging
import math
from urllib.request import Request, urlopen
from urllib.error import URLError

from .llm_provider import read_bounded

_logger = logging.getLogger(__name__)

# Must match VECTOR(768) in the shared knowledge migration. Changing the embedding
# model or dimension requires the documented re-embedding procedure.
EMBEDDING_DIMENSIONS = 768


class KnowledgeRAGError(Exception):
    pass


def search_knowledge(env, query, limit=4):
    """Search shared and current-company knowledge using Odoo's DB transaction."""
    if not isinstance(query, str) or not query.strip() or len(query) > 4000:
        raise KnowledgeRAGError("Knowledge query must contain 1-4000 characters.")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 10:
        raise KnowledgeRAGError("Knowledge result limit is invalid.")
    params = env["ir.config_parameter"].sudo()
    ollama_url = (
        params.get_str("ai_odoo20.rag_ollama_url")
        or "http://ollama:11434"
    ).rstrip("/")
    embedding_model = (
        params.get_str("ai_odoo20.embedding_model")
        or "nomic-embed-text"
    )

    payload = json.dumps({
        "model": embedding_model,
        "input": [query],
    }).encode("utf-8")

    req = Request(
        ollama_url + "/api/embed",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(req, timeout=45) as response:
            result = json.loads(read_bounded(response).decode("utf-8"))
    except (URLError, TimeoutError, ValueError, OSError, http.client.HTTPException, RecursionError) as exc:
        raise KnowledgeRAGError("Knowledge embedding service is unavailable.") from exc

    if not isinstance(result, dict):
        raise KnowledgeRAGError("Knowledge embedding response is invalid.")
    vectors = result.get("embeddings")
    if not isinstance(vectors, list) or len(vectors) != 1:
        raise KnowledgeRAGError("Knowledge embedding response is invalid.")
    values = vectors[0]
    if not isinstance(values, list) or len(values) != EMBEDDING_DIMENSIONS:
        raise KnowledgeRAGError("Knowledge embedding dimensions are invalid.")
    try:
        numeric_values = [float(value) for value in values]
    except (TypeError, ValueError, OverflowError) as exc:
        raise KnowledgeRAGError("Knowledge embedding values are invalid.") from exc
    if not all(math.isfinite(value) for value in numeric_values):
        raise KnowledgeRAGError("Knowledge embedding values are invalid.")

    vector = "[" + ",".join(str(value) for value in numeric_values) + "]"
    project_key = params.get_str("ai_odoo20.rag_project_key") or "project_a"
    company_id = env.company.id

    try:
        # PostgreSQL marks the whole transaction failed after a SQL error.
        # Isolate this optional retrieval so chat/provider operations can
        # continue safely when the shared knowledge store is unavailable.
        with env.cr.savepoint():
            env.cr.execute(
                """
                SELECT set_config('app.project_key', %s, true),
                       set_config('app.company_id', %s, true)
                """,
                (project_key, str(company_id)),
            )
            env.cr.execute(
                """
                SELECT id, source, chunk_index, content,
                       1 - (embedding <=> %s::vector) AS similarity
                FROM ai_knowledge_chunks
                WHERE project_key = %s
                  AND ((company_id IS NULL AND shared_approved IS TRUE) OR company_id = %s)
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (vector, project_key, company_id, vector, limit),
            )
            rows = env.cr.fetchall()
    except Exception as exc:
        _logger.exception("Odoo knowledge retrieval failed")
        raise KnowledgeRAGError("Knowledge database retrieval failed.") from exc

    return [
        {
            "id": row[0],
            "source": row[1],
            "chunk_index": row[2],
            "content": row[3],
            "similarity": round(float(row[4]), 4),
        }
        for row in rows
    ]
