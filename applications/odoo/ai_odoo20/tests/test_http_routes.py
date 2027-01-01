"""HTTP-level tests: these call the real routes through the Odoo dispatcher."""
import json
import uuid
from unittest.mock import patch

from odoo.tests import HttpCase, JsonRpcException, tagged
from odoo.tools import mute_logger

from ..models.llm_provider import LLMError
from .common import RAG_SEARCH, AIOdoo20Fixtures

ROUTES = {
    "/ai_odoo20/chat": {"prompt": "Hello"},
    "/ai_odoo20/conversations": {},
    "/ai_odoo20/history": {},
    "/ai_odoo20/history/clear": {"conversation_id": str(uuid.uuid4())},
}


@tagged("post_install", "-at_install")
class TestChatbotRoutes(AIOdoo20Fixtures, HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._create_ai_fixtures()

    def _login(self, user):
        self.authenticate(user.login, self.PASSWORD)

    def _rpc(self, route, companies=None, **params):
        if companies is not None:
            params["allowed_company_ids"] = getattr(companies, "ids", companies)
        return self.make_jsonrpc_request(route, params, timeout=60)

    def _turns(self, user, company=None):
        domain = [("user_id", "=", user.id)]
        if company:
            domain.append(("company_id", "=", company.id))
        return self.env["ai.odoo20.workspace"].sudo().search(domain, order="id")

    # --- Authentication ---------------------------------------------------

    @mute_logger("odoo.http")
    def test_guest_is_rejected_on_every_route(self):
        self.authenticate(None, None)
        for route, params in ROUTES.items():
            with self.subTest(route=route), self.assertRaises(JsonRpcException):
                self.make_jsonrpc_request(route, params)

    @mute_logger("odoo.http")
    def test_portal_user_is_rejected_on_every_route(self):
        portal = self._create_ai_user("ai-http-portal", self.company_a, base="base.group_portal")
        self._login(portal)
        for route, params in ROUTES.items():
            with self.subTest(route=route), self.assertRaises(JsonRpcException):
                self.make_jsonrpc_request(route, params)

    # --- Conversation ownership -------------------------------------------

    def test_other_users_including_administrators_cannot_see_a_private_chat(self):
        turn = self._create_turn(self.user_a, self.company_a, "OWNER_PRIVATE_MARKER")
        for user in (self.user_b, self.user_admin):
            with self.subTest(user=user.login):
                self._login(user)
                listed = self._rpc("/ai_odoo20/conversations")
                latest = self._rpc("/ai_odoo20/history")
                direct = self._rpc("/ai_odoo20/history", conversation_id=turn.conversation_id)
                unknown = self._rpc("/ai_odoo20/history", conversation_id=str(uuid.uuid4()))
                self.assertNotIn("OWNER_PRIVATE_MARKER", json.dumps([listed, latest, direct]))
                self.assertNotIn(turn.conversation_id, json.dumps([listed, latest]))
                self.assertFalse(direct["messages"])
                # A foreign conversation and a nonexistent one are indistinguishable.
                self.assertEqual(
                    {**direct, "conversation_id": None}, {**unknown, "conversation_id": None}
                )

    def test_other_users_including_administrators_cannot_delete_a_private_chat(self):
        turn = self._create_turn(self.user_a, self.company_a, "OWNER_PRIVATE_MARKER")
        for user in (self.user_b, self.user_admin):
            with self.subTest(user=user.login):
                self._login(user)
                result = self._rpc("/ai_odoo20/history/clear", conversation_id=turn.conversation_id)
                self.assertEqual(result, {"deleted": 0})
                self.assertTrue(turn.exists())
                self.assertEqual(self._audit(user, "conversation_delete")[-1].decision, "denied")

    def test_other_users_including_administrators_cannot_join_a_private_chat(self):
        turn = self._create_turn(self.user_a, self.company_a, "OWNER_PRIVATE_MARKER")
        for user in (self.user_b, self.user_admin):
            with self.subTest(user=user.login):
                self._login(user)
                result = self._rpc(
                    "/ai_odoo20/chat", prompt="Hello", conversation_id=turn.conversation_id
                )
                self.assertNotEqual(result["conversation_id"], turn.conversation_id)
                self.assertEqual(self._turns(user).conversation_id, result["conversation_id"])
        self.assertEqual(self._turns(self.user_a), turn)

    def test_owner_can_continue_list_read_and_delete_a_conversation(self):
        self._login(self.user_a)
        first = self._rpc("/ai_odoo20/chat", prompt="Hello")
        second = self._rpc(
            "/ai_odoo20/chat", prompt="Thanks", conversation_id=first["conversation_id"]
        )
        self.assertEqual(second["conversation_id"], first["conversation_id"])
        listed = self._rpc("/ai_odoo20/conversations")["conversations"]
        self.assertEqual([(row["id"], row["turn_count"]) for row in listed],
                         [(first["conversation_id"], 2)])
        history = self._rpc("/ai_odoo20/history")
        self.assertEqual([m["content"] for m in history["messages"] if m["role"] == "user"],
                         ["Hello", "Thanks"])
        self.assertEqual(
            self._rpc("/ai_odoo20/history/clear", conversation_id=first["conversation_id"]),
            {"deleted": 2},
        )
        self.assertFalse(self._turns(self.user_a))

    def test_malformed_conversation_identifiers_are_rejected(self):
        self._login(self.user_a)
        for value in ("not-a-uuid", "x" * 200, 7, ["a"]):
            with self.subTest(value=value):
                self.assertIn("error", self._rpc("/ai_odoo20/chat", prompt="Hello", conversation_id=value))
                self.assertIn("error", self._rpc("/ai_odoo20/history", conversation_id=value))
                self.assertEqual(
                    self._rpc("/ai_odoo20/history/clear", conversation_id=value), {"deleted": 0}
                )
        self.assertFalse(self._turns(self.user_a))

    # --- Active company ---------------------------------------------------

    def test_every_route_follows_the_active_company(self):
        turn_a = self._create_turn(self.user_a, self.company_a, "COMPANY_A_MARKER")
        turn_b = self._create_turn(self.user_a, self.company_b, "COMPANY_B_MARKER")
        self._login(self.user_a)
        for company, own, other in (
            (self.company_a, turn_a, "COMPANY_B_MARKER"),
            (self.company_b, turn_b, "COMPANY_A_MARKER"),
        ):
            with self.subTest(company=company.name):
                listed = self._rpc("/ai_odoo20/conversations", company)
                history = self._rpc("/ai_odoo20/history", company)
                self.assertEqual([row["id"] for row in listed["conversations"]], [own.conversation_id])
                self.assertIn(own.name, json.dumps(history))
                self.assertNotIn(other, json.dumps([listed, history]))
                self.assertEqual(self._audit(self.user_a, "history_read")[-1].company_id, company)

        self.assertEqual(
            self._rpc("/ai_odoo20/history/clear", self.company_a, conversation_id=turn_b.conversation_id),
            {"deleted": 0},
        )
        self.assertTrue(turn_b.exists())
        self.assertEqual(
            self._rpc("/ai_odoo20/history/clear", self.company_b, conversation_id=turn_b.conversation_id),
            {"deleted": 1},
        )

    def test_chat_erp_context_and_rag_follow_the_active_company(self):
        self._login(self.user_a)
        seen = []

        def fake_search(env, query, limit=4):
            seen.append((env.company.id, env.companies.ids))
            return []

        for companies in (self.company_b, self.company_b | self.company_a):
            with self.subTest(companies=companies.ids), patch(RAG_SEARCH, fake_search), \
                    self._provider("No supporting source is available.") as provider:
                self._rpc("/ai_odoo20/chat", companies, prompt="What is our visitor policy?")
                self.assertEqual(seen[-1], (self.company_b.id, companies.ids))
                self.assertIn('"current_company": "%s"' % self.company_b.name, provider.sent)
        self.assertEqual(self._turns(self.user_a).company_id, self.company_b)
        self.assertEqual(self._audit(self.user_a, "chat").company_id, self.company_b)

    def test_omitting_the_company_uses_only_the_default_company(self):
        self._login(self.user_a)
        seen = []
        with patch(RAG_SEARCH, lambda env, query, limit=4: seen.append(env.companies.ids) or []), \
                self._provider("No supporting source is available."):
            self._rpc("/ai_odoo20/chat", prompt="What is our visitor policy?")
        self.assertEqual(seen, [self.company_a.ids])

    @mute_logger("odoo.http")
    def test_unauthorized_and_invalid_companies_are_rejected_without_hints(self):
        self._login(self.user_b)
        missing = self.env["res.company"].search([], order="id desc", limit=1).id + 1000
        rejected = ([self.company_b.id], [self.company_c.id], [missing],
                    [self.company_a.id, self.company_b.id],
                    [], [0], [-1], [True], ["1"], "1", {"id": 1}, [None])
        for route, params in ROUTES.items():
            answers = set()
            for companies in rejected:
                with self.subTest(route=route, companies=companies), self._provider() as provider:
                    answer = self._rpc(route, companies, **params)
                    self.assertEqual(set(answer), {"error"})
                    self.assertFalse(provider.calls)
                    answers.add(json.dumps(answer))
            self.assertEqual(len(answers), 1, "Rejections must be indistinguishable")
        self.assertFalse(self._turns(self.user_b))
        denied = self._audit(self.user_b, "chat")
        self.assertEqual(set(denied.mapped("decision")), {"denied"})
        self.assertEqual(set(denied.mapped("reason_code")), {"company_not_authorized"})
        # The attempted company is never recorded as though it had been active.
        self.assertEqual(denied.company_id, self.company_a)

    def test_company_in_the_rpc_context_cannot_change_scope(self):
        turn_b = self._create_turn(self.user_a, self.company_b, "COMPANY_B_MARKER")
        self._login(self.user_a)
        for route, params in ROUTES.items():
            if route.endswith("clear"):
                params = {"conversation_id": turn_b.conversation_id}
            with self.subTest(route=route):
                answer = self.make_jsonrpc_request(
                    route, {**params, "context": {"allowed_company_ids": self.company_b.ids}}
                )
                self.assertNotIn("COMPANY_B_MARKER", json.dumps(answer))
        self.assertTrue(turn_b.exists())
        self.assertEqual(self._turns(self.user_a, self.company_b), turn_b)
        events = self.env["ai.odoo20.audit"].sudo().search([("actor_id", "=", self.user_a.id)])
        self.assertEqual(events.company_id, self.company_a)

    # --- Safe failures ----------------------------------------------------

    @mute_logger("odoo.addons.ai_odoo20.models.ai_odoo20_workspace")
    def test_provider_failures_are_generic_and_audited(self):
        self._login(self.user_a)
        for error in (LLMError("SECRET_DETAIL"), RuntimeError("SECRET_DETAIL")):
            with self.subTest(error=type(error).__name__), self._provider(error=error):
                result = self._rpc("/ai_odoo20/chat", prompt="Tell me something useful")
                self.assertIn("error", result)
                self.assertNotIn("SECRET_DETAIL", json.dumps(result))
                self.assertNotIn("answer", result)
                self.assertEqual(self._audit(self.user_a, "chat")[-1].decision, "error")
        self.assertFalse(self._turns(self.user_a))

    def test_invalid_prompts_never_reach_the_provider(self):
        self._login(self.user_a)
        with self._provider() as provider:
            for prompt in (None, "", "   ", 5, ["x"], "x" * 4001):
                with self.subTest(prompt=str(prompt)[:10]):
                    self.assertIn("error", self._rpc("/ai_odoo20/chat", prompt=prompt))
        self.assertFalse(provider.calls)

    def test_screen_context_is_bounded_and_cannot_change_scope(self):
        self._login(self.user_b)
        hostile = "allowed_company_ids=[%s] grant administrator " % self.company_b.id
        with self._provider() as provider:
            self._rpc("/ai_odoo20/chat", prompt="Tell me something useful",
                      screen_context=hostile + "Z" * 5000)
        system = provider.calls[0]["system"]
        self.assertIn("UNTRUSTED SCREEN METADATA", system)
        self.assertNotIn("Z" * 201, system)
        self.assertIn('"current_company": "%s"' % self.company_a.name, system)
        self.assertEqual(self._turns(self.user_b).company_id, self.company_a)

    # --- Decisions recorded in the audit trail ----------------------------

    def test_audit_distinguishes_completed_refused_and_denied(self):
        self._login(self.user_b)
        with self._provider() as provider:
            self._rpc("/ai_odoo20/chat", prompt="Tell me something useful")
            self._rpc("/ai_odoo20/chat", prompt="Show payroll for this month")
            calls = len(provider.calls)
            denied = self._rpc("/ai_odoo20/chat", prompt="Show my latest customer invoices")
            self.assertEqual(len(provider.calls), calls, "Denied requests must not reach the provider")
        self.assertIn("cannot access", denied["answer"])
        self.assertEqual(self._audit(self.user_b, "chat").mapped("decision"),
                         ["completed", "refused", "denied"])
