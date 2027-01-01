"""Lightweight text RAG pipeline backed by Ollama embeddings and PostgreSQL pgvector.

This module deliberately handles knowledge documents only. ERP balances and
transactional facts must be fetched from the ERP through permission-checked tools.
"""
from __future__ import annotations

import hashlib
import http.client
import math
import os
from pathlib import Path
from typing import Iterable
from urllib.error import URLError
from urllib.request import Request, urlopen
import json

CHUNK_SIZE = int(os.getenv("RAG_CHUNK_SIZE", "1200"))
CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", "150"))
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")
EMBEDDING_DIMENSIONS = int(os.getenv("EMBEDDING_DIMENSIONS", "768"))
MAX_RESPONSE_BYTES = 16 * 1024 * 1024


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into bounded, overlapping chunks without returning blanks."""
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("Require size > overlap >= 0")
    # Keep line breaks: a list item or heading without a full stop must stay separate.
    text = "\n".join(line for line in (" ".join(raw.split()) for raw in text.splitlines()) if line)
    if not text:
        return []
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = max(text.rfind(" ", start, end), text.rfind("\n", start, end))
            if boundary > start + size // 2:
                end = boundary
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings through Ollama's /api/embed endpoint."""
    if not texts:
        return []
    payload = json.dumps({"model": EMBEDDING_MODEL, "input": texts}).encode()
    request = Request(f"{OLLAMA_URL.rstrip('/')}/api/embed", data=payload,
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=45) as response:
            body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("The response is too large")
            result = json.loads(body.decode())
    except (URLError, TimeoutError, ValueError, OSError, http.client.HTTPException, RecursionError) as exc:
        raise RuntimeError("Embedding provider is unavailable or returned invalid JSON") from exc
    if not isinstance(result, dict):
        raise RuntimeError("Embedding provider returned an invalid response")
    vectors = result.get("embeddings")
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise RuntimeError("Embedding provider returned an unexpected vector count")
    normalized = []
    for vector in vectors:
        if not isinstance(vector, list) or len(vector) != EMBEDDING_DIMENSIONS:
            raise RuntimeError("Embedding dimensions do not match EMBEDDING_DIMENSIONS")
        try:
            values = [float(value) for value in vector]
        except (TypeError, ValueError, OverflowError) as exc:
            raise RuntimeError("Embedding provider returned non-numeric values") from exc
        if any(isinstance(value, bool) for value in vector) or not all(math.isfinite(value) for value in values):
            raise RuntimeError("Embedding provider returned non-finite values")
        normalized.append(values)
    return normalized


def ingest_text(conn, *, project_key: str, source: str, content: str,
                company_id: int | None = None, metadata: dict | None = None,
                shared_approved: bool = False, commit: bool = True) -> int:
    """Chunk, embed and upsert one text document; caller supplies a scoped DB connection.

    With ``commit=False`` the caller commits, for example together with an audit event.
    """
    if not project_key or not source or not content.strip():
        raise ValueError("project_key, source and non-empty content are required")
    chunks = chunk_text(content)
    vectors = embed_texts(chunks)
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    with conn.cursor() as cur:
        _set_scope(cur, project_key, company_id)
        cur.execute(
            "DELETE FROM ai_knowledge_chunks WHERE project_key=%s AND source=%s AND company_id IS NOT DISTINCT FROM %s",
            (project_key, source, company_id),
        )
        for index, (chunk, vector) in enumerate(zip(chunks, vectors)):
            cur.execute(
                """INSERT INTO ai_knowledge_chunks
                   (project_key, company_id, shared_approved, source, content, embedding, metadata, content_sha256, chunk_index)
                   VALUES (%s,%s,%s,%s,%s,%s::vector,%s::jsonb,%s,%s)""",
                (project_key, company_id, bool(shared_approved) if company_id is None else False,
                 source, chunk, _vector_literal(vector), json.dumps(metadata or {}), digest, index),
            )
    if commit:
        conn.commit()
    return len(chunks)


def search_knowledge(conn, *, project_key: str, query: str,
                     company_id: int | None = None, limit: int = 5) -> list[dict]:
    """Retrieve only shared or same-company chunks inside the requested project."""
    if not isinstance(project_key, str) or not project_key.strip() or len(project_key) > 128:
        raise ValueError("project_key must contain 1-128 characters")
    if not isinstance(query, str) or not query.strip() or len(query) > 4000:
        raise ValueError("query must contain 1-4000 characters")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 20:
        raise ValueError("limit must be an integer between 1 and 20")
    if company_id is not None and (not isinstance(company_id, int) or isinstance(company_id, bool) or company_id <= 0):
        raise ValueError("company_id must be a positive integer or None")
    vector = _vector_literal(embed_texts([query])[0])
    with conn.cursor() as cur:
        _set_scope(cur, project_key, company_id)
        cur.execute(
            """SELECT id, source, chunk_index, content, company_id, metadata,
                      1 - (embedding <=> %s::vector) AS similarity
               FROM ai_knowledge_chunks
               WHERE project_key=%s
                 AND ((company_id IS NULL AND shared_approved IS TRUE) OR (company_id = %s AND %s::bigint IS NOT NULL))
               ORDER BY embedding <=> %s::vector
               LIMIT %s""",
            (vector, project_key, company_id, company_id, vector, limit),
        )
        columns = [item.name for item in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def _set_scope(cursor, project_key: str, company_id: int | None) -> None:
    """Set transaction-local RLS context; values are never interpolated into SQL."""
    cursor.execute(
        "SELECT set_config('app.project_key', %s, true), set_config('app.company_id', %s, true)",
        (project_key, "" if company_id is None else str(company_id)),
    )


def _vector_literal(vector: Iterable[float]) -> str:
    values = list(vector)
    if len(values) != EMBEDDING_DIMENSIONS:
        raise ValueError("Invalid embedding dimensions")
    return "[" + ",".join(str(float(value)) for value in values) + "]"


def ingest_file(conn, *, project_key: str, path: str | Path,
                company_id: int | None = None) -> int:
    """Ingest UTF-8 .txt/.md files only; reject unsupported formats explicitly."""
    file_path = Path(path)
    if file_path.suffix.lower() not in {".txt", ".md"}:
        raise ValueError("Only UTF-8 .txt and .md documents are currently supported")
    content = file_path.read_text(encoding="utf-8")
    return ingest_text(conn, project_key=project_key, source=file_path.name,
                       content=content, company_id=company_id,
                       metadata={"filename": file_path.name, "format": file_path.suffix.lower()})
