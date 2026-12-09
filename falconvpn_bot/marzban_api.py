"""ارتباط با پنل Marzban از طریق API"""
from __future__ import annotations

import logging
import re
import secrets
import string
from datetime import datetime, timedelta
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

# اینباندهای فروش: ۴۴۳ (اصلی) + ۲۰۸۷ (پشتیبان). بدون Vision برای سازگاری حداکثری کلاینت‌ها.
SALE_INBOUND_TAG = "VLESS_REALITY_443"
SALE_INBOUND_TAGS = ["VLESS_REALITY_443", "VLESS_REALITY_2087"]
# خالی = سازگار با تقریباً همه کلاینت‌ها (v2rayNG / Streisand / v2rayN / Hiddify / ...)
SALE_FLOW = ""


class MarzbanAPI:
    def __init__(self, base_url: str, username: str, password: str):
        # بدون اسلش آخر تا مسیرها دوبل نشوند و redirect 307 نخوریم
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.token: Optional[str] = None
        self.sale_tag = SALE_INBOUND_TAG
        self.inbounds: dict = {"vless": [self.sale_tag]}
        # follow_redirects لازم است؛ بعضی پروکسی‌ها 307 می‌دهند
        self._client = httpx.AsyncClient(
            verify=False, timeout=30, follow_redirects=True
        )

    def _api(self, path: str) -> str:
        """ساخت URL نهایی بدون اسلش اضافه در انتهای path.
        مثال: http://127.0.0.1:8000/api/user  (نه /api/user/)
        """
        path = "/" + str(path).lstrip("/")
        if path != "/":
            path = path.rstrip("/")
        url = f"{self.base_url}{path}"
        logger.debug("Marzban API URL: %s", url)
        return url

    async def login(self) -> bool:
        """گرفتن توکن از پنل Marzban"""
        url = self._api("/api/admin/token")
        logger.info("Marzban login → POST %s", url)
        try:
            resp = await self._client.post(
                url,
                data={"username": self.username, "password": self.password},
            )
            if resp.status_code == 200:
                self.token = resp.json()["access_token"]
                await self._load_inbounds()
                logger.info("ورود به پنل Marzban موفق بود")
                return True
            logger.error(
                "ورود به Marzban ناموفق: status=%s body=%s",
                resp.status_code,
                resp.text,
            )
            return False
        except Exception as exc:
            logger.error("خطا در اتصال به Marzban (%s): %s", url, exc)
            return False

    async def _load_inbounds(self) -> None:
        """خواندن inboundهای واقعی پنل"""
        try:
            resp = await self._client.get(
                self._api("/api/inbounds"),
                headers=self._headers,
            )
            if resp.status_code == 200:
                data = resp.json()
                tags = [item["tag"] for item in data.get("vless") or [] if item.get("tag")]
                wanted = list(SALE_INBOUND_TAGS)
                if self.sale_tag and self.sale_tag not in wanted:
                    wanted.insert(0, self.sale_tag)
                selected = [t for t in wanted if t in tags] or (
                    [self.sale_tag] if self.sale_tag in tags else []
                )
                if not selected:
                    logger.error(
                        "هیچ اینباند فروشی در پنل نیست. خواسته‌شده=%s موجود=%s",
                        wanted,
                        tags,
                    )
                    selected = [self.sale_tag or SALE_INBOUND_TAG]
                self.inbounds = {"vless": selected}
                logger.info("Inbound فروش: %s", self.inbounds)
            else:
                self.inbounds = {"vless": list(SALE_INBOUND_TAGS)}
                logger.warning(
                    "inbounds status=%s — پیش‌فرض %s استفاده شد",
                    resp.status_code,
                    SALE_INBOUND_TAGS,
                )
        except Exception as exc:
            logger.warning(
                "خواندن inbound ناموفق، از %s استفاده می‌شود: %s",
                SALE_INBOUND_TAGS,
                exc,
            )
            self.inbounds = {"vless": list(SALE_INBOUND_TAGS)}

    @property
    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    async def _ensure_token(self) -> None:
        if not self.token:
            await self.login()

    async def _request(self, method: str, path: str, **kwargs):
        """درخواست به Marzban؛ اگر توکن منقضی شده باشد یک بار دوباره لاگین می‌کند."""
        await self._ensure_token()
        url = self._api(path)
        resp = await self._client.request(method, url, headers=self._headers, **kwargs)
        if resp.status_code == 401:
            self.token = None
            if await self.login():
                resp = await self._client.request(method, url, headers=self._headers, **kwargs)
        return resp

    async def create_user(
        self,
        username: str,
        data_limit_gb: int,
        days: int,
        *,
        data_limit_bytes: int | None = None,
    ) -> Optional[dict]:
        """ساخت کاربر جدید در پنل Marzban — POST /api/user (بدون / انتهایی)"""
        await self._ensure_token()
        expire_ts = int((datetime.now() + timedelta(days=days)).timestamp())
        if data_limit_bytes is None:
            data_limit_bytes = int(data_limit_gb) * 1024 * 1024 * 1024

        proxies = {"vless": {"flow": SALE_FLOW}}
        inbounds = self.inbounds or {"vless": list(SALE_INBOUND_TAGS)}

        payload = {
            "username": username,
            "proxies": proxies,
            "inbounds": inbounds,
            "expire": expire_ts,
            "data_limit": data_limit_bytes,
            "data_limit_reset_strategy": "no_reset",
            "status": "active",
        }

        logger.info(
            "create_user → POST /api/user | user=%s gb=%s days=%s",
            username,
            data_limit_gb,
            days,
        )
        try:
            resp = await self._request("POST", "/api/user", json=payload)
            if resp.status_code in (200, 201):
                logger.info("کاربر %s در Marzban ساخته شد", username)
                return resp.json()
            logger.error(
                "ساخت کاربر Marzban ناموفق: status=%s body=%s",
                resp.status_code,
                resp.text,
            )
            return None
        except Exception as exc:
            logger.error("خطا در ساخت کاربر Marzban: %s", exc)
            return None

    async def get_user(self, username: str) -> Optional[dict]:
        """دریافت اطلاعات کاربر از Marzban"""
        try:
            resp = await self._request("GET", f"/api/user/{username}")
            if resp.status_code == 200:
                return resp.json()
            logger.warning(
                "get_user %s ناموفق: status=%s",
                username,
                resp.status_code,
            )
            return None
        except Exception as exc:
            logger.error("خطا در دریافت کاربر Marzban: %s", exc)
            return None

    async def search_users(self, search: str, limit: int = 50) -> list[dict]:
        """جستجوی کاربران Marzban (مثلاً با پیشوند falcon_{telegram_id}_)."""
        try:
            resp = await self._request(
                "GET",
                "/api/users",
                params={"search": search, "limit": limit},
            )
            if resp.status_code == 200:
                return list((resp.json() or {}).get("users") or [])
            logger.warning("search_users ناموفق: status=%s", resp.status_code)
            return []
        except Exception as exc:
            logger.error("خطا در جستجوی کاربران Marzban: %s", exc)
            return []

    async def users_for_telegram(self, user_id: int) -> list[dict]:
        """همه کانفیگ‌های ساخته‌شده برای یک آیدی تلگرام."""
        prefix = f"falcon_{user_id}_"
        found = await self.search_users(prefix, limit=50)
        users = [u for u in found if str(u.get("username") or "").startswith(prefix)]
        users.sort(key=lambda u: str(u.get("username") or ""), reverse=True)
        return users

    async def set_user_status(self, username: str, status: str) -> Optional[dict]:
        """فعال/غیرفعال کردن موقت کاربر (active / disabled)."""
        try:
            resp = await self._request(
                "PUT", f"/api/user/{username}", json={"status": status}
            )
            if resp.status_code == 200:
                return resp.json()
            logger.error(
                "تغییر وضعیت %s ناموفق: status=%s body=%s",
                username,
                resp.status_code,
                resp.text,
            )
            return None
        except Exception as exc:
            logger.error("خطا در تغییر وضعیت کاربر Marzban: %s", exc)
            return None

    async def delete_user(self, username: str) -> bool:
        """حذف کاربر از Marzban"""
        try:
            resp = await self._request("DELETE", f"/api/user/{username}")
            return resp.status_code == 200
        except Exception as exc:
            logger.error("خطا در حذف کاربر Marzban: %s", exc)
            return False

    async def reset_user_traffic(self, username: str) -> bool:
        """ریست ترافیک کاربر"""
        try:
            resp = await self._request("POST", f"/api/user/{username}/reset")
            return resp.status_code == 200
        except Exception as exc:
            logger.error("خطا در ریست ترافیک: %s", exc)
            return False

    async def modify_user(self, username: str, data_limit_gb: int, days: int) -> Optional[dict]:
        """تمدید / تغییر پلن کاربر"""
        expire_ts = int((datetime.now() + timedelta(days=days)).timestamp())
        data_limit_bytes = data_limit_gb * 1024 * 1024 * 1024

        payload = {
            "expire": expire_ts,
            "data_limit": data_limit_bytes,
            "status": "active",
        }
        try:
            resp = await self._request("PUT", f"/api/user/{username}", json=payload)
            if resp.status_code == 200:
                return resp.json()
            logger.error(
                "تغییر کاربر Marzban ناموفق: status=%s body=%s",
                resp.status_code,
                resp.text,
            )
            return None
        except Exception as exc:
            logger.error("خطا در تغییر کاربر Marzban: %s", exc)
            return None

    async def normalize_sale_proxies(self, username: str) -> Optional[dict]:
        """حذف Vision و اتصال به هر دو اینباند Reality — UUID حفظ می‌شود."""
        existing = await self.get_user(username)
        if not existing:
            logger.error("normalize_sale_proxies: کاربر %s پیدا نشد", username)
            return None
        vless = ((existing.get("proxies") or {}).get("vless")) or {}
        proxy_body: dict = {"flow": SALE_FLOW}
        # بدون id مارزبان ممکن است UUID را عوض کند و لینک‌های قبلی بشکند
        if isinstance(vless, dict) and vless.get("id"):
            proxy_body["id"] = vless["id"]
        inbounds = self.inbounds or {"vless": list(SALE_INBOUND_TAGS)}
        payload = {
            "proxies": {"vless": proxy_body},
            "inbounds": inbounds,
        }
        try:
            resp = await self._request("PUT", f"/api/user/{username}", json=payload)
            if resp.status_code == 200:
                return resp.json()
            logger.error(
                "normalize_sale_proxies ناموفق %s: status=%s body=%s",
                username,
                resp.status_code,
                resp.text,
            )
            return None
        except Exception as exc:
            logger.error("خطا در normalize_sale_proxies(%s): %s", username, exc)
            return None

    async def extend_user(
        self,
        username: str,
        add_gb: int = 0,
        add_days: int = 0,
    ) -> Optional[dict]:
        """افزودن حجم/مدت به همان کانفیگ بدون ریست مصرف.

        اگر سرویس منقضی شده باشد و فقط حجم اضافه شود، همچنان منقضی می‌ماند؛
        برای همین در حالت منقضی حداقل چند روز فرصت استفاده اضافه می‌کنیم.
        """
        existing = await self.get_user(username)
        if not existing:
            logger.error("extend_user: کاربر %s پیدا نشد", username)
            return None

        now = int(datetime.now().timestamp())
        current_expire = int(existing.get("expire") or 0)
        expired = current_expire <= now
        base = current_expire if current_expire > now else now
        extra_days = max(0, int(add_days))
        if expired and extra_days == 0:
            extra_days = 30
        current_limit = int(existing.get("data_limit") or 0)
        limit = current_limit + max(0, int(add_gb)) * 1024 * 1024 * 1024

        payload = {
            "expire": base + extra_days * 86400,
            "data_limit": limit,
            "status": "active",
        }
        try:
            resp = await self._request("PUT", f"/api/user/{username}", json=payload)
            if resp.status_code != 200:
                logger.error(
                    "extend_user ناموفق: status=%s body=%s",
                    resp.status_code,
                    resp.text,
                )
                return None
        except Exception as exc:
            logger.error("خطا در extend_user: %s", exc)
            return None
        return await self.get_user(username)

    async def renew_user(
        self,
        username: str,
        data_limit_gb: int,
        days: int,
        *,
        data_limit_bytes: int | None = None,
    ) -> Optional[dict]:
        """تمدید همان کانفیگ: ریست مصرف، حجم پلن جدید، افزودن مدت به باقی‌مانده."""
        existing = await self.get_user(username)
        if not existing:
            logger.error("renew_user: کاربر %s پیدا نشد", username)
            return None

        now = int(datetime.now().timestamp())
        current_expire = int(existing.get("expire") or 0)
        base = current_expire if current_expire > now else now
        expire_ts = base + max(0, int(days)) * 86400
        if data_limit_bytes is None:
            data_limit_bytes = int(data_limit_gb) * 1024 * 1024 * 1024

        payload = {
            "expire": expire_ts,
            "data_limit": data_limit_bytes,
            "status": "active",
        }
        try:
            resp = await self._request("PUT", f"/api/user/{username}", json=payload)
            if resp.status_code != 200:
                logger.error(
                    "renew_user ناموفق: status=%s body=%s",
                    resp.status_code,
                    resp.text,
                )
                return None
        except Exception as exc:
            logger.error("خطا در renew_user: %s", exc)
            return None

        await self.reset_user_traffic(username)
        verified = await self.get_user(username)
        if not verified:
            logger.error("renew_user: verify برای %s ناموفق بود", username)
            return None
        return verified

    async def ensure_user(
        self,
        username: str,
        data_limit_gb: int,
        days: int,
    ) -> Optional[dict]:
        """اگر کاربر باشد تمدید، وگرنه بساز — بعد از عملیات حتماً verify می‌کند"""
        existing = await self.get_user(username)
        if existing:
            result = await self.modify_user(username, data_limit_gb, days)
        else:
            result = await self.create_user(username, data_limit_gb, days)

        if not result:
            return None

        verified = await self.get_user(username)
        if not verified:
            logger.error(
                "کاربر %s بعد از create/modify در Marzban پیدا نشد (verify ناموفق)",
                username,
            )
            return None
        return verified

    async def create_fresh_user(
        self,
        user_id: int,
        data_limit_gb: int,
        days: int,
        name: str | None = None,
        retries: int = 8,
        *,
        data_limit_bytes: int | None = None,
    ) -> tuple[Optional[str], Optional[dict]]:
        """همیشه کاربر جدید بساز (برای هر سفارش یک یوزر جدا).

        یوزرنیم Marzban حداکثر ۳۲ کاراکتر است؛ نام سفارشی در صورت نیاز بریده
        می‌شود و اگر باز هم ساخته نشد، به پسوند تصادفی کوتاه برمی‌گردد.
        """
        from utils.helpers import build_marzban_username, marzban_name_prefix

        # حروف انگلیسی + عدد + _ (هم‌راستا با sanitize_config_name)
        base = re.sub(r"[^a-z0-9_]", "", (name or "").strip().lower())
        # فقط زیرخط نباشد
        if base and not re.search(r"[a-z0-9]", base):
            base = ""
        prefix_len = len(marzban_name_prefix(user_id))
        budget = max(1, 32 - prefix_len)

        async def _try(suffix: str) -> tuple[Optional[str], Optional[dict]]:
            username = build_marzban_username(user_id, suffix)
            result = await self.create_user(
                username,
                data_limit_gb,
                days,
                data_limit_bytes=data_limit_bytes,
            )
            if not result:
                return None, None
            verified = await self.get_user(username)
            return (username, verified) if verified else (None, None)

        # ۱) تلاش با نام درخواستی (با جا برای رقم تلاش مجدد)
        if base:
            for attempt in range(retries):
                if attempt == 0:
                    suffix = base[:budget]
                else:
                    num = str(attempt + 1)
                    keep = max(1, budget - len(num))
                    suffix = f"{base[:keep]}{num}"
                username, verified = await _try(suffix)
                if username and verified:
                    return username, verified

        # ۲) پسوند تصادفی کوتاه — تضمین ساخت حتی اگر نام سفارشی رد شود
        for _ in range(retries):
            suffix = "".join(
                secrets.choice(string.ascii_lowercase + string.digits)
                for _ in range(min(4, budget))
            )
            username, verified = await _try(suffix)
            if username and verified:
                return username, verified
        return None, None

    async def get_subscription_links(self, username: str) -> list[str]:
        """دریافت لینک‌های اشتراک (vless://...)"""
        user_data = await self.get_user(username)
        if not user_data:
            return []
        links = user_data.get("links") or []
        sub = user_data.get("subscription_url")
        if sub and sub not in links:
            links = list(links) + [sub]
        return links

    async def close(self) -> None:
        await self._client.aclose()
