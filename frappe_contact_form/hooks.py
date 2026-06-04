app_name = "frappe_contact_form"
app_title = "Frappe Contact Form"
app_publisher = "Yablonsky.io"
app_description = (
    "SMTP-only contact form app for Frappe with embeddable forms, "
    "CAPTCHA support, rate limiting and no CRM submissions by default"
)
app_email = "dev@yablonsky.io"
app_license = "mit"

# Keep assets opt-in.
# The form can be embedded manually with:
# /assets/frappe_contact_form/js/embed.js
# /assets/frappe_contact_form/css/contact_form.css

# Public endpoint used by embeddable website forms.
# CAPTCHA, honeypot, origin validation and rate limits are handled server-side.
ignore_csrf = [
    "frappe_contact_form.api.submit",
    "frappe_contact_form.api.get_public_settings",
]