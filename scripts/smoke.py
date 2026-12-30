"""Run against a release build with disposable storage and Chrome's fake device."""

import os
import tempfile
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import uvicorn
from app.main import create_app
from playwright.sync_api import sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def exercise(page, api):
    page.set_default_timeout(6500)
    blocked = []

    def intercept(route):
        if route.request.url.startswith(
            ("http://localhost:5173/", "http://127.0.0.1:8000/", "blob:", "data:")
        ):
            route.continue_()
        else:
            blocked.append(True)
            route.abort()

    page.route("**/*", intercept)
    page.on("pageerror", lambda e: print("Browser error", e.name))
    page.on(
        "response",
        lambda r: print(r.status, r.url.split("?")[0]) if ":8000/" in r.url else None,
    )
    page.goto("http://localhost:5173")
    page.locator("flt-semantics-placeholder").evaluate("e=>e.click()")

    def button(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    button("Choose a song")
    for label, value in [
        ("Session token", api.state.token),
        ("Project name", "Test"),
        ("Song title", "Fixture"),
        ("Artist", "Example"),
    ]:
        page.get_by_role("textbox", name=label).click()
        page.wait_for_timeout(250)
        page.keyboard.insert_text(value)
        page.wait_for_timeout(130)
    for voice in ("Lily","Lewis"):
        with page.expect_response(lambda r: "/presenters/" in r.url) as sample:
            button("Hear "+voice)
        assert sample.value.status==200
    page.get_by_role("radio").last.click()
    page.get_by_role("checkbox").click()
    button("Save song")
    page.wait_for_timeout(500)
    snap = page.locator("body").aria_snapshot()
    print(
        "required",
        snap.count("Required"),
        "failed",
        "Could not save" in snap,
        "blocked",
        len(blocked),
        flush=True,
    )
    button("Start interview")
    with page.expect_response(lambda r: "/presenters/bm_lewis/1" in r.url) as question:
        button("Hear Lewis ask the question")
    assert question.value.status==200
    button("Pause and discard draft")
    button("Resume")
    for i in range(3):
        button("Record answer")
        button("Record")
        page.wait_for_timeout(1600)
        button("Stop")
        button("Play")
        button("Use recording")
        button("Confirm answer")
        page.wait_for_timeout(700)
    button("Review programme")
    button("Play clip 1")
    button("Approve listed clips and questions")
    button("Render private preview")
    button("Play private preview")
    page.wait_for_timeout(500)
    button("Back")
    button("Withdraw consent and delete project")
    button("Delete permanently")
    button_ready = page.get_by_role("button", name="Choose a song")
    button_ready.wait_for()
    with api.state.store.transaction() as db:
        assert db.execute("SELECT count(*) FROM projects").fetchone()[0] == 0
    print("PASS full browser workflow")
    assert not blocked


def main():
    root = Path(__file__).resolve().parents[1]
    with (
        tempfile.TemporaryDirectory() as folder,
        ThreadingHTTPServer(
            ("127.0.0.1", 5173), partial(Quiet, directory=str(root / "app/build/web"))
        ) as http,
    ):
        os.environ["DATA_DIR"] = folder
        api = create_app()
        server = uvicorn.Server(
            uvicorn.Config(
                api,
                host="127.0.0.1",
                port=8000,
                access_log=False,
                proxy_headers=False,
                log_level="error",
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        threading.Thread(target=http.serve_forever, daemon=True).start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            assert server.started
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    channel="chrome",
                    headless=True,
                    args=[
                        "--use-fake-device-for-media-stream",
                        "--use-fake-ui-for-media-stream",
                        "--mute-audio",
                        "--disable-background-networking",
                    ],
                )
                try:
                    exercise(
                        browser.new_page(viewport={"width": 1250, "height": 1050}), api
                    )
                finally:
                    browser.close()
        finally:
            http.shutdown()
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    main()
