from html import escape
import re

import frappe


def _plain(value):
    return str(value or "").strip()


def _value(value):
    return escape(_plain(value))


def _split_email_addresses(value):
    raw = _plain(value)

    if not raw:
        return []

    parts = re.split(r"[,;\n\r]+", raw)

    emails = []
    seen = set()

    for part in parts:
        email = part.strip()

        if not email:
            continue

        key = email.lower()

        if key in seen:
            continue

        seen.add(key)
        emails.append(email)

    return emails


def _looks_like_email(value):
    email = _plain(value)

    if not email:
        return False

    if "@" not in email:
        return False

    local, _, domain = email.rpartition("@")

    if not local or not domain:
        return False

    if "." not in domain:
        return False

    return True


def build_email_subject(settings, subject):
    prefix = (getattr(settings, "default_subject_prefix", None) or "[Contact Form]").strip()
    clean_subject = (subject or "New message").strip()

    if clean_subject.startswith(prefix):
        return clean_subject

    return f"{prefix} {clean_subject}"


def build_sender_copy_subject(settings, subject):
    prefix = (
        getattr(settings, "sender_copy_subject_prefix", None)
        or "Copy of your message"
    ).strip()

    clean_subject = (subject or "Contact form message").strip()

    if clean_subject.startswith(prefix):
        return clean_subject

    return f"{prefix}: {clean_subject}"


def build_email_body(data, meta):
    name = _value(data.get("name"))
    email = _value(data.get("email"))
    phone = _value(data.get("phone"))
    subject = _value(data.get("subject"))
    message = _value(data.get("message"))

    form_slug = _value(meta.get("form_slug"))
    ip_address = _value(meta.get("ip_address"))
    user_agent = _value(meta.get("user_agent"))
    referrer = _value(meta.get("referrer"))
    origin = _value(meta.get("origin"))

    message_html = message.replace("\n", "<br>")

    return f"""
<div style="font-family: Arial, sans-serif; font-size: 14px; line-height: 1.5;">
  <h2 style="margin: 0 0 16px;">New contact form message</h2>

  <p><strong>Name:</strong><br>{name}</p>
  <p><strong>Email:</strong><br>{email}</p>
  <p><strong>Phone:</strong><br>{phone}</p>
  <p><strong>Subject:</strong><br>{subject}</p>

  <p><strong>Message:</strong><br>{message_html}</p>

  <hr>

  <p style="color: #666;">
    <strong>Meta</strong><br>
    Form slug: {form_slug}<br>
    IP: {ip_address}<br>
    User-Agent: {user_agent}<br>
    Origin: {origin}<br>
    Referrer: {referrer}
  </p>
</div>
""".strip()


def build_sender_copy_body(settings, data):
    intro = _value(
        getattr(settings, "sender_copy_intro", None)
        or "Thank you. We have received your message. A copy of your submission is included below."
    )

    name = _value(data.get("name"))
    email = _value(data.get("email"))
    phone = _value(data.get("phone"))
    subject = _value(data.get("subject"))
    message = _value(data.get("message"))

    message_html = message.replace("\n", "<br>")

    return f"""
<div style="font-family: Arial, sans-serif; font-size: 14px; line-height: 1.5;">
  <h2 style="margin: 0 0 16px;">Your message copy</h2>

  <p>{intro}</p>

  <hr>

  <p><strong>Name:</strong><br>{name}</p>
  <p><strong>Email:</strong><br>{email}</p>
  <p><strong>Phone:</strong><br>{phone}</p>
  <p><strong>Subject:</strong><br>{subject}</p>

  <p><strong>Message:</strong><br>{message_html}</p>
</div>
""".strip()


def send_contact_email(settings, data, meta):
    recipients = _split_email_addresses(getattr(settings, "recipient_email", None))

    if not recipients:
        return False, "Recipient email is not configured."

    subject = build_email_subject(settings, data.get("subject"))
    message = build_email_body(data, meta)

    sender = (getattr(settings, "sender_email_account", None) or "").strip() or None
    submitter_email = (data.get("email") or "").strip() or None
    reply_to = submitter_email if _looks_like_email(submitter_email) else None

    admin_kwargs = {
        "recipients": recipients,
        "subject": subject,
        "message": message,
        "reply_to": reply_to,
        "now": False,
        "expose_recipients": "header",
    }

    if sender:
        admin_kwargs["sender"] = sender

    try:
        frappe.sendmail(**admin_kwargs)

        if getattr(settings, "send_copy_to_sender", 0) and _looks_like_email(submitter_email):
            sender_copy_kwargs = {
                "recipients": [submitter_email],
                "subject": build_sender_copy_subject(settings, data.get("subject")),
                "message": build_sender_copy_body(settings, data),
                "reply_to": recipients[0],
                "now": False,
                "expose_recipients": "header",
            }

            if sender:
                sender_copy_kwargs["sender"] = sender

            frappe.sendmail(**sender_copy_kwargs)

    except Exception:
        frappe.log_error(
            title="Frappe Contact Form Email Error",
            message=frappe.get_traceback(),
        )
        return False, "Email sending failed."

    return True, ""