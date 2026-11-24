"""ساخت تصویر PNG از QR کد لینک کانفیگ."""
from __future__ import annotations

import io


def make_config_qr_png(payload: str) -> bytes:
    import qrcode

    image = qrcode.make(payload or "falcon")
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()
