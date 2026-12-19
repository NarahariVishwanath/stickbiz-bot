# Daily 5 PM market-wrap video (from 19 Dec 2026, 16:9)
- **Style:** a bright TV news package, with the Lemo-Opuscar "Broadcast News Package" grammar made brighter.
  - Light gradient background with soft yellow light bands.
  - Each section's photo sits behind the frame, washed and blurred.
  - Charts are drawn on white panels.
- **Order:**
  1. Hook graphic.
  2. Sting: the STICKBIZ plate slams in, then flies to the corner as the bug.
  3. Today's rundown: a date block and 5 rows, under the greeting only; then straight into the first fact (no teaser).
  4. 6–9 sections, news first; the LAST one is the split-flap closing board ("…hare/laal nishaan mein band hue"). Each is opened by a yellow band wipe, with its own lower-third strap (tab + English headline + Hinglish line) and source line.
  5. Recap: the rundown is ticked off.
  6. Disclaimer card.
  7. End card: YOUR TURN question, SUBSCRIBE, mascot.
- **Graphics:** split-flap closing board; sector bars; gainer/loser bars; big number; two-value compare; paper document (reports, company news); cause → effect chain; dated cards; statement card; verdict stamp.
- **Sound:** a synth news theme (major key, 120 BPM) only in the breaks, silent under the voice; flaps, whooshes, stamps, paper.
- **Crawl:** a SUBSCRIBE · COMMENT strip along the bottom edge for the whole video (owner, 20 Dec 2026).
- **Voice:** index names said as-is ("Nifty fifty"); levels and points rounded down when spoken.
- **Fonts:** Bebas Neue, Poppins, Space Mono.

# Current look of StickBiz Brief Shorts (from 5 Dec 2026: Newsroom for news, Cards for IPO + movers + commodity)

Owner's pick on 4 Dec 2026 ("B news + C IPO") from the samples in the content folder
`youtube_growth/template_samples_2026-12-04`. `config.json` "looks" maps each slot to a look; both reuse the Story Map
timing (render2.py segments, beats, caption chunks, mouth sync) and only change what is drawn.

**Newsroom** (`bot/newsroom.py`, slots am / pm / night / explain)
- Every frame: a real photo or clip, darkened, slow pan (segment `bg`, chosen by `build_script.pick_bg`: the story's
  own clip beat first, else keyword map `BG_KEYS`, never the same one twice in a Short; credited in the description).
- Top: red tag (BREAKING · NIGHT NEWS / STORY 1/2 · tag) + "STICKBIZ BRIEF · 9 PM", yellow per-story progress bar.
- Headline: Bebas Neue, line 1 white, line 2 yellow. Data: compare → big bars, bignum → yellow chip, icons/flow →
  dark tiles with arrows, movers → green/red rows, chain (9 PM explainer) → 2–4 stacked steps with yellow down-arrows, newest outlined, clip → the photo becomes the background + red label.
- Captions: Poppins ExtraBold, white with black outline, the word being said in yellow. "NEXT >" teaser before each
  story change. Footer: photo credit (hook) or the story's sources.
- Since 19 Dec 2026 the news Shorts (8 AM, 4 PM) are one fast recap: hook → 5–7 one-beat stories ("STORY 3/6",
  progress bar, NEXT >) → close, with no opening recap card. The explainer keeps the order below.
- Order since 17 Dec 2026: recap → hook → stories → close. Opening recap "IN 10 SECONDS" (explainer: "IN ONE LINE"):
  white flash, then one big line per story popping in. Close "YOUR TURN": yellow box with the pinned-comment
  question, SUBSCRIBE, mascot, disclaimer. No Thought of the Day (removed 17 Dec 2026).

**Cards** (`bot/cards.py`, slots ipo / movers / commodity)
- Light blue-grey page, navy brand pill with the slot pill (IPO WATCH · 12:30 PM), story dots.
- One white shadowed card per beat: blue kicker (Story 1 of 2 · tag), two-line navy/blue headline, then rounded bars,
  a huge number, icon tiles, a rounded photo/clip inset or gainers/losers rows; sources at the card foot.
- Captions in a white pill (said word blue), mascot bottom-right. Hook: big number card + red question card.
- Glowing SUBSCRIBE button (owner, 4 Dec 2026) under the caption on every hook/story frame (y 1450, above the
  Shorts title overlay) and bigger on the quote and recap: red glow breathes every 1.6 s, a shine sweeps every 3 s,
  the bell rings (`cards.glow_button`).
- Quote card, recap cards with icons, blue YOUR TURN card with the pinned-comment question, SUBSCRIBE, disclaimer.

---

# Current look of StickBiz Brief Shorts (Story Map fusion, from 1 Dec 2026)

Renderer: `bot/storymap.py` (chosen by config.json "look"/"look_from"; produce.yml runs bot/<look>.py). Built to keep
viewers to the last story by fusing an explainer-trader style (roadmap, chapters, flat data drawings, captions, payoff)
with an editorial-poster style (kinetic narration type, one red accent). Photos and icons stay in full colour
(owner, 2 Dec 2026; `editorial.MONO = True` brings back the old black-and-white subjects).

Voice (from 1 Dec 2026): ElevenLabs "Shyam – Strong and Authoritative", multilingual v2, no speed-up, clarity chain;
it reads each part's `voice` text (Hindi in Devanagari, names/terms in English); captions show the Roman Hinglish `cap`.

- Cold open: number slam, then TODAY'S MAP — a red line with one stop per story, "N STORIES · STAY TILL THE END",
  our CC0 3D man at stop 1.
- Progress map strip under the top bar (replaces the ticker): "2/5", ticked stops, the man runs to the next stop.
- Each story opens with a stamp: "STORY 02 OF 05" + the story name in huge condensed type (Anton).
- Every beat picks a page by what it says (bot/flatdata.py `is_data`):
  - data beats -> flat dotted-cream page: blue spaced caps over huge Anton caps; seesaw (compare), dot grid (big
    number), line-art buildings with a crate riding a red line (money flow), numbered step cards ending in a red box,
    calendar cards for dates; the mascot stands beside the drawing as presenter;
  - story beats -> dark poster page (bot/editorial.py): script kicker, the note as phrase pairs (small words + giant
    lowercase line), numbers in red boxes, red underlines, full-colour subjects and photos, faint giant background word.
- A red line draws from the beat counter into each scene; "NEXT >" tease of the next story in its last 1.4 s.
- Spoken Hinglish captions in a white box at the bottom, the word being said underlined in red.
- Quote of the Day: still the mascot screen (bot/explainer.py). Recap: "map complete" — each story ticked, the man
  at the finish flag, "FOLLOW · 8 AM · 4 PM · 9 PM".
- Fonts (OFL): Anton, Poppins, Great Vibes, Space Mono, Bebas Neue. Sprites: Fluent Emoji 3D (MIT), Quaternius
  "Animated Human" (CC0) run/idle/fall frames in media/toons/runner3d.
- Since 4 Dec 2026: ~45 s with 2 stories (3 at most; since 19 Dec: 5–7 one-beat stories, ~50 s), titles about the lead story only, and the last spoken line is a
  question to viewers ("… Comment mein batao!") after the disclaimer; the pinned comment asks the same.
- Since 4 Dec 2026 (evening): planned stories have their own 12:30 PM "IPO & market calendar" Short (slot `ipo`, only on
  days with something planned); the 8 AM / 4 PM / 9 PM Shorts are news only, at most 1 IPO story.
- Since 4 Dec 2026 (night): a 4:30 PM top gainers & losers Short (slot `movers`, Mon–Fri): the Nifty 50
  board (2–3 green gainers, 2–3 red losers, adaptive row height) + why the top gainer/loser moved; #TopGainers #TopLosers.
- Since 4 Dec 2026 (night): a 5:30 PM commodity Short (slot `commodity`, Mon–Fri): the biggest MCX movers (gold, silver,
  crude, gas, metals), by how much in ₹, why, and other commodity news; hashtags #Commodities #MCX #GoldPrice #CrudeOil.
- Since 17 Dec 2026 (owner): 3 Shorts a day - 8 AM and 4 PM news (Newsroom) and the explainer at 9 PM. The ipo,
  movers, commodity and night slots are off (config.json retired_slots), so the Cards look is not used for now.
- Since 6 Dec 2026: a 7 PM explainer Short (moved to 9 PM on 17 Dec 2026; slot `explain`, every day): one "why/how" money question, 50–60 s, 1 story
  (number → growing why-chain → twist → what it means), no quote card, recap "Ek line mein", #Explained; newsroom tags read EXPLAINED / EXPLAINED · <tag> / IN ONE LINE, hook line "THE ANSWER IN 60 SECONDS".
- Since 4 Dec 2026 (night): the 4 PM Short's Sensex/Nifty close story can have a "movers" board beat (flatdata.py
  movers_board): TOP GAINERS (green, ▲) and TOP LOSERS (red, ▼), 2–3 rows each with the closing %, on the flat cream
  page beside the presenter; the voice names only the biggest gainer and loser.
- Since 4 Dec 2026, planned Shorts (bot/planned.py): on an IPO stage day (opens, allotment, listing, follow-up after
  listing), the day before an NSE/BSE holiday, or when NSE changes the F&O list, that story leads the Short with a
  searched-question title ("… IPO Allotment Status Out? ✅", "Stock Market Holiday Tomorrow? 📅"); the look is the same.
  Any GMP figure on screen comes with a beat saying it is unofficial and unregulated (SEBI caution).
- Tags/hashtags: bot/trend_tags.py ranks the script's tags by today's Google Trends India, the most-covered business
  headlines, YouTube's most-watched Indian news and (since 4 Dec 2026) the tags on the tracked competitors' best Shorts
  of the week (a term is added only if 60%+ of its words are in our stories; max 3, after the story tags); lead story's tags first, so the first 3 hashtags are about the lead (the title's) story.
  Titles may follow the competitors' winning search phrasing (in our own words), never their advice styles.

---
Previous look (explainer v6, until 30 Nov 2026):

# Current look of StickBiz Brief Shorts (explainer v6 — headline on top + cartoon skits, 30 Nov 2026)

- 1080×1920, 70–90 s, Hinglish voice since 28 Nov (ElevenLabs "Bhavesh", language hi, numbers spoken in Hindi, excited tag, tempo 1.15); on-screen text in English, warm 112 BPM music bed.
- Top bar: "StickBiz Brief" pill, date + slot, pulsing red SUBSCRIBE pill. Right under it: red "TOP NEWS" label and a
  scrolling ticker with one line per story.
- Order: cold open on the most hyped story → all news (by hype) → Quote of the Day → quick recap.
- Cold open (no host): white flash, a red tilted "BIG STORY · …" tape sweeps in, an icon pops, the big number SLAMS in
  (zoom-down + shockwave ring + gold sparks + screen shake), label under it, then a gold "+N MORE STORIES · STAY TILL
  THE END" card with the other stories' icons; slow push-in so it never sits still. Voice = 1–2 Hinglish teaser lines.
- News part: no host; the whole screen is the explanation:
  - background = dark glow by mood (green up / red down / blue neutral), drifting slowly, with floating particles;
  - one scene per sentence: flow (icon A → icon B with an animated dashed arc and a value chip), compare (two white
    number cards with ▲/▼ colours and "VS"), bignum (icon + huge coloured number), icons (1–3 popping icons with
    labels and arrows), clip (real Pexels/Wikimedia video in a rounded card with a label);
  - the big Bebas headline (kicker + white/gold lines) at the TOP, right under the ticker; the scene sits below it;
  - a small tilted pop-up explanation note per sentence, at a different spot each beat (under the headline or
    left/centre/right under the scene), sliding in; 2–3 key phrases get a gold marker swipe one after another;
  - along the bottom: a dirt path with swaying grass and a funny cartoon skit every 9 s, picked by mood —
    up: bull chasing a runner ("BULL RUN!"), bull riding a rocket ("UP UP UP!"); down: bear chasing a runner
    ("BHAAGO!"), banana-peel trip and fall ("OOPS!"); neutral: coin juggler ("BALANCE!"), chasing a rolling coin
    ("RUK JA!"). The runner is a CC0 3D man (Quaternius) with a real run cycle and fall; the animals and props
    are Fluent Emoji 3D. Effects: speed lines, a faint motion trail, dust on each footstep, pulsing anger marks,
    nose steam, sparkles, a rocket smoke trail, speech bubbles.
- Quote of the Day: the mascot walks back in; big gold-edged quote card (English text, line by line) while he READS IT
  IN HINDI (quotes.json `hi`); SUBSCRIBE (red) and FOLLOW (pink) pills glow and breathe in turn; "Daily market news ·
  8 AM · 4 PM · 9 PM". Headline "THOUGHT OF / THE DAY".
- Quick recap: "QUICK RECAP" title, one row per story (icon + English line + green tick) popping in as he reads them;
  "For information only · not investment advice" under the rows; the spoken disclaimer ends the video.
- No burned-in captions (YouTube and Meta translate/dub the Hinglish audio). Transitions: scenes pop in with a small overshoot; tone colours crossfade.
- Renderer: `bot/explainer.py` (PIL), scenes in `SCENES`; skits in `bot/bg_gags.py`; assets in `media/icons`,
  `media/toons` (skit sprites; `runner3d/` frames made by `tools/render_runner_sprites.py` in Blender), `media/videos`,
  `media/images`.
