# Changelog

## 3.5.1-formstack.1 (2026-12-16)

- \* A plain text box whose label doesn't look like a name is no longer joined into `ec_name`. When the name was collected in a plain text box, every other plain text box was added to it (for example the address: "Jane Doe 123 Test St"). The label is read only for this check: it is never sent, and no new contact keys are filled from labels. The built-in Name and Address fields work as before, and fields with no label behave exactly as before.
- `formstack-gtm-container.json` updated to 3.5.1-formstack.1.

## 3.5.0-formstack.1 (2026-12-11)

First public release. Formstack only, rebuilt on the shared tracker core used by the other listeners (privacy modes and form abandonment). Replaces the earlier private combined tracker (v1.0.0, Formstack plus a franchise CMS module).

Every change is a config option: `payload: 'full'`, `failedPayload: 'full'`, `piiMode: 'plain'` and `trackAbandon: false` give the full payload with contact data on every event and no abandonment, apart from the fixes marked *.

### Formstack

- Checked against the current Formstack renderer (7.56.3, v4 schema): it still submits with a programmatic `form.submit()` and no submit event, posts to `{account}.formstack.com` and redirects. The tracker saves the final values at that submit and fires `formstack_form_success` on the thank-you page (`stored_recall`).
- Name and Address subfields (`-first`, `-last`, `-address`, `-city`, `-state`, `-zip`, `-country`) fill `ec_first_name`, `ec_last_name`, `ec_street`, `ec_city`, `ec_region`, `ec_postal_code` and `ec_country`.
- Fields hidden by conditional logic (disabled) are never collected.
- `formNameField` reads a Formstack Hidden field by its input name (`field123456`).

### Core (shared with the other listeners)

- Email and phone validation (invalid values dropped, phone always E.164), country code from a country field, attribution keys, consent queue and replay, `ec_submit_attempt`, failed field names.
- Storage key `ec_formstack_form_data`, debug API `window._ecFormTrackers.formstack.status()`.

### Privacy and payload

- `event` is the first key in every push.
- `piiMode`: `'plain'` (default), `'hashed'` (email and phone only as SHA-256) or `'none'` (no contact data). `'hashed'` waits up to `hashWaitMs` (300 ms) for the hash so an instant submit still gets it.
- `rawFields` accepts an array as an allowlist. In hashed or none mode without one, `ec_raw_fields` keeps only select, radio and checkbox values.
- `failedPayload: 'minimal'` (default): `formstack_form_failed` carries no contact data, hashes or raw fields. Field names and the count stay.
- `payload: 'lean'` (default): no `ec_attribution` object, first-touch detail, `ec_time_to_submit_ms` or `form_url`, debug-only keys only with `debug`, blanks removed.
- Stale keys from an earlier push are cleared before the next push, so one form's data never leaks into another event.
- In hashed and none mode the copy kept for thank-you pages has no plain contact data and lives in sessionStorage only.
- Heartbeat adds `ec_pii_mode` and `ec_abandon`; `status()` lists every option and per-form abandon state.

### Form abandonment

- New event `formstack_form_abandon`: a started form left without submitting, on `pagehide`, the tab going hidden or an SPA route change. One per form per page load.
- Payload: form metadata, `ec_abandon_stage` (`before_submit` or `after_error`), `ec_abandon_field`, `ec_fields_completed`, `ec_fields_total`, `ec_time_on_form_s`. Never field values, contact keys, hashes or raw fields, in any mode.
- Only Formstack's own submit (after validation passed) suppresses the abandon, so a Submit click that fails validation still lets it fire.
- A success after the visitor came back to a hidden tab carries `ec_resumed: true`.
- `trackAbandon` (default `true`) and `abandonOnHidden` (default `true`).

### Fixes compared with v1.0.0

- \* `ec_failed_fields` names the fields Formstack marked as invalid. The current renderer draws the error message first and marks the field a moment later; the names are now read after that.
- \* `formstack_form_failed` fires only after a Submit attempt. v1.0.0 also fired it when Formstack checked a field as the visitor left it, for example on switching tabs mid-form.
- \* Failed events no longer carry the visitor's email, phone, name or field values (v1.0.0 sent them).
- \* Sensitive fields are always stripped: password, card, SSN, IBAN, API key, secret, token, CSRF and nonce. v1.0.0 had no redaction.
- \* A thank-you page only fires a success for a form that was submitted. v1.0.0 also fired it for a form that was only typed into.
- \* `form_url` no longer reaches the dataLayer in lean mode. It stays in `payload: 'full'`.
- \* With PII consent denied, all contact keys including the address keys are stripped.
