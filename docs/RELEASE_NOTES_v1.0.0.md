# Frappe Contact Form App v1.0.0

Initial stable release of **Frappe Contact Form App**.

## Summary

Frappe Contact Form App provides a lightweight, SMTP-only public contact form for Frappe Framework websites.

It is designed for websites that need a simple public contact form without automatically creating CRM Leads, Web Form Submissions, Communications, or storing message bodies in the database.

## Key features

- SMTP-only contact form submit
- Frappe Contact Form Settings
- Server-side recipient email configuration
- Public embed script
- Neutral product CSS
- Optional site/page-specific styling with `data-fcf-no-css="1"`
- Cloudflare Turnstile support
- Google reCAPTCHA v2 support
- Google reCAPTCHA v3 support
- Server-side CAPTCHA verification
- CSRF support for logged-in Frappe sessions
- Honeypot protection
- Minimum submit time
- Rate limit by IP
- Rate limit by email
- Consent checkbox
- Optional allowed origin list
- No CRM Lead creation by default
- No Web Form Submission storage by default
- No Communication creation by default

## Tested environment

- Frappe Framework `16.18.3`
- Ubuntu `24.04`
- Bench production setup
- Frappe outgoing email queue
- Cloudflare-proxied domain
- Public website page embed
- Logged-in Frappe session submit
- Guest submit

## Compatibility

Expected to work with Frappe Framework `v16.x`.

ERPNext is not required.

ERPNext `v16.x` environments should work because the app depends on Frappe Framework, not ERPNext-specific DocTypes.

## Upgrade notes

This is the first stable release.

## Installation

```bash
bench get-app frappe_contact_form https://github.com/Alex-Yablonsky/frappe-contact-form
bench --site your-site.example.com install-app frappe_contact_form
bench --site your-site.example.com migrate
bench build --app frappe_contact_form
```

## After installation

Open Desk and configure:

```text
Frappe Contact Form Settings
```

Set:

- Enabled
- Recipient Email
- CAPTCHA Provider if needed
- Consent Label
- Rate limits

## Embed example

```html
<div data-frappe-contact-form="main"></div>
<script src="/assets/frappe_contact_form/js/embed.js"></script>
```

## License

MIT
