"""ثابت‌ها و کمک‌تابع‌های پلن (آزمایشی و حجم)."""
from __future__ import annotations

TRIAL_PLAN_ID = "plan_trial_500m"
TRIAL_DATA_LIMIT_BYTES = 500 * 1024 * 1024  # ۵۰۰ مگابایت
TRIAL_DAYS = 3


def is_trial_plan(plan: dict | None = None, plan_id: str | None = None) -> bool:
    pid = (plan_id or (plan or {}).get("id") or "").strip()
    return pid == TRIAL_PLAN_ID


def plan_data_limit_bytes(plan: dict) -> int:
    if is_trial_plan(plan):
        return TRIAL_DATA_LIMIT_BYTES
    return int(plan.get("data_limit_gb") or 0) * 1024 * 1024 * 1024


def format_plan_volume(plan: dict | None = None, *, data_limit_gb: int | None = None, plan_id: str | None = None) -> str:
    if is_trial_plan(plan, plan_id):
        return "۵۰۰ مگابایت"
    gb = data_limit_gb if data_limit_gb is not None else (plan or {}).get("data_limit_gb")
    return f"{int(gb or 0)} GB"
