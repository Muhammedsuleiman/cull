# Cull: design spec

Binding. Read it before touching any page, report or email in this kit. If code and this spec disagree, the spec wins until the spec is changed in a commit of its own.

**Direction:** A, Contact Sheet, chosen 17 Oct 2026 from `design/directions.html`. Research behind it: `design/RESEARCH.md`.

**Governs:** the website in `web/` (the React site that replaced `site/index.html` and `site/sample-audit.html`, which stay as the reference), `demo/audit_report.html` and `site/sample-audit.html` (both written by `demo/score.py`), `email/audit-ready.html`, `email/welcome.html`. Cold outreach (`outreach.md`) is plain text and is outside this spec on purpose.

## 0. The idea

Photographers cull a shoot: every frame on a contact sheet, a red china marker circling the keepers and crossing out the rest, frame numbers printed along the film edge. A lead audit is a cull of the inbox. So each inquiry is a numbered frame on black film, and the marker does the judging:

| Verdict | Mark | Word |
|---|---|---|
| Looks real | red hand-drawn circle around the frame | "looks real" |
| Unclear | red question mark in the frame's top right | "unclear" |
| Likely fake | red cross through the frame | "likely fake" |

Light mode is proof paper. Dark mode is the darkroom: the same lit frames on black.

## 1. Principles (each has a test)

1. **The vendor's own inquiries are the imagery.** No photos, no illustrations, no stock. *Test:* the page contains no `<img>` except `og.png`, and every frame shows real (or clearly labelled sample) inquiry data.
2. **The verdict never depends on colour.** Shape (circle, ?, cross) plus a word carries it everywhere, including emails and print. *Test:* view in greyscale; every verdict is still readable. Every frame has a screen-reader label with the verdict word.
3. **One red, and it only judges.** `mark` is used for marks, the logo ring, the headline ring, positive point weights, focus rings and link underlines. Never for body text, backgrounds or decoration. *Test:* no element has `background: var(--mark)`.
4. **Careful words.** "Looks real", "unclear", "likely fake", always with reasons beside them. Never "fake", "scam" or "bot" as a statement about a person. *Test:* no verdict label, heading or button says "Fake" on its own.
5. **Nothing leaves the browser.** The in-page audit makes no network request. The page's CSP sets `connect-src 'none'` and `form-action 'none'`, and nothing may weaken it. *Test:* run the audit with DevTools' Network tab open; no request after load.
6. **Works from 390 px to 1440 px, light and dark, with no horizontal page scroll.** *Test:* section 12.

## 2. Colour tokens

Defined once on `:root` and swapped under `@media (prefers-color-scheme: dark)`. No theme toggle.

| Token | Light | Dark | Role |
|---|---|---|---|
| `--bg` | `#F3EFE6` | `#11100E` | Page (proof paper / darkroom) |
| `--card` | `#FBF9F4` | `#221F1A` | Cards, inputs, envelope card |
| `--ink` | `#17140F` | `#EEE8DC` | Text, rules that matter, input borders |
| `--ink2` | `#5B554A` | `#A69E90` | Secondary text, labels |
| `--rule` | `#D6CFBF` | `#38332C` | Hairlines, card borders (decorative only) |
| `--film` | `#1A1815` | `#030303` | Film base behind frames, report header bar, offer block |
| `--frame` | `#FBF9F4` | `#34302A` | A frame (one inquiry) |
| `--edge` | `#E3A33F` | `#E8A845` | Edge print: frame numbers, roll captions, only on `film` |
| `--hole` | `#F3EFE6` | `#4A443B` | Sprocket holes |
| `--mark` | `#C8321E` | `#FF6B50` | China marker |
| `--btn` / `--btn-ink` | `#17140F` / `#FBF9F4` | `#EEE8DC` / `#11100E` | Primary button |

The offer block under an audit result sits on `film` in both modes with fixed text `#F3EFE6` (15.4:1) and `#CFC7B8` (10.6:1) and a `#FBF9F4` button.

**Measured contrast** (`python3 design/contrast.py`, WCAG):

| Pair | Light | Dark | Use |
|---|---|---|---|
| `ink` on `bg` / `card` / `frame` | 16.0 / 17.5 / 17.5 | 15.6 / 13.5 / 10.7 | text |
| `ink2` on `bg` / `card` / `frame` | 6.4 / 7.0 / 7.0 | 7.2 / 6.2 / 4.9 | text |
| `mark` on `bg` / `card` | 4.7 / 5.1 | 6.8 / 5.8 | text allowed (point weights, verdict labels) |
| `mark` on `frame` / `film` | 5.1 / 3.3 | 4.7 / 7.3 | strokes only on `film` in light |
| `edge` on `film` | 8.1 | 9.9 | edge print |

Rules: `rule` is never the only boundary of an interactive element (inputs use a 1.5 px `ink` border). Red text never sits on `film` in light mode.

## 3. Type

Google Fonts, one request (the website in `web/` self-hosts the same families and fallbacks through `next/font`; reports written by `score.py` keep this link):
`https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..800&family=DM+Mono:wght@400;500&family=Permanent+Marker&display=swap`

| Family | Fallbacks | Use |
|---|---|---|
| Archivo (variable, width axis) | `system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif` | Headlines, numbers, body |
| DM Mono | `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` | Labels, buttons, edge print, point weights, frame numbers |
| Permanent Marker | `'Marker Felt', 'Chalkboard SE', cursive` | Margin notes on the hero sheet only, always `aria-hidden` |

| Token | Size / line height | Weight, width, tracking | Use |
|---|---|---|---|
| Display | `clamp(38px, 4.4vw, 60px)` / 0.98 | 800, 112%, -2.5% | Hero H1 only |
| H2 | `clamp(30px, 3.6vw, 46px)` / 1.03 | 800, 112%, -2% | Section titles, max 22ch |
| Number | `clamp(46px, 6.6vw, 88px)` / 0.95 | 800, 115%, -3.5%, tabular | Cost per inquiry, cost per real lead |
| H3 | 18 to 22 px / 1.2 | 700, 106 to 108% | Card and step titles |
| Lead | `clamp(17px, 1.4vw, 19px)` / 1.55 | 400 | Section intros, max 60ch |
| Body | 16 px / 1.6 | 400 | Everything else, max 68ch |
| Label | 12 px / 1.4 mono | 500, caps, +8% | Kickers, field labels, table heads |
| Edge | 10 to 11 px mono | 500, caps, +12% | Only on `film` |

Inputs are 16 px so iOS does not zoom. Nothing below 10 px.

## 4. Space and layout

- Spacing steps: 4, 8, 12, 16, 24, 32, 48, 72, 96 px. Sections: `clamp(56px, 8vw, 104px)` top and bottom, divided by a 1 px `rule` hairline. No shadows anywhere.
- Container: max 1200 px, side gutter `clamp(16px, 4vw, 56px)` (16 px at 390). Nav, sections, report and footer all share it.
- Breakpoints: 900 px (two columns become one, nav links hide) and 480 px (phone details: 2-frame hero sheet, short tables).
- Hero: copy and sheet side by side at `1fr / 1.1fr` above 900 px.
- Audit tool: paste box and settings at `1.5fr / 1fr`; one column below 900 px.
- Corners: 2 px on buttons, inputs and the film strip. Everything else square.

## 5. Components

**Button.** Mono 13 px caps, +6% tracking, min height 48 px (40 px for `.sm`), 2 px radius. Primary: `btn` fill. Ghost: transparent with 1.5 px `ink` border. Text link button (`.linkbtn`): mono, underlined in `mark`. One primary per view.

**Film strip (`.sheet`).** `film` background, 22 px top and bottom padding, sprocket rows drawn with a repeating gradient in `hole` (9 px on, 11 px off, 7 px tall) 7 px from each edge. Edge print rows top and bottom in `edge`: roll caption on the left (for example "Cull 30 · sample roll" or "All 30 inquiries, in order of arrival"), count or frame pointer on the right, legend at the bottom ("○ looks real · ? unclear · ✕ likely fake").

**Frame (`.fr`).** `frame` background, aspect 3 : 2.4 (3 : 2.15 in the hero with message text), grid `repeat(auto-fill, minmax(100px, 1fr))`, three columns at 480 px and below. Content top to bottom: platform (mono caps), name, wedding date (mono). Frame number below the frame in `edge` (`1A`, `2A`...). The whole frame is a link to its reason card. Order is arrival order, always.

**Marks.** Inline SVG, `fill: none`, stroke `mark`, 2.6 px, round caps, `vector-effect: non-scaling-stroke`, overlapping the frame by 6 px on every side. Use exactly these paths (they are in `score.py` as `MARK` and in the page script):
- circle `M14 40 C 8 18, 36 5, 60 6 C 86 8, 98 24, 94 42 C 89 60, 56 68, 30 63 C 10 58, 3 44, 10 28 C 14 20, 22 14, 30 11` (viewBox 0 0 100 70)
- cross `M10 8 C 35 26, 62 46, 92 64 M 90 6 C 62 26, 36 46, 8 63`
- question mark `M78 20 C 78 10, 94 8, 94 19 C 94 27, 86 28, 86 35 M 86 43 L 86 44`
The same circle rings the logo and the word "real?" in the H1; a hand-drawn strike crosses out the platforms' cost per inquiry.

**Headline numbers (`.big`).** Three columns: platforms' quote (dimmed, struck through), cost per real lead (ringed), counts with small mark icons. Two columns at 760 px, one at 480 px. With no spend entered the two money slots say "Add your spend" in `ink2`.

**Reason card (`.nt`).** `card` with a `rule` border. Header: "Frame 2A · score +11" and the verdict word in `mark`. Name as H3, then platform, wedding date, received. Reasons as a mono list with the signed weight (`+3`, `−2`) in a 30 px column, positive in `mark`, negative in `ink2`. The message sits behind "Read the message".

**Form fields.** Label above in Label style, input on `card` with a 1.5 px `ink` border, 2 px radius, 12 px padding, min height 48 px, 16 px text. Hint below in 13.5 px `ink2`, linked with `aria-describedby`. The paste box is mono 14 px, at least 300 px tall. Selects use the same box with a drawn chevron. File upload is a ghost button over a transparent native input (keyboard focus shows on the button).

**Privacy note.** The boxed statement next to the form: card, 1.5 px `ink` border, bold first line "Nothing is uploaded." It is not optional.

**Tables.** Header row in Label style over a 1.5 px `ink` rule, body rows split by `rule` hairlines, numbers right-aligned and tabular. Row headers are `<th scope="row">`. Wrap wide tables in a focusable region (`role="region"`, `tabindex="0"`, `aria-label`). At 480 px, the platform table drops Unclear, Likely fake, Spend and Per inquiry.

**Envelope card (pricing).** `card`, 1.5 px `ink` border, a flap row with a dashed 1.5 px bottom border ("Founding member · 20 places"), the price in Number style at 60 px, and a ticked list (a small `ink` box with a `mark` tick).

**Offer block.** Only directly under an in-browser audit result: `film` block, edge-print caption, the question "Want this on every new inquiry, with a first reply drafted for the real ones?" and one button "Founding member, $39/month" to `{{STRIPE_PAYMENT_LINK}}`.

## 6. Signature details (keep all of them)

- The red ring around "real?" in the H1 and around the wordmark.
- Frame numbers with the letter A (`1A`, `16A`) in amber edge print.
- Sprocket holes on every film strip.
- Margin notes in marker on the hero sheet only ("real!", "same words ×6").
- The platforms' number struck through next to the ringed real number.

## 7. Imagery

None beyond the above. No photos of couples, rings, flowers or people. No logos of The Knot or WeddingWire. No icons except the three marks. `og.png` (1200 × 630) is a render of the hero sheet; regenerate it from the page, never draw a new one.

## 8. Motion and interaction

Almost none. Smooth scroll to anchors (off under `prefers-reduced-motion`). The result appears instantly, scrolls into view, and focus moves to its heading. Spend inputs update the numbers on every keystroke. Focus ring: 2 px `mark` outline, 3 px offset, on everything focusable.

## 9. Email

- Table layout, inline styles, 600 px max, web-safe fonts only: Arial/Helvetica for text, Courier New for labels and edge print. No web fonts, no images, no tracking pixels, no external CSS.
- Same palette: paper `#F3EFE6` outside, card `#FBF9F4`, film `#1A1815` header strip with amber `#E3A33F` caps, red `#C8321E` (links `#B8301C`) for marks only.
- Dark mode: `color-scheme` and `supported-color-schemes` metas, a `prefers-color-scheme: dark` block for Apple Mail and Outlook for Mac, `[data-ogsc]` and `[data-ogsb]` rules for Outlook.com. Every text colour is set inline on the element so a client that strips `<style>` still shows readable text, and the design survives Gmail's forced inversion because nothing relies on an image or on a background colour alone.
- One boxed fact per email (the numbers, or the forwarding address) with a 3 px red left rule. One button at most, as a bulletproof table cell.
- Glyphs in emails: ○ ? ✕ (`&#9675;`, `?`, `&#10005;`), always with the words beside them.
- The audit-ready email never pitches the paid plan (`outreach.md` rule). Cold outreach stays plain text.
- Footer: deletion promise, independence line, `{{BUSINESS_ADDRESS}}`, `{{CONTACT_EMAIL}}`.

## 10. Copy rules

- No em dashes, and no "X, not Y" slogans. Use full stops or commas.
- No testimonials, logos, user counts, star ratings or invented stats. Vendor quotes are real public reviews with the source linked beside each one, and The Knot's denial is shown alongside them.
- First person singular from Subomi ("I check each one by hand"). Plain US English, short sentences.
- Say "inquiry", never "lead" in headlines (vendors say inquiry); "cost per real lead" is the one exception, because it is the number.
- "Independent" appears near the top of the page and in every footer.

## 11. Do and don't

| Do | Don't |
|---|---|
| Show the verdict as mark plus word | Use colour alone, or a green tick / red badge |
| Keep red for judging | Fill buttons, backgrounds or icons with red |
| Keep frames in arrival order | Sort the contact sheet by verdict |
| Say "likely fake" with reasons | Say "fake", "scam" or "bot" about a person |
| Put sample data under a dashed "Sample" note | Show sample numbers anywhere without that note |
| Keep the CSP and the "Nothing is uploaded" box | Add analytics, a fetch, a form post or a third-party script |
| Use DM Mono for labels and numbers on film | Use Permanent Marker for anything a user must read |
| Hairlines and flat cards | Shadows, gradients, glass, blobs, rounded pills |
| Keep cold email plain text | Turn outreach into an HTML newsletter |
| Change `score.py` and `web/lib/scorer.ts` together | Change one scorer without running `node demo/parity.mjs` |

## 12. Before you ship a change

1. `node demo/parity.mjs` and `cd web && npm test`: Python, the static page and `web/lib/scorer.ts` agree on every fixture, the report CSS and sample data have not drifted, and the sample page renders the same markup as `score.py`.
2. `python3 design/contrast.py` passes.
3. Render every page at 390 px and 1440 px in light and dark (headless browser): `document.documentElement.scrollWidth` equals the viewport width, axe-core reports no violations, the sample audit and a messy paste both produce a result.
4. Grep the copy for em dashes (U+2014), and read every use of "fake": it may describe a verdict ("likely fake") or the problem, never a person.
