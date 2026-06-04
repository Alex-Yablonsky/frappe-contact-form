import time

import frappe
from frappe.utils import cint


WINDOW_SECONDS = 60 * 60


def _clean_key(value):
    value = (value or "").strip().lower()
    allowed = []
    for char in value:
        if char.isalnum() or char in ("@", ".", "_", "-", ":"):
            allowed.append(char)
    return "".join(allowed)[:160] or "unknown"


def _hit_limit(cache_key, limit, window_seconds=WINDOW_SECONDS):
    limit = cint(limit)

    if limit <= 0:
        return True, 0, limit

    cache = frappe.cache()

    try:
        current = cint(cache.get_value(cache_key) or 0)
        current += 1
        cache.set_value(cache_key, current, expires_in_sec=window_seconds)
    except Exception:
        # If Redis/cache is temporarily unavailable, do not block legitimate contact form usage.
        # Other anti-spam layers still apply.
        return True, 0, limit

    if current > limit:
        return False, current, limit

    return True, current, limit


def check_rate_limits(settings, ip_address=None, email=None):
    """
    Rate limit by IP and email using Frappe cache / Redis.

    Returns:
        tuple(bool, str)
    """
    if not getattr(settings, "rate_limit_enabled", 0):
        return True, ""

    bucket = int(time.time() // WINDOW_SECONDS)

    ip_limit = cint(getattr(settings, "rate_limit_per_ip_per_hour", 5) or 5)
    email_limit = cint(getattr(settings, "rate_limit_per_email_per_hour", 3) or 3)

    if ip_address:
        ip_key = _clean_key(ip_address)
        ok, current, limit = _hit_limit(
            f"frappe_contact_form:rate_limit:ip:{ip_key}:{bucket}",
            ip_limit,
        )
        if not ok:
            return False, "Too many submissions from this IP address."

    if email:
        email_key = _clean_key(email)
        ok, current, limit = _hit_limit(
            f"frappe_contact_form:rate_limit:email:{email_key}:{bucket}",
            email_limit,
        )
        if not ok:
            return False, "Too many submissions from this email address."

    return True, ""