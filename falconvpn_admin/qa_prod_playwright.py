"""Prod QA for pay method + plan column width."""
from __future__ import annotations

import re
import sys

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = "https://ashkanmasoumian.com/falcon"


def main() -> None:
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(25000)
        page.goto(f"{BASE}/login/")
        page.fill('input[name="username"]', "admin")
        page.fill('input[name="password"]', "Falcon-uWk-2XySp3w")
        page.click('button[type="submit"]')
        page.wait_for_url(re.compile(r".*/dashboard/?.*"), timeout=20000)
        print("OK login")

        page.goto(f"{BASE}/orders/")
        if page.locator(".data-table").count() < 1:
            errors.append("orders table missing")
        body = page.locator(".data-table tbody").inner_text()
        if "هنوز انتخاب نشده" in body:
            errors.append("old pending label still visible")
        methods = page.locator(".col-method .badge").all_inner_texts()
        print("methods:", methods[:10])
        if not any(m in {"کارت‌به‌کارت", "آنلاین", "کیف پول", "زرین‌پال"} for m in methods):
            # after backfill should have real methods
            errors.append("no resolved payment methods on prod")

        plan_th = page.locator(".data-table thead th.col-plan").first
        if plan_th.count():
            box = plan_th.bounding_box()
            print("plan width", box["width"] if box else None)
            if box and box["width"] > 280:
                errors.append(f"plan too wide {box['width']}")

        browser.close()
    if errors:
        print("FAILURES", errors)
        raise SystemExit(1)
    print("PROD QA PASSED")


if __name__ == "__main__":
    main()
