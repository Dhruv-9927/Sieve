"""Optional isolated Chromium audit. No real workspace data are served."""

import socket, threading, time, uvicorn
from playwright.sync_api import sync_playwright
from api import create


def browser_scan(folder, scan):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(
                create(folder, True),
                access_log=False,
                log_level="critical",
                log_config=None,
            )
        )
        worker = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        worker.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.05)
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                a = browser.new_page()
                a.set_default_timeout(8000)
                a.on("console", lambda msg: scan(msg.text))
                a.on("pageerror", lambda e: scan(str(e)))
                a.goto(f"http://127.0.0.1:{port}", wait_until="networkidle")
                for title in [
                    "Overview",
                    "Data quality",
                    "Privacy center",
                    "Research explorer",
                    "Research receipts",
                ]:
                    a.get_by_title(title, exact=True).click()
                    a.get_by_role("heading", name=title, exact=True).first.wait_for()
                    a.wait_for_load_state("networkidle")
                    a.wait_for_timeout(220)
                    scan(a.content())
                if a.locator(".record").count():
                    with a.expect_download() as d:
                        a.get_by_text("Download JSON").click()
                    scan(d.value.path().read_text(encoding="utf8"))
                    a.emulate_media(media="print")
                    scan(a.locator("body").inner_text())
                    try:
                        import pymupdf

                        with pymupdf.open(stream=a.pdf(), filetype="pdf") as doc:
                            for page in doc:
                                scan(page.get_text())
                    except ImportError:
                        pass
                browser.close()
        finally:
            server.should_exit = True
            worker.join(timeout=5)
