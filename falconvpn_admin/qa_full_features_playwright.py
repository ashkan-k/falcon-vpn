"""Full Playwright QA for accounting filters, Excel export, and panel smoke."""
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

        # ── Accounting ──
        page.goto(f"{BASE}/accounting/?range=today")
        page.wait_for_selector(".tabs")
        tabs = [t.strip() for t in page.locator(".tabs .tab-item").all_inner_texts()]
        print("accounting tabs:", tabs)
        if not tabs or tabs[0] != "همه":
            errors.append(f"first filter tab should be همه, got {tabs!r}")
        if "همه" not in tabs:
            errors.append("همه filter missing")

        page.screenshot(path=str(SHOTS / "accounting_today.png"), full_page=True)
        settle_title = page.locator(".card-header .card-title").filter(has_text="تسویه").first.inner_text()
        print("settle title today:", settle_title)
        if "امروز" not in settle_title:
            errors.append(f"settlement title not filtered for today: {settle_title!r}")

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

        # Compare filtered numbers change between today and all (at least title differs)
        if settle_title == settle_all and "امروز" in settle_title:
            errors.append("today and all settlement titles unexpectedly identical with today label")

        # Spot-check that period cards exist
        if page.locator(".list-stat-card").count() < 3:
            errors.append("accounting stat cards missing")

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
            text = raw.decode("utf-8-sig", errors="replace")
            for needed in (
                "شماره سفارش",
                "تاریخ ثبت (شمسی)",
                "روش پرداخت",
                "وضعیت",
                "آیدی تلگرام",
            ):
                if needed not in text:
                    errors.append(f"excel missing Persian header {needed}")
            if "id,user_id,plan_name" in text:
                errors.append("old English CSV headers still present")
            if not re.search(r"\d{4}/\d{2}/\d{2}", text):
                rows = page.locator(".data-table tbody tr").count()
                empty = "هنوز سفارشی" in page.locator("body").inner_text()
                if rows > 0 and not empty:
                    errors.append("excel has no Jalali LTR dates")
            page.screenshot(path=str(SHOTS / "orders.png"), full_page=True)

        # ── Dashboard smoke ──
        page.goto(f"{BASE}/dashboard/")
        page.wait_for_load_state("domcontentloaded")
        dash_body = page.locator("body").inner_text()
        if "ورود" in dash_body and "username" in page.content().lower() and "داشبورد" not in dash_body:
            errors.append("dashboard redirected to login unexpectedly")
        else:
            print("OK dashboard")
        page.screenshot(path=str(SHOTS / "dashboard.png"), full_page=True)

        browser.close()

    if errors:
        print("FAILURES:")
        for err in errors:
            print(" -", err)
        raise SystemExit(1)
    print("QA PASSED")


if __name__ == "__main__":
    main()
