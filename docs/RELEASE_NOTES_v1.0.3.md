# Frappe Contact Form App v1.0.3

Email behaviour and documentation release.

## Changes

* Added support for multiple internal recipient email addresses.
* `Recipient Email(s)` can now contain one or more addresses separated by comma, semicolon, or new line.
* Added sender confirmation copy email.
* Added `Send Copy to Sender` setting.
* Added `Sender Copy Subject Prefix` setting.
* Added `Sender Copy Intro` setting.
* Added clear reply-to behaviour:

  * internal recipient email uses the submitted sender email as `Reply-To`;
  * sender copy email uses the first configured internal recipient email as `Reply-To`.
* Updated README with admin access URLs.
* Updated README with recipient, sender copy, CAPTCHA and security notes.
* Added `ai.yablonsky.io` project link.
* Kept site-specific language and text outside the reusable app.

## Why this matters

A normal contact form should work in both directions:

* the site owner receives the enquiry;
* the visitor receives a copy of what they submitted.

This helps the visitor remember the exact message they sent and keeps the reply flow clear.

## Security notes

Sender copy is controlled by the server-side `Send Copy to Sender` setting.

A copy can only be sent to the email address submitted in the form and only after the submission passes validation.

For public websites, anti-spam protection should stay enabled:

* Honeypot Enabled;
* Rate Limit Enabled;
* Minimum Submit Time Seconds;
* CAPTCHA provider where appropriate.

## Compatibility

Same as v1.0.2.

Tested with Frappe Framework v16.

## Author

Developed and maintained by [Yablonsky.io](https://yablonsky.io/).

AI tools and automation platform: [ai.yablonsky.io](https://ai.yablonsky.io/)
