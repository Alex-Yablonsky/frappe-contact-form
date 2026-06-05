import frappe
from frappe.model.document import Document
from frappe.utils import flt


CAPTCHA_PROVIDER_NONE = "None"
CAPTCHA_PROVIDER_TURNSTILE = "Cloudflare Turnstile"
CAPTCHA_PROVIDER_RECAPTCHA_V2 = "Google reCAPTCHA v2"
CAPTCHA_PROVIDER_RECAPTCHA_V3 = "Google reCAPTCHA v3"


class FrappeContactFormSettings(Document):
    def validate(self):
        if self.recipient_email:
            self.recipient_email = self.recipient_email.strip()

        if self.sender_email_account:
            self.sender_email_account = self.sender_email_account.strip()

        if self.default_subject_prefix:
            self.default_subject_prefix = self.default_subject_prefix.strip()

        if getattr(self, "sender_copy_subject_prefix", None):
            self.sender_copy_subject_prefix = self.sender_copy_subject_prefix.strip()

        if getattr(self, "sender_copy_intro", None):
            self.sender_copy_intro = self.sender_copy_intro.strip()

        if not self.captcha_provider:
            # Backward compatibility for the first MVP version.
            if getattr(self, "turnstile_enabled", 0):
                self.captcha_provider = CAPTCHA_PROVIDER_TURNSTILE
            else:
                self.captcha_provider = CAPTCHA_PROVIDER_NONE

        allowed_providers = {
            CAPTCHA_PROVIDER_NONE,
            CAPTCHA_PROVIDER_TURNSTILE,
            CAPTCHA_PROVIDER_RECAPTCHA_V2,
            CAPTCHA_PROVIDER_RECAPTCHA_V3,
        }

        if self.captcha_provider not in allowed_providers:
            frappe.throw("Invalid CAPTCHA Provider.")

        # Legacy compatibility field. Hidden in the UI, but kept so older code/settings do not break.
        self.turnstile_enabled = 1 if self.captcha_provider == CAPTCHA_PROVIDER_TURNSTILE else 0

        if not self.rate_limit_per_ip_per_hour:
            self.rate_limit_per_ip_per_hour = 5

        if not self.rate_limit_per_email_per_hour:
            self.rate_limit_per_email_per_hour = 3

        if not self.minimum_submit_time_seconds:
            self.minimum_submit_time_seconds = 3

        if not self.max_subject_length:
            self.max_subject_length = 160

        if not self.max_message_length:
            self.max_message_length = 5000

        if self.recaptcha_v3_min_score is None:
            self.recaptcha_v3_min_score = 0.5

        self.recaptcha_v3_min_score = flt(self.recaptcha_v3_min_score)

        if self.recaptcha_v3_min_score < 0 or self.recaptcha_v3_min_score > 1:
            frappe.throw("Google reCAPTCHA v3 Minimum Score must be between 0 and 1.")

        if not self.recaptcha_v3_action:
            self.recaptcha_v3_action = "contact_form"

        # The core privacy rule of this app:
        # submissions are not stored by default.
        if self.store_submissions is None:
            self.store_submissions = 0