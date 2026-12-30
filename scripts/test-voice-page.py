from pathlib import Path

from playwright.sync_api import sync_playwright

page_path = Path(__file__).resolve().parents[1] / "runtime/voices/listen.html"
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True, args=["--mute-audio"])
    try:
        page = browser.new_page()
        page.set_default_timeout(6000)
        page.goto(page_path.as_uri())
        audio = page.locator("audio")
        assert audio.count() == 8
        for i in range(8):
            audio.nth(i).evaluate("a => a.play()")
            page.wait_for_function(
                "i => document.querySelectorAll('audio')[i].currentTime > 0.05", arg=i
            )
            assert (
                page.locator("audio").evaluate_all(
                    "aa => aa.filter(a=>!a.paused).length"
                )
                == 1
            )
        page.get_by_role("button", name="Shortlist Emma").click()
        page.get_by_role("button", name="Shortlist Lewis").click()
        page.locator("#filter").click()
        assert page.locator("article:visible").count() == 2
        page.get_by_role("button", name="Shortlist Lewis").click()
        assert audio.last.evaluate("a=>a.paused")
        page.locator("#filter").click()
        assert page.locator("article:visible").count() == 8
        audio.first.evaluate("a=>{a.currentTime=0;return a.play()}")
        page.wait_for_function("() => document.querySelector('audio').currentTime > 0.05")
        print("Eight playbacks, switching, shortlist and replay passed")
    finally:
        browser.close()

