"""صفحهٔ رسیدها: نمایش تمام‌عرض تصویر + صف بررسی و نمایش همهٔ رسیدها."""
from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from django.test import SimpleTestCase


class _Page:
    def __init__(self, rows):
        self._rows = rows

    def __iter__(self):
        return iter(self._rows)

    def __len__(self):
        return len(self._rows)


def make_order(**overrides):
    order = {
        "id": 134,
        "user_id": 380721617,
        "plan_display": "۱۰ گیگابایت — ۱ ماهه",
        "amount": 85000,
        "receipt_file": "order_134_380721617_20261125_093412.jpg",
        "status": "awaiting_review",
        "created_at": None,
    }
    order.update(overrides)
    return order


def render(rows, **ctx):
    base = {"page_obj": _Page(rows), "scope": "pending", "show_all": False, "total_all": 0, "total_pending": 0}
    base.update(ctx)
    return render_to_string("panel/receipts.html", base)


class ReceiptThumbnailTests(SimpleTestCase):
    def test_thumbnail_uses_the_full_width_class(self) -> None:
        html = render([make_order()])
        self.assertIn("receipt-thumb-grid", html, "کلاس عرض کامل روی تصویر نیست")
        self.assertNotIn('style="height:180px"', html, "استایل قدیمی نوار باریک هنوز باقی است")

    def test_image_links_to_the_full_size_file(self) -> None:
        html = render([make_order()])
        self.assertIn(
            'href="/falcon-media/receipts/order_134_380721617_20261125_093412.jpg"', html
        )
        self.assertIn('target="_blank"', html)

    def test_missing_receipt_does_not_render_a_broken_image(self) -> None:
        html = render([make_order(receipt_file="")])
        self.assertNotIn("<img", html, "برای سفارش بدون رسید نباید تصویر رندر شود")
        self.assertIn("receipt-thumb-empty", html)

    def test_css_rule_exists_for_the_full_width_thumb(self) -> None:
        css = Path(settings.BASE_DIR) / "static" / "panel" / "css" / "falcon-ui.css"
        text = css.read_text(encoding="utf-8")
        self.assertIn(".receipt-thumb-grid {", text)
        self.assertIn("object-fit: contain", text, "کل تصویر باید دیده شود، نه برش آن")
        self.assertIn(".receipt-scope__item", text, "استایل تب‌های دامنه لازم است")


class ReceiptScopeTests(SimpleTestCase):
    def test_pending_tab_is_active_by_default(self) -> None:
        html = render([make_order()], show_all=False, total_pending=1, total_all=12)
        self.assertIn("is-active", html)
        self.assertEqual(html.count('class="receipt-scope__item is-active"'), 1)
        self.assertIn("در انتظار بررسی", html)

    def test_all_tab_marks_the_second_item_active(self) -> None:
        html = render([make_order(status="paid")], show_all=True, scope="all", total_pending=0, total_all=12)
        self.assertEqual(html.count('class="receipt-scope__item is-active"'), 1)
        self.assertIn("scope=all", html)

    def test_paid_order_shows_paid_badge(self) -> None:
        html = render([make_order(status="paid")], show_all=True)
        self.assertIn("پرداخت‌شده", html)
        self.assertNotIn("badge-warning\">بررسی", html)

    def test_empty_queue_points_to_the_all_tab(self) -> None:
        html = render([], show_all=False)
        self.assertIn("همهٔ رسیدها", html)
        self.assertNotIn("هنوز هیچ رسیدی ثبت نشده", html)

    def test_empty_all_tab_message(self) -> None:
        html = render([], show_all=True)
        self.assertIn("هنوز هیچ رسیدی ثبت نشده است.", html)


class ReceiptsViewFilterTests(SimpleTestCase):
    """فیلتر دامنه در ویو: پیش‌فرض صف بررسی، scope=all همه‌چیز."""

    def test_default_scope_is_pending(self) -> None:
        import inspect

        from panel import views

        source = inspect.getsource(views.receipts_list)
        self.assertIn('request.GET.get("scope") or "pending"', source)
        self.assertIn('qs.filter(status="awaiting_review")', source)

    def test_all_scope_skips_the_status_filter(self) -> None:
        import inspect

        from panel import views

        source = inspect.getsource(views.receipts_list)
        self.assertIn('if not show_all:', source)
        self.assertIn("total_all", source)
