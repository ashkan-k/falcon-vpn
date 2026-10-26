"""نقش‌های پنل: مدیر همه چیز را می‌بیند، پشتیبان فقط کار روزمره."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def is_manager(user) -> bool:
    if not user.is_authenticated or not user.is_staff:
        return False
    if user.is_superuser:
        return True
    return user.groups.filter(name="manager").exists()


def is_support(user) -> bool:
    if not user.is_authenticated or not user.is_staff:
        return False
    return is_manager(user) or user.groups.filter(name="support").exists()


def manager_required(view):
    @login_required
    def wrapped(request, *args, **kwargs):
        if is_manager(request.user):
            return view(request, *args, **kwargs)
        messages.error(request, "این بخش فقط برای مدیر است.")
        return redirect("panel:dashboard")

    return wrapped
