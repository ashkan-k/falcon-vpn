"""ماژول پرداخت — زرین‌پال + کارت به کارت"""
from __future__ import annotations

import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

ZARINPAL_REQUEST_URL = "https://api.zarinpal.com/pg/v4/payment/request.json"
ZARINPAL_VERIFY_URL = "https://api.zarinpal.com/pg/v4/payment/verify.json"
ZARINPAL_STARTPAY = "https://www.zarinpal.com/pg/StartPay/"


class ZarinPalPayment:
    def __init__(self, merchant_id: str, callback_url: str):
        self.merchant_id = merchant_id
        self.callback_url = callback_url

    async def create_payment(
        self, amount: int, description: str, email: str = "", mobile: str = ""
    ) -> Optional[str]:
        """ساخت لینک پرداخت زرین‌پال — مبلغ به تومان"""
        payload = {
            "merchant_id": self.merchant_id,
            "amount": amount * 10,  # تبدیل تومان به ریال
            "callback_url": self.callback_url,
            "description": description,
        }
        if email:
            payload["metadata"] = {"email": email, "mobile": mobile}

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(ZARINPAL_REQUEST_URL, json=payload)
                data = resp.json()
                if data.get("data", {}).get("code") == 100:
                    authority = data["data"]["authority"]
                    return f"{ZARINPAL_STARTPAY}{authority}", authority
                logger.error("خطای زرین‌پال: %s", data)
                return None, None
        except Exception as exc:
            logger.error("خطا در اتصال به زرین‌پال: %s", exc)
            return None, None

    async def verify_payment(self, authority: str, amount: int) -> Optional[int]:
        """تأیید پرداخت — برگرداندن ref_id در صورت موفقیت"""
        payload = {
            "merchant_id": self.merchant_id,
            "authority": authority,
            "amount": amount * 10,
        }
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(ZARINPAL_VERIFY_URL, json=payload)
                data = resp.json()
                if data.get("data", {}).get("code") == 100:
                    return data["data"]["ref_id"]
                return None
        except Exception as exc:
            logger.error("خطا در تأیید زرین‌پال: %s", exc)
            return None
