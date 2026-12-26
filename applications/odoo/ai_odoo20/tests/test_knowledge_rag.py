import json
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged

from ..models import knowledge_rag


class FakeEmbeddingResponse:
    def __init__(self, vector):
        self.vector = vector

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps({"embeddings": [self.vector]}).encode("utf-8")


@tagged("post_install", "-at_install")
class TestKnowledgeRAGScope(TransactionCase):

    def test_retrieval_is_limited_to_shared_and_active_company_chunks(self):
        active_company = self.env.company
        other_company = self.env["res.company"].create({
            "name": "RAG isolation test company",
        })
        project_key = "odoo20_rag_scope_test"
        self.env["ir.config_parameter"].sudo().set_param(
            "ai_odoo20.rag_project_key", project_key
        )

        vector = [1.0] + [0.0] * 767
        vector_literal = "[" + ",".join(str(value) for value in vector) + "]"

        def insert_chunk(source, company_id, digest):
            self.env.cr.execute(
                "SELECT set_config('app.project_key', %s, true), "
                "set_config('app.company_id', %s, true)",
                (project_key, "" if company_id is None else str(company_id)),
            )
            self.env.cr.execute(
                """
                INSERT INTO ai_knowledge_chunks
                    (project_key, company_id, source, content, embedding,
                     metadata, content_sha256, chunk_index)
                VALUES (%s, %s, %s, %s, %s::vector, %s::jsonb, %s, 0)
                """,
                (
                    project_key, company_id, source, "approved test content",
                    vector_literal, json.dumps({"test": True}), digest,
                ),
            )

        with self.env.cr.savepoint():
            insert_chunk("shared-policy.md", None, "a" * 64)
            insert_chunk("active-company-policy.md", active_company.id, "b" * 64)
            insert_chunk("other-company-policy.md", other_company.id, "c" * 64)

            with patch.object(
                knowledge_rag,
                "urlopen",
                return_value=FakeEmbeddingResponse(vector),
            ):
                results = knowledge_rag.search_knowledge(
                    self.env, "approved policy", limit=10
                )

            sources = {item["source"] for item in results}
            self.assertEqual(
                sources,
                {"shared-policy.md", "active-company-policy.md"},
            )
            self.assertNotIn("other-company-policy.md", sources)
            self.assertTrue(all(item["similarity"] >= 0.99 for item in results))
