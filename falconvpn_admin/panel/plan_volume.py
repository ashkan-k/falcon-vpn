"""حجم واقعی پلن‌ها (تست رایگان، حجمی و نامحدود)."""
from __future__ import annotations

TRIAL_PLAN_ID = "plan_trial_500m"
TRIAL_DATA_LIMIT_BYTES = 500 * 1024 * 1024

TRIAL_5G_PLAN_ID = "plan_trial_5g"
TRIAL_5G_DATA_LIMIT_BYTES = 5 * 1024 * 1024 * 1024

TRIAL_PLAN_IDS = {TRIAL_PLAN_ID, TRIAL_5G_PLAN_ID}

_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def is_trial_plan(plan: dict | None = None, plan_id: str | None = None) -> bool:
    pid = (plan_id or (plan or {}).get("id") or "").strip()
    return pid in TRIAL_PLAN_IDS


def plan_data_limit_bytes(plan: dict) -> int:
    pid = (plan or {}).get("id")
    if pid == TRIAL_PLAN_ID:
        return TRIAL_DATA_LIMIT_BYTES
    if pid == TRIAL_5G_PLAN_ID:
        return TRIAL_5G_DATA_LIMIT_BYTES
    return int(plan.get("data_limit_gb") or 0) * 1024 * 1024 * 1024


def format_plan_volume(
    plan: dict | None = None, *, data_limit_gb=None, plan_id: str | None = None
) -> str:
    pid = plan_id or (plan or {}).get("id")
    if pid == TRIAL_PLAN_ID:
        return "۵۰۰ مگابایت"
    if pid == TRIAL_5G_PLAN_ID:
        return "۵ گیگابایت"
    gb = data_limit_gb if data_limit_gb is not None else (plan or {}).get("data_limit_gb")
    if int(gb or 0) <= 0:
        return "نامحدود"
    return f"{int(gb)} گیگابایت".translate(_DIGITS)
