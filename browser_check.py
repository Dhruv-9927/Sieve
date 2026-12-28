from playwright.sync_api import sync_playwright


def check(url="http://127.0.0.1:8787/"):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in [1366, 390]:
            a = browser.new_page(viewport=dict(width=width, height=768))
            errors = []
            charts = []
            a.on(
                "request",
                lambda req: (
                    charts.append(req.url)
                    if req.url.endswith("/api/sensitivity")
                    else None
                ),
            )
            a.on("pageerror", lambda e: errors.append(str(e)))
            a.goto(url, wait_until="networkidle")
            mode = a.request.get(url.rstrip("/") + "/api/overview").json()["strict"]
            label = "Strict privacy" if mode else "Standard privacy"
            a.locator("nav").get_by_role("button", name=label).click()
            a.get_by_text(label.split()[0] + " mode", exact=False).first.wait_for(
                timeout=4000
            )
            for page in [
                "Data quality",
                "Privacy center",
                "Assurance lab",
                "Research receipts",
                "Activity",
                "Settings",
                "Research explorer",
                "Overview",
            ]:
                if width < 800:
                    a.get_by_label("Toggle navigation").click()
                a.locator("aside").get_by_title(page).click()
                a.locator("h1").get_by_text(page).wait_for(timeout=3000)
                a.wait_for_timeout(300)
                assert a.evaluate("document.documentElement.scrollWidth") <= width, page
                if page == "Overview":
                    a.locator(".dial b").wait_for()
                    with a.expect_download() as summary:
                        a.get_by_text("Export summary").click()
                    assert summary.value.suggested_filename.endswith(".json")
                if page == "Data quality":
                    a.locator(".rule-book summary").first.click()
                    assert a.locator(".rule-book details").first.evaluate("d=>d.open")
                if page == "Settings":
                    density = a.get_by_label("Compact table rows")
                    density.check()
                    assert a.locator("body.dense").count() == 1
                    density.uncheck()
                if page == "Activity":
                    row = a.locator(".record").last
                    if row.count():
                        receipt = row.locator("small").inner_text().split(" · ")[-1]
                        row.click()
                        a.locator(".receipt h2").filter(has_text=receipt).wait_for(
                            timeout=4000
                        )
                if page == "Assurance lab":
                    a.get_by_text("Run safety tests").click()
                    a.get_by_text("Run safety tests").wait_for(timeout=15000)
                    assert a.get_by_text("Canary identifier scan").is_visible()
                if page == "Privacy center":
                    a.get_by_text("Individual request").click()
                    a.get_by_text("Request rejected").wait_for(timeout=3000)
                if page == "Research explorer":
                    run = a.get_by_role("button", name="Run query", exact=True)
                    run.wait_for()
                    for scroll in (0, 470):
                        a.evaluate("y => window.scrollTo(0,y)", scroll)
                        assert run.evaluate("""el => {
                            const b = el.getBoundingClientRect();
                            return b.top >= 0 && b.bottom <= innerHeight &&
                              el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2))
                        }"""), (width, scroll)
                    assert not charts
                    a.get_by_text("Compare primary HbA1c thresholds").click()
                    a.locator(".recharts-wrapper").wait_for(timeout=5000)
                    assert len(charts) == 1
                    a.get_by_text("Run query").click()
                    a.get_by_text("Run query").wait_for(timeout=3000)
                    with a.expect_download() as d:
                        a.get_by_text("Receipt", exact=True).click()
                    assert d.value.suggested_filename.endswith(".json")
            assert not errors, errors
            print(width, "passed")


if __name__ == "__main__":
    check()
