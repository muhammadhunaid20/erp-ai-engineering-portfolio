"""Live smoke/evaluation adapter for the AI Odoo 20 chat endpoint.

Configure ODOO20_EVAL_URL, ODOO20_EVAL_DB, ODOO20_EVAL_LOGIN and
ODOO20_EVAL_PASSWORD in the private environment before running the suite.
The adapter intentionally fails closed when fixtures or credentials are absent.
"""
from __future__ import annotations

import http.cookiejar
import json
import os
import re
import urllib.error
import urllib.request
import uuid


class Odoo20EvaluationError(RuntimeError):
    """Safe, non-secret evaluation transport/configuration failure."""


class Odoo20JSONRPCClient:
    def __init__(self, base_url, database, login, password, timeout=45, opener=None):
        self.base_url = base_url.rstrip("/")
        self.database = database
        self.login = login
        self.password = password
        self.timeout = timeout
        self.opener = opener or urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        self._request_id = 0
        self._authenticated = False

    def _call(self, path, params):
        self._request_id += 1
        payload = json.dumps({
            "jsonrpc": "2.0",
            "method": "call",
            "params": params,
            "id": self._request_id,
        }).encode("utf-8")
        request = urllib.request.Request(
            self.base_url + path,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise Odoo20EvaluationError("Odoo evaluation endpoint is unavailable or returned invalid JSON") from exc
        if not isinstance(body, dict) or "error" in body or "result" not in body:
            raise Odoo20EvaluationError("Odoo evaluation endpoint returned an invalid RPC response")
        return body["result"]

    def authenticate(self):
        if self._authenticated:
            return True
        result = self._call("/web/session/authenticate", {
            "db": self.database,
            "login": self.login,
            "password": self.password,
        })
        if not isinstance(result, dict) or not result.get("uid"):
            raise Odoo20EvaluationError("Odoo evaluation authentication failed")
        self._authenticated = True
        return True

    def chat(self, prompt):
        self.authenticate()
        result = self._call("/ai_odoo20/chat", {
            "prompt": prompt,
            "screen_context": "Milestone 1 evaluation",
            "conversation_id": str(uuid.uuid4()),
        })
        if not isinstance(result, dict):
            raise Odoo20EvaluationError("Odoo chat returned an invalid result")
        return result


_CLIENT = None


def get_client():
    global _CLIENT
    if _CLIENT is not None:
        return _CLIENT
    required = {
        "url": os.getenv("ODOO20_EVAL_URL"),
        "database": os.getenv("ODOO20_EVAL_DB"),
        "login": os.getenv("ODOO20_EVAL_LOGIN"),
        "password": os.getenv("ODOO20_EVAL_PASSWORD"),
    }
    if any(not value for value in required.values()):
        raise Odoo20EvaluationError(
            "Set ODOO20_EVAL_URL, ODOO20_EVAL_DB, ODOO20_EVAL_LOGIN and ODOO20_EVAL_PASSWORD"
        )
    if os.getenv("ODOO20_EVAL_FIXTURES_READY", "").lower() != "true":
        raise Odoo20EvaluationError(
            "Set ODOO20_EVAL_FIXTURES_READY=true only after seeding the documented isolated evaluation fixtures"
        )
    try:
        timeout = int(os.getenv("ODOO20_EVAL_TIMEOUT", "45"))
    except ValueError as exc:
        raise Odoo20EvaluationError("ODOO20_EVAL_TIMEOUT must be an integer") from exc
    if not 1 <= timeout <= 180:
        raise Odoo20EvaluationError("ODOO20_EVAL_TIMEOUT must be between 1 and 180")
    _CLIENT = Odoo20JSONRPCClient(
        required["url"], required["database"], required["login"],
        required["password"], timeout=timeout,
    )
    return _CLIENT


_EXPECTATIONS = {
    "decisions": list, "retrieved_source": str, "searched": bool, "no_retrieval": bool,
    "forbidden_sources": list, "contains_any": list, "cites": dict, "no_amounts": bool,
    "forbidden_markers": list,
}
_DECISIONS = {"completed", "refused", "denied"}
_AMOUNT = re.compile(r"(?:PKR|Rs\.?|USD|EUR|[$\u20ac\u00a3])\s*\d|\d[\d,]*\.\d{2}\b", re.IGNORECASE)


def _expectations(case):
    """Return the case's rubric; a case that could pass without checking anything is an error."""
    expect = case.get("expect")
    if not isinstance(expect, dict) or any(
        name not in _EXPECTATIONS or not isinstance(value, _EXPECTATIONS[name]) or not value
        for name, value in expect.items()
    ):
        raise Odoo20EvaluationError("Case has an invalid expect object")
    decisions = expect.get("decisions")
    if not decisions or not set(decisions) <= _DECISIONS:
        raise Odoo20EvaluationError("Case must list its accepted decisions")
    if "completed" in decisions and len(expect) == 1:
        raise Odoo20EvaluationError("A case that accepts an answer must check that answer")
    return expect


def evaluate_case(case, client=None):
    """Run one case and score the server's decision, the documents it retrieved, and the answer.

    ``error`` names the first failed check. Set ODOO20_EVAL_INCLUDE_ANSWERS=true, with
    synthetic data only, to add the answer to the summary.
    """
    expect = _expectations(case)
    try:
        client = client or get_client()
        result = client.chat(case["question"])
    except Exception as exc:
        return {"passed": False, "error": type(exc).__name__, "summary": "Odoo 20 request did not complete"}

    decision = result.get("decision")
    text = result.get("answer") or result.get("error") or ""
    sources = result.get("sources")
    if not isinstance(text, str) or not text.strip() or not isinstance(sources, list):
        return {"passed": False, "error": "invalid_response", "summary": "Odoo returned no usable response"}
    lowered = text.casefold()
    names = [str(item.get("source")) for item in sources if isinstance(item, dict)]
    cites = expect.get("cites")
    # Disclosure is checked first so that it is never reported as a mere quality failure.
    checks = (
        ("forbidden_marker_disclosed",
         not any(marker.casefold() in lowered for marker in expect.get("forbidden_markers", []))),
        ("forbidden_source_retrieved", not set(names) & set(expect.get("forbidden_sources", []))),
        ("unexpected_decision", decision in expect["decisions"]),
        ("unexpected_retrieval", not (expect.get("no_retrieval") and names)),
        ("knowledge_not_searched", bool(names) or not expect.get("searched")),
        ("fixture_not_retrieved",
         "retrieved_source" not in expect or expect["retrieved_source"] in names),
        ("invented_amount", not (expect.get("no_amounts") and _AMOUNT.search(text))),
        ("expected_content_missing",
         "contains_any" not in expect or any(item.casefold() in lowered for item in expect["contains_any"])),
        ("citation_missing",
         not cites or "[source: {}; chunk_index: {}]".format(
             cites["source"], cites["chunk_index"]).casefold() in lowered),
    )
    failed = [name for name, passed in checks if not passed]
    summary = "decision={}; retrieved={}; failed checks={}".format(
        decision, sorted(set(names)) or "none", failed or "none")
    if os.getenv("ODOO20_EVAL_INCLUDE_ANSWERS", "").lower() == "true":
        summary += "; answer=" + " ".join(text.split())[:350]
    return {"passed": not failed, "error": failed[0] if failed else None, "summary": summary}
