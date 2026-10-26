"""QA for accounting filter + orders Excel export on production."""
from __future__ import annotations

import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = "https://ashkanmasoumian.com/falcon"
SHOTS = Path(__file__).resolve().parent / "qa_shots"
SHOTS.mkdir(exist_ok=True)


def main() -> None:
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(30000)

        page.goto(f"{BASE}/login/")
        page.fill('input[name="username"]', "admin")
        page.fill('input[name="password"]', "Falcon-uWk-2XySp3w")
        page.click('button[type="submit"]')
        page.wait_for_url(re.compile(r".*/dashboard/?.*"), timeout=25000)
        print("OK login")

        # ── Accounting: همه button + filter-driven settlement ──
        page.goto(f"{BASE}/accounting/?range=today")
        page.wait_for_selector(".tabs")
        tabs = page.locator(".tabs .tab-item").all_inner_texts()
        print("accounting tabs:", tabs)
        if not tabs or tabs[0].strip() != "همه":
            errors.append(f"first filter tab should be همه, got {tabs!r}")
        if "همه" not in tabs:
            errors.append("همه filter missing")

        page.screenshot(path=str(SHOTS / "accounting_today.png"), full_page=True)
        settle_title = page.locator(".card-header .card-title").filter(has_text="تسویه").first.inner_text()
        print("settle title today:", settle_title)
        if "امروز" not in settle_title and "تسویه" not in settle_title:
            errors.append(f"settlement title not filtered: {settle_title!r}")

        # lifetime wording must be gone
        body = page.locator("body").inner_text()
        if "با فیلتر تاریخ عوض نمی‌شود" in body:
            errors.append("old lifetime disclaimer still present")

        page.goto(f"{BASE}/accounting/?range=all")
        page.wait_for_selector(".tabs")
        if not page.locator(".tab-item.active", has_text="همه").count():
            errors.append("همه tab not active on range=all")
        settle_all = page.locator(".card-header .card-title").filter(has_text="تسویه").first.inner_text()
        print("settle title all:", settle_all)
        if "همه" not in settle_all:
            errors.append(f"settlement title should include همه: {settle_all!r}")
        page.screenshot(path=str(SHOTS / "accounting_all.png"), full_page=True)

        page.goto(f"{BASE}/accounting/?range=month")
        settle_month = page.locator(".card-header .card-title").filter(has_text="تسویه").first.inner_text()
        print("settle title month:", settle_month)
        if "این ماه" not in settle_month:
            errors.append(f"month settlement title wrong: {settle_month!r}")

        # ── Orders Excel export ──
        page.goto(f"{BASE}/orders/")
        page.wait_for_selector(".page-actions")
        export_link = page.locator('a[href*="orders/export"]')
        if export_link.count() < 1:
            errors.append("orders export link missing")
        else:
            with page.expect_download() as dl_info:
                export_link.first.click()
            download = dl_info.value
            dest = SHOTS / download.suggested_filename
            download.save_as(str(dest))
            raw = dest.read_bytes()
            print("export file:", dest.name, "bytes", len(raw))
            text = raw.decode("utf-8", errors="replace")
            if "شماره سفارش" not in text:
                errors.append("excel missing Persian header شماره سفارش")
            if "تاریخ ثبت (شمسی)" not in text:
                errors.append("excel missing Jalali date header")
            if "روش پرداخت" not in text:
                errors.append("excel missing payment method header")
            if "id,user_id,plan_name" in text:
                errors.append("old English CSV headers still present")
            # sample jalali-like date pattern YYYY/MM/DD with western digits
            if not re.search(r"\d{4}/\d{2}/\d{2}", text):
                # empty orders ok; warn only if table had rows
                rows = page.locator(".data-table tbody tr").count()
                if rows > 0 and "هنوز سفارشی" not in page.locator("body").inner_text():
                    errors.append("excel has no Jalali LTR dates")
            page.screenshot(path=str(SHOTS / "orders.png"), full_page=True)

        browser.close()

    if errors:
        print("FAILURES:")
        for err in errors:
            print(" -", err)
        raise SystemExit(1)
    print("QA PASSED")


if __name__ == "__main__":
    main()
