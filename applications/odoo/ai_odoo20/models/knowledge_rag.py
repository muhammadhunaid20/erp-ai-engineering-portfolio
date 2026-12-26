"""Odoo-side retrieval from the shared pgvector knowledge index."""
import json
import logging
from urllib.request import Request, urlopen
from urllib.error import URLError

_logger = logging.getLogger(__name__)


class KnowledgeRAGError(Exception):
    pass


def search_knowledge(env, query, limit=4):
    """Search project/company-scoped knowledge without poisoning Odoo's transaction."""
    params = env["ir.config_parameter"].sudo()
    ollama_url = (
        params.get_param("ai_odoo20.rag_ollama_url")
        or "http://ollama:11434"
    ).rstrip("/")
    embedding_model = (
        params.get_param("ai_odoo20.embedding_model")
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
            result = json.loads(response.read().decode("utf-8"))
    except (URLError, TimeoutError, ValueError, OSError) as exc:
        raise KnowledgeRAGError("Knowledge embedding service is unavailable.") from exc

    vectors = result.get("embeddings", [])
    if len(vectors) != 1 or len(vectors[0]) != 768:
        raise KnowledgeRAGError("Knowledge embedding dimensions are invalid.")

    vector = "[" + ",".join(str(float(v)) for v in vectors[0]) + "]"
    project_key = params.get_param("ai_odoo20.rag_project_key") or "project_a"
    company_id = env.company.id

    try:
        # A failed optional RAG query must roll back only its own work. Without
        # this savepoint PostgreSQL marks the whole Odoo request transaction as
        # aborted, causing unrelated ORM operations (including provider config)
        # to fail even though the controller intends to fall back gracefully.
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
                SELECT source, content,
                       1 - (embedding <=> %s::vector) AS similarity
                FROM ai_knowledge_chunks
                WHERE project_key = %s
                  AND (company_id IS NULL OR company_id = %s)
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (vector, project_key, company_id, vector, max(1, min(int(limit), 20))),
            )
            rows = env.cr.fetchall()
    except Exception as exc:
        _logger.exception("Odoo knowledge retrieval failed")
        raise KnowledgeRAGError("Knowledge database retrieval failed.") from exc

    return [
        {
            "source": row[0],
            "content": row[1],
            "similarity": round(float(row[2]), 4),
        }
        for row in rows
    ]
