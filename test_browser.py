import os, subprocess, sys, time, socket, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

os.environ["ZANY_HOME"] = tempfile.mkdtemp()
from media import ff


def test_browser(tmp_path):
    src = tmp_path / "test.mp4"
    ff("-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=3", "-c:v", "libx264", src)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    p = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--port", str(port)],
        env={**os.environ, "ZANY_HOME": str(tmp_path / "jobs")},
    )
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page()
            for i in range(30):
                try:
                    page.goto(f"http://127.0.0.1:{port}")
                    break
                except Exception:
                    time.sleep(0.5)
            page.get_by_role("button", name="Settings").click()
            expect(page.get_by_text("Studio settings")).to_be_visible()
            expect(page.get_by_text("Highest available resolution and frame rate", exact=False)).to_be_visible()
            page.get_by_role("button", name="Add source").click()
            expect(page.get_by_text("Choose your source")).to_be_visible()
            page.get_by_label("Project workflow").select_option("review")
            page.get_by_placeholder("Paste", exact=False).fill(str(src))
            page.get_by_text("Add to queue", exact=False).click()
            expect(page.get_by_role("heading", name="Download queue")).to_be_visible()
            page.get_by_role("button", name="View project").click()
            page.get_by_role("button", name="Gameplay Review").click(timeout=45000)
            page.get_by_role("button", name="+1 frame").click()
            page.get_by_label("Round note").fill("Test duel")
            page.get_by_role("button", name="Log at playhead").click()
            expect(page.get_by_text("Test duel", exact=False)).to_be_visible()
            page.get_by_role("button", name="Clip this moment").click()
            player = page.locator("video").first
            expect(player).to_have_js_property("videoWidth", 640)
            assert "/original/" in player.evaluate("v => v.currentSrc")
            page.get_by_text("Caption at playhead", exact=False).click()
            page.get_by_role("button", name="Long-form Video").click()
            page.get_by_role("button", name="Export long-form video").click()
            output = tmp_path / "jobs"
            for i in range(90):
                if list(output.glob("*/Metadata/channel.json")):
                    break
                page.wait_for_timeout(500)
            assert list(output.glob("*/Long_Videos/*.mp4")), page.locator(
                "body"
            ).inner_text()
            assert not list(output.glob("*/Shorts/*.mp4"))
            page.get_by_role("button", name="Clipping", exact=True).click()
            page.get_by_role("button", name="Export clips").click()
            for _ in range(90):
                if list(output.glob("*/Reels/*.mp4")):
                    break
                page.wait_for_timeout(500)
            assert list(output.glob("*/Reels/*.mp4"))
            page.get_by_role("button", name="Downloads").click()
            page.once("dialog", lambda dialog: dialog.accept())
            page.get_by_role("button", name="Remove project").click()
            expect(page.get_by_role("button", name="View project")).to_have_count(0)
            assert src.exists() and list(output.glob("*/Long_Videos/*.mp4"))
            browser.close()
    finally:
        p.terminate()
        p.wait()
