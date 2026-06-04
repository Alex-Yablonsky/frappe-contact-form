import time
from email.utils import parseaddr

import frappe
from frappe.utils import cint, flt

from frappe_contact_form.captcha import (
    CAPTCHA_PROVIDER_NONE,
    CAPTCHA_PROVIDER_RECAPTCHA_V2,
    CAPTCHA_PROVIDER_RECAPTCHA_V3,
    CAPTCHA_PROVIDER_TURNSTILE,
    verify_captcha,
)
from frappe_contact_form.emailer import send_contact_email
from frappe_contact_form.rate_limit import check_rate_limits


DEFAULT_PUBLIC_ERROR = "Sorry, we could not send your message. Please try again later."


def _get_settings():
    try:
        return frappe.get_single("Frappe Contact Form Settings")
    except Exception:
        frappe.log_error(
            title="Frappe Contact Form Settings Error",
            message=frappe.get_traceback(),
        )
        return None


def _get_request():
    return getattr(frappe.local, "request", None)


def _get_request_data():
    request = _get_request()

    if request and getattr(request, "is_json", False):
        try:
            data = request.get_json(silent=True) or {}
        except Exception:
            data = {}
    else:
        data = dict(getattr(frappe.local, "form_dict", {}) or {})

    # Remove Frappe internal command field if present.
    data.pop("cmd", None)

    return data


def _response(ok, message=None, error=None, http_status_code=None):
    if http_status_code:
        frappe.local.response["http_status_code"] = http_status_code

    payload = {"ok": bool(ok)}

    if message:
        payload["message"] = message

    if error:
        payload["error"] = error

    return payload


def _public_error(settings=None, error=None, debug_detail=None, http_status_code=400):
    public_error = (
        getattr(settings, "error_message", None)
        or error
        or DEFAULT_PUBLIC_ERROR
    )

    if settings and cint(getattr(settings, "debug_mode", 0)) and debug_detail:
        public_error = debug_detail

    return _response(
        ok=False,
        error=public_error,
        http_status_code=http_status_code,
    )


def _normalize_text(value, max_length=None):
    value = (value or "").strip()

    if max_length and len(value) > max_length:
        value = value[:max_length]

    return value


def _is_valid_email(email):
    email = (email or "").strip()

    if not email:
        return False

    parsed_name, parsed_email = parseaddr(email)

    if parsed_email != email:
        return False

    if "@" not in parsed_email:
        return False

    local_part, domain = parsed_email.rsplit("@", 1)

    if not local_part or not domain or "." not in domain:
        return False

    return True


def _get_ip_address():
    request = _get_request()

    if not request:
        return ""

    headers = getattr(request, "headers", {}) or {}

    cf_ip = headers.get("CF-Connecting-IP")
    if cf_ip:
        return cf_ip.strip()

    forwarded = headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()

    real_ip = headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()

    return getattr(request, "remote_addr", "") or ""


def _get_meta(data):
    request = _get_request()
    headers = getattr(request, "headers", {}) if request else {}

    return {
        "form_slug": _normalize_text(data.get("form_slug") or "main", 80),
        "ip_address": _get_ip_address(),
        "user_agent": _normalize_text(headers.get("User-Agent"), 500),
        "referrer": _normalize_text(headers.get("Referer"), 500),
        "origin": _normalize_text(headers.get("Origin"), 300),
    }


def _origin_is_allowed(settings, meta):
    allowed_origins_raw = (getattr(settings, "allowed_origins", None) or "").strip()

    if not allowed_origins_raw:
        return True

    origin = (meta.get("origin") or "").strip()
    referrer = (meta.get("referrer") or "").strip()

    allowed_origins = [
        line.strip().rstrip("/")
        for line in allowed_origins_raw.splitlines()
        if line.strip()
    ]

    if not allowed_origins:
        return True

    for allowed_origin in allowed_origins:
        if origin and origin.rstrip("/").startswith(allowed_origin):
            return True

        if referrer and referrer.rstrip("/").startswith(allowed_origin):
            return True

    return False


def _minimum_submit_time_ok(settings, data):
    minimum_seconds = cint(getattr(settings, "minimum_submit_time_seconds", 3) or 3)

    if minimum_seconds <= 0:
        return True

    started_at = data.get("started_at")

    if not started_at:
        return False

    try:
        started_at_float = float(started_at)
    except Exception:
        return False

    # Frontend may send Date.now() in milliseconds.
    if started_at_float > 9999999999:
        started_at_float = started_at_float / 1000

    elapsed = time.time() - started_at_float

    return elapsed >= minimum_seconds


def _honeypot_is_clean(settings, data):
    if not cint(getattr(settings, "honeypot_enabled", 1)):
        return True

    honeypot_values = [
        data.get("honeypot"),
        data.get("website"),
        data.get("company_website"),
    ]

    return not any((value or "").strip() for value in honeypot_values)


def _consent_is_ok(settings, data):
    if not cint(getattr(settings, "consent_required", 1)):
        return True

    value = data.get("consent")

    if isinstance(value, bool):
        return value is True

    value = str(value or "").strip().lower()

    return value in ("1", "true", "yes", "on", "accepted")


def _get_captcha_provider(settings):
    provider = (getattr(settings, "captcha_provider", None) or "").strip()

    # Backward compatibility for the first MVP version.
    if not provider and cint(getattr(settings, "turnstile_enabled", 0)):
        provider = CAPTCHA_PROVIDER_TURNSTILE

    if not provider:
        provider = CAPTCHA_PROVIDER_NONE

    return provider


def _validate_and_clean(settings, data):
    max_subject_length = cint(getattr(settings, "max_subject_length", 160) or 160)
    max_message_length = cint(getattr(settings, "max_message_length", 5000) or 5000)

    clean = {
        "name": _normalize_text(data.get("name"), 120),
        "email": _normalize_text(data.get("email"), 254),
        "phone": _normalize_text(data.get("phone"), 80),
        "subject": _normalize_text(data.get("subject") or "New message", max_subject_length),
        "message": _normalize_text(data.get("message"), max_message_length),
        "form_slug": _normalize_text(data.get("form_slug") or "main", 80),
        "captcha_token": _normalize_text(
            data.get("captcha_token")
            or data.get("turnstile_token")
            or data.get("recaptcha_token")
            or data.get("cf-turnstile-response")
            or data.get("g-recaptcha-response"),
            4096,
        ),
        "captcha_action": _normalize_text(
            data.get("captcha_action")
            or data.get("recaptcha_action"),
            120,
        ),
        "consent": data.get("consent"),
    }

    if not clean["name"]:
        return None, "Name is required."

    if not clean["email"]:
        return None, "Email is required."

    if not _is_valid_email(clean["email"]):
        return None, "Valid email is required."

    if not clean["message"]:
        return None, "Message is required."

    if len(clean["message"]) > max_message_length:
        return None, "Message is too long."

    if len(clean["subject"]) > max_subject_length:
        return None, "Subject is too long."

    return clean, ""


@frappe.whitelist(allow_guest=True)
def get_public_settings():
    """
    Return public settings needed by embed.js.

    Never expose recipient email, sender email, CAPTCHA secrets or debug settings.
    """
    settings = _get_settings()

    if not settings:
        return _response(
            ok=False,
            error=DEFAULT_PUBLIC_ERROR,
            http_status_code=500,
        )

    captcha_provider = _get_captcha_provider(settings)

    return {
        "ok": True,
        "enabled": bool(cint(getattr(settings, "enabled", 0))),
        "captcha_provider": captcha_provider,

        # Backward-compatible public fields.
        "turnstile_enabled": captcha_provider == CAPTCHA_PROVIDER_TURNSTILE,
        "turnstile_site_key": getattr(settings, "turnstile_site_key", None) or "",

        # Google reCAPTCHA public fields.
        "recaptcha_enabled": captcha_provider in (
            CAPTCHA_PROVIDER_RECAPTCHA_V2,
            CAPTCHA_PROVIDER_RECAPTCHA_V3,
        ),
        "recaptcha_site_key": getattr(settings, "recaptcha_site_key", None) or "",
        "recaptcha_v3_action": (
            getattr(settings, "recaptcha_v3_action", None)
            or "contact_form"
        ),
        "recaptcha_v3_min_score": flt(
            getattr(settings, "recaptcha_v3_min_score", 0.5) or 0.5
        ),

        "success_message": (
            getattr(settings, "success_message", None)
            or "Thank you. Your message has been sent."
        ),
        "consent_required": bool(cint(getattr(settings, "consent_required", 1))),
        "consent_label": (
            getattr(settings, "consent_label", None)
            or "I agree that my submitted data may be processed for the purpose of responding to my enquiry, in accordance with the Privacy Policy."
        ),
    }


@frappe.whitelist(allow_guest=True)
def submit():
    request = _get_request()

    if request and getattr(request, "method", "GET").upper() != "POST":
        return _public_error(
            error="Method not allowed.",
            debug_detail="Only POST requests are allowed.",
            http_status_code=405,
        )

    settings = _get_settings()

    if not settings:
        return _public_error(http_status_code=500)

    if not cint(getattr(settings, "enabled", 0)):
        return _public_error(
            settings=settings,
            error="Contact form is disabled.",
            debug_detail="Frappe Contact Form is disabled in settings.",
            http_status_code=403,
        )

    raw_data = _get_request_data()
    meta = _get_meta(raw_data)

    if not _origin_is_allowed(settings, meta):
        return _public_error(
            settings=settings,
            error="Request origin is not allowed.",
            debug_detail="Request origin/referrer is not allowed by Frappe Contact Form Settings.",
            http_status_code=403,
        )

    if not _honeypot_is_clean(settings, raw_data):
        return _public_error(
            settings=settings,
            error="Validation failed.",
            debug_detail="Honeypot field is not empty.",
            http_status_code=400,
        )

    if not _minimum_submit_time_ok(settings, raw_data):
        return _public_error(
            settings=settings,
            error="Validation failed.",
            debug_detail="Form was submitted too quickly or started_at is missing.",
            http_status_code=400,
        )

    clean_data, validation_error = _validate_and_clean(settings, raw_data)

    if validation_error:
        return _public_error(
            settings=settings,
            error="Validation failed.",
            debug_detail=validation_error,
            http_status_code=400,
        )

    if not _consent_is_ok(settings, clean_data):
        return _public_error(
            settings=settings,
            error="Consent is required.",
            debug_detail="Consent checkbox is required but was not accepted.",
            http_status_code=400,
        )

    captcha_provider = _get_captcha_provider(settings)

    if captcha_provider != CAPTCHA_PROVIDER_NONE:
        captcha_ok, captcha_error = verify_captcha(
            settings=settings,
            token=clean_data.get("captcha_token"),
            remote_ip=meta.get("ip_address"),
            action=clean_data.get("captcha_action"),
        )

        if not captcha_ok:
            return _public_error(
                settings=settings,
                error="CAPTCHA verification failed.",
                debug_detail=captcha_error,
                http_status_code=400,
            )

    rate_ok, rate_error = check_rate_limits(
        settings=settings,
        ip_address=meta.get("ip_address"),
        email=clean_data.get("email"),
    )

    if not rate_ok:
        return _public_error(
            settings=settings,
            error="Too many submissions. Please try again later.",
            debug_detail=rate_error,
            http_status_code=429,
        )

    # Important privacy rule:
    # Do not store message body or create Lead / Web Form Submission / Communication.
    # store_submissions is intentionally ignored in MVP even if enabled accidentally.

    sent, send_error = send_contact_email(
        settings=settings,
        data=clean_data,
        meta=meta,
    )

    if not sent:
        return _public_error(
            settings=settings,
            error=DEFAULT_PUBLIC_ERROR,
            debug_detail=send_error,
            http_status_code=500,
        )

    success_message = (
        getattr(settings, "success_message", None)
        or "Thank you. Your message has been sent."
    )

    return _response(
        ok=True,
        message=success_message,
    )