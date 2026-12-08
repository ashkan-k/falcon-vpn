"""قفل فروش و حالت تعمیر."""
from __future__ import annotations

import pytest

from handlers.gates import SHOP_DISABLED_MSG, _flag


def test_flag_truthy_values():
    assert _flag({"shop_enabled": "1"}, "shop_enabled", False) is True
    assert _flag({"shop_enabled": "true"}, "shop_enabled", False) is True
    assert _flag({"shop_enabled": "ON"}, "shop_enabled", False) is True


def test_flag_falsey_and_default():
    assert _flag({"shop_enabled": "0"}, "shop_enabled", True) is False
    assert _flag({}, "shop_enabled", True) is True
    assert _flag({"shop_enabled": ""}, "maintenance_mode", False) is False
    assert _flag({"maintenance_mode": "1"}, "maintenance_mode", False) is True


def test_shop_disabled_message_mentions_sales():
    assert "فروش" in SHOP_DISABLED_MSG
