"""Capture the real activation payloads (order + content) for the demo video."""
from __future__ import annotations

import asyncio
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "falconvpn_bot"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from handlers.shop import send_activation_messages  # noqa: E402
from utils.qrcode_png import make_config_qr_png  # noqa: E402

LINK = (
    "vless://f3a30553-b0cf-4228-b743-1f0fb3b3f054@76.13.146.52:443?security=reality"
    "&type=tcp&headerType=&flow=xtls-rprx-vision&path=&host=&sni=ashkanmasoumian.com"
    "&fp=chrome&pbk=0q4r3BA0r7mJ4Sn5-Eyxrzsx_MxeHTU9ynZiFtXZ2Bc&sid=1122334455667788"
    "#Falcon%20(falcon_380721617_demo)%20%5BVLESS%20-%20tcp%5D"
)

TEXT = (
    "✅ <b>اشتراک شما فعال شد!</b>\n\n"
    "📦 پلن: ۵ گیگابایت — ۱ ماهه\n"
    "📊 حجم: 5 GB\n"
    "📅 مدت: 30 روز\n"
    "👤 یوزرنیم پنل: falcon_380721617_demo\n"
    "🧾 شماره پیگیری سفارش: FV-000131\n\n"
    "🔗 <b>لینک اتصال شما</b>\n"
    "روی لینک بزنید تا کپی شود:\n"
    f"{LINK}\n\n"
    "📱 نحوه اتصال:\n"
    "۱. برنامه را نصب کنید (اندروید: v2rayNG، آیفون: Streisand، ویندوز: v2rayN)\n"
    "۲. لینک بالا را کپی کنید یا QR کد را اسکن کنید\n"
    "۳. Import from clipboard / Scan QR را بزنید و وصل شوید\n\n"
    "🦅 با تشکر از انتخاب شما — Falcon VPN"
)


class CaptureBot:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def send_photo(self, **kwargs) -> None:
        photo = kwargs.get("photo")
        raw = b""
        if photo is not None and getattr(photo, "input_file_content", None):
            raw = photo.input_file_content
        self.calls.append({
            "kind": "photo",
            "caption": kwargs.get("caption", ""),
            "png_b64": base64.b64encode(raw).decode() if raw else "",
        })

    async def send_message(self, **kwargs) -> None:
        self.calls.append({"kind": "text", "text": kwargs.get("text", "")})


async def main() -> None:
    bot = CaptureBot()
    await send_activation_messages(bot, 380721617, TEXT, "MENU", LINK)

    qr = make_config_qr_png(LINK)
    out_dir = ROOT / "reports"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "qr_demo.png").write_bytes(qr)

    order = [c["kind"] for c in bot.calls]
    payload = {
        "order": order,
        "qr_order_ok": order[0] == "photo" and order[1] == "text",
        "calls": bot.calls,
        "qr_png_b64": base64.b64encode(qr).decode(),
    }
    (out_dir / "task1_payloads.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print("order:", order)
    print("qr first:", payload["qr_order_ok"])


if __name__ == "__main__":
    asyncio.run(main())
