"""Source of the Formstack walkthrough on iyrexmedia.com (/formstack-gtm-tracking/).
Writes docs/walkthrough.json (json.dumps indent=1, ensure_ascii=False, no trailing newline).
Image URLs are filled in after upload (IMG map); run with the uploaded URLs."""
import json, sys

IMG = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
L = "https://iyrexmedia.com/gtm-form-listeners/formstack-forms/"
JSON_URL = "https://iyrexmedia.com/wp-content/uploads/gtm-form-listeners/formstack-gtm-container-v3.5.1-formstack.1.json"
TAG_URL = "https://iyrexmedia.com/wp-content/uploads/gtm-form-listeners/formstack-form-tracker-v3.5.1-formstack.1.gtm.txt"
GH = "https://github.com/Iyke76/formstack-gtm-form-tracker"


def fig(key, cap):
    u = IMG.get(key, "IMG:" + key)
    return ('<figure class="bc-shot"><a href="%s" target="_blank" rel="noopener"><img src="%s" alt="%s" loading="lazy"></a>'
            '<figcaption>%s</figcaption></figure>') % (u, u, cap, cap)


def note(html):
    return '<div class="bc-note">%s</div>' % html


def table(head, rows):
    h = "".join("<th>%s</th>" % c for c in head)
    b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % c for c in r) for r in rows)
    return '<div class="bc-table"><table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (h, b)


sections = []

sections.append(("Why GTM can't see a Formstack submit", (
 "<p>Most GTM form tracking starts with the built-in <strong>Form Submission</strong> trigger, a click trigger on the submit button, or a page view on the thank-you page. On a Formstack embed, all three let you down:</p>"
 "<ol><li><strong>No submit event to hear.</strong> When the visitor clicks Submit, Formstack's own code checks every field. Only when the form is valid does it send the form with a programmatic <code>form.submit()</code> call. That call skips the browser's submit event, so GTM's Form Submission trigger has nothing to catch.</li>"
 "<li><strong>Clicks are not leads.</strong> A click trigger on the Submit button fires on every attempt, including the ones Formstack rejects for an empty required field or a mistyped email.</li>"
 "<li><strong>The thank-you page counts visits, not leads.</strong> Formstack posts the form to its own servers (<code>{account}.formstack.com</code>) and then redirects to your thank-you page. A page view trigger on that page also counts refreshes, back-button visits, bookmarks and anyone who finds the URL.</li></ol>"
 "<p>The listener fixes this by working with Formstack instead of around it. It saves the form's final values at the exact moment Formstack really submits it, after its validation has passed. When the visitor lands on your thank-you page, it fires one <code>formstack_form_success</code> event for that saved submission, and only once.</p>"
 + table(["What happens on the page", "What GTM sees without the listener", "What the listener pushes"], [
   ["Visitor types into the form", "Nothing", "<code>ec_form_interaction</code> (once, no personal data)"],
   ["Clicks Submit, Formstack shows errors", "A click (if you track clicks)", "<code>formstack_form_failed</code> with the names of the fields that failed"],
   ["Formstack accepts the form and redirects", "Nothing, then a thank-you page view", "<code>formstack_form_success</code> on the thank-you page, with the lead's details"],
   ["Visitor refreshes the thank-you page", "Another page view", "Nothing"],
   ["Visitor leaves without submitting", "Nothing", "<code>formstack_form_abandon</code> with the last field and progress"]])
)))

sections.append(("What you get", (
 "<p>Three events you can build on, plus two diagnostic ones:</p>"
 + table(["dataLayer event", "When it fires", "Use it for"], [
   ["<code>formstack_form_success</code>", "On your thank-you page, once, for a form Formstack actually submitted", "GA4 <code>generate_lead</code> key event, Google Ads conversion, Meta Lead, CRM"],
   ["<code>formstack_form_failed</code>", "After a Submit attempt that Formstack rejected", "GA4 <code>form_failed</code>: which fields stop people"],
   ["<code>formstack_form_abandon</code>", "A started form left without submitting (tab closed, tab hidden, page changed)", "GA4 <code>form_abandon</code>: where people give up. Analytics only, never an ad conversion"],
   ["<code>ec_form_interaction</code>", "First real input in a form", "Form start step in a GA4 funnel"],
   ["<code>ec_tracker_initialized</code>", "Once per page load", "Checking the listener loaded"]])
 + "<p>The success event carries the lead's email, phone, first and last name and address in the format Google Enhanced Conversions and Meta expect, the Formstack form ID, the button text, a unique <code>ec_event_id</code> for deduplication, and where the visitor came from (source, medium, click ID). You choose how much of the contact data reaches the dataLayer; more on that under privacy below.</p>"
)))

sections.append(("Limitations, before you start", (
 "<ol><li><strong>You need a thank-you page on your own domain.</strong> The success event fires on that page. If the form shows Formstack's own message after submitting, or redirects to another domain, no success event fires (failed, abandon and interaction events still work).</li>"
 "<li><strong>The form has to be in the page, not in an iframe.</strong> Use Formstack's JavaScript embed. With the iframe embed, the form lives on Formstack's domain and no script on your page can read it.</li>"
 "<li><strong>Spam that passes Formstack's validation counts.</strong> The listener counts real submits, not good leads. Keep Formstack's spam protection on and import qualified leads to Google Ads later if you can.</li>"
 "<li><strong>Multi-page Formstack forms are not verified yet.</strong> The events work; the abandon event just does not report which page the visitor left on.</li>"
 "<li><strong>Formstack can change its renderer.</strong> This guide was tested on renderer 7.56.3 (December 2026). Test again after a big Formstack update.</li></ol>"
)))

sections.append(("Before you begin", (
 "<ul><li>Google Tag Manager installed on every page of the site, including the thank-you page.</li>"
 "<li>A GA4 web data stream and its Measurement ID (<code>G-...</code>).</li>"
 "<li>For Google Ads: a lead conversion action set up for Google Tag Manager, with its conversion ID and label.</li>"
 "<li>The Formstack form embedded with the <strong>JavaScript</strong> embed code.</li>"
 "<li>The form set to redirect to a thank-you page on your site after it is submitted, with a URL that contains <code>thank-you</code>, <code>thanks</code>, <code>confirmation</code> or <code>success</code> (or add your own word to the config).</li>"
 "<li>Any old Formstack click or thank-you page conversion written down, so you can pause it after this one is live. Running both counts every lead twice.</li></ul>"
)))

sections.append(("Option A: import the ready-made GTM container", (
 "<p>This is the fastest way: one file adds the listener and everything around it.</p>"
 "<ol><li><a class=\"uft-download\" href=\"%s\" download>Download the GTM container JSON</a>, or get <code>formstack-gtm-container.json</code> from the <a href=\"%s\">GitHub repository</a>.</li>"
 "<li>In GTM, go to <strong>Admin</strong>, then <strong>Import Container</strong>, and choose the file.</li>"
 "<li>Choose your workspace. Under <strong>Choose an import option</strong>, pick <strong>Merge</strong>, then <strong>Rename conflicting tags, triggers and variables</strong>.</li>"
 "<li>Check the summary says <strong>0 Modified, 0 Deleted</strong>, then click <strong>Confirm</strong> (or <strong>Add to workspace</strong>).</li></ol>"
 % (JSON_URL, GH)
 + fig("formstack-gtm-import-merge-rename", "Import with Merge and Rename conflicting. The summary should show only additions.")
 + note("<p><strong>Never choose Overwrite</strong> on a workspace you use. Overwrite replaces the whole workspace with the file, so every tag, trigger and variable that is not in the file is deleted. With Rename, anything that clashes with your container gets <code>_import_1</code> added to its name and GTM rewires the imported tags to the renamed copy.</p>")
 + "<p>Everything lands in one folder called <strong>Formstack Form Listener (iyrexmedia.com)</strong>:</p>"
 + fig("formstack-gtm-imported-folder", "The imported folder: listener, three triggers, GA4 and Google Ads tags, and the variables they use.")
 + "<p>Now fill in your own IDs. Open each of the three <code>Const -</code> variables and replace the placeholder:</p>"
 + table(["Variable", "Replace with", "Where to find it"], [
   ["<code>Const - GA4 Measurement ID</code>", "<code>G-XXXXXXXXXX</code>", "GA4, Admin, Data streams, your web stream"],
   ["<code>Const - Google Ads Conversion ID</code>", "The numbers after <code>AW-</code>", "Google Ads, Goals, your lead conversion, Tag setup, Use Google Tag Manager"],
   ["<code>Const - Google Ads Lead Label</code>", "The conversion label", "Same screen as the conversion ID"]])
 + fig("formstack-gtm-const-ads-id", "A Const variable after import. Replace 000000000 with your own ID.")
 + "<p>Two last checks:</p><ul><li>If your container already has a Google Analytics tag for the same stream, or a Google Ads tag for the same account, delete the imported <code>Google Analytics - GA4 stream</code> or <code>Google Ads - Account</code> tag.</li>"
 "<li>Turn on <strong>user-provided data</strong> in your Google tag settings, so Google Ads can use the lead's details for Enhanced Conversions.</li></ul>"
)))

sections.append(("Option B: set it up by hand", (
 "<p>Prefer to build it yourself, or adding it to a busy container? These are the pieces the import creates.</p>"
 "<h3>1. The listener tag</h3>"
 "<ol><li><a class=\"uft-download\" href=\"%s\" download>Download the GTM tag</a> (or copy <code>formstack-form-tracker.gtm.html</code> from GitHub).</li>"
 "<li>In GTM, <strong>Tags</strong>, <strong>New</strong>, tag type <strong>Custom HTML</strong>. Paste the whole file. It already has the <code>&lt;script&gt;</code> wrapper and a config block at the top.</li>"
 "<li>Trigger: <strong>All Pages</strong>. The tag must load on the form pages and on the thank-you page.</li>"
 "<li>Name it <code>cHTML - Formstack form listener</code> and save.</li></ol>"
 % TAG_URL
 + fig("formstack-gtm-listener-tag", "The listener as a Custom HTML tag on All Pages.")
 + "<h3>2. Three Custom Event triggers</h3>"
 + table(["Trigger name", "Event name"], [
   ["<code>CE - formstack_form_success</code>", "<code>formstack_form_success</code>"],
   ["<code>CE - formstack_form_failed</code>", "<code>formstack_form_failed</code>"],
   ["<code>CE - formstack_form_abandon</code>", "<code>formstack_form_abandon</code>"]])
 + "<h3>3. Data Layer Variables</h3>"
 "<p>Create a Data Layer Variable (version 2) for each key you will use. Name them <code>Dlv - </code> plus the key: <code>form_id</code>, <code>form_name</code>, <code>form_cta</code>, <code>form_position</code>, <code>ec_detection_method</code>, <code>ec_event_id</code>, <code>ec_failed_field_count</code>, <code>ec_abandon_stage</code>, <code>ec_abandon_field</code>, <code>ec_fields_completed</code>, <code>ec_fields_total</code>, <code>ec_time_on_form_s</code>, and for Enhanced Conversions <code>ec_email</code>, <code>ec_phone</code>, <code>ec_first_name</code>, <code>ec_last_name</code>, <code>ec_street</code>, <code>ec_city</code>, <code>ec_region</code>, <code>ec_postal_code</code>, <code>ec_country</code>.</p>"
 "<p>For the failed fields, add a Custom JavaScript variable <code>cJS - failed_fields</code> that turns the list into one text value:</p>"
 "<pre class=\"uft-pre\"><code>function () {\n  var f = {{Dlv - ec_failed_fields}};\n  return Object.prototype.toString.call(f) === '[object Array]' ? f.join(',') : undefined;\n}</code></pre>"
 "<h3>4. Three GA4 event tags</h3>"
 + table(["Tag", "Event name", "Trigger", "Parameters"], [
   ["<code>GA4 - generate_lead</code>", "<code>generate_lead</code>", "CE - formstack_form_success", "form_id, form_name, form_cta, form_position, detection_method"],
   ["<code>GA4 - form_failed</code>", "<code>form_failed</code>", "CE - formstack_form_failed", "form_id, form_name, failure_reason, failed_fields, failed_field_count"],
   ["<code>GA4 - form_abandon</code>", "<code>form_abandon</code>", "CE - formstack_form_abandon", "form_id, form_name, abandon_stage, abandon_field, abandon_trigger, fields_completed, fields_total, time_on_form"]])
 + fig("formstack-gtm-ga4-form-abandon", "GA4 - form_abandon: event name, parameters and the abandon trigger.")
 + note("<p><strong>Keep contact data out of GA4.</strong> None of these GA4 tags send email, phone or name. Google's terms do not allow personal data in GA4 event parameters.</p>")
)))

sections.append(("Google Ads conversion with Enhanced Conversions", (
 "<p>The success event already carries the lead's details, normalised the way Google wants them: email lowercased, phone in E.164 format (<code>+15551234567</code>), and Formstack's Name and Address subfields split into first name, last name, street, city, state, ZIP and country.</p>"
 "<ol><li>Create a <strong>User-Provided Data</strong> variable, type <strong>Manual configuration</strong>, and map each field to its Data Layer Variable (<code>Dlv - ec_email</code>, <code>Dlv - ec_phone</code> and so on). Blank values are skipped.</li>"
 "<li>Create a <strong>Google Ads Conversion Tracking</strong> tag with your conversion ID and label.</li>"
 "<li>Set <strong>Transaction ID</strong> to <code>{{Dlv - ec_event_id}}</code>. Each lead gets its own ID, so Google Ads never counts the same push twice.</li>"
 "<li>Tick <strong>Include user-provided data from your website</strong> and choose the User-Provided Data variable.</li>"
 "<li>Trigger: <code>CE - formstack_form_success</code>.</li></ol>"
 + fig("formstack-gtm-google-ads-conversion", "The Google Ads lead conversion: transaction ID from ec_event_id, user-provided data and the success trigger.")
 + "<p><strong>Meta:</strong> send your Lead event on the same trigger, and pass <code>ec_event_id</code> as the event ID on both the Pixel and the Conversions API so Meta counts the lead once.</p>"
 "<p><strong>Do not</strong> send <code>form_abandon</code> or <code>form_failed</code> to Google Ads or Meta as conversions. They are for finding problems in the form, not for bidding.</p>"
)))

sections.append(("Test it before you publish", (
 "<p>Open GTM <strong>Preview</strong>, connect to the page with the form, and run these checks with clearly marked test entries (and delete them in Formstack afterwards).</p>"
 "<h3>1. The listener loads</h3><p>On the form page you should see <code>ec_tracker_initialized</code>, with <code>ec_platforms_detected: [\"formstack\"]</code> and <code>ec_forms_attached: 1</code>. If not, the tag is not firing or the form is in an iframe.</p>"
 "<h3>2. A failed submit</h3><p>Type a name and email, leave required fields empty and click Submit. Expect one <code>formstack_form_failed</code> with <code>ec_detection_method: \"validation_message\"</code> and <code>ec_failed_fields</code> listing the fields Formstack marked. There is no email or name in it. Also check the other direction: type into a field, click into the next one and switch tabs. Formstack may flag the field you left, but that is not a submit, so no failed event should fire.</p>"
 + fig("formstack-failed-event-live", "A rejected submit on a live Formstack form: formstack_form_failed names the 7 invalid fields, never their values. The panel shows the dataLayer push; form IDs are masked.")
 + "<h3>3. An abandon</h3><p>Fill a few fields and switch to another tab. Expect <code>formstack_form_abandon</code> with <code>ec_detection_method: \"visibility_hidden\"</code>, the last field you were in, how many fields were complete and the seconds spent. After a failed submit the stage is <code>after_error</code>; otherwise <code>before_submit</code>.</p>"
 + fig("formstack-abandon-event-live", "Leaving after a failed submit: formstack_form_abandon with stage after_error, 4 of 16 fields done. Nothing that was typed is in it.")
 + "<h3>4. A real submit</h3><p>Fill every field with test data and submit. Formstack redirects to your thank-you page, where you should see one <code>formstack_form_success</code> with <code>ec_detection_method: \"stored_recall\"</code>, the contact keys, the Formstack form ID and an <code>ec_event_id</code>. If you switched tabs earlier and came back to submit, it also carries <code>ec_resumed: true</code>.</p>"
 + fig("formstack-success-event-tag-assistant", "The success event in Tag Assistant on the thank-you page. Contact values and the form ID are masked here.")
 + "<h3>5. A refresh</h3><p>Refresh the thank-you page. Nothing new should fire.</p>"
 "<h3>6. In GA4 and Google Ads</h3><p>Open GA4 <strong>Admin, DebugView</strong> and check <code>generate_lead</code> arrives with its parameters. In Google Ads, the conversion's diagnostics shows the tag as active once a real conversion has been recorded, and Enhanced Conversions coverage after a few days of real leads.</p>"
 "<p>Then submit the GTM container. In the browser console, <code>window._ecFormTrackers.formstack.status()</code> shows the version, consent state, attached forms and the last event at any time.</p>"
)))

sections.append(("Report on it in GA4", (
 "<ol><li>In GA4, <strong>Admin, Events</strong>: mark <code>generate_lead</code> as a <strong>key event</strong>. Leave <code>form_failed</code> and <code>form_abandon</code> as normal events.</li>"
 "<li>In <strong>Admin, Custom definitions</strong>, register the parameters you want to report on:</li></ol>"
 + table(["Parameter", "Register as", "Scope and unit"], [
   ["<code>form_id</code>, <code>form_name</code>", "Custom dimension", "Event"],
   ["<code>failure_reason</code>, <code>failed_fields</code>", "Custom dimension", "Event"],
   ["<code>abandon_stage</code>, <code>abandon_field</code>, <code>abandon_trigger</code>", "Custom dimension", "Event"],
   ["<code>failed_field_count</code>", "Custom metric", "Event, Standard"],
   ["<code>fields_completed</code>, <code>fields_total</code>", "Custom metric", "Event, Standard"],
   ["<code>time_on_form</code>", "Custom metric", "Event, Seconds"]])
 + "<p>Then build a <strong>Funnel exploration</strong>: step 1 <code>ec_form_interaction</code> (if you send it to GA4) or a page view of the form page, step 2 <code>generate_lead</code>. Add a second exploration on <code>form_abandon</code> broken down by <code>abandon_field</code> and <code>abandon_stage</code>. The field with the most abandons after an error is usually the first thing to fix. Filter out <code>abandon_trigger = visibility_hidden</code> when you compare with leads, because some of those visitors come back and submit.</p>"
)))

sections.append(("Privacy and consent", (
 "<p>Set <code>piiMode</code> in the config block at the top of the listener:</p>"
 + table(["piiMode", "What the dataLayer gets", "What stays in the browser"], [
   ["<code>'plain'</code> (default)", "Normalised email, phone, name and address", "A copy for the thank-you page"],
   ["<code>'hashed'</code>", "Email and phone only as SHA-256 hashes", "Session storage only, no readable contact data"],
   ["<code>'none'</code>", "No contact data and no hashes", "Session storage only, no contact data"]])
 + "<ul><li>Failed and abandon events never carry contact data or anything typed, in any mode.</li>"
 "<li>The listener reads Google Consent Mode v2, OneTrust and Cookiebot. With analytics consent denied, nothing fires and nothing is stored. With ad consent denied, events still fire without contact data.</li>"
 "<li>Password, card, SSN, IBAN, API key, token and similar fields are always stripped.</li></ul>"
)))

sections.append(("Troubleshooting", (
 table(["What you see", "Likely cause", "Fix"], [
   ["No <code>ec_tracker_initialized</code>", "Tag not firing, or analytics consent denied", "Check the All Pages trigger and your consent banner in Preview"],
   ["<code>ec_forms_attached: 0</code>", "Form is in an iframe", "Switch to Formstack's JavaScript embed"],
   ["No success on the thank-you page", "Tag not on that page, the URL has no thank-you word, or the redirect goes to another domain", "Fire the tag on All Pages, add the word with <code>extraThankYouPatterns</code>, redirect to your own domain"],
   ["Success fires twice", "An old Formstack tracker or a thank-you page conversion is still live", "Remove the old tag or pause the old conversion"],
   ["Failed event without field names", "Older listener build", "Update to the current version from GitHub"],
   ["Contact keys empty", "PII consent denied, or <code>piiMode</code> is <code>'hashed'</code> or <code>'none'</code>", "Expected. Check <code>ec_pii_redacted</code> and the config"],
   ["Events in Preview but not live", "Container not published, or a cache plugin delays GTM", "Publish, then exclude GTM from JavaScript delay settings"]])
 + "<p>Set <code>debug: true</code> in the config while testing to see <code>[EC]</code> logs in the console.</p>"
)))

faq = [
 ("Can Google Tag Manager track Formstack form submissions?", "Yes, with a listener. GTM's built-in Form Submission trigger cannot see Formstack's submit because Formstack sends the form in code without a submit event. The free Formstack listener saves the form at that moment and pushes formstack_form_success on your thank-you page."),
 ("Why doesn't the GTM Form Submission trigger work with Formstack?", "Formstack validates the form itself and then calls form.submit() in JavaScript. That call does not fire the browser's submit event, which is what the Form Submission trigger listens for."),
 ("Do I need a thank-you page to track Formstack conversions?", "For the success event, yes: set the form to redirect to a thank-you page on your own domain. Failed, abandon and interaction events work without one."),
 ("Does it work with Formstack's iframe embed?", "No. The listener has to read the form in your page, so use Formstack's JavaScript embed. A form in an iframe lives on Formstack's domain."),
 ("Should I also use Formstack's Google Analytics plugin?", "You can, but don't count leads from both. Pick the listener's generate_lead as your key event and leave the plugin's events as extra detail, or turn the plugin off."),
 ("Can I send Formstack leads to Google Ads with Enhanced Conversions?", "Yes. The success event carries normalised email, phone, name and address. Map them into a User-Provided Data variable on your Google Ads conversion tag, and use ec_event_id as the transaction ID."),
 ("Does the listener send personal data to GA4?", "Not with the GA4 tags in this guide. Contact data is only for ad platform tags, and you can switch it to hashed-only or off with piiMode."),
 ("Is the Formstack listener free?", "Yes. It is MIT licensed and on GitHub, with a ready-made GTM container to import."),
]

data = {
 "title": "How to Track Formstack Form Submissions in Google Tag Manager and GA4",
 "intro": ("<p>Formstack is great at collecting leads and terrible at telling Google Tag Manager about them. The form submits in its own code, sends the visitor through Formstack's servers and back to your thank-you page, and GTM's built-in triggers never see a real submit. So most Formstack setups count button clicks or thank-you page views, and the numbers in GA4 and Google Ads drift away from the leads in Formstack.</p>"
           "<p>This guide sets up a free listener that counts one lead per real Formstack submit, reports the submits Formstack rejects and the visitors who give up, and passes the lead's details to Google Ads Enhanced Conversions. You can import everything as one GTM container or build it by hand. Tested on a live Formstack form (renderer 7.56.3) in December 2026.</p>"),
 "tldr": ("<p>GTM cannot see a Formstack submit on its own. Add the free Formstack listener (import the container or paste one Custom HTML tag), redirect the form to a thank-you page on your site, and you get <code>formstack_form_success</code> once per real lead, plus <code>formstack_form_failed</code> and <code>formstack_form_abandon</code>. Send the success to GA4 as <code>generate_lead</code> and to Google Ads with Enhanced Conversions.</p>"),
 "business": ("<p>If you pay for traffic to a page with a Formstack form, the number that matters is how many real leads it produces. Counting clicks or thank-you page views overstates it, and Google Ads then optimises toward the wrong thing. This setup counts a lead only when Formstack accepts the form, gives Google Ads the lead's details so more conversions are matched to your ads, and shows you which fields make people give up, so you can fix the form instead of buying more clicks.</p>"),
 "sections": [[h, b] for h, b in sections],
 "faq": [[q, a] for q, a in faq],
 "closing": "<p>If you'd rather have this installed and checked for you, I can help.</p>",
 "related": ('<p><strong>Related:</strong> <a href="%s">Formstack listener</a> · <a href="%s">GitHub repository</a> · '
             '<a href="https://iyrexmedia.com/gravity-forms-gtm-tracking/">Gravity Forms walkthrough</a> · '
             '<a href="https://iyrexmedia.com/gtm-form-listeners/">All GTM form listeners</a></p>') % (L, GH),
 "seo": {"title": "Formstack Google Tag Manager Tracking: GA4 and Google Ads Setup",
         "desc": "Track Formstack form submissions in Google Tag Manager: one GA4 lead per real submit, failed submits, form abandonment and Google Ads Enhanced Conversions. Free container.",
         "kw": "Formstack Google Tag Manager", "slug": "formstack-gtm-tracking",
         "card": "GTM can't see a Formstack submit on its own. Here's how to count one lead per real submit, with failed submits, abandons and Enhanced Conversions."},
}
s = json.dumps(data, indent=1, ensure_ascii=False)
assert "—" not in s
open("docs/walkthrough.json", "w", encoding="utf-8").write(s)
words = len(__import__("re").sub("<[^>]+>", " ", s).split())
print("ok words~", words)
