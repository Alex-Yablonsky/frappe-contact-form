from html import escape

import frappe


def _value(value):
    return escape((value or "").strip())


def build_email_subject(settings, subject):
    prefix = (getattr(settings, "default_subject_prefix", None) or "[Contact Form]").strip()
    clean_subject = (subject or "New message").strip()

    if clean_subject.startswith(prefix):
        return clean_subject

    return f"{prefix} {clean_subject}"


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


def send_contact_email(settings, data, meta):
    recipient = (getattr(settings, "recipient_email", None) or "").strip()

    if not recipient:
        return False, "Recipient email is not configured."

    subject = build_email_subject(settings, data.get("subject"))
    message = build_email_body(data, meta)

    sender = (getattr(settings, "sender_email_account", None) or "").strip() or None
    reply_to = (data.get("email") or "").strip() or None

    kwargs = {
        "recipients": [recipient],
        "subject": subject,
        "message": message,
        "reply_to": reply_to,
        "now": False,
        "expose_recipients": "header",
    }

    if sender:
        kwargs["sender"] = sender

    try:
        frappe.sendmail(**kwargs)
    except Exception:
        frappe.log_error(
            title="Frappe Contact Form Email Error",
            message=frappe.get_traceback(),
        )
        return False, "Email sending failed."

    return True, ""