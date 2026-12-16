"""کلاینت همگام Marzban برای فعال‌سازی از پنل ادمین"""
from __future__ import annotations

import logging
import secrets
import string
from datetime import datetime, timedelta
from typing import Optional

import requests
import urllib3
from django.conf import settings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
logger = logging.getLogger(__name__)

SALE_INBOUND_TAG = "VLESS_REALITY_443"
SALE_FLOW = "xtls-rprx-vision"


def normalize_marzban_url(raw: str) -> str:
    url = (raw or "").strip().rstrip("/")
    if url.endswith("/dashboard"):
        url = url[: -len("/dashboard")].rstrip("/")
    return url


def pick_direct_link(user_data: dict | None) -> str | None:
    """لینک vless پورت ۴۴۳ را برای کپی مستقیم در اپ برمی‌گرداند."""
    if not user_data:
        return None
    links = [
        link.strip()
        for link in (user_data.get("links") or [])
        if isinstance(link, str) and link.strip().lower().startswith("vless://")
    ]
    if not links:
        return None

    def rank(link: str) -> tuple[bool, bool, bool]:
        lower = link.lower()
        return (
            ":443?" in lower or ":443#" in lower,
            "flow=xtls-rprx-vision" in lower,
            "security=reality" in lower,
        )

    return max(links, key=rank)


def generate_marzban_username(user_id: int) -> str:
    """یوزرنیم تصادفی با سقف ۳۲ کاراکتر Marzban."""
    prefix = f"falcon_{int(user_id)}_"
    budget = max(1, 32 - len(prefix))
    suffix = "".join(
        secrets.choice(string.ascii_lowercase + string.digits)
        for _ in range(min(4, budget))
    )
    return f"{prefix}{suffix}"[:32]


class SyncMarzban:
    def __init__(self):
        self.base_url = normalize_marzban_url(getattr(settings, "MARZBAN_URL", "") or "")
        self.username = getattr(settings, "MARZBAN_USERNAME", "") or ""
        self.password = getattr(settings, "MARZBAN_PASSWORD", "") or ""
        self.token: Optional[str] = None
        self._login_failed = False
        self.sale_tag = SALE_INBOUND_TAG
        self.inbounds = {"vless": [self.sale_tag]}

    def _api(self, path: str) -> str:
        path = "/" + path.lstrip("/")
        path = path.rstrip("/") if path != "/" else path
        return f"{self.base_url}{path}"

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.username and self.password)

    def login(self) -> bool:
        if not self.configured:
            return False
        try:
            resp = requests.post(
                self._api("/api/admin/token"),
                data={"username": self.username, "password": self.password},
                timeout=20,
                verify=False,
                allow_redirects=True,
            )
            if resp.status_code != 200:
                logger.error("Marzban login failed: %s %s", resp.status_code, resp.text)
                return False
            self.token = resp.json()["access_token"]
            self._load_inbounds()
            return True
        except Exception as exc:
            logger.error("Marzban login error: %s", exc)
            return False

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.token}"}

    def _ensure(self) -> bool:
        if self.token:
            return True
        if self._login_failed:
            return False
        ok = self.login()
        if not ok:
            self._login_failed = True
        return ok

    def _load_inbounds(self) -> None:
        try:
            resp = requests.get(
                self._api("/api/inbounds"),
                headers=self._headers(),
                timeout=20,
                verify=False,
                allow_redirects=True,
            )
            if resp.status_code == 200:
                data = resp.json()
                tags = [item["tag"] for item in data.get("vless") or [] if item.get("tag")]
                tag = self.sale_tag or SALE_INBOUND_TAG
                if tag not in tags:
                    logger.error("اینباند %s در پنل نیست. تگ‌ها: %s", tag, tags)
                self.inbounds = {"vless": [tag]}
        except Exception:
            self.inbounds = {"vless": [self.sale_tag or SALE_INBOUND_TAG]}

    def get_user(self, username: str) -> Optional[dict]:
        if not self._ensure():
            return None
        try:
            resp = requests.get(
                self._api(f"/api/user/{username}"),
                headers=self._headers(),
                timeout=20,
                verify=False,
                allow_redirects=True,
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception as exc:
            logger.error("get_user error: %s", exc)
        return None

    def get_user_usage(self, username: str) -> Optional[dict]:
        """مصرف تجمیعی کاربر به تفکیک نود؛ تاریخچهٔ سایت برنمی‌گرداند."""
        if not self._ensure():
            return None
        try:
            resp = requests.get(
                self._api(f"/api/user/{username}/usage"),
                headers=self._headers(),
                timeout=20,
                verify=False,
                allow_redirects=True,
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception as exc:
            logger.error("get_user_usage error: %s", exc)
        return None

    def create_user(
        self,
        username: str,
        data_limit_gb: int,
        days: int,
        *,
        data_limit_bytes: int | None = None,
    ) -> Optional[dict]:
        if not self._ensure():
            return None
        limit = (
            int(data_limit_bytes)
            if data_limit_bytes is not None
            else int(data_limit_gb) * 1024 * 1024 * 1024
        )
        payload = {
            "username": username,
            "proxies": {"vless": {"flow": SALE_FLOW}},
            "inbounds": {"vless": [self.sale_tag]},
            "expire": int((datetime.now() + timedelta(days=days)).timestamp()),
            "data_limit": limit,
            "data_limit_reset_strategy": "no_reset",
            "status": "active",
        }
        try:
            resp = requests.post(
                self._api("/api/user"),
                json=payload,
                headers=self._headers(),
                timeout=20,
                verify=False,
                allow_redirects=True,
            )
            if resp.status_code in (200, 201):
                return resp.json()
            logger.error("create_user failed: %s %s", resp.status_code, resp.text)
            return None
        except Exception as exc:
            logger.error("create_user error: %s", exc)
            return None

    @classmethod
    def for_credentials(cls, api_url: str, username: str, password: str, inbound_tag: str):
        client = cls()
        client.base_url = normalize_marzban_url(api_url)
        client.username = username
        client.password = password
        client.sale_tag = inbound_tag or SALE_INBOUND_TAG
        client.inbounds = {"vless": [client.sale_tag]}
        client.token = None
        return client

    def update_user(self, username: str, **fields) -> Optional[dict]:
        if not self._ensure():
            return None
        try:
            resp = requests.put(
                self._api(f"/api/user/{username}"),
                json=fields,
                headers=self._headers(),
                timeout=20,
                verify=False,
                allow_redirects=True,
            )
            if resp.status_code == 200:
                return resp.json()
            logger.error("update_user failed: %s %s", resp.status_code, resp.text)
            return None
        except Exception as exc:
            logger.error("update_user error: %s", exc)
            return None

    def extend_user(self, username: str, add_days: int = 0, add_gb: int = 0) -> Optional[dict]:
        user = self.get_user(username)
        if not user:
            return None
        now = int(datetime.now().timestamp())
        expire = int(user.get("expire") or 0)
        base = expire if expire > now else now
        limit = int(user.get("data_limit") or 0)
        return self.update_user(
            username,
            expire=base + max(0, add_days) * 86400,
            data_limit=limit + max(0, add_gb) * 1024 * 1024 * 1024,
            status="active",
        )

    def set_status(self, username: str, status: str) -> Optional[dict]:
        return self.update_user(username, status=status)

    def add_volume(self, username: str, add_gb: int, add_days: int = 0) -> Optional[dict]:
        """افزودن حجم به همان کانفیگ بدون ریست مصرف (برای سفارش افزایش حجم)."""
        user = self.get_user(username)
        if not user:
            return None
        now = int(datetime.now().timestamp())
        current_expire = int(user.get("expire") or 0)
        expired = current_expire <= now
        base = current_expire if current_expire > now else now
        extra_days = max(0, int(add_days))
        if expired and extra_days == 0:
            extra_days = 30
        current_limit = int(user.get("data_limit") or 0)
        limit = current_limit + max(0, int(add_gb)) * 1024 * 1024 * 1024
        return self.update_user(
            username,
            expire=base + extra_days * 86400,
            data_limit=limit,
            status="active",
        )

    def reset_traffic(self, username: str) -> bool:
        if not self._ensure():
            return False
        try:
            resp = requests.post(
                self._api(f"/api/user/{username}/reset"),
                headers=self._headers(),
                timeout=20,
                verify=False,
                allow_redirects=True,
            )
            return resp.status_code == 200
        except Exception as exc:
            logger.error("reset error: %s", exc)
            return False

    def modify_user(self, username: str, data_limit_gb: int, days: int) -> Optional[dict]:
        if not self._ensure():
            return None
        payload = {
            "expire": int((datetime.now() + timedelta(days=days)).timestamp()),
            "data_limit": data_limit_gb * 1024 * 1024 * 1024,
            "status": "active",
        }
        try:
            resp = requests.put(
                self._api(f"/api/user/{username}"),
                json=payload,
                headers=self._headers(),
                timeout=20,
                verify=False,
                allow_redirects=True,
            )
            if resp.status_code == 200:
                return resp.json()
            logger.error("modify_user failed: %s", resp.text)
            return None
        except Exception as exc:
            logger.error("modify_user error: %s", exc)
            return None

    def renew_user(
        self,
        username: str,
        data_limit_gb: int,
        days: int,
        *,
        data_limit_bytes: int | None = None,
    ) -> Optional[dict]:
        """تمدید همان کانفیگ: حجم پلن جدید + افزودن مدت به باقی‌مانده + ریست مصرف."""
        user = self.get_user(username)
        if not user:
            return None
        now = int(datetime.now().timestamp())
        current_expire = int(user.get("expire") or 0)
        base = current_expire if current_expire > now else now
        limit = (
            int(data_limit_bytes)
            if data_limit_bytes is not None
            else int(data_limit_gb) * 1024 * 1024 * 1024
        )
        result = self.update_user(
            username,
            expire=base + max(0, int(days)) * 86400,
            data_limit=limit,
            status="active",
        )
        if not result:
            return None
        self.reset_traffic(username)
        return self.get_user(username) or result

    def ensure_user(self, username: str, data_limit_gb: int, days: int) -> Optional[dict]:
        existing = self.get_user(username)
        if existing:
            result = self.modify_user(username, data_limit_gb, days)
        else:
            result = self.create_user(username, data_limit_gb, days)
        if not result:
            return None
        verified = self.get_user(username)
        if not verified:
            logger.error("verify failed for %s after create/modify", username)
            return None
        return verified

    def get_links(self, username: str) -> list[str]:
        user = self.get_user(username)
        if not user:
            return []
        links = list(user.get("links") or [])
        sub = user.get("subscription_url")
        if sub and sub not in links:
            links.append(sub)
        return links
