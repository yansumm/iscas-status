"""Run with Python Playwright and Chromium installed."""
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from unittest.mock import patch
from build import build, history


def sample(hour, ids):
    return {"label": f"Last checked · 2027-01-05 {hour:02d}:00 UTC+8",
            "rows": [[str(pid), "3.1", "Poster"] for pid in ids]}


# 总数相同也可能有进出。空档后再次出现的记录只算恢复，不重复累计。
samples = [sample(7, [90001, 90002]), sample(8, [90001, 90002]),
           sample(10, [90001, 90003]), sample(11, [90001, 90002])]
summary = history(samples)
assert summary["cumulative"] == 3 and len(summary["events"]) == 2
latest, earlier = summary["events"]
assert earlier["start"].endswith("08:00") and earlier["end"].endswith("10:00")
assert (earlier["new"], earlier["missing"], earlier["visible"]) == (1, 1, 2)
assert (latest["new"], latest["returned"], latest["missing"]) == (0, 1, 1)
assert "90003" not in str(summary)

with TemporaryDirectory() as folder, sync_playwright() as pw:
    source = Path(folder) / "test.csv"
    output = Path(folder) / "test.html"
    source.write_text("paper_id,track_id,decision,extra\n90001,3.10,Accept as Poster,OMIT_ME\n")
    build(source, "Example", output)
    assert "OMIT_ME" not in output.read_text()
    timeline = Path(folder) / "timeline.html"
    with patch("build.published_snapshots", return_value=samples + [
            sample(12, [90001]), sample(13, [90001, 90003])]):
        build(source, sample(14, [])["label"], timeline, with_history=True)
    assert "OMIT_ME" not in timeline.read_text()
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
        page.click("#bars button:nth-child(3)")
        page.select_option("#format", "Poster")
        assert page.locator("#papers tbody .Poster").count() > 0
        page.fill("#query", "999999")
        assert "No matching" in page.inner_text("#papers tbody")
        page.click("#reset")
        page.click("#sort")
        assert page.inner_text("#papers tbody tr:first-child td:first-child") != "90001"
        page.goto(output.as_uri())
        assert page.locator("#history").is_hidden()
        page.fill("#query", "3.10")
        assert page.inner_text("#total") == "1" and "90001" in page.inner_text("#papers tbody")
        page.goto(timeline.as_uri())
        assert [page.inner_text("#" + k) for k in ("visible", "cumulative", "missing")] == ["1", "3", "2"]
        assert page.locator("#changes tr").count() == 4
        page.click("#expand")
        assert page.locator("#changes tr").count() == 5
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.fill("#query", "000000")
        assert "No matching" in page.inner_text("#papers tbody")
        assert page.locator("#changes tr").count() == 5
        page.click("#expand")
        assert page.locator("#changes tr").count() == 4
    assert not errors, errors
    browser.close()
print("Passed: snapshot, visibility history, filters, paging, sort, layout")
