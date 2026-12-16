# Formstack GTM Form Tracker

Outcome-based form tracking for Formstack forms in Google Tag Manager.

This standalone tracker pushes dataLayer events when a Formstack form is really submitted and the visitor lands on your thank-you page, when Formstack shows validation errors after a submit attempt, and when someone starts a form and leaves without submitting. It is built for GTM, GA4, server-side GTM, Meta CAPI and Google Enhanced Conversions workflows where button-click tracking is too noisy.

Works with the current Formstack form renderer (React, v4 schema). Checked against renderer 7.56.3.

## Why this exists

Formstack embeds do not fire a submit event that GTM can see. The renderer validates the form, then submits it with a programmatic `form.submit()`, posts to `{account}.formstack.com` and redirects to your thank-you page. GTM's Form Submission trigger never sees it, click tracking counts validation failures and double clicks, and a thank-you page view counts refreshes and direct visits.

This script saves the form's final values at the moment Formstack really submits it, then fires the success event on your thank-you page only for a form that was submitted.

## Files

| File | Use case |
| --- | --- |
| `formstack-form-tracker.js` | Raw JavaScript for GitHub, CDN, or custom hosting. Do not wrap this file in another `<script>` tag when loading by URL. |
| `formstack-form-tracker.gtm.html` | GTM Custom HTML paste-ready version. Includes the `<script>` wrapper. |
| `formstack-gtm-container.json` | Ready-made GTM container to import: listener, GA4 and Google Ads tags, triggers and variables. |

## Events

The tracker pushes these events to `window.dataLayer`:

```text
formstack_form_success
formstack_form_failed
formstack_form_abandon
ec_form_interaction
ec_tracker_initialized
```

### Success event

`formstack_form_success` fires on your thank-you page (`stored_recall`) when:

- the visitor submitted a Formstack form on your site (Formstack's own submit ran after its validation passed),
- Formstack redirected back to a page on the same domain whose URL looks like a thank-you page (`thank-you`, `thanks`, `confirmation`, `success` and more; add your own with `extraThankYouPatterns`),
- and the stored submission is fresh (`ttlMs`, 10 minutes).

A refresh or a direct visit to the thank-you page never fires it, and a repeat for the same form and email inside 5 minutes is suppressed.

### Failure event

`formstack_form_failed` fires when the visitor clicked Submit (or pressed Enter) and Formstack rendered validation errors within `submitWindowMs`. Formstack also checks each field as the visitor leaves it; those field-level checks never count as a failed submit.

By default (`failedPayload: 'minimal'`) a failed event carries no contact data, hashes or raw field values. It keeps the form metadata, `ec_detection_method`, and `ec_failed_fields` / `ec_failed_field_count` (field names only). Set `failedPayload: 'full'` to include the contact keys.

### Abandon event

`formstack_form_abandon` fires when someone started a form and left without submitting it. See [Form abandonment](#form-abandonment).

### Diagnostic events

`ec_form_interaction` fires once per form after the first real user input. It contains metadata only, not PII.

`ec_tracker_initialized` fires once per page load so you can confirm the script loaded even before a test submission.

## Payload example

Default (lean) success payload, `event` first:

```js
{
  event: "formstack_form_success",
  ec_name: "Jane Doe",
  ec_first_name: "Jane",
  ec_last_name: "Doe",
  ec_street: "12 Main St",
  ec_city: "Austin",
  ec_region: "TX",
  ec_postal_code: "78701",
  ec_email: "jane@example.com",
  ec_phone: "+15551234567",
  form_name: "quote_request",
  form_cta: "Submit Form",
  form_platform: "formstack",
  form_position: "top",
  form_index: 1,
  form_id: "1234567",
  ec_event_id: "uuid-v4",
  ec_detection_method: "stored_recall",
  ec_submit_attempt: 1,
  ec_time_to_submit_s: 72,
  ec_fast_submit: false,
  ec_last_source: "google",
  ec_click_id: "Cj0KCQ...",
  ec_click_id_type: "gclid"
}
```

Formstack Name and Address fields are split into subfields (`field123-first`, `-last`, `-address`, `-city`, `-state`, `-zip`, `-country`). The tracker maps each one to the matching `ec_*` key, which is what Google Enhanced Conversions and Meta CAPI want.

Lean rules (`payload: 'lean'`, the default):

- `event` is always the first key.
- No `ec_attribution` object, `ec_first_landing`, `ec_first_referrer`, `ec_first_ts` or `ec_time_to_submit_ms`. The compact attribution keys stay.
- No `form_url`. GA4 already records the page as `page_location`.
- `ec_tracker_version` and `ec_dedupe_basis` only with `debug: true`.
- Blank, null and undefined keys are removed.
- `payload: 'full'` restores the full key set, including `form_url`.

Other payload rules:

- `form_id` is the Formstack form ID.
- `form_cta` is the submit button's label.
- Fields hidden by Formstack's conditional logic (disabled inputs) are never collected.
- `rawFields` adds `ec_raw_fields`. It also accepts an array as an allowlist, for example `rawFields: ['field123456']`.
- `hashPii: true` adds `ec_email_sha256` and `ec_phone_sha256`.
- `form_name` comes from a hidden field (see [form_name](#form_name)).
- Before each push, keys from an earlier push that the new push does not set are cleared, so one form's raw fields or failed fields never leak into the next event.

When PII consent is denied, contact keys, hashes and raw fields are removed and `ec_pii_redacted: true` is added.

## Privacy modes

`piiMode` decides what contact data leaves the browser.

| `piiMode` | Payload | Browser storage (thank-you recall) |
| --- | --- | --- |
| `'plain'` (default) | Normalized `ec_email`, `ec_phone`, name and address keys | Full copy in localStorage and sessionStorage |
| `'hashed'` | No plain contact keys. Email and phone only as `ec_email_sha256` / `ec_phone_sha256` | Minimal copy in sessionStorage only (form name, allowlisted and choice fields, hashes). localStorage copy removed |
| `'none'` | No contact keys and no hashes | Minimal copy in sessionStorage only. localStorage copy removed |

- `'hashed'` turns `hashPii` on and waits up to `hashWaitMs` (300 ms) for the hash, so an instant submit still gets it.
- In `'hashed'` and `'none'` mode without an allowlist, `ec_raw_fields` keeps only select, radio and checkbox values.
- Failed events carry no contact data in any mode unless `failedPayload: 'full'`.

Recommended config when GA4 is the only consumer:

```js
window.EC_FORM_CONFIG = {
  piiMode: 'none',
  rawFields: false,
  payload: 'lean',
  failedPayload: 'minimal'
};
```

### form_name

A stable label per form purpose keeps triggers working when a form is rebuilt with a new ID.

1. In the Formstack builder, add a **Hidden** field and set its default value to your label, for example `quote_request`.
2. Formstack names the input after the field ID (`field123456`). Find it in the form's HTML or in `ec_raw_fields` with `rawFields: true`, and set `formNameField: 'field123456'`.

The value is pushed as `form_name` on success, failed and abandon events. It is never treated as a name or other contact field.

## Form abandonment

`formstack_form_abandon` tells you who started a form and left without submitting, which field they stopped on, how far they got and how long they spent. It never sends what was typed.

- **Started**: the first input or change that leaves a field with a value (browser autofill counts). Focus alone does not count. Hidden, disabled, redacted and `form_name` fields are ignored.
- **Exit signals**: `pagehide`, the tab going hidden (`abandonOnHidden`, catches mobile app closes), and an SPA route change to another path. The first signal wins, at most one abandon per form per page load.
- **Never fires** when the form was submitted (Formstack's own submit ran and the page is leaving for the thank-you page), analytics consent is denied, or `trackAbandon` is false. A Submit click that fails validation does not count as submitted.
- **Stages**: `before_submit` (never submitted) and `after_error` (Submit clicked, Formstack showed validation errors, no submit).
- If the visitor switches tabs (abandon with `visibility_hidden`), comes back and submits, the success on the thank-you page carries `ec_resumed: true`.

```js
{
  event: "formstack_form_abandon",
  form_id: "1234567",
  form_name: "quote_request",
  form_platform: "formstack",
  form_position: "top",
  form_index: 1,
  ec_detection_method: "pagehide",    // pagehide | visibility_hidden | spa_route
  ec_abandon_stage: "before_submit",  // before_submit | after_error
  ec_abandon_field: "field123456",    // last field focused, same key as ec_raw_fields
  ec_fields_completed: 9,
  ec_fields_total: 16,
  ec_time_on_form_s: 47,
  ec_event_id: "uuid-v4"
}
```

Formstack notes:

- Fields are keyed by input name (`field123456`, `field123456-first`), so `ec_abandon_field` matches `ec_raw_fields` and `ec_failed_fields`.
- `ec_form_step` is not sent: multi-page Formstack forms have not been verified yet.
- Turn it off with `trackAbandon: false`.

## Quick start in GTM

1. Open Google Tag Manager.
2. Create a new **Custom HTML** tag.
3. Paste the contents of `formstack-form-tracker.gtm.html`.
4. Trigger it on **All Pages - Page View** (it must also run on the thank-you page).
5. Preview the container.
6. Submit a real Formstack test form and let it redirect to your thank-you page.
7. Confirm `formstack_form_success` appears on the thank-you page. Click Submit with a required field empty to see `formstack_form_failed`. Type into a field and close or switch the tab to see `formstack_form_abandon`.
8. Create GA4, server-side GTM, Meta CAPI or Enhanced Conversions tags that listen for the events.

## Import a ready-made GTM container

`formstack-gtm-container.json` holds the listener plus everything to use it, built for GTM's new tagging experience (Google Analytics and Google Ads destination tags, no legacy Google tag):

- `cHTML - Formstack form listener v3.5.0` on All Pages
- `Google Analytics - GA4 stream` and `Google Ads - Account` destination tags on Initialization
- GA4 events `generate_lead`, `form_failed` and `form_abandon` (no contact data sent to GA4)
- `Google Ads - Lead conversion` with Enhanced Conversions from the `ec_*` keys and `ec_event_id` as the transaction ID
- Custom Event triggers for the three events, Data Layer Variables and a User-Provided Data variable, all in one folder

To use it:

1. In GTM go to Admin, Import Container, and choose the file.
2. Pick a new or existing workspace, choose **Merge**, then **Rename conflicting tags, triggers and variables**. Never choose Overwrite on a workspace you use: it deletes everything not in the file.
3. Open the three `Const -` variables and enter your GA4 Measurement ID, Google Ads conversion ID (numbers only) and lead conversion label.
4. If your container already has a Google Analytics or Google Ads tag for the same stream or account, delete the imported destination tag.
5. In the container's Settings, turn on user-provided data so Enhanced Conversions can use the lead's details.
6. Preview, submit a test form, then publish.

## Loading as raw JavaScript

If you host `formstack-form-tracker.js` yourself, load it on every page (form pages and thank-you pages):

```html
<script src="https://your-domain.example/formstack-form-tracker.js"></script>
```

Do not use `formstack-form-tracker.gtm.html` as a hosted JavaScript file. It is only for GTM Custom HTML paste-in use.

## Configuration

Define `window.EC_FORM_CONFIG` before loading the tracker:

```html
<script>
window.EC_FORM_CONFIG = {
  debug: false,
  hashPii: false,
  piiMode: "plain",
  payload: "lean",
  failedPayload: "minimal",
  formNameField: "form_name",
  trackAbandon: true,
  abandonOnHidden: true,
  dedupe: true,
  submitWindowMs: 15000,
  ttlMs: 600000,
  defaultCountryCode: "1",
  extraThankYouPatterns: []
};
</script>
```

| Option | Default | What it does |
| --- | --- | --- |
| `debug` | `false` | Enables `[EC]` console logs. Use in GTM Preview/testing only. |
| `hashPii` | `false` | Adds `ec_email_sha256` and `ec_phone_sha256` when possible. Forced on by `piiMode: 'hashed'`. |
| `piiMode` | `'plain'` | `'plain'`, `'hashed'` (email and phone only as SHA-256) or `'none'` (no contact data). See [Privacy modes](#privacy-modes). |
| `hashWaitMs` | `300` | In hashed mode, how long to wait for the SHA-256 before pushing. |
| `rawFields` | `false` | `true` adds `ec_raw_fields`. An array is an allowlist, e.g. `['field123456']`. |
| `redactFields` | `[]` | Extra field names always stripped. |
| `payload` | `'lean'` | `'lean'` sends only keys with a use; `'full'` restores the full key set. |
| `failedPayload` | `'minimal'` | `'minimal'` keeps contact data off failed events; `'full'` includes it. |
| `formNameField` | `'form_name'` | Input name of the Hidden field pushed as `form_name` (on Formstack, `field` plus the field ID). |
| `trackAbandon` | `true` | Push `formstack_form_abandon` when a started form is left unsubmitted. `false` registers no listeners. |
| `abandonOnHidden` | `true` | Also treat the tab going hidden as an exit. `false` uses only `pagehide` and route changes. |
| `countryCodeField` | `''` | Exact field name holding an ISO2 or dial code for phone normalization. |
| `dedupe` | `true` | Suppresses duplicate success events for the same form/email/phone within 5 minutes. |
| `submitWindowMs` | `15000` | How long after a Submit click validation errors count as a failed submit, and how long after Formstack's submit the page counts as leaving for the thank-you page. |
| `ttlMs` | `600000` | Freshness window for stored form data used by the thank-you page recall. |
| `defaultCountryCode` | `"1"` | Country code used for phone normalization when the form has no country. Set `""` to disable. |
| `extraThankYouPatterns` | `[]` | Additional URL substrings that identify thank-you pages. |

Always stripped, whatever the config: password, card, SSN and IBAN style fields, plus API key, secret, access/auth token, CSRF and nonce fields.

Need the plainest payload, with contact data on every event? Use `payload: 'full'`, `failedPayload: 'full'`, `piiMode: 'plain'` and `trackAbandon: false`.

## Consent

The tracker checks consent before firing events or writing storage.

Auto-detected consent systems:

- Google Consent Mode v2
- OneTrust
- Cookiebot

You can override consent with `window.EC_FORM_CONSENT_CHECK` before the tracker loads:

```html
<script>
window.EC_FORM_CONSENT_CHECK = function () {
  return {
    analytics: true,
    pii: false
  };
};
</script>
```

| Consent state | Behavior |
| --- | --- |
| `analytics: false` | No events fire and no storage is written (events are queued and replayed if consent is granted on the same page). |
| `pii: false` | Events can fire, but contact keys, hashes and raw fields are removed. Storage and recall data are redacted. |

If no CMP or override is detected, the tracker defaults to full consent. You are responsible for matching this behavior to your site and legal requirements.

## PII warning

The success payload can include:

- `ec_email`, `ec_phone`
- `ec_name`, `ec_first_name`, `ec_last_name`
- `ec_street`, `ec_city`, `ec_region`, `ec_postal_code`, `ec_country`
- `ec_raw_fields` (with `rawFields`)

`form_name` is a label you choose, so keep personal data out of it.

Do not send raw PII to GA4. GA4 terms prohibit PII in event parameters.

Recommended approaches:

- Use server-side GTM and hash values before forwarding to ad platforms.
- Use `piiMode: 'hashed'` (only hashed email and phone reach the browser's dataLayer) or `piiMode: 'none'` when no tag needs contact data.
- Explicitly exclude raw PII fields from GA4 Event tags.
- Use raw fields only for first-party CRM workflows where you are allowed to process the data.
- Never send `formstack_form_abandon` to ad platforms as a conversion, and never attach contact data to it.

## GA4 reporting

Failed events:

- `failure_reason` = `{{Dlv - ec_detection_method}}`, `failed_fields` = a Custom JavaScript variable that joins `ec_failed_fields` with commas, `failed_field_count` = `{{Dlv - ec_failed_field_count}}`.
- Register `failure_reason` and `failed_fields` as event-scoped **custom dimensions**, and `failed_field_count` as an event-scoped **custom metric** (unit Standard).

Abandonment: a GA4 event tag named `form_abandon` on a Custom Event trigger matching `_form_abandon$` (regex), with:

- `form_id`, `form_name`;
- `abandon_stage` = `{{Dlv - ec_abandon_stage}}`, `abandon_field` = `{{Dlv - ec_abandon_field}}`, `abandon_trigger` = `{{Dlv - ec_detection_method}}`;
- `fields_completed`, `fields_total`, `time_on_form` (from `ec_time_on_form_s`).

Register `abandon_stage`, `abandon_field` and `abandon_trigger` as event-scoped custom dimensions, and `fields_completed`, `fields_total`, `time_on_form` as event-scoped custom metrics (unit Standard; `time_on_form` can use Seconds). Then build a funnel exploration from `ec_form_interaction` (form start) to `form_abandon` / `form_submit`, broken down by `abandon_field` and `abandon_stage`.

Don't send `form_url` (GA4 has `page_location`), and drop `form_platform` on single-platform sites.

## Detection methods

Every success/failure/abandon event includes `ec_detection_method`.

```text
stored_recall        success, on the thank-you page
validation_message   failed, Formstack errors after a Submit attempt
pagehide             abandon, the page was closed or left
visibility_hidden    abandon, the tab went hidden
spa_route            abandon, the site changed page without a reload
```

## Debugging

Console logs are disabled by default for privacy. To enable logs in GTM Preview:

```html
<script>
window.EC_FORM_CONFIG = {
  debug: true
};
</script>
```

You can also inspect tracker status in the browser console:

```js
window._ecFormTrackers.formstack.status()
```

The status output includes the tracker version, consent state, forms attached, last event, secure-context status, runtime config and per-form abandonment state.

## Browser support

The script uses standard browser APIs including `MutationObserver`, `localStorage`, `sessionStorage`, `history.pushState`, `crypto.randomUUID` (with fallback) and `crypto.subtle` for optional hashing. Hashing requires a secure context, usually HTTPS. ES5 only, so it passes GTM's Custom HTML compiler.

## Known limitations

- Contact fields: a text field whose label doesn't look like a name (Roof Type, Project Location) is kept out of `ec_name`. A text field with no label is still treated as part of the name, so give every field a label.
- The success event needs a thank-you page on your own domain. If the form's After Submit setting shows a Formstack-hosted message or redirects to another domain, no success fires (the interaction, failed and abandon events still work).
- Formstack renderer markup can change. Always test on a real page before publishing GTM changes.
- Bot or spam submissions that pass Formstack validation count as success.
- Multi-page Formstack forms have not been verified; `ec_form_step` is not sent.
- Do not run this tracker on the same page as an older combined Formstack tracker: each Formstack submit would be counted twice.
- Phone normalization is best-effort. Raw values remain in `ec_raw_fields` when PII consent and `rawFields` allow them.

## Suggested GTM triggers

```text
Event name equals formstack_form_success
Event name equals formstack_form_failed
Event name matches RegEx _form_abandon$     (its own GA4 form_abandon tag)
Event name equals ec_form_interaction
Event name equals ec_tracker_initialized
```

## Version

Current version: `3.5.1-formstack.1`

## License

MIT. See `LICENSE`.

## Author

Iyke Abel  
LinkedIn: https://www.linkedin.com/in/iykeabel/  
Email: abeliyke05@gmail.com
