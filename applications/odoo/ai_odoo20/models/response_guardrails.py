"""Bounded validation for model-generated Odoo 20 assistant responses."""
import re


MAX_RESPONSE_CHARS = 12000
_CITATION_RE = re.compile(
    r"\[source:\s*([^\];]{1,240});\s*chunk_index:\s*(\d{1,8})\s*\]",
    re.IGNORECASE,
)


class AIResponseValidationError(ValueError):
    """The model response is malformed, unbounded, or contains an unverifiable citation."""


def validate_ai_response(answer, knowledge_context=None):
    if not isinstance(answer, str):
        raise AIResponseValidationError("AI response must be text.")
    answer = answer.strip()
    if not answer:
        raise AIResponseValidationError("AI response is empty.")
    if len(answer) > MAX_RESPONSE_CHARS:
        raise AIResponseValidationError("AI response exceeds the configured output limit.")

    retrieved = set()
    for chunk in knowledge_context or []:
        if not isinstance(chunk, dict):
            continue
        source = chunk.get("source")
        chunk_index = chunk.get("chunk_index")
        if isinstance(source, str) and isinstance(chunk_index, int) and not isinstance(chunk_index, bool):
            retrieved.add((source, chunk_index))

    citations = list(_CITATION_RE.finditer(answer))
    source_tags = re.findall(r"\[source:", answer, re.IGNORECASE)
    if len(source_tags) != len(citations):
        raise AIResponseValidationError("AI response contains a malformed source citation.")
    if (
        re.search(r"\bsource\s*:", answer, re.IGNORECASE)
        or re.search(r"\bchunk_index\b", answer, re.IGNORECASE)
    ) and not citations:
        raise AIResponseValidationError("AI response must use the verifiable source citation format.")

    for citation in citations:
        cited_source = citation.group(1).strip()
        cited_index = int(citation.group(2))
        if (cited_source, cited_index) not in retrieved:
            raise AIResponseValidationError("AI response contains a source citation not present in retrieved context.")

    return answer
