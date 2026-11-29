# Current look of StickBiz Brief Shorts (explainer v5 — cold open, 29 Nov 2026)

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
  - an explanation card under the scene: one sentence; 2–3 key phrases get a gold marker swipe one after another;
  - the big Bebas headline at the bottom.
- Quote of the Day: the mascot walks back in; big gold-edged quote card (English text, line by line) while he READS IT
  IN HINDI (quotes.json `hi`); SUBSCRIBE (red) and FOLLOW (pink) pills glow and breathe in turn; "Daily market news ·
  8 AM · 4 PM · 9 PM". Headline "THOUGHT OF / THE DAY".
- Quick recap: "QUICK RECAP" title, one row per story (icon + English line + green tick) popping in as he reads them;
  "For information only · not investment advice" under the rows; the spoken disclaimer ends the video.
- No burned-in captions (YouTube and Meta translate/dub the Hinglish audio). Transitions: scenes pop in with a small overshoot; tone colours crossfade.
- Renderer: `bot/explainer.py` (PIL), scenes in `SCENES`; assets in `media/icons`, `media/videos`, `media/images`.
