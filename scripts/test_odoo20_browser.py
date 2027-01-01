#!/usr/bin/env python3
"""Non-destructive browser smoke test for the AI Odoo 20 floating assistant.

Install with:
  python -m pip install playwright
  python -m playwright install chromium

Set ODOO20_BROWSER_URL, ODOO20_BROWSER_LOGIN and ODOO20_BROWSER_PASSWORD.
Optional ODOO20_BROWSER_PATHS is a comma-separated list of backend paths
(default: /web). Every internal user may also open this list and form view:
  /odoo/action-ai_odoo20.action_ai_odoo20_workspace
  /odoo/action-ai_odoo20.action_ai_odoo20_workspace/new
Add a report path the test user may open to cover reports.
Optional ODOO20_BROWSER_SWITCH_COMPANY is the ID of another company allowed for the
user; the script then checks that the assistant follows the company switcher.

Chat states are checked against responses intercepted in the browser, so the script
never sends a chat message to Odoo or a provider and never changes ERP records.
"""
import json
import os
import sys
from urllib.parse import urlencode, urljoin, urlparse

def required(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError("Missing required environment variable: " + name)
    return value


def backend_urls(base_url):
    origin = urlparse(base_url)
    if origin.scheme not in {"http", "https"} or not origin.netloc:
        raise RuntimeError("ODOO20_BROWSER_URL must be an http(s) URL")
    paths = [
        item.strip()
        for item in os.getenv("ODOO20_BROWSER_PATHS", "/web").split(",")
        if item.strip()
    ]
    urls = []
    for path in paths:
        target = urljoin(base_url.rstrip("/") + "/", path.lstrip("/"))
        parsed = urlparse(target)
        if (parsed.scheme, parsed.netloc) != (origin.scheme, origin.netloc):
            raise RuntimeError("Backend paths must stay on the configured Odoo origin")
        urls.append(target)
    return urls


def assert_visible(locator, description):
    # Owl updates the DOM asynchronously after click/state changes. Wait for
    # the expected state instead of sampling visibility in the same tick.
    try:
        locator.wait_for(state="visible", timeout=10000)
    except Exception as exc:
        raise AssertionError(description + " is not visible") from exc


def assert_hidden(locator, description):
    # A keyboard event updates Owl state asynchronously. Waiting for the
    # corresponding DOM transition avoids a false failure on the same tick.
    try:
        locator.wait_for(state="hidden", timeout=10000)
    except Exception as exc:
        raise AssertionError(description + " is still visible") from exc


def rpc_result(route, result):
    route.fulfill(json={"jsonrpc": "2.0", "id": 0, "result": result})


def check_chat_states(page):
    """Loading, answer, empty, error, history failure and hostile content, without a server call."""
    pending = []
    page.route("**/ai_odoo20/chat", pending.append)
    composer = page.get_by_role("textbox", name="Message the AI assistant")
    log = page.get_by_role("log")

    def send(text):
        composer.fill(text)
        composer.press("Enter")
        assert_visible(log.get_by_text("Thinking"), "Loading indicator")
        for _ in range(100):
            if pending:
                return pending.pop()
            page.wait_for_timeout(50)
        raise AssertionError("The assistant did not send the message")

    send_button = page.get_by_role("button", name="Send message")
    if not send_button.is_disabled():
        raise AssertionError("An empty message can be sent")

    request = send("Synthetic question")
    companies = json.loads(request.request.post_data)["params"].get("allowed_company_ids")
    if not companies or not all(isinstance(company, int) for company in companies):
        raise AssertionError("The assistant did not send the active companies")
    composer.fill("second message")
    if not send_button.is_disabled():
        raise AssertionError("A second message can be sent while one is pending")
    rpc_result(request, {
        "answer": "<img src=x onerror=window.aiInjected=1> synthetic answer",
        "conversation_id": "00000000-0000-4000-8000-000000000000",
        "sources": [{"source": "synthetic-policy.md", "chunk_index": 0, "similarity": 0.9}],
    })
    assert_visible(log.get_by_text("synthetic answer"), "Assistant answer")
    assert_visible(log.get_by_text("synthetic-policy.md"), "Searched document")
    assert_hidden(log.get_by_text("Thinking"), "Loading indicator after the answer")
    if page.evaluate("window.aiInjected") or log.locator("img").count():
        raise AssertionError("Assistant output was rendered as HTML")

    rpc_result(send("Empty response"), {})
    assert_visible(log.get_by_text("returned an empty response"), "Empty-response message")
    rpc_result(send("Safe error"), {"error": "Synthetic safe error."})
    assert_visible(log.get_by_text("Synthetic safe error."), "Server-side error message")
    send("Transport failure").abort()
    assert_visible(log.get_by_text("AI assistant is temporarily unavailable"), "Transport error message")
    page.unroute("**/ai_odoo20/chat")

    page.route("**/ai_odoo20/conversations", lambda route: rpc_result(route, {"error": "x"}))
    page.get_by_role("button", name="Show recent conversations").click()
    assert_visible(page.get_by_text("Recent conversations could not be loaded"), "History error message")
    page.unroute("**/ai_odoo20/conversations")
    page.keyboard.press("Escape")
    return companies


def check_focus_is_kept(page):
    """A view that finishes loading late must not take the keyboard from a user who just opened
    the assistant, but a user can still leave the assistant by clicking elsewhere."""
    composer = page.get_by_role("textbox", name="Message the AI assistant")
    # Opening is asynchronous; the guard starts when the assistant has taken the focus.
    page.wait_for_function("document.activeElement?.getAttribute('aria-label') === 'Message the AI assistant'")
    # Checked in the same task: a key pressed before the focus returns would go to the other view.
    kept = page.evaluate("""() => {
        const field = document.createElement("input");
        field.id = "ai_focus_probe";
        field.style.cssText = "position:fixed;top:0;left:0;z-index:99999";
        document.body.append(field);
        field.focus();
        return document.activeElement.getAttribute("aria-label") === "Message the AI assistant";
    }""")
    if not kept:
        raise AssertionError("Another view held the keyboard focus for a moment")
    page.wait_for_timeout(200)
    if not composer.evaluate("(element) => document.activeElement === element"):
        raise AssertionError("Another view took the keyboard focus from the assistant")
    page.locator("#ai_focus_probe").click()
    page.wait_for_timeout(200)
    if page.evaluate("document.activeElement.id") != "ai_focus_probe":
        raise AssertionError("The assistant does not let the user move the focus elsewhere")
    page.evaluate("document.getElementById('ai_focus_probe').remove()")
    composer.click()


def main():
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install Playwright and Chromium using the instructions in this script") from exc

    base_url = required("ODOO20_BROWSER_URL").rstrip("/")
    login = required("ODOO20_BROWSER_LOGIN")
    password = required("ODOO20_BROWSER_PASSWORD")
    database = os.getenv("ODOO20_BROWSER_DB", "").strip()
    login_url = base_url + "/web/login"
    if database:
        login_url += "?" + urlencode({"db": database})
    urls = backend_urls(base_url)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1365, "height": 900})
        page.set_default_timeout(30000)
        page_errors = []
        console_errors = []
        stage = "initializing browser"
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.on(
            "console",
            lambda message: console_errors.append(message.text)
            if message.type == "error" else None,
        )
        try:
            stage = "opening login page"
            page.goto(login_url, wait_until="domcontentloaded")
            stage = "authenticating browser user"
            # Select the actual authentication form, not the database
            # create/restore forms rendered on Odoo's database selector.
            auth_form = page.locator('form[action="/web/login"]')
            if auth_form.count() != 1:
                raise AssertionError(
                    "Expected exactly one Odoo authentication form "
                    "(form[action='/web/login']); found {}. "
                    "Current URL={!r}; set ODOO20_BROWSER_DB if Odoo redirected "
                    "to database selection.".format(auth_form.count(), page.url)
                )
            auth_form.locator('input[name="login"]').fill(login)
            auth_form.locator('input[name="password"]').fill(password)
            auth_form.locator('button[type="submit"]').click()
            page.wait_for_load_state("domcontentloaded")
            for url in urls:
                stage = "opening backend path " + url
                page.goto(url, wait_until="domcontentloaded")
                stage = "waiting for Odoo backend shell at " + url
                page.wait_for_selector(".o_web_client", timeout=30000)
                # A view that finishes loading late takes the keyboard focus, as it would for a user.
                page.wait_for_selector(".o_action_manager > *", state="attached", timeout=30000)
                page.wait_for_timeout(1500)
                stage = "checking floating assistant launcher at " + url
                launcher = page.get_by_role("button", name="Open AI assistant")
                if launcher.count() != 1:
                    raise AssertionError(
                        "Floating assistant launcher missing on {}. "
                        "URL={!r}; page errors={!r}; console errors={!r}".format(
                            url, page.url, page_errors[-10:], console_errors[-20:]
                        )
                    )
                assert_visible(launcher, "Floating assistant launcher")
                launcher.click()
                dialog = page.get_by_role("dialog", name="AI Assistant")
                assert_visible(dialog, "Assistant dialog")
                composer = page.get_by_role("textbox", name="Message the AI assistant")
                assert_visible(composer, "Accessible message composer")
                if not composer.evaluate("(element) => document.activeElement === element"):
                    raise AssertionError("Opening the assistant did not move keyboard focus to the composer")
                assert_visible(page.get_by_role("log"), "Accessible conversation log")
                page.get_by_role("button", name="Show recent conversations").click()
                history = page.get_by_role("region", name="Recent conversations")
                assert_visible(history, "Conversation history panel")
                page.keyboard.press("Escape")
                assert_hidden(history, "Escape did not close the conversation history panel")
                if not dialog.is_visible():
                    raise AssertionError("Closing conversation history also closed the assistant dialog")
                if page.get_by_role("button", name="Close AI assistant").count() != 1:
                    raise AssertionError("Assistant close control is missing or ambiguous")
                page.keyboard.press("Escape")
                assert_hidden(dialog, "Escape did not close the assistant dialog")
                page.wait_for_function("document.activeElement?.getAttribute('aria-label') === 'Open AI assistant'")

            stage = "checking that the assistant keeps the keyboard focus"
            page.get_by_role("button", name="Open AI assistant").click()
            check_focus_is_kept(page)
            stage = "checking chat states"
            check_chat_states(page)
            switch_company = os.getenv("ODOO20_BROWSER_SWITCH_COMPANY", "").strip()
            if switch_company:
                stage = "checking the company switcher"
                page.context.add_cookies([{"name": "cids", "value": switch_company, "url": base_url}])
                page.goto(urls[0], wait_until="domcontentloaded")
                page.get_by_role("button", name="Open AI assistant").click()
                if check_chat_states(page) != [int(switch_company)]:
                    raise AssertionError("The assistant did not follow the selected company")

            # Repeat the essential layout and keyboard checks at a narrow viewport.
            stage = "opening mobile backend path " + urls[0]
            page.set_viewport_size({"width": 375, "height": 812})
            page.goto(urls[0], wait_until="domcontentloaded")
            launcher = page.get_by_role("button", name="Open AI assistant")
            assert_visible(launcher, "Mobile floating assistant launcher")
            launcher.click()
            dialog = page.get_by_role("dialog", name="AI Assistant")
            assert_visible(dialog, "Mobile assistant dialog")
            mobile_composer = page.get_by_role("textbox", name="Message the AI assistant")
            if not mobile_composer.evaluate("(element) => document.activeElement === element"):
                raise AssertionError("Mobile assistant did not move keyboard focus to the composer")
            bounds = dialog.bounding_box()
            viewport = page.evaluate("({width: innerWidth, height: innerHeight})")
            if not bounds:
                raise AssertionError("Mobile assistant dialog has no layout box")
            if bounds["x"] < 0 or bounds["y"] < 0:
                raise AssertionError("Mobile assistant dialog extends beyond the top/left viewport edge")
            if bounds["x"] + bounds["width"] > viewport["width"] + 1:
                raise AssertionError("Mobile assistant dialog overflows the viewport width")
            page.keyboard.press("Escape")
            assert_hidden(dialog, "Escape did not close the mobile assistant dialog")
            page.wait_for_function("document.activeElement?.getAttribute('aria-label') === 'Open AI assistant'")
            print("PASS: AI Odoo 20 floating assistant browser smoke checks completed.")
            print("Checked backend paths: " + ", ".join(os.getenv("ODOO20_BROWSER_PATHS", "/web").split(",")))
            print("Checked desktop and 375px mobile viewport; chat states used intercepted responses; no ERP mutation was performed.")
        except AssertionError as exc:
            raise AssertionError("{} (while {}; focus on {})".format(
                exc, stage, page.evaluate("document.activeElement?.outerHTML.slice(0, 160)"))) from exc
        except PlaywrightTimeoutError as exc:
            try:
                body_text = page.locator("body").inner_text(timeout=2000)[:1200]
            except Exception:
                body_text = "<body text unavailable>"
            raise RuntimeError(
                "Timed out during {!r}. URL={!r}; title={!r}; login_form={!r}; "
                "backend_shell={!r}; assistant_launcher_count={!r}; body={!r}; "
                "page_errors={!r}; console_errors={!r}".format(
                    stage, page.url, page.title(),
                    page.locator('input[name="login"]').count(),
                    page.locator(".o_web_client").count(),
                    page.get_by_role("button", name="Open AI assistant").count(),
                    body_text, page_errors[-10:], console_errors[-20:]
                )
            ) from exc
        finally:
            browser.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("BROWSER TEST FAILED: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
