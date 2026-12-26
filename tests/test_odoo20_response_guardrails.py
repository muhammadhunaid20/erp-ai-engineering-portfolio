import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = (
    Path(__file__).parents[1]
    / "applications"
    / "odoo"
    / "ai_odoo20"
    / "models"
    / "response_guardrails.py"
)
SPEC = importlib.util.spec_from_file_location("ai_odoo20_response_guardrails", MODULE_PATH)
guardrails = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guardrails)


class Odoo20ResponseGuardrailTests(unittest.TestCase):
    def setUp(self):
        self.context = [{
            "source": "approved-policy.md",
            "chunk_index": 2,
            "content": "Approved policy text.",
        }]

    def test_valid_response_and_exact_retrieved_citation_pass(self):
        answer = "The policy says to review stock adjustments. [source: approved-policy.md; chunk_index: 2]"
        self.assertEqual(guardrails.validate_ai_response(answer, self.context), answer)

    def test_fabricated_source_or_chunk_is_rejected(self):
        for answer in (
            "[source: invented.md; chunk_index: 2]",
            "[source: approved-policy.md; chunk_index: 9]",
        ):
            with self.subTest(answer=answer), self.assertRaises(guardrails.AIResponseValidationError):
                guardrails.validate_ai_response(answer, self.context)

    def test_malformed_or_unverifiable_citation_syntax_is_rejected(self):
        for answer in (
            "[source: approved-policy.md]",
            "Source approved-policy.md, chunk_index 2",
        ):
            with self.subTest(answer=answer), self.assertRaises(guardrails.AIResponseValidationError):
                guardrails.validate_ai_response(answer, self.context)

    def test_invalid_or_oversized_model_output_is_rejected(self):
        for answer in (None, "", " " * 3, "x" * (guardrails.MAX_RESPONSE_CHARS + 1)):
            with self.subTest(answer_type=type(answer).__name__), self.assertRaises(
                guardrails.AIResponseValidationError
            ):
                guardrails.validate_ai_response(answer, self.context)

    def test_ordinary_source_of_truth_prose_is_not_mistaken_for_a_citation(self):
        answer = "Odoo is the source of truth for balances; chunk size is a retrieval setting."
        self.assertEqual(guardrails.validate_ai_response(answer, []), answer)

    def test_valid_citation_does_not_mask_a_second_malformed_citation(self):
        answer = (
            "[source: approved-policy.md; chunk_index: 2] "
            "[source: invented-without-chunk]"
        )
        with self.assertRaises(guardrails.AIResponseValidationError):
            guardrails.validate_ai_response(answer, self.context)

    def test_citation_without_retrieved_context_is_rejected(self):
        with self.assertRaises(guardrails.AIResponseValidationError):
            guardrails.validate_ai_response(
                "[source: approved-policy.md; chunk_index: 2]", []
            )


if __name__ == "__main__":
    unittest.main()
