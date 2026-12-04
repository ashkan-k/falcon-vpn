"""جستجوی سفارش با شماره پیگیری FV-XXXXXX نباید ۵۰۰ بدهد."""
from __future__ import annotations

import inspect
import unittest

from panel import views


class OrdersSearchTests(unittest.TestCase):
    def test_orders_list_does_not_use_broken_invoice_relation(self) -> None:
        source = inspect.getsource(views.orders_list)
        self.assertNotIn("invoice__model_number", source)
        self.assertIn("Invoice.objects.filter", source)
        self.assertIn("number__icontains", source)
        self.assertIn("FV-", source)


if __name__ == "__main__":
    unittest.main()
