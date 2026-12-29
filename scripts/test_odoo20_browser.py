#!/usr/bin/env python3
"""Non-destructive browser smoke test for the AI Odoo 20 floating assistant.

Install with:
  python -m pip install playwright
  python -m playwright install chromium

Set ODOO20_BROWSER_URL, ODOO20_BROWSER_LOGIN and ODOO20_BROWSER_PASSWORD.
Optional ODOO20_BROWSER_PATHS is a comma-separated list of backend paths
(default: /web). The script never sends a chat message or changes ERP records.
"""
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
            print("Checked desktop and 375px mobile viewport; no chat message or ERP mutation was performed.")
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
