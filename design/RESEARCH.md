# Design research: wedding lead checker

Researched 17 October 2026 for the design pass. Product research lives in `~/Desktop/web-niche-research/01_small_business.md` (candidate #1). Sample data comes from the kit's `demo/sample_inquiries.csv` (Dana, a wedding photographer in Columbus, OH, 30 inquiries from 17 Sep to 16 Oct 2026).

Anything I could not check directly is marked **(unverified)**.

---

## 1. The buyer's world

The buyer is a wedding photographer, venue, DJ or planner who sells **dates**. A photographer has roughly one Saturday a week to sell, so every inquiry is a question about a date. They are visual people who judge a stranger by the look of the thing they send.

### Objects they handle every week

| Object | What it looks like | What it gives the design |
|---|---|---|
| **The cull** (photographers) | Thousands of frames reduced to a few hundred. In Lightroom, P flags a pick and X flags a reject; stars and colour labels rank the rest. Aftershoot sells AI culling on exactly this verb ("learns how you cull"). Before digital, the same job was a contact sheet, a loupe and a red china marker: circles on the keepers, crosses through the rest, frame numbers along the film edge. | Culling is the exact mental model of a lead audit. Pick, reject, check. A red grease-pencil circle is the most honest "this one is real" mark a photographer knows. |
| **The invitation suite** | Main invitation, details card, reply card, envelope with liner, often letterpress on heavy cotton paper, deckled edges, vellum wrap, wax seal, calligraphed names. The reply card reads "Kindly reply by…" with "joyfully accepts / regretfully declines". | A report laid out as a suite: the main card carries the one number, enclosures carry the detail, a reply card per inquiry. "Regrets" is a polite, wedding-native word for "not a real couple". |
| **The pricing guide** | Every vendor sends a PDF pricing guide to inquiries (inquiry #22 in the sample asks for one). Most are built in Canva: serif display (Cormorant, Playfair, Bodoni), letterspaced sans caps, cream, sage, dusty blue, terracotta, full-bleed photos. | This is their house style. Familiar, but a page that copies it looks like one more vendor template. Borrow the vocabulary and leave the clichés behind. |
| **"Featured on" badges** | Vendors put "As featured in" strips on their sites (Style Me Pretty, Junebug, Green Wedding Shoes, Magnolia Rouge) and submit styled shoots to blogs and magazines. Being published is status. | An editorial, magazine-cover treatment speaks to what they aspire to. The audit can be "the issue about your inquiries". |
| **The calendar** | Saturdays booked, held, open. "Is June 12 open?" is the first question in most real inquiries. Retainers hold a date. | Dates are the currency. Every real inquiry in the sample names one; most automated ones do not, or name one that has passed. |
| **Lead notification emails** | The Knot and WeddingWire send a notification for each inquiry with name, date, guest count and message, and the vendor replies in the WeddingPro inbox **(exact template unverified)**. | The raw material we score. Forwarding these is the onboarding. |
| **CRM paperwork** | HoneyBook and Dubsado "smart files": proposal, contract, invoice, retainer in one link. Clean, white, friendly sans. | The tools they already pay for. Our report should feel at least as finished as a HoneyBook proposal. |

### Their vocabulary
inquiry (they say inquiry more than lead), booked, the date is open, hold, retainer, second shooter, sneak peek, gallery, cull, storefront, listing, Best of Weddings badge, styled shoot, featured, ghosted, "fake brides" (the New Yorker headline, April 2025), "Hello Photographer" (the giveaway greeting).

### The red flags vendors already use
From WeddingPro's own guide (https://pros.weddingpro.com/blog/how-to-spot-fake-lead-wedding-scam): disjointed or "overly generic" messages, "overly generous offerings", requests that do not fit the business ("asking about florals when you're a photographer"), replies that ignore what you sent, the same message across platforms, urgency, pressure to go off-platform, checks or wire transfers, requests for bank details or a home address. Florists in the New Yorker piece called the messages "robotic" and "eerily similar" (via https://floranext.com/are-fake-brides-wasting-florists-time-what-you-need-to-know/). The research report adds phone numbers spelled out in words and missing date, venue or budget.

All of these show up in the 30-row sample: six near-identical "Hello Photographer… Kindly get back to me" messages, a phone number written as words (#9), an overpayment check scam (#13), a WhatsApp request (#29), a venue-and-catering question sent to a photographer (#7, #23), dates already past (#11, #18), throwaway inbox domains (yopmail, mailinator, guerrillamail, sharklasers).

### Colour and type they live with
- **Paper:** cream, ecru, cotton white, kraft. Ink in navy, charcoal, oxblood. Foil in gold or copper on invitations.
- **Darkroom and lightbox:** warm proof paper, black film base, amber safelight, red china marker.
- **Editorial:** black and white with a single bold accent, Didone headlines, wide margins, folio lines.
- **Type:** Didone and Garamond-style serifs, letterspaced small caps, calligraphy scripts, plus the plain sans of their CRM and gallery tools.

---

## 2. Landing pages they already trust

Fetched 17 Oct 2026 unless marked.

| # | Product | URL | What it does well | What it does badly or what to avoid |
|---|---|---|---|---|
| 1 | Flodesk | https://flodesk.com | Sells on design itself: "Email marketing that's different by design". The hero is a carousel of real, beautiful emails. Beloved by exactly this crowd. | Leans on a big ROI stat ("$1 returns $40") that is industry boilerplate. |
| 2 | Pic-Time | https://pic-time.com | Dark, gallery-first hero; the product's output (galleries) is the imagery. "Start for free", 30 days, no card. 30+ print-lab logos as proof. | Generic "Your Vision, Delivered" headline. |
| 3 | Aftershoot | https://aftershoot.com | The AI product photographers already trust. Frames AI as assistive ("learns how you cull") and keeps the photographer in charge. "No credit card · No per-image fees". | Stats pile-up (4.9/5, 94%, 39+ hours, 64%) that we could not honestly match. |
| 4 | Pixieset | https://pixieset.com | "Designed for photographers." Real galleries as imagery, named photographers with portfolio links. "Free forever" tier. | Numbers wall (1M users, 6B photos). |
| 5 | ShootProof | https://www.shootproof.com | Serif and sans pairing, warm palette, real client galleries. "$0 in commission" is a sharp, specific promise. | Busy feature list. |
| 6 | Showit | https://showit.com | Shows real customer websites; endorsements from industry names (Jenna Kutcher, Jasmine Star). 14 days, no card. | Copy is generic ("Build Your Dream Website", "stinking easy"). |
| 7 | Dubsado | https://www.dubsado.com | Says plainly what it does: "Book clients, send contracts and get paid". Live demo offer. | Diverse-entrepreneur stock imagery and a logo strip. |
| 8 | Aisle Planner | https://www.aisleplanner.com | Speaks to fatigue: "Tired of doing it all?" Google reviews widget. | Laptop screenshot hero, generic "Software for Event Pros". |
| 9 | VSCO Workspace | https://www.vsco.co/workspace | Names competitors and offers free migration; "a real life human team". | Dashboard screenshots. |
| 10 | HoneyBook | https://www.honeybook.com | The category default CRM; now bundles lead-scoring alerts per the research report. | **(Unverified: site would not resolve from here.)** |
| 11 | WeddingPro (The Knot) | https://pros.weddingpro.com | The seller of the leads. Its post on fake leads says it "does not send, and has never sent, 'fake leads'" and frames many as couples using templates. | This is the voice our buyer distrusts. Our page must not sound like it. |
| 12 | Tack Tools Pro | https://www.capterra.ca/software/1095014/Tack-Tools-Pro | Closest precedent: instant reply plus refund requests for Thumbtack, $79 flat. | **(Unverified: listing returned 403.)** |

**Pattern:** every trusted page uses the product's own output as the hero image (galleries, emails, websites), offers a free start with no card, and names real customers. We can do the first two honestly from day one. We cannot do the third yet, so we replace it with transparency (published rules, a real sample report, a named founder).

---

## 3. Trust signals for this buyer

### What earns trust
- **Their own data first.** "Forward your last 30 inquiries, get the report back, keep it." The proof arrives before any ask.
- **The output as the hero.** A finished, beautiful sample report on the page, built from the 30-row sample and labelled as sample.
- **Published scoring rules.** Every flag explained in plain words ("Same message seen word for word in other inboxes"). They can check our work against their own gut.
- **Careful language.** The kit's labels are "looks real", "unclear" and "likely fake", always with the reasons beside them. Never "fake" as a statement of fact about a person, matching the legal-tone rule in the research and The Knot's own framing.
- **Independence.** We don't sell leads, so we have no reason to grade them kindly.
- **Month to month.** They resent 12-month directory contracts.
- **Control over replies.** Drafted replies they approve, in their voice, with their packages. An unsupervised bot replying to a real couple is their nightmare.
- **A real person's name** on the outreach and the page, with a reply-to that a human reads.

### What makes them suspicious (cold traffic)
- Anything that sounds like a directory sales rep: "maximize your visibility", "boost bookings", guarantees.
- "AI-powered" as the headline. AI is the thing flooding their inbox.
- Asking for The Knot or WeddingWire login.
- Testimonials or logos they can't trace. This crowd knows each other; invented praise gets found out in a Facebook group.
- Countdown timers, "only 3 spots left".
- An outreach email that itself reads like a bot inquiry. If our cold email opens "Hello Photographer", we are the problem we claim to solve. Use their name, their city and one specific detail.
- Heavy HTML newsletter emails from a stranger. A plain, personal note reads as a person.

---

## 4. The AI-slop list to avoid
- Purple or blue gradients.
- Floating blobs, glassmorphism, glows.
- Generic dashboard screenshots with fake charts.
- Emoji bullets.
- Stock photos of smiling couples or "diverse team" photos.
- Inter-only typography.
- "Revolutionize your workflow", "supercharge", "unlock".
- Fake logos, fake testimonials, invented user counts.

### Category-specific slop to avoid
- Blush pink and gold script on everything (the cheap end of wedding design).
- A Canva pricing-guide clone: Playfair plus letterspaced Montserrat on beige.
- Robots, shield icons, red alarm badges. The tone is calm and exact.

---

## 5. What this means for the directions
1. Use a real artefact from their world as the frame for the report: the cull, the suite, the magazine.
2. Make the sample audit the hero image in every direction.
3. The headline number is **cost per real lead** ($44.54 in the sample), set big, beside the cost per inquiry the platforms quote ($19.30).
4. Verdicts in three states, using the kit's labels: looks real, unclear, likely fake. Colour is never the only signal (shape, mark or word too).
5. Outreach email: personal, plain, table-based, email-safe fonts, readable when a mail client forces dark mode.
