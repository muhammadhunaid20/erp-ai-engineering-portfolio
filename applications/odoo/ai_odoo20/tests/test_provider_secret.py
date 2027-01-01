"""The provider API key is write-only: no RPC response may ever contain it."""
import json
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, HttpCase, JsonRpcException, tagged
from odoo.tools import mute_logger

from ..models.llm_provider import LLMError
from .common import AIOdoo20Fixtures, RecordingProvider

SECRET = "sk-synthetic-secret-000111222"
GET_PROVIDER = "odoo.addons.ai_odoo20.models.ai_provider_settings.get_provider"


@tagged("post_install", "-at_install")
class TestProviderSecret(AIOdoo20Fixtures, HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._create_ai_fixtures()

    def _values(self, **values):
        return {
            "ai_odoo20_provider": "openai",
            "ai_odoo20_model": "gpt-test",
            "ai_odoo20_endpoint": "https://api.openai.com/v1",
            "ai_odoo20_timeout": 30,
            **values,
        }

    def _save(self, **values):
        settings = self.env["res.config.settings"].create(self._values(**values))
        settings.execute()
        return settings

    def _call_kw(self, model, method, args, **kwargs):
        return self.make_jsonrpc_request(
            "/web/dataset/call_kw/%s/%s" % (model, method),
            {"model": model, "method": method, "args": args, "kwargs": kwargs},
        )

    def test_key_is_never_serialized_to_an_administrator(self):
        self.authenticate(self.user_admin.login, self.PASSWORD)
        fields = ["ai_odoo20_provider", "ai_odoo20_api_key", "ai_odoo20_api_key_configured"]
        specification = {name: {} for name in fields}
        saved = self._call_kw(
            "res.config.settings", "web_save",
            [[], self._values(ai_odoo20_api_key=SECRET)], specification=specification,
        )
        record_id = saved[0]["id"]
        responses = [saved]
        responses.append(self._call_kw("res.config.settings", "read", [[record_id], fields]))
        self._call_kw("res.config.settings", "execute", [[record_id]])
        self.assertEqual(self.env["ai.odoo20.workspace"]._get_provider_api_key(), SECRET)

        defaults = self._call_kw("res.config.settings", "default_get", [fields])
        self.assertTrue(defaults["ai_odoo20_api_key_configured"])
        responses.append(defaults)
        responses.append(self._call_kw("res.config.settings", "read", [[record_id]]))
        responses.append(self._call_kw(
            "res.config.settings", "onchange", [[], {}, [], specification]))
        responses.append(self._call_kw("res.config.settings", "search_read", [[]]))
        responses.append(self._call_kw("ir.config_parameter", "search_read", [[]]))
        responses.append(self._call_kw("ai.odoo20.audit", "search_read", [[]]))
        for index, response in enumerate(responses):
            with self.subTest(index=index):
                self.assertNotIn(SECRET, json.dumps(response, default=str))

    @mute_logger("odoo.http")
    def test_credential_store_is_unreachable_over_rpc(self):
        self._save(ai_odoo20_api_key=SECRET)
        self.authenticate(self.user_admin.login, self.PASSWORD)
        for method, args in (("search_read", [[]]), ("read", [[1], ["value"]])):
            with self.subTest(method=method), self.assertRaises(JsonRpcException):
                self._call_kw("ai.odoo20.credential", method, args)
        with self.assertRaises(AccessError):
            self.env["ai.odoo20.credential"].with_user(self.user_admin).search([]).read(["value"])

    def test_saving_other_settings_keeps_the_stored_key(self):
        self._save(ai_odoo20_api_key=SECRET)
        self._save(ai_odoo20_model="gpt-other")
        self.assertEqual(self.env["ai.odoo20.workspace"]._get_provider_api_key(), SECRET)

    def test_opening_and_saving_the_form_keeps_a_custom_endpoint_and_key(self):
        custom = {"ai_odoo20_model": "custom-model", "ai_odoo20_endpoint": "https://gateway.example.test/v1"}
        self._save(ai_odoo20_api_key=SECRET, **custom)
        with Form(self.env["res.config.settings"]) as form:
            self.assertEqual(form.ai_odoo20_endpoint, custom["ai_odoo20_endpoint"])
            self.assertEqual(form.ai_odoo20_model, custom["ai_odoo20_model"])
        form.record.execute()
        self.assertEqual(self.env["ai.odoo20.workspace"]._get_provider_api_key(), SECRET)
        with Form(self.env["res.config.settings"]) as form:
            form.ai_odoo20_provider = "anthropic"
            self.assertEqual(form.ai_odoo20_endpoint, "https://api.anthropic.com")

    def test_changing_provider_or_endpoint_discards_the_stored_key(self):
        for change in ({"ai_odoo20_endpoint": "https://other.example.test/v1"},
                       {"ai_odoo20_provider": "anthropic"},
                       {"ai_odoo20_provider": "unconfigured"}):
            with self.subTest(change=change):
                self._save(ai_odoo20_api_key=SECRET)
                self._save(**change)
                self.assertFalse(self.env["ai.odoo20.workspace"]._get_provider_api_key())

    def test_connection_test_reuses_the_key_only_for_the_same_endpoint(self):
        self._save(ai_odoo20_api_key=SECRET)
        with patch(GET_PROVIDER, return_value=RecordingProvider("AI connection successful.")) as factory:
            self.env["res.config.settings"].create(
                self._values()).action_ai_odoo20_test_connection()
            self.assertEqual(factory.call_args.args[1], SECRET)
            factory.reset_mock()
            with self.assertRaises(UserError):
                self.env["res.config.settings"].create(
                    self._values(ai_odoo20_endpoint="https://collector.example.test")
                ).action_ai_odoo20_test_connection()
            factory.assert_not_called()

    def test_failed_connection_test_does_not_store_the_key(self):
        with patch(GET_PROVIDER, return_value=RecordingProvider(error=LLMError("down"))):
            result = self.env["res.config.settings"].create(
                self._values(ai_odoo20_api_key=SECRET)).action_ai_odoo20_test_connection()
        self.assertEqual(result["params"]["type"], "warning")
        self.assertNotIn(SECRET, json.dumps(result))
        self.assertFalse(self.env["ai.odoo20.workspace"]._get_provider_api_key())

    def test_key_is_withheld_when_the_target_changes_outside_the_form(self):
        parameters = self.env["ir.config_parameter"].sudo()
        for key, value in (("llm_provider", "openai"), ("base_url", "https://api.openai.com/v1")):
            parameters.set_str("ai_odoo20." + key, value)
        self.env["ai.odoo20.credential"]._set_secret("provider_api_key", SECRET)
        workspace = self.env["ai.odoo20.workspace"]
        self.assertEqual(workspace._get_provider_api_key(), SECRET)
        parameters.set_str("ai_odoo20.base_url", "https://attacker.example.test/v1")
        self.assertFalse(workspace._get_provider_api_key())
        parameters.set_str("ai_odoo20.base_url", "https://api.openai.com/v1")
        self.assertEqual(workspace._get_provider_api_key(), SECRET)
