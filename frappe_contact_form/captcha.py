import json
import urllib.parse
import urllib.request

from frappe.utils import flt


CAPTCHA_PROVIDER_NONE = "None"
CAPTCHA_PROVIDER_TURNSTILE = "Cloudflare Turnstile"
CAPTCHA_PROVIDER_RECAPTCHA_V2 = "Google reCAPTCHA v2"
CAPTCHA_PROVIDER_RECAPTCHA_V3 = "Google reCAPTCHA v3"

TURNSTILE_VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
RECAPTCHA_VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"


def _get_password_value(document, fieldname):
    """
    Safely read Frappe Password field values.
    """
    try:
        value = document.get_password(fieldname, raise_exception=False)
    except TypeError:
        try:
            value = document.get_password(fieldname)
        except Exception:
            value = None
    except Exception:
        value = None

    if value:
        return value

    return getattr(document, fieldname, None)


def _post_siteverify(url, payload, timeout=8, user_agent="frappe-contact-form/1.0"):
    encoded_payload = urllib.parse.urlencode(payload).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=encoded_payload,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": user_agent,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8")
            return True, json.loads(raw or "{}")
    except Exception:
        return False, {}


def _get_captcha_provider(settings):
    provider = (getattr(settings, "captcha_provider", None) or "").strip()

    # Backward compatibility for the first MVP version.
    if not provider and getattr(settings, "turnstile_enabled", 0):
        provider = CAPTCHA_PROVIDER_TURNSTILE

    if not provider:
        provider = CAPTCHA_PROVIDER_NONE

    return provider


def verify_turnstile_token(settings, token, remote_ip=None, timeout=8):
    """
    Verify Cloudflare Turnstile token server-side.

    Returns:
        tuple(bool, str)
    """
    secret_key = _get_password_value(settings, "turnstile_secret_key")

    if not secret_key:
        return False, "Cloudflare Turnstile secret key is not configured."

    if not token:
        return False, "Cloudflare Turnstile token is missing."

    payload = {
        "secret": secret_key,
        "response": token,
    }

    if remote_ip:
        payload["remoteip"] = remote_ip

    request_ok, result = _post_siteverify(
        TURNSTILE_VERIFY_URL,
        payload,
        timeout=timeout,
        user_agent="frappe-contact-form-turnstile/1.0",
    )

    if not request_ok:
        return False, "Cloudflare Turnstile verification request failed."

    if result.get("success") is True:
        return True, ""

    return False, "Cloudflare Turnstile verification failed."


def verify_recaptcha_token(settings, token, remote_ip=None, action=None, timeout=8):
    """
    Verify Google reCAPTCHA v2 or v3 token server-side.

    For v2:
        success must be true.

    For v3:
        success must be true,
        score must be >= configured minimum score,
        action should match configured action when present.

    Returns:
        tuple(bool, str)
    """
    provider = _get_captcha_provider(settings)
    secret_key = _get_password_value(settings, "recaptcha_secret_key")

    if not secret_key:
        return False, "Google reCAPTCHA secret key is not configured."

    if not token:
        return False, "Google reCAPTCHA token is missing."

    payload = {
        "secret": secret_key,
        "response": token,
    }

    if remote_ip:
        payload["remoteip"] = remote_ip

    request_ok, result = _post_siteverify(
        RECAPTCHA_VERIFY_URL,
        payload,
        timeout=timeout,
        user_agent="frappe-contact-form-recaptcha/1.0",
    )

    if not request_ok:
        return False, "Google reCAPTCHA verification request failed."

    if result.get("success") is not True:
        return False, "Google reCAPTCHA verification failed."

    if provider == CAPTCHA_PROVIDER_RECAPTCHA_V3:
        min_score = flt(getattr(settings, "recaptcha_v3_min_score", 0.5) or 0.5)
        score = flt(result.get("score", 0))

        if score < min_score:
            return False, "Google reCAPTCHA v3 score is too low."

        expected_action = (getattr(settings, "recaptcha_v3_action", None) or "").strip()
        returned_action = (result.get("action") or "").strip()

        if expected_action and returned_action and returned_action != expected_action:
            return False, "Google reCAPTCHA v3 action mismatch."

        if expected_action and not returned_action:
            return False, "Google reCAPTCHA v3 action is missing."

    return True, ""


def verify_captcha(settings, token, remote_ip=None, action=None):
    """
    Provider-agnostic CAPTCHA verification entry point.

    Returns:
        tuple(bool, str)
    """
    provider = _get_captcha_provider(settings)

    if provider == CAPTCHA_PROVIDER_NONE:
        return True, ""

    if provider == CAPTCHA_PROVIDER_TURNSTILE:
        return verify_turnstile_token(
            settings=settings,
            token=token,
            remote_ip=remote_ip,
        )

    if provider in (CAPTCHA_PROVIDER_RECAPTCHA_V2, CAPTCHA_PROVIDER_RECAPTCHA_V3):
        return verify_recaptcha_token(
            settings=settings,
            token=token,
            remote_ip=remote_ip,
            action=action,
        )

    return False, "Invalid CAPTCHA provider."