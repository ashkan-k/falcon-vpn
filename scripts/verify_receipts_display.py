"""Measure the live receipts page: image box size, CSS rule, whole-image fit."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
LOGIN = os.getenv("FALCON_PANEL_URL", "https://ashkanmasoumian.com/falcon/login/")
USER = os.getenv("FALCON_PANEL_USER", "ashkanamir")
PASSWORD = os.getenv("FALCON_PANEL_PASSWORD", "")
OUT = ROOT / "reports" / "shots"
BASE = LOGIN.rsplit("/login", 1)[0]

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if not PASSWORD:
    raise SystemExit("set FALCON_PANEL_PASSWORD")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_context(viewport={"width": 1440, "height": 950}).new_page()
        page.goto(LOGIN, wait_until="domcontentloaded", timeout=60000)
        page.fill("input[name='username']", USER)
        page.fill("input[name='password']", PASSWORD)
        page.click("button[type='submit']")
        page.wait_for_load_state("domcontentloaded")
        page.wait_for_timeout(2000)

        page.goto(BASE + "/receipts/?scope=all", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(3500)

        thumbs = page.locator(".receipt-thumb-grid")
        print("CSS served:", page.evaluate(
            "[...document.styleSheets].map(s=>s.href).filter(h=>h&&h.includes('falcon-ui'))[0]"
        ))
        print("receipt cards with an image:", thumbs.count())

        rules = page.evaluate(
            """() => {
                const el = document.querySelector('.receipt-thumb-grid');
                if (!el) return null;
                const cs = getComputedStyle(el);
                const img = el.querySelector('img');
                const ics = img ? getComputedStyle(img) : null;
                return {
                    thumbWidth: cs.width, thumbHeight: cs.height,
                    display: cs.display, objectFit: ics ? ics.objectFit : null,
                    imgWidth: ics ? ics.width : null, imgHeight: ics ? ics.height : null,
                };
            }"""
        )
        print("computed style of the first receipt thumbnail:", rules)

        for i in range(min(thumbs.count(), 3)):
            box = thumbs.nth(i).bounding_box()
            if box:
                print(f"  card {i}: {box['width']:.0f} x {box['height']:.0f} px")
                assert box["width"] > 150, "عرض تصویر هنوز باریک است"

        print("tabs:", page.locator(".receipt-scope__item").all_inner_texts())

        page.screenshot(path=str(OUT / "receipts-all.png"))
        page.screenshot(path=str(OUT / "receipts-all-full.png"), full_page=True)

        page.goto(BASE + "/receipts/", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2500)
        print("pending queue empty state:", page.locator(".empty-state").all_inner_texts())
        page.screenshot(path=str(OUT / "receipts-pending.png"))

        browser.close()
        print("screenshots saved in reports/shots/")


if __name__ == "__main__":
    main()
