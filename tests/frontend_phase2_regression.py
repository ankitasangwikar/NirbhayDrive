"""Phase 2 Playwright regression checks (Risk Analytics, Safety Alerts, Incident Reports, Safety Intervention).

Run: REACT_APP_BACKEND_URL=<url> python /app/tests/frontend_phase2_regression.py
Frontend-only app; all data mocked. No backend/database used.
"""
import asyncio
import os
from playwright.async_api import async_playwright

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
HOOK = """() => { window.__csv=[]; window.__print=0; window.print=()=>{window.__print++};
 const o=URL.createObjectURL; URL.createObjectURL=(b)=>{ b.text().then(t=>window.__csv.push(t)); return o(b); }; }"""


async def check(name, coro):
    try:
        await coro
        print("PASS", name)
    except Exception as exc:  # noqa: BLE001
        print("FAIL", name, repr(exc))


async def risk(page):
    t = page.get_by_test_id
    await page.goto(BASE + "/risk-analytics")
    await t("overall-risk-panel").wait_for()
    gauge = page.locator('[data-testid="overall-risk-panel"] svg.gauge text').first
    for rng, score, total in [("24h", "58", "342"), ("7d", "55", "2,189"), ("30d", "53", "8,721")]:
        await t("risk-range-" + rng).click()
        await page.wait_for_timeout(300)
        assert await gauge.text_content() == score
        assert total in await t("risk-range-label").inner_text()
    await t("risk-range-24h").click()
    assert (await t("overall-risk-level").inner_text()).lower() == "medium"
    await t("risk-sort-risk").click()
    first = await page.locator('[data-testid^="risk-location-"]').first.get_attribute("data-testid")
    assert first == "risk-location-freight-corridor"


async def alerts(page):
    t = page.get_by_test_id
    await page.goto(BASE + "/safety-alerts")
    await t("alert-list").wait_for()
    assert await page.locator('[data-testid^="alert-card-"]').count() == 12
    assert await t("unread-alert-count").inner_text() == "8"
    await t("alert-mark-read-ALT-104").click()
    assert (await t("alert-read-state-ALT-104").inner_text()).lower() == "read"
    assert await t("notification-count").inner_text() == "7"
    await t("alert-dismiss-ALT-105").click()
    assert await t("alert-card-ALT-105").count() == 0
    assert await t("restore-dismissed-button").is_visible()
    await t("alert-details-ALT-103").click()
    await page.keyboard.press("Escape")
    assert await t("alert-details-modal").count() == 0
    await t("alert-details-ALT-104").click()
    await t("alert-open-incident-link").click()
    await page.wait_for_url("**/incident-reports?incident=INC-8092")
    assert await t("incident-report-modal").count() == 1


async def reports(page):
    t = page.get_by_test_id
    await page.goto(BASE + "/incident-reports")
    await t("incident-report-table").wait_for()
    await page.evaluate(HOOK)
    await t("report-severity-filter").select_option(label="Critical")
    await t("export-csv-button").click()
    await page.wait_for_timeout(500)
    lines = (await page.evaluate("window.__csv"))[-1].split("\n")
    assert len(lines) == 4 and lines[0].startswith('"Incident ID"')
    await t("report-open-INC-8087").click()
    await t("print-report-button").click()
    assert await page.evaluate("window.__print") == 1
    await t("close-report-modal").click()
    assert await t("incident-report-modal").count() == 0


async def intervention(page):
    t = page.get_by_test_id
    await page.goto(BASE + "/safety-intervention")
    await t("before-after-comparison").wait_for()
    assert await t("after-risk-score").inner_text() == "48/100"
    assert await t("risk-improvement-percent").inner_text() == "41%"
    await t("scenario-markings").click()
    assert await t("after-risk-score").inner_text() == "71/100"
    assert await t("after-lane-changes").inner_text() == "19"
    await t("scenario-baseline").click()
    assert await t("no-intervention-note").is_visible()


async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})
        for name, fn in [("risk analytics", risk), ("safety alerts", alerts),
                         ("incident reports", reports), ("safety intervention", intervention)]:
            await check(name, fn(page))
        await browser.close()


if __name__ == "__main__":
    asyncio.run(run())
