# Outreach copy

Plain text only. No images, no tracking pixels, no attachments, at most one link per email. Send each email individually from a real inbox with Subomi's name on it. Stop the sequence the moment a vendor replies.

Placeholders:
- `{{first_name}}`: owner's first name from `leads.csv`. If blank, open with "Hi there," or "Hi {{business_name}} team,".
- `{{personal_line}}`: one sentence written by hand from the `personalisation_note` column. It must be true and specific, and it must show you looked at their work. No compliments you can't back up.
- `{{platform}}`: "The Knot" or "WeddingWire", whichever their listing is on.
- `{{SITE_URL}}`, `{{AUDIT_EMAIL}}`, `{{STRIPE_PAYMENT_LINK}}`, `{{BUSINESS_ADDRESS}}`: filled once before sending starts.

## Subject lines

1. `how many of your inquiries were real?`
2. `your {{platform}} inquiries`
3. `free lead audit for {{business_name}}`

Use 1 as the default. Test 2 against it on alternate days. Keep 3 for follow-up 2. All three are lowercase on purpose, so they read like a note from a person.

## Email 1: the free audit

> Subject: how many of your inquiries were real?
>
> Hi {{first_name}},
>
> {{personal_line}}
>
> I'm writing because vendors on The Knot and WeddingWire have been saying, in reviews and in a class action, that most of their inquiries are bots or scams. And when a real couple does write in, the reply can get buried under the rest.
>
> I've built a simple check for this. Forward me your last 30 inquiries and within 24 hours I'll send back a report: which ones look real, which look fake and why, and what each real lead actually cost you at your listing price. It's free, there's no card, and you keep the report.
>
> This is what a report looks like (made from invented inquiries): {{SITE_URL}}/sample-audit.html
>
> Want me to run yours? Reply "yes" and I'll send the address to forward them to.
>
> Subomi
> Cull
>
> {{BUSINESS_ADDRESS}}
> You're getting this because your business is listed on {{platform}}. This is a one-off offer of a service. If you'd rather not hear from me, reply "stop" and I won't email you again.

Example `{{personal_line}}` drawn from a note: "I saw your gallery from the Franklin Park Conservatory wedding, and the greenhouse light in those portraits is lovely." Keep it to one sentence. If the note is thin, use something plain and true instead: "I came across your listing while looking at photographers around Columbus."

## Follow-up 1 (3 to 4 days later, same thread)

> Hi {{first_name}},
>
> Quick follow-up on the free lead audit.
>
> The number most vendors find useful is cost per real lead. If you pay $300 a month and get 30 inquiries, the platform's maths says $10 a lead. If only 12 of those are real couples, it's $25.
>
> If you'd like your own number, forward your last 30 inquiries to {{AUDIT_EMAIL}} and tell me what you pay each month. I'll have it back to you within a day.
>
> Subomi
>
> {{BUSINESS_ADDRESS}}
> Reply "stop" and I won't email again.

## Follow-up 2 (6 to 7 days after follow-up 1, last email)

> Subject: free lead audit for {{business_name}}
>
> Hi {{first_name}},
>
> Last note from me on this.
>
> The offer stands: send your last 30 inquiries to {{AUDIT_EMAIL}} and I'll tell you which look real, which don't, and what each real one cost you. No card, nothing to install.
>
> I'm also taking twenty founding members who want every new inquiry checked as it comes in, with a first reply drafted for the real ones. It's $39 a month, month to month, with a full refund in the first 30 days if it isn't worth it. Details are on {{SITE_URL}} if that's useful later in the season.
>
> Either way, good luck with the 2027 bookings.
>
> Subomi
>
> {{BUSINESS_ADDRESS}}
> This is my last email. Reply "stop" if you'd like to be removed from my list now.

## Handling the five likeliest replies

Reply within a few hours during US daytime. Keep replies as short as the vendor's message.

### 1. "Yes" / "Sure, send it"

> Great, thanks {{first_name}}. Forward your last 30 inquiries (fewer is fine) to {{AUDIT_EMAIL}}. Forwarding the notification emails works best. Pasting them into one email or sending screenshots also works.
>
> Also tell me roughly what you pay each platform a month and the area you cover. I'll send the report back within 24 hours.

Then: run `demo/score.py` on what they send, read every result by hand, correct anything the rules got wrong, and send the report with two or three plain sentences on what stood out. Do not mention the paid plan in the report email. Mention it only if they ask "what next?" or reply positively. In that case:

> Glad it was useful. If you want this on every new inquiry as it arrives, with a first reply drafted for the real ones, the founding plan is $39 a month, month to month, refund in the first 30 days if it isn't worth it: {{STRIPE_PAYMENT_LINK}}. No pressure either way.

### 2. "What's the catch?" / "How much is this?"

> No catch. The audit is free and you keep the report. I'm doing them to see whether vendors want this checked every month. If they do, there's a paid version at $39 a month that checks each new inquiry as it lands and drafts a first reply for the real ones. You don't need it to get the audit.

### 3. "Our leads are fine" / "We left The Knot" / "We already use HoneyBook for this"

> Fair enough, thanks for letting me know. If you ever want a second opinion on a batch, the offer stands. I won't follow up again.

(If they mention HoneyBook or another CRM, don't argue. Optionally add one line: "The difference is that it covers every platform in one report and gives you cost per real lead per platform." Then stop.)

Mark them `not_now` in the tracker and remove them from the sequence.

### 4. "Are you with The Knot?" / "Is this a scam?" / "I'm not comfortable sending couples' details"

> Good question to ask. I'm not connected to The Knot, WeddingWire or any lead platform, and I never ask for your platform login. I'm Subomi, an independent developer, and the site with the full rules and privacy terms is {{SITE_URL}}.
>
> On the couples' details: I only use them to make your report, I never contact anyone, and audit data is deleted 30 days after the report goes out. If you'd rather, you can blank out names, emails and phone numbers before forwarding. The check still works on the message text, dates and locations, though the email checks won't run.

### 5. "Stop" / "Unsubscribe" / "Not interested" / an angry reply

Remove them from every list the same day, well inside the 10 business days CAN-SPAM allows. Add their address and domain to the suppression list. Either send nothing, or one line:

> Understood, you're removed and won't hear from me again. Sorry for the bother.

Never argue, never send a follow-up, never re-add them from a later list.

## CAN-SPAM checklist (US)

These are cold commercial emails, so the US CAN-SPAM Act applies. Each email must:

- [ ] **Have accurate header information.** The From name and address are Subomi's real name and a real inbox on a domain he controls. Never use Subomi's monitored work address or any address on that domain.
- [ ] **Have an honest subject line** that matches the content. The three above do.
- [ ] **Identify itself as a solicitation.** The footer line "This is a one-off offer of a service" does this plainly.
- [ ] **Include a valid physical postal address:** `{{BUSINESS_ADDRESS}}`. A street address, a US Postal Service PO box, or a private mailbox registered under USPS rules all qualify. It must be filled before the first send.
- [ ] **Explain how to opt out.** Every email has "reply 'stop'" in the footer. The opt-out must keep working for at least 30 days after sending.
- [ ] **Honour opt-outs within 10 business days** (aim for same day), never charge or ask for anything to opt out, and never sell or pass on an opted-out address.
- [ ] **Stay responsible for anyone sending on your behalf.** If a sending tool or assistant is used, the same rules apply.

Also:
- Only use business email addresses the vendor published on their own website (that is how `leads.csv` was built). No guessed or pattern-built addresses.
- Keep a suppression list (`suppression.csv`: email, domain, date, reason) and check every new list against it before sending.
- Send nothing to anyone outside the US from this sequence, since other countries' rules differ (for example Canada's CASL needs prior consent).
