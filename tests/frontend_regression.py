"""Reusable Playwright checks consolidated from the browser-tool frontend review.

Run with REACT_APP_BACKEND_URL exported from frontend/.env.
Requires Playwright and its Chromium browser. No backend or database is used.
"""
import asyncio
import os
from playwright.async_api import async_playwright


async def run():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        page = await browser.new_page(viewport={"width": 1920, "height": 1080})
        await page.goto(os.environ["REACT_APP_BACKEND_URL"])
        try:
            await page.get_by_test_id("stat-total-vehicles").wait_for()
            await page.wait_for_timeout(2000)
            for key, value in [("total-vehicles", "24,892"), ("total-violations", "342"),
                               ("high-risk-incidents", "28"), ("road-risk-level", "moderate")]:
                assert value in (await page.get_by_test_id("stat-" + key).inner_text()).lower()
            assert await page.locator(".recharts-pie-sector").count() == 5
            assert await page.locator(".recharts-line-curve").count() == 2
            print("PASS overview metrics and charts")
            await page.get_by_test_id("nav-violations").click(force=True)
            for query, incident in [("dl-04", "INC-8092"), ("inc-8062", "INC-8062")]:
                await page.get_by_test_id("violation-search-input").fill(query)
                assert await page.locator('[data-testid^="violation-row-"]').count() == 1
                assert await page.get_by_test_id("violation-row-" + incident).is_visible()
                await page.get_by_test_id("clear-violation-filters").click(force=True)
            for field, value, count in [("type", "Lane departure", 3),
                                        ("severity", "Critical", 3), ("status", "Resolved", 4)]:
                await page.get_by_test_id("violation-" + field + "-filter").select_option(label=value)
                assert await page.locator('[data-testid^="violation-row-"]').count() == count
                await page.get_by_test_id("clear-violation-filters").click(force=True)
                assert await page.locator('[data-testid^="violation-row-"]').count() == 12
            print("PASS searches and filters")
        except Exception as exc:
            print("FAIL core frontend checks", repr(exc))
        await page.set_viewport_size({"width": 390, "height": 844})
        try:
            await page.get_by_test_id("violation-search-input").fill("INC-8092")
            await page.get_by_test_id("inspect-INC-8092").click(force=True)
            await page.wait_for_timeout(500)
            unobstructed = await page.get_by_test_id("close-incident-modal").evaluate("""el => {
                const r=el.getBoundingClientRect();
                return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));
            }""")
            assert unobstructed, "Modal close button is covered by sticky topbar"
            await page.get_by_test_id("close-incident-modal").click(force=True)
            assert await page.get_by_test_id("incident-details-modal").count() == 0
            print("PASS mobile incident close")
        except Exception as exc:
            print("FAIL mobile incident close", repr(exc))
        await page.goto(os.environ["REACT_APP_BACKEND_URL"])
        try:
            await page.get_by_test_id("mobile-nav-open").click(force=True)
            await page.wait_for_timeout(400)
            await page.get_by_test_id("nav-live-monitoring").click(force=True)
            await page.wait_for_timeout(400)
            for camera in ["01", "02", "03"]:
                assert await page.get_by_test_id("camera-select-cam-" + camera).is_visible(), camera
            print("PASS mobile camera choices")
        except Exception as exc:
            print("FAIL mobile camera choices", repr(exc))
        error_text = await page.evaluate("""() => {
            const errorElements = Array.from(document.querySelectorAll('.error, [class*="error"], [id*="error"]'));
            return errorElements.map(el => el.textContent).join(", ");
        }""")
        print(f"Found error message: {error_text}" if error_text else "No error messages found on the page")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(run())