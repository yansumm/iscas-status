"""Run with Python Playwright and Chromium installed."""
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from build import build

with TemporaryDirectory() as folder, sync_playwright() as pw:
    source = Path(folder) / "test.csv"
    output = Path(folder) / "test.html"
    source.write_text("paper_id,track_id,decision,extra\n90001,12.10,Accept as Poster,OMIT_ME\n")
    build(source, "Example", output)
    assert "OMIT_ME" not in output.read_text()
    browser = pw.chromium.launch()
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    for width in (360, 728, 1280):
        page.set_viewport_size(dict(width=width, height=850))
        page.goto(Path("index.html").resolve().as_uri())
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        star = page.get_by_role("link", name="Star on GitHub")
        assert star.is_visible()
        assert star.get_attribute("href") == "https://github.com/yansumm/iscas-status"
        assert star.get_attribute("target") == "_blank"
        assert page.locator("#bars button").count() == 17
        page.click("#next")
        assert page.inner_text("#range").startswith("9")
        page.click("#bars button:nth-child(12)")
        page.select_option("#format", "Poster")
        assert page.locator("tbody .Poster").count() > 0
        page.fill("#query", "999999")
        assert "No matching" in page.inner_text("tbody")
        page.click("#reset")
        page.click("#sort")
        assert page.inner_text("tbody tr:first-child td:first-child") != "90001"
        page.goto(output.as_uri())
        page.fill("#query", "12.10")
        assert page.inner_text("#total") == "1" and "90001" in page.inner_text("tbody")
    assert not errors, errors
    browser.close()
print("Passed: snapshot, filters, paging, sort, layout")
