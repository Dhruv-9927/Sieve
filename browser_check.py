from playwright.sync_api import sync_playwright


def check(url="http://127.0.0.1:8787/"):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in [1440, 390]:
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
            a = browser.new_page(viewport=dict(width=width, height=960))
            a.on("pageerror", lambda e: errors.append(str(e)))
            a.goto(url, wait_until="networkidle")
            for page in [
                "Data quality",
                "Privacy center",
                "Assurance lab",
                "Research receipts",
                "Activity",
                "Settings",
                "Research assistant",
                "Simulation lab",
                "Research explorer",
                "Overview",
            ]:
                if width < 800:
                    a.get_by_label("Toggle navigation").click()
                a.locator("aside").get_by_title(page).click()
                a.locator("h1").get_by_text(page).wait_for(timeout=3000)
                a.wait_for_timeout(300)
                assert a.evaluate("document.documentElement.scrollWidth") <= width, page
                if page == "Simulation lab":
                    a.get_by_text("Try a same-day result").click()
                    a.get_by_text("Excluded", exact=True).wait_for(timeout=4000)
                    a.get_by_text("Hospital feed & predictions").click()
                    a.get_by_text("Send mock FHIR observation").click(timeout=5000)
                    a.get_by_text("Synthetic adapter", exact=True).wait_for(
                        timeout=5000
                    )
                if page == "Research assistant":
                    a.get_by_text("How many patients qualified?", exact=True).click()
                    a.get_by_text("distinct patients", exact=False).first.wait_for(
                        timeout=8000
                    )
                if page == "Assurance lab":
                    a.get_by_text("Run safety tests").click()
                    a.get_by_text("Run safety tests").wait_for(timeout=15000)
                    assert a.get_by_text("Canary identifier scan").is_visible()
                if page == "Privacy center":
                    a.get_by_text("Individual request").click()
                    a.get_by_text("Request rejected").wait_for(timeout=3000)
                if page == "Research explorer":
                    assert not charts
                    a.get_by_text("Run query").click()
                    a.get_by_text("Run query").wait_for(timeout=3000)
                    with a.expect_download() as d:
                        a.get_by_text("Receipt", exact=True).click()
                    assert d.value.suggested_filename.endswith(".json")
            assert not errors, errors
            print(width, "passed")


if __name__ == "__main__":
    check()
