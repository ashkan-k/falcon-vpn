"""QA for orders pay-method display + dense plan column."""
from __future__ import annotations

import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = "http://127.0.0.1:8000/falcon"
USER = "admin"
PASS = "Falcon-uWk-2XySp3w"


def main() -> None:
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(20000)

        page.goto(f"{BASE}/login/")
        page.fill('input[name="username"]', USER)
        page.fill('input[name="password"]', PASS)
        page.click('button[type="submit"]')
        page.wait_for_url(re.compile(r".*/dashboard/?.*"), timeout=15000)
        print("OK login")

        for name, path in [
            ("dashboard", "/dashboard/"),
            ("orders", "/orders/"),
            ("tickets", "/tickets/"),
            ("payments", "/payments/"),
            ("users", "/users/"),
        ]:
            resp = page.goto(f"{BASE}{path}", wait_until="domcontentloaded")
            status = resp.status if resp else 0
            if status >= 400 or "Exception Value" in page.content():
                errors.append(f"{name}:{status}")
            else:
                print("OK", name, status)

        page.goto(f"{BASE}/orders/")
        headers = page.locator(".data-table thead th").all_inner_texts()
        print("headers:", " | ".join(headers))
        if "روش" not in headers:
            errors.append("missing method col")

        body = page.locator(".data-table tbody").inner_text()
        if "هنوز انتخاب نشده" in body:
            errors.append("still showing هنوز انتخاب نشده")

        methods = page.locator(".col-method .badge").all_inner_texts()
        print("methods sample:", methods[:8])
        # اگر پرداخت ثبت شده باشد نباید همه نامشخص باشند
        if methods and any(m in {"کارت‌به‌کارت", "آنلاین", "کیف پول", "زرین‌پال"} for m in methods):
            print("OK resolved methods present")
        elif methods and all(m in {"نامشخص", "—", ""} for m in methods):
            print("OK all unknown locally (no payment rows)")

        # plan column should not be hugely wider than its text
        plan_th = page.locator(".data-table thead th.col-plan")
        amount_th = page.locator(".data-table thead th.col-amount")
        if plan_th.count() and amount_th.count():
            pb = plan_th.first.bounding_box()
            ab = amount_th.first.bounding_box()
            print("plan width", pb["width"] if pb else None, "amount width", ab["width"] if ab else None)
            if pb and pb["width"] > 280:
                errors.append(f"plan column still too wide: {pb['width']}")

        # CSS version bumped
        html = page.content()
        if "falcon-ui.css?v=11" not in html:
            errors.append("css v11 not loaded")

        browser.close()

    if errors:
        print("FAILURES:")
        for e in errors:
            print("-", e)
        raise SystemExit(1)
    print("ALL QA CHECKS PASSED")


if __name__ == "__main__":
    main()
