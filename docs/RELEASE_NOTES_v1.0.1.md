# Frappe Contact Form App v1.0.1

Documentation and frontend default text cleanup release.

## Changes

- Replaced project-specific localized public examples with neutral English examples.
- Removed non-English built-in fallback text from the public embed script.
- Kept custom frontend labels configurable through data attributes.
- Kept site-specific localization outside the reusable app documentation.
- No database schema changes.
- No API changes.
- No installation changes.

## Compatibility

Same as v1.0.0.

Tested with Frappe Framework v16.

## Upgrade

Pull the latest version and rebuild assets:

    bench get-app frappe_contact_form https://github.com/Alex-Yablonsky/frappe-contact-form
    bench --site your-site.example.com migrate
    bench build --app frappe_contact_form
    bench --site your-site.example.com clear-cache
    bench --site your-site.example.com clear-website-cache
