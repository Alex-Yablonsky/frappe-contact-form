# Frappe Contact Form App

**Frappe Contact Form App** is a lightweight, SMTP-only contact form app for Frappe Framework.

Current release: **v1.0.3**

Developed and maintained by [Yablonsky.io](https://yablonsky.io/).

It provides an embeddable public contact form that sends messages by email through Frappe’s outgoing email system, without creating CRM Leads, Web Form Submissions, Communications, or storing message bodies in the database by default.

---

## Why this app exists

Frappe has powerful Web Forms and CRM forms, but they are often too heavy for a simple public contact form.

For many websites, a contact form should only do one thing:

> accept a message, validate it, protect it from spam, send it to the configured inbox, and send the visitor a copy of what they submitted.

This app solves that problem by separating a simple contact form from CRM workflows.

Use it when you need:

* a public contact form for a Frappe website;
* SMTP-only message delivery;
* no CRM Lead creation by default;
* no Web Form Submission storage by default;
* internal recipient email configured server-side;
* support for one or multiple internal recipient addresses;
* reply-to behaviour based on the visitor’s submitted email;
* optional confirmation copy sent to the sender;
* Cloudflare Turnstile support;
* Google reCAPTCHA v2 support;
* Google reCAPTCHA v3 support;
* rate limiting and honeypot protection;
* a reusable embeddable form that can be styled by each website.

---

## Main features

### SMTP-only contact form

Messages are sent through Frappe’s configured outgoing email system using `frappe.sendmail()`.

The recipient email is configured server-side in **Frappe Contact Form Settings** and is never accepted from the frontend request.

### No CRM submissions by default

The app does not create CRM Leads, Web Form Submissions, Communications, or other CRM records by default.

This keeps the contact form separate from business workflows unless the site owner explicitly builds additional logic later.

### Multiple internal recipients

The **Recipient Email(s)** setting can contain one or more internal recipient email addresses.

Supported separators:

* comma;
* semicolon;
* new line.

Example:

```text
admin@example.com, sales@example.com
```

or:

```text
admin@example.com
sales@example.com
support@example.com
```

### Copy to sender

The app can send a confirmation copy to the email address submitted in the form.

This is useful because:

* the site owner receives the enquiry;
* the visitor receives a copy of what they submitted;
* the visitor can remember exactly what they asked;
* the reply path stays clear.

The internal recipient email uses:

```text
Reply-To: visitor email submitted in the form
```

The sender copy email uses:

```text
Reply-To: first configured internal recipient email
```

### CAPTCHA provider selection

The app supports one selected CAPTCHA provider at a time:

* `None`
* `Cloudflare Turnstile`
* `Google reCAPTCHA v2`
* `Google reCAPTCHA v3`

The selected provider is configured in **Frappe Contact Form Settings**.

Only the selected frontend script is loaded. If CAPTCHA Provider is `None`, no Cloudflare or Google CAPTCHA script is loaded.

### Anti-spam protection

The app includes:

* honeypot protection;
* rate limiting per IP;
* rate limiting per submitted email;
* minimum submit time validation;
* optional CAPTCHA validation;
* subject and message length limits;
* optional origin allow-list.

---

## Requirements

* Frappe Framework v16.
* A working Frappe bench and site.
* Configured outgoing email in Frappe.
* Access to Desk / Admin for app settings.
* Optional Cloudflare Turnstile keys.
* Optional Google reCAPTCHA v2 or v3 keys.

No external database, SaaS backend, or third-party form service is required.

---

## Compatibility

### Tested with

* Frappe Framework v16.18.x.
* Ubuntu-based production bench environment.
* Frappe websites and custom website pages.

### ERPNext compatibility

ERPNext is **not required**.

The app is expected to work on ERPNext v16 sites that run on Frappe Framework v16, because it works at the Frappe website/email layer and does not depend on ERPNext-specific DocTypes or modules.

### Frappe Builder compatibility

Frappe Builder is optional.

The form can be embedded into regular Frappe pages, custom HTML blocks, Builder pages, or any page where the required HTML container and script can be added.

---

## Installation

From your Frappe bench:

```bash
bench get-app frappe_contact_form https://github.com/Alex-Yablonsky/frappe-contact-form
bench --site your-site.example.com install-app frappe_contact_form
bench --site your-site.example.com migrate
bench build --app frappe_contact_form
bench --site your-site.example.com clear-cache
bench --site your-site.example.com clear-website-cache
```

Restart your web process if needed:

```bash
sudo supervisorctl restart your-bench-name-web:
```

---

## Admin access

Open Desk and search for:

```text
Frappe Contact Form Settings
```

Direct admin URLs usually look like:

```text
/app/frappe-contact-form-settings
```

or:

```text
/desk/frappe-contact-form-settings
```

The settings page controls recipients, public messages, CAPTCHA provider, anti-spam rules, consent text, and debug mode.

---

## Configuration

Configure the following fields in **Frappe Contact Form Settings**.

### General

| Field                      | Description                                                                                                                              |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Enabled                    | Turns the public form on or off.                                                                                                         |
| Recipient Email(s)         | One or more internal recipient email addresses. Use comma, semicolon, or one email per line. Public requests cannot override this value. |
| Send Copy to Sender        | Sends a confirmation copy to the email address submitted in the form. Recommended for normal contact forms.                              |
| Sender Copy Subject Prefix | Subject prefix for the sender confirmation email. Default: `Copy of your message`.                                                       |
| Sender Copy Intro          | Intro text shown in the sender confirmation email.                                                                                       |
| Sender Email Account       | Optional sender email/account. Leave empty to use Frappe default outgoing email.                                                         |
| Default Subject Prefix     | Prefix added to the internal recipient email subject, for example `[Contact Form]`.                                                      |
| Success Message            | Public success message shown after successful submit.                                                                                    |
| Public Error Message       | Generic public error message.                                                                                                            |

### Email behaviour

The app sends the main contact form message to the configured internal recipient address or addresses.

The main recipient email uses:

```text
Reply-To: sender email submitted in the form
```

When **Send Copy to Sender** is enabled, the sender also receives a copy of their submitted message.

The sender copy email uses:

```text
Reply-To: first configured internal recipient email
```

This allows the site owner to reply directly to the visitor, while the visitor also keeps a copy of what they submitted.

### CAPTCHA

| Field                             | Description                                                                      |
| --------------------------------- | -------------------------------------------------------------------------------- |
| CAPTCHA Provider                  | `None`, `Cloudflare Turnstile`, `Google reCAPTCHA v2`, or `Google reCAPTCHA v3`. |
| Turnstile Site Key                | Public Cloudflare Turnstile key.                                                 |
| Turnstile Secret Key              | Private Cloudflare Turnstile secret key.                                         |
| Google reCAPTCHA Site Key         | Public Google reCAPTCHA key.                                                     |
| Google reCAPTCHA Secret Key       | Private Google reCAPTCHA secret key.                                             |
| Google reCAPTCHA v3 Minimum Score | Minimum accepted v3 score. Default: `0.5`.                                       |
| Google reCAPTCHA v3 Action        | Expected v3 action name. Default: `contact_form`.                                |

### Anti-spam

| Field                         | Description                               |
| ----------------------------- | ----------------------------------------- |
| Honeypot Enabled              | Enables hidden trap field for bots.       |
| Rate Limit Enabled            | Enables rate limit checks.                |
| Rate Limit per IP per Hour    | Default: `5` or your preferred value.     |
| Rate Limit per Email per Hour | Default: `3` or your preferred value.     |
| Minimum Submit Time Seconds   | Blocks unrealistically fast submissions.  |
| Max Subject Length            | Default: `160`.                           |
| Max Message Length            | Default: `5000`.                          |
| Allowed Origins               | Optional allow-list, one origin per line. |

### Privacy

| Field             | Description                                         |
| ----------------- | --------------------------------------------------- |
| Store Submissions | Reserved for future use. Default should remain off. |
| Consent Required  | Requires consent checkbox before submit.            |
| Consent Label     | Public consent text.                                |

### Debug

| Field      | Description                                                               |
| ---------- | ------------------------------------------------------------------------- |
| Debug Mode | Shows more specific public errors during testing. Turn off in production. |

---

## Getting CAPTCHA keys

### Cloudflare Turnstile

Create a Turnstile widget in Cloudflare.

Recommended basic setup:

* Widget Mode: `Managed`
* Hostname: your public site domain
* Pre-clearance: off unless you intentionally use Cloudflare security rules that need it

Copy the generated values into **Frappe Contact Form Settings**:

* Turnstile Site Key
* Turnstile Secret Key

Select:

```text
CAPTCHA Provider: Cloudflare Turnstile
```

### Google reCAPTCHA v2 or v3

Create website keys in Google reCAPTCHA / Google Cloud reCAPTCHA and copy:

* Site Key
* Secret Key

Then select one of:

```text
Google reCAPTCHA v2
Google reCAPTCHA v3
```

For v3, also configure:

```text
Google reCAPTCHA v3 Minimum Score
Google reCAPTCHA v3 Action
```

Default v3 action:

```text
contact_form
```

---

## Embed the form

Add the form container to a page:

```html
<div
  data-frappe-contact-form="main"
  data-fcf-button-label="Send message"
  data-fcf-label-name="Name"
  data-fcf-label-email="Email"
  data-fcf-label-phone="Phone"
  data-fcf-label-subject="Subject"
  data-fcf-label-message="Message"
></div>

<script src="/assets/frappe_contact_form/js/embed.js"></script>
```

### Disable product CSS and use page/theme CSS

The app includes a small default CSS file, but a website can use its own page or theme CSS instead.

```html
<div
  data-frappe-contact-form="main"
  data-fcf-load-css="0"
></div>

<script src="/assets/frappe_contact_form/js/embed.js"></script>
```

This is useful when the app is used as a clean reusable component and the final visual style should come from the website theme.

---

## Frontend labels

Labels can be customized through data attributes:

```html
<div
  data-frappe-contact-form="main"
  data-fcf-button-label="Send message"
  data-fcf-label-name="Name"
  data-fcf-label-email="Email"
  data-fcf-label-phone="Phone"
  data-fcf-label-subject="Subject"
  data-fcf-label-message="Message"
></div>
```

Site-specific translations should be kept in the target website/page configuration, not hardcoded into the reusable app.

---

## API methods

### Public settings

```text
/api/method/frappe_contact_form.api.get_public_settings
```

Returns public configuration needed by the frontend:

* enabled status;
* selected CAPTCHA provider;
* public CAPTCHA site key;
* success message;
* consent requirement;
* consent label.

Private values such as secret keys and recipient emails are never returned by this method.

### Submit

```text
/api/method/frappe_contact_form.api.submit
```

Accepts public form submission data and sends the email if validation passes.

Typical JSON payload:

```json
{
  "name": "John Smith",
  "email": "john@example.com",
  "phone": "+123456789",
  "subject": "Website enquiry",
  "message": "Hello, I would like to ask a question.",
  "form_slug": "main",
  "started_at": "1780000000",
  "consent": "1",
  "honeypot": "",
  "website": ""
}
```

---

## Security model

The app follows a server-side security model.

### Recipient protection

The recipient email is configured in Settings and never accepted from the frontend request.

The frontend cannot override where messages are sent.

### Sender copy protection

Sender copy is controlled by the server-side **Send Copy to Sender** setting.

A sender copy can only be sent to the email address submitted in the form and only after the submission passes validation.

For public websites, keep anti-spam protection enabled. CAPTCHA is strongly recommended when sender copy is enabled.

### CAPTCHA validation

CAPTCHA tokens are verified server-side.

The frontend only provides the token. The secret key remains server-side.

### Rate limits

The app can limit submissions by:

* IP address;
* submitted email address.

### Honeypot

The frontend includes hidden fields that normal users do not fill in.

If a bot fills them in, the request is rejected.

### Minimum submit time

The app can reject unrealistically fast submissions.

This helps block basic automated form posts.

### No message storage by default

Messages are not stored as database records by default.

This keeps the app lightweight and privacy-oriented.

---

## Production checklist

Before using the form in production:

* configure outgoing email in Frappe;
* set Recipient Email(s);
* enable the app;
* choose CAPTCHA Provider if needed;
* keep Honeypot Enabled on;
* keep Rate Limit Enabled on;
* keep Minimum Submit Time Seconds enabled;
* configure public success and error messages;
* configure consent label according to your privacy policy;
* enable Send Copy to Sender if you want visitors to receive a copy;
* set Debug Mode off.

---

## Development notes

Compile-check Python files:

```bash
python3 -m py_compile \
frappe_contact_form/api.py \
frappe_contact_form/captcha.py \
frappe_contact_form/emailer.py \
frappe_contact_form/rate_limit.py \
frappe_contact_form/frappe_contact_form/doctype/frappe_contact_form_settings/frappe_contact_form_settings.py
```

Build assets:

```bash
bench build --app frappe_contact_form
```

Typical release flow:

```bash
git status
git add .
git commit -m "Release vX.Y.Z: describe the change"
git tag -a vX.Y.Z -m "Frappe Contact Form App vX.Y.Z"
git push origin main
git push origin vX.Y.Z
```

---

## Release v1.0.3 highlights

* Added multiple internal recipient email support.
* Added sender confirmation copy email.
* Added sender copy subject and intro settings.
* Documented admin URLs.
* Documented email reply-to behaviour.
* Added `ai.yablonsky.io` project link.
* Kept site-specific language and text outside the reusable app.

---

## Roadmap

Possible future improvements:

* optional stored submission records;
* optional file upload support;
* per-form settings;
* admin dashboard shortcut / workspace;
* richer email templates;
* automated tests for validation and email behaviour.

---

## Author

Developed and maintained by [Yablonsky.io](https://yablonsky.io/).

For business, automation, AI, SEO and Frappe-related projects, visit [Yablonsky.io](https://yablonsky.io/).

AI tools and automation platform: [ai.yablonsky.io](https://ai.yablonsky.io/)

---

## License

MIT
