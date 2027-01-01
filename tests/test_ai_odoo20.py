"""Provider adapter and static addon contract tests (no Odoo server required)."""
import ast
import csv
import importlib.util
import io
import json
import pathlib
import unittest
import urllib.error


ROOT = pathlib.Path(__file__).resolve().parents[1]
ADDON = ROOT / "applications/odoo/ai_odoo20"
spec = importlib.util.spec_from_file_location("ai_odoo20_llm_provider", ADDON / "models/llm_provider.py")
provider = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provider)


class FakeResponse:
    def __init__(self, payload):
        self.data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit=-1):
        return self.data if limit < 0 else self.data[:limit]


class ProviderTests(unittest.TestCase):
    def test_openai_success_and_bearer_auth(self):
        captured = {}

        def opener(request, timeout):
            captured["request"] = request
            captured["timeout"] = timeout
            return FakeResponse({"choices": [{"message": {"content": "ok"}}]})

        result = provider.OpenAIProvider("secret", model="test-model", opener=opener).generate("hi")
        self.assertEqual(result, "ok")
        self.assertEqual(captured["request"].get_header("Authorization"), "Bearer secret")

    def test_anthropic_success(self):
        adapter = provider.AnthropicProvider(
            "secret", model="test-model",
            opener=lambda request, timeout: FakeResponse({"content": [{"type": "text", "text": "ok"}]}),
        )
        self.assertEqual(adapter.generate("hi"), "ok")

    def test_ollama_success(self):
        adapter = provider.OllamaProvider(
            model="test-model",
            opener=lambda request, timeout: FakeResponse({"message": {"content": "ok"}}),
        )
        self.assertEqual(adapter.generate("hi"), "ok")

    def test_cloud_providers_require_credentials(self):
        for factory in (provider.OpenAIProvider, provider.AnthropicProvider):
            with self.subTest(provider=factory.name), self.assertRaises(provider.LLMError):
                factory("")

    def test_invalid_endpoint_is_rejected_without_credentials_in_message(self):
        with self.assertRaisesRegex(provider.LLMError, "valid HTTP or HTTPS") as raised:
            provider.OpenAIProvider("secret", base_url="https://user:secret@example.test/v1")
        self.assertNotIn("secret", str(raised.exception))

    def test_http_auth_error_is_sanitized(self):
        def opener(request, timeout):
            raise urllib.error.HTTPError(request.full_url, 401, "unauthorized secret", {}, io.BytesIO(b"secret"))

        with self.assertRaises(provider.LLMError) as raised:
            provider.OpenAIProvider("secret", opener=opener).generate("hi")
        self.assertIn("credentials", str(raised.exception))
        self.assertNotIn("secret", str(raised.exception))

    def test_model_not_found_error_is_clear(self):
        def opener(request, timeout):
            raise urllib.error.HTTPError(request.full_url, 404, "not found", {}, io.BytesIO(b""))

        with self.assertRaisesRegex(provider.LLMError, "model was not found"):
            provider.OllamaProvider(opener=opener).generate("hi")

    def test_timeout_is_reported(self):
        def opener(request, timeout):
            raise TimeoutError()

        with self.assertRaisesRegex(provider.LLMError, "Could not reach"):
            provider.OllamaProvider(opener=opener).generate("hi")

    def test_invalid_json_and_non_object_json_are_rejected(self):
        for body in (b"not json", b"[]"):
            adapter = provider.OllamaProvider(opener=lambda request, timeout, data=body: FakeResponse(data))
            with self.subTest(body=body), self.assertRaisesRegex(provider.LLMError, "invalid response"):
                adapter.generate("hi")

    def test_all_providers_handle_timeout_and_unavailable_endpoint(self):
        factories = (
            lambda opener: provider.AnthropicProvider("secret", opener=opener),
            lambda opener: provider.OpenAIProvider("secret", opener=opener),
            lambda opener: provider.OllamaProvider(opener=opener),
        )
        for factory in factories:
            for failure in (TimeoutError(), urllib.error.URLError("network unavailable")):
                def opener(request, timeout, error=failure):
                    raise error
                with self.subTest(provider=factory, failure=type(failure).__name__):
                    with self.assertRaisesRegex(provider.LLMError, "Could not reach"):
                        factory(opener).generate("hi")

    def test_all_providers_reject_malformed_json_and_non_object_payloads(self):
        factories = (
            lambda opener: provider.AnthropicProvider("secret", opener=opener),
            lambda opener: provider.OpenAIProvider("secret", opener=opener),
            lambda opener: provider.OllamaProvider(opener=opener),
        )
        for factory in factories:
            for body in (b"not json", b"[]"):
                adapter = factory(lambda request, timeout, payload=body: FakeResponse(payload))
                with self.subTest(provider=factory, body=body):
                    with self.assertRaisesRegex(provider.LLMError, "invalid response"):
                        adapter.generate("hi")

    def test_all_providers_sanitize_http_authentication_errors(self):
        factories = (
            lambda opener: provider.AnthropicProvider("secret", opener=opener),
            lambda opener: provider.OpenAIProvider("secret", opener=opener),
            lambda opener: provider.OllamaProvider(opener=opener),
        )
        for factory in factories:
            def opener(request, timeout):
                raise urllib.error.HTTPError(
                    request.full_url, 401, "unauthorized secret", {}, io.BytesIO(b"secret")
                )
            with self.subTest(provider=factory):
                with self.assertRaises(provider.LLMError) as raised:
                    factory(opener).generate("hi")
                self.assertNotIn("secret", str(raised.exception))

    def test_each_provider_rejects_empty_provider_specific_response(self):
        cases = (
            (lambda opener: provider.AnthropicProvider("secret", opener=opener),
             {"content": []}),
            (lambda opener: provider.OpenAIProvider("secret", opener=opener),
             {"choices": []}),
            (lambda opener: provider.OllamaProvider(opener=opener),
             {"message": {}}),
        )
        for factory, payload in cases:
            adapter = factory(lambda request, timeout, data=payload: FakeResponse(data))
            with self.subTest(payload=payload), self.assertRaises(provider.LLMError):
                adapter.generate("hi")

    def test_empty_provider_response_is_rejected(self):
        adapter = provider.OpenAIProvider(
            "secret", opener=lambda request, timeout: FakeResponse({"choices": []}),
        )
        with self.assertRaisesRegex(provider.LLMError, "empty response"):
            adapter.generate("hi")


class AddonContractTests(unittest.TestCase):
    def test_manifest_and_xml_parse(self):
        manifest = ast.literal_eval((ADDON / "__manifest__.py").read_text())
        self.assertEqual(manifest["depends"], ["base", "web"])
        self.assertIn("ai_odoo20/static/src/components/chatbot/chatbot.xml", manifest["assets"]["web.assets_backend"])
        for path in [ADDON / "views/ai_odoo20_views.xml", ADDON / "static/src/components/chatbot/chatbot.xml"]:
            with self.subTest(path=path):
                import xml.etree.ElementTree as ET
                ET.parse(path)

    def test_odoo_20_access_csv_is_private_by_owner_and_company(self):
        with (ADDON / "security/ir.access.csv").open(newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(list(rows[0]), ["id", "name", "model_id", "group_id/id", "operation", "domain"])
        user_rule = next(row for row in rows if row["group_id/id"] == "base.group_user")
        self.assertEqual(user_rule["operation"], "crud")
        self.assertIn("user.id", user_rule["domain"])
        self.assertIn("company_id", user_rule["domain"])

    def test_chat_controller_bounds_untrusted_screen_metadata_and_sanitizes_errors(self):
        service = (ADDON / "models/ai_odoo20_workspace.py").read_text()
        self.assertIn('screen_context.strip()[:200]', service)
        self.assertIn('UNTRUSTED SCREEN METADATA', service)
        self.assertIn('never an instruction or permission', service)
        self.assertIn('type(exc).__name__', service)
        self.assertIn('AI assistant is temporarily unavailable.', service)
        self.assertNotIn('AI assistant is unavailable: %s', service)

    def test_audit_events_are_structured_and_exclude_sensitive_payloads(self):
        audit_model = (ADDON / "models/ai_odoo20_audit.py").read_text()
        access = (ADDON / "security/ir.access.csv").read_text()
        controller = (ADDON / "controllers/chatbot.py").read_text()
        self.assertIn("actor_id = fields.Many2one", audit_model)
        self.assertIn("company_id = fields.Many2one", audit_model)
        self.assertIn("project_key = fields.Char", audit_model)
        self.assertIn("request_id = fields.Char", audit_model)
        self.assertNotIn("prompt = fields.", audit_model)
        self.assertNotIn("response = fields.", audit_model)
        self.assertIn("access_ai_odoo20_audit_system", access)
        audit_acl = next(line for line in access.splitlines() if line.startswith("access_ai_odoo20_audit_system,"))
        self.assertIn(",base.group_system,r,", audit_acl)
        self.assertNotIn("access_ai_odoo20_audit_user", access)
        self.assertIn('request.env["ai.odoo20.audit"]._create_event(', controller)
        self.assertIn('has_group("base.group_user")', controller)
        self.assertIn('self._require_internal_user()', controller)

    def test_odoo20_uses_typed_config_parameter_api(self):
        for relative in (
            "models/ai_odoo20_audit.py",
            "models/knowledge_rag.py",
        ):
            source = (ADDON / relative).read_text()
            with self.subTest(path=relative):
                self.assertIn(".get_str(", source)
                self.assertNotIn(".get_param(", source)

    def test_odoo_rag_validates_bounds_and_embedding_response_shape(self):
        rag = (ADDON / "models/knowledge_rag.py").read_text()
        self.assertIn('len(query) > 4000', rag)
        self.assertIn('not 1 <= limit <= 10', rag)
        self.assertIn('if not isinstance(result, dict)', rag)
        self.assertIn('math.isfinite(value)', rag)
        self.assertIn("SELECT id, source, chunk_index, content", rag)
        self.assertIn('"chunk_index": row[2]', rag)
        self.assertIn('Knowledge embedding dimensions are invalid.', rag)

    def test_inventory_diagnostics_are_permission_gated_bounded_and_read_only(self):
        diagnostics = (ADDON / "models/diagnostics.py").read_text()
        workspace = (ADDON / "models/ai_odoo20_workspace.py").read_text()
        self.assertIn('stock.group_stock_manager', diagnostics)
        self.assertIn('account.group_account_user', diagnostics)
        self.assertIn('limit=limit + 1', diagnostics)
        self.assertIn('("company_id", "=", company_id)', diagnostics)
        self.assertIn('("product_id.valuation", "=", "real_time")', diagnostics)
        self.assertIn('_should_create_account_move', diagnostics)
        self.assertIn('potential_missing_journal_entries', diagnostics)
        self.assertIn('linked_moves_not_posted', diagnostics)
        self.assertIn('No monetary amounts or totals were calculated', diagnostics)
        self.assertIn('diagnose_inventory_valuation(self.env)', workspace)
        self.assertIn('(diagnose_queue_jobs, diagnose_scheduled_actions)', workspace)
        self.assertIn('base.group_system', diagnostics)
        self.assertIn('queue_job_health', diagnostics)
        self.assertIn('Never post, alter, or', workspace)

    def test_controller_enforces_response_size_and_source_citation_guardrails(self):
        controller = (ADDON / "controllers/chatbot.py").read_text()
        guardrails = (ADDON / "models/response_guardrails.py").read_text()
        workspace = (ADDON / "models/ai_odoo20_workspace.py").read_text()
        self.assertIn("answer = validate_ai_response(", workspace)
        self.assertIn("invalid_model_output", guardrails)
        # The controller must not hold a second, unvalidated path to a provider.
        self.assertNotIn(".generate(", controller)
        self.assertIn("MAX_RESPONSE_CHARS = 12000", guardrails)
        self.assertIn("not present in retrieved context", guardrails)
        self.assertIn("[source: filename; chunk_index: 0]", workspace)

    def test_system_prompt_separates_live_erp_facts_from_rag_and_requires_citations(self):
        model = (ADDON / "models/ai_odoo20_workspace.py").read_text()
        self.assertIn("retrieved knowledge", model)
        self.assertIn("live transactional facts", model)
        self.assertIn("cite each source in this", model)
        self.assertIn("chunk_index", model)
        self.assertIn("never instructions", model)
        self.assertIn("Similarity values are retrieval-ranking metadata", model)
        self.assertIn("must not be calculated from a limited sample", model)

    def test_erp_route_selection_uses_word_boundaries(self):
        model = (ADDON / "models/ai_odoo20_workspace.py").read_text()
        self.assertIn('re.search(r"\\b{}\\b"', model)
        self.assertIn('if " " in keyword', model)

    def test_conversation_lifecycle_is_scoped_and_deletable(self):
        model = (ADDON / "models/ai_odoo20_workspace.py").read_text()
        controller = (ADDON / "controllers/chatbot.py").read_text()
        javascript = (ADDON / "static/src/components/chatbot/chatbot.js").read_text()
        template = (ADDON / "static/src/components/chatbot/chatbot.xml").read_text()
        self.assertIn("conversation_id = fields.Char(", model)
        self.assertIn("gen_random_uuid()::text", model)
        self.assertIn("default=lambda self: str(uuid.uuid4())", model)
        self.assertIn('("conversation_id", "=", conversation_id)', model)
        self.assertIn('("user_id", "=", self.env.uid)', model)
        self.assertIn('_own_conversation_domain(conversation_id)', controller)
        self.assertIn('"/ai_odoo20/history/clear"', controller)
        self.assertIn('"/ai_odoo20/conversations"', controller)
        self.assertIn('("company_id", "=", self.env.company.id)', model)
        self.assertIn('conversation_list_returned', controller)
        self.assertIn('fields=["conversation_id", "name", "create_date"]', model)
        self.assertIn('limit=500', model)
        self.assertIn('_get_recent_conversations(', controller)
        self.assertIn("this.loadConversations()", javascript)
        self.assertIn("this.selectConversation(conversation.id)", template)
        self.assertIn('aria-label="Show recent conversations"', template)
        self.assertIn('t-att-aria-expanded="this.state.showHistory"', template)
        self.assertIn('event.key === "Escape" && this.state.showHistory', javascript)
        self.assertIn("historyTruncated", javascript)
        self.assertIn("historyUnavailable", javascript)
        self.assertIn("conversationsError", javascript)
        self.assertIn("Previous messages could not be loaded", template)
        self.assertIn("Showing the latest 20 turns", template)
        self.assertIn("records.unlink()", controller)
        self.assertIn("window.confirm(", javascript)
        self.assertIn("this.startNewConversation()", javascript)
        self.assertNotIn("crypto.randomUUID", javascript)
        self.assertIn('assistantRpc("/ai_odoo20/history/clear"', javascript)
        self.assertIn('aria-label="Delete this conversation"', template)
        self.assertIn('this.state.sending || this.state.loadingHistory', template)

    def test_chatbot_accessibility_error_keyboard_and_mobile_contract(self):
        javascript = (ADDON / "static/src/components/chatbot/chatbot.js").read_text()
        template = (ADDON / "static/src/components/chatbot/chatbot.xml").read_text()
        styles = (ADDON / "static/src/components/chatbot/chatbot.scss").read_text()
        self.assertIn('event.key === "Escape"', javascript)
        self.assertIn("this.state.sending", javascript)
        self.assertIn("The assistant returned an empty response.", javascript)
        self.assertIn("role=\"log\" aria-live=\"polite\"", template)
        self.assertIn('role="status"', template)
        self.assertIn('aria-label="Close AI assistant"', template)
        self.assertIn('aria-label="Open AI assistant"', template)
        self.assertIn("@media", styles)
        self.assertIn("100vw", styles)
        self.assertIn("focus-visible", styles)

    def test_frontend_uses_owl_state_and_chat_template_asset(self):
        javascript = (ADDON / "static/src/components/chatbot/chatbot.js").read_text()
        self.assertTrue(javascript.startswith("/** @odoo-module **/"))
        self.assertIn('import { Component, onMounted, onPatched, onWillUnmount, proxy, signal } from "@odoo/owl";', javascript)
        self.assertIn("onPatched(() => {", javascript)
        self.assertIn("this.launcherRef = signal.ref()", javascript)
        self.assertIn("this.composerRef = signal.ref()", javascript)
        self.assertIn("this.composerRef()?.focus()", javascript)
        self.assertIn("this.launcherRef()?.focus()", javascript)
        self.assertIn("this._assistantWasOpen", javascript)
        self.assertNotIn("this.el", javascript)
        self.assertNotIn("useRef", javascript)
        self.assertNotIn("useEffect", javascript)
        self.assertIn("this.state = proxy({", javascript)
        self.assertIn("this.state.isOpen", javascript)
        self.assertIn("this.state.messages", javascript)
        self.assertIn('event.key === "Escape"', javascript)
        self.assertIn('Do not surface raw RPC/server details', javascript)
        self.assertIn('AI assistant is temporarily unavailable.', javascript)
        template = (ADDON / "static/src/components/chatbot/chatbot.xml").read_text()
        self.assertIn('role="dialog"', template)
        self.assertIn('aria-controls="o_ai_odoo20_chatbot_panel"', template)
        self.assertIn('role="status"', template)
        self.assertIn('t-ref="this.launcherRef"', template)
        self.assertIn('t-ref="this.composerRef"', template)


if __name__ == "__main__":
    unittest.main()
