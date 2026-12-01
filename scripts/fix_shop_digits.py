"""یک‌بارمصرف: تبدیل اعداد لاتین به فارسی در متن‌های پرداخت shop.py"""
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "falconvpn_bot" / "handlers" / "shop.py"
s = p.read_text(encoding="utf-8")
s = s.replace("format_price(", "format_price_fa(")
s = s.replace(
    "from config import format_price_fa, format_price_fa",
    "from config import format_price_fa, to_fa_digits",
)
s = s.replace(
    "from config import format_price_fa\n",
    "from config import format_price_fa, to_fa_digits\n",
)
s = s.replace('f"👥 تعداد: <b>{quantity}</b>"', 'f"👥 تعداد: <b>{to_fa_digits(quantity)}</b>"')
s = s.replace(
    'f"👥 تعداد: <b>{len(created)}</b>\\n"',
    'f"👥 تعداد: <b>{to_fa_digits(len(created))}</b>\\n"',
)
p.write_text(s, encoding="utf-8")
print("\n".join(s.splitlines()[:12]))
