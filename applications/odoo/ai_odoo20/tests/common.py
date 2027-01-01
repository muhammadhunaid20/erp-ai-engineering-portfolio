"""Shared synthetic fixtures for the AI Odoo 20 tests."""
import uuid
from contextlib import contextmanager
from unittest.mock import patch

from odoo import Command

WORKSPACE_CLASS = "odoo.addons.ai_odoo20.models.ai_odoo20_workspace.AIOdoo20Workspace"
RAG_SEARCH = "odoo.addons.ai_odoo20.models.ai_odoo20_workspace.search_knowledge"

# A statement that the output checks accept without any evidence.
SAFE_ANSWER = "No matching records are available."


class RecordingProvider:
    """Provider double that records what would have left the Odoo server."""

    def __init__(self, answer=SAFE_ANSWER, error=None):
        self.answers = list(answer) if isinstance(answer, (list, tuple)) else [answer]
        self.error = error
        self.calls = []

    def generate(self, prompt, system=None):
        self.calls.append({"prompt": prompt, "system": system or ""})
        if self.error:
            raise self.error
        return self.answers[min(len(self.calls), len(self.answers)) - 1]

    @property
    def sent(self):
        return "\n".join(call["system"] + call["prompt"] for call in self.calls)


class AIOdoo20Fixtures:
    """Two companies, two ordinary users and one administrator; all synthetic."""

    PASSWORD = "synthetic-test-password-20"

    @classmethod
    def _create_ai_fixtures(cls):
        cls.company_a = cls.env.company
        cls.company_b = cls.env["res.company"].create({"name": "AI synthetic company B"})
        cls.company_c = cls.env["res.company"].create({"name": "AI synthetic company C"})
        cls.user_a = cls._create_ai_user("ai-http-a", cls.company_a | cls.company_b)
        cls.user_b = cls._create_ai_user("ai-http-b", cls.company_a)
        cls.user_admin = cls._create_ai_user(
            "ai-http-admin", cls.company_a | cls.company_b, "base.group_system"
        )

    @classmethod
    def _create_ai_user(cls, login, companies, *groups, base="base.group_user"):
        return cls.env["res.users"].with_context(no_reset_password=True).create({
            "name": login,
            "login": login,
            "password": cls.PASSWORD,
            "email": login + "@example.test",
            "company_id": companies[0].id,
            "company_ids": [Command.set(companies.ids)],
            "group_ids": [Command.set([cls.env.ref(xmlid).id for xmlid in (base, *groups)])],
        })

    @classmethod
    def _create_turn(cls, user, company, marker, conversation_id=None):
        return cls.env["ai.odoo20.workspace"].with_user(user).with_company(company).create({
            "name": marker,
            "conversation_id": conversation_id or str(uuid.uuid4()),
            "prompt": marker + " prompt",
            "response": marker + " response",
            "state": "completed",
        })

    @contextmanager
    def _provider(self, answer=SAFE_ANSWER, error=None):
        provider = RecordingProvider(answer, error)
        with patch(WORKSPACE_CLASS + "._get_llm_provider", lambda workspace: provider):
            yield provider

    def _audit(self, user, action):
        return self.env["ai.odoo20.audit"].sudo().search([
            ("actor_id", "=", user.id), ("action", "=", action),
        ], order="id")
