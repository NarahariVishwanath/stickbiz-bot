# StickBiz Brief bot

**3 Shorts a day** (owner, 17 Dec 2026): market news at **8 AM and 4 PM IST** and a one-question **explainer at 9 PM IST**, written by Claude from news double-verified
across 2+ publishers, approved by you on your phone, then posted to **YouTube** and **Instagram**.
Runs entirely on GitHub Actions — your PC can stay off.

**19 Dec 2026 (owner): plus a daily 5 PM market-wrap VIDEO** (16:9, about 4–5 min) on trading days. See
"Daily 5 PM market wrap (video)" below.

**17 Dec 2026 (owner): fewer posts.** The 12:30 PM IPO, 4:30 PM movers, 5:30 PM commodity and 9 PM news Shorts are
off, and the explainer moved from 7 PM to 9 PM. Their settings are kept in `config.json` → `retired_slots` and their
sections below stay as reference; to bring one back, move it into `slots` and restore its 3 crons in `slot.yml`.
A cron-job.org alarm that still names an old slot is picked by time (15:35 → a 2nd 4 PM try, 19:45 → the 9 PM
explainer; 10:55, 16:25 and 18:05 stop by themselves).

**19 Dec 2026 (owner): the 8 AM and 4 PM news Shorts are ONE fast recap of the day.** Hook (one line + number
slam) → **5–7 stories (6 is the aim), 1–2 short sentences and one beat each** → close. There is no separate opening
recap card in news Shorts any more (the whole Short is the recap); the "STORY 3/6" tag, the progress bar and the
"NEXT >" teaser carry the pace. ~50 s target; `checks.py` sends back fewer than 5 or more than 7 stories, a story
with 3+ beats, a story voice over 150 characters, or over ~60 s. The 9 PM explainer is unchanged (it still opens
with "Ek line mein…").

**17 Dec 2026 (owner): new order in every Short — recap → hook → stories → close** (news Shorts: see 19 Dec above). The video OPENS with the recap
("Aaj ki khabrein, ek nazar mein…": one line + one row per story; the explainer opens with its "Ek line mein…"
answer), then the hook with the number slam, then the stories. There is **no recap and no Thought of the Day at the
end** any more: the last segment (`close`) is the disclaimer + the question to viewers + the follow line on the
"YOUR TURN" card with SUBSCRIBE. `build_script.py` makes the segments `brief`, `hook`, stories, `close`; newsroom
and cards draw `brief` as the recap rows and `close` as the end card. The quote jobs (5 and 6) are kept for a
possible comeback, but the 2-monthly schedule is off.

## How a slot works
| Step | Where | When (9 PM slot; same for the explainer) |
|---|---|---|
| Wake up, wait for the news cut-off | `slot.yml` | 19:50 → 20:20 |
| Trend Scout + open the full articles | `bot/research.py` | 20:20 |
| Claude writes the script in its own words (`prompts/write_script.md`) | `bot/write.py` → `bot/ai.py` | ~20:25 |
| Code checks: every number/date in 2+ publishers, no copied wording, SEBI words, format | `bot/checks.py` | ~20:35 |
| Script + publishing kit; tags/hashtags ranked by what is trending (see below) | `bot/build_script.py`, `bot/trend_tags.py` | ~20:38 |
| **ntfy: "please review"** + a GitHub issue with the full script | `bot/review.py` | **~20:40** |
| You reply on the issue: `OK` / `SKIP` / `STOP` / *your changes in plain words* | `review.yml` | — |
| Voice (ElevenLabs, Shyam), render on 4 Windows machines, join | `produce.yml` | +5–8 min |
| **ntfy: preview link** (reply `STOP` to cancel) | | |
| Tags/hashtags refreshed from what is trending at posting time | `bot/trend_tags.py refresh` | 21:00 |
| Post at the slot time (up to 30 min late is allowed), report links | `produce.yml` | 21:00 |

No reply by 20 minutes after the slot time = nothing is posted.

**Writer:** Claude only (Claude Code headless, your subscription via `CLAUDE_CODE_OAUTH_TOKEN`). The Gemini option was
removed on 30 Nov 2026.

## The voice
Since 1 Dec 2026 (picked by the owner from a 9-way A/B): **Shyam – Strong and Authoritative** on ElevenLabs
`eleven_multilingual_v2`, native speed 1.2 = ElevenLabs max (6 Dec; no speed-up afterwards), plus a clarity chain on the voice (rumble/mud cut,
presence lift, light compression) and music that steps further back under speech (`config.json` → `elevenlabs`, `music`).
- Every caption (`cap`, Roman Hinglish, shown on screen) has a `voice` twin that is what gets spoken: the same sentences,
  Hindi in **Devanagari**, names/brands/terms in **English letters**, numbers as digits (spoken in Hindi by
  `bot/hindi_numbers.py`). Example: `Tata Sons के IPO plan पर board का बड़ा फ़ैसला, और Noel Tata का विरोध!`
- `bot/checks.py` blocks a draft whose `voice` is missing, has a different sentence count or different numbers from its
  `cap`, has Hindi grammar words in English letters (hai, ka, ne, mein…) or no Devanagari at all (4 Dec: a
  "mostly Devanagari" letter count wrongly blocked correct lines full of names). Old drafts without `voice` are spoken from the caption.
- **Hook and delivery (6 Dec 2026)**, learned from a 347K-subscriber Hindi finance Shorts channel (hits at ~240 words/min,
  first word at 0.0 s): the first word now comes at 0.25 s and parts are 0.2 s apart; the prompt asks for a ~3 s
  one-line hook in one of 5 patterns (one event → big result, "X ne aisa kya kiya?", paradox, "yeh company…" + twist,
  a comparison the sources make), the hard number by the 2nd sentence, 6–12-word sentences, spoken connectors
  ("lekin kamaal ki baat to yeh hai…") and one takeaway line per story. Every Short ends with the question and then
  `config.json` → `follow_line` ("… StickBiz Brief ko follow karo!").
- **Length: ~50 s, 5–7 one-beat stories since 19 Dec 2026** (before that ~45 s, 2 stories, 3 at most, from 4 Dec 2026 (was ~90 s with 4 stories: the 28–50 s Shorts were
  watched 74–77% of the way, the 80–110 s ones 40–55%). The prompt budgets the `voice` texts (hook 60–85 characters,
  each story 60–110 and 380–560 together, question 30–60); `bot/checks.py` estimates the finished length from the spoken
  text (~14.8 characters/second at speed 1.2, + disclaimer and follow line): over 56 s warns, over 60 s (or under 30 s) sends the draft back to Claude.

### Growth rules (4 Dec 2026, from the channel audit)
- **Titles are about the lead story only**, starting with the words people search ("RBI Policy Today: …",
  "… IPO Allotment Status Out?"). `checks.py` blocks a title that names another story's company or topic (from its `tag`).
- **Ends on a question.** The draft has an `ask` (`cap` + `voice`): one short Hinglish question about the lead story +
  "Comment mein batao!", spoken after the disclaimer as the last line. The `pinned_comment` asks the same in English.
  Never a buy/sell/hold question.
- **No repeats.** `bot/research.py` reads the channel's public uploads feed (`config.json` → `youtube_channel_id`) and
  lists the last 9 titles at the top of the research pack. `checks.py` blocks a lead story that was in 2 of the last 3
  uploads and warns when it was in 2 of the last 9 (a story is matched by its `tag` names). If the feed is down, the
  slot still runs without this check.

### Top gainers & losers Short, 4:30 PM (slot `movers`, 4 Dec 2026)
Owner's request: the day's top Nifty 50 movers right after the close — first as a board in the 4 PM Short, then
(same evening) as **its own Short** at 4:30 PM (cut-off 16:05, look Cards). The 4 PM Short no longer has the board.
- **Source:** the publishers' closing-bell reports (`bot/close_movers.py` `find`; Bing News RSS + full articles).
  NSE/BSE data is licensed and their sites are not scraped. Bing's dates were 7–8 h off on 4 Dec, so "today's close"
  is decided from the article text (close words + today's date or weekday); opening / mid-day / prediction pieces are
  skipped by title. Fewer than 2 reports → wait 4 min and try again (3 tries), then no Short that day (weekends and
  market holidays stop the same way, quietly, with no issue).
- **Why it moved:** `close_movers.reasons` takes the 4 Nifty 50 stocks named next to a % in the most closing reports
  (`NIFTY50` = a search hint list) and opens today's articles about each (candidates `R1`–`R4`).
- **Script:** hook = the day's biggest move; story 1 "Nifty 50 today" = index close + the board scene
  `{"type": "movers", "gainers": [...], "losers": [...]}` (2–3 each); stories 2–3 = why the top gainer / loser
  moved, only with a reason 2+ publishers give (the closing reports count). Hashtags #TopGainers #TopLosers #Nifty50.
- **Checks:** every row's stock name and % must sit next to each other in 2+ publishers' texts (`mover_confirmed`, to
  0.01); the movers Short must have the board in story 1; the board is blocked in every other Short. The SEBI/advice
  checks apply as always: report only, no "stocks to watch", targets or buy/sell.
- **Rules followed:** factual reporting of the day's moves (not a recommendation, so no SEBI registration needed),
  numbers from publishers' reports (not NSE/BSE data), holdings disclosure via `config.json` `holdings`, disclaimer
  in the description and the recap.

### Commodity Short, 5:30 PM (slot `commodity`, 4 Dec 2026)
Owner's request: "commodity markets, most moved, reason and any news regarding it". `bot/commodities.py` builds the
research pack instead of Trend Scout:
- **Movers:** free Yahoo Finance chart data for the global benchmarks (gold, silver, WTI and Brent crude, natural gas,
  copper, aluminium) + the rupee, and how many Indian publishers cover each in the last 30 h (Bing News RSS).
  Rank = global % move + 0.5 × publishers (max 8). (The first dry run showed why: at night global gold was +0.2% while
  Indian outlets led with "MCX gold down ₹3,500, silver crashes 5.6%".) The table is a trigger only.
- **Candidates:** the top 3 commodities (one oil story at most) with up to 5 publishers' full articles each, plus a
  "other commodity news" candidate (OPEC, duties, MCX/NCDEX, agri, metals).
- **Writer rules** (`prompts/write_script.md`, "Commodity Short"): lead with the biggest move in India, say how much in ₹
  and why exactly as the articles say, no stock stories, never advice or predictions. Same length, 2-publisher,
  SEBI and voice checks as every Short. Hashtags: #Commodities #MCX #GoldPrice #CrudeOil #Shorts #StickBizBrief.
- **Mon–Fri only:** on Saturday and Sunday (MCX closed) the run stops quietly, like the 12:30 Short with nothing planned.
- Try it: `python bot/commodities.py` prints today's movers and candidates.

### Explainer Short, 9 PM (slot `explain`, 6 Dec 2026; 7 PM until 17 Dec 2026)
Owner's pick after studying a 347K-subscriber Hindi finance channel whose single-question explainers (50–62 s) get
50–100× the views of its daily news: one **"why / how" money question** a day, every day (weekends too).
- **Research:** the normal Trend Scout pack (cut-off 20:20), plus **"Past explainers"**: the explainer titles of the
  last 30 days, read from the scripts saved on the `runs` branch (`research.past_explainers`) — no question twice.
- **Writer rules** (`prompts/write_script.md`, "Explainer Short"): a top-level `question` ("Why is the rupee
  falling?"), the hook asks it, then exactly 1 story of 4–6 beats: the hard number → 2–3 reasons as a growing
  **`chain`** scene → a twist ("lekin kamaal ki baat…") → what it means for ordinary people. No quote card; the recap
  is "Ek line mein: …" (1–3 rows), then the disclaimer, the question to viewers and the follow line.
- **Checks:** 1 story, 4–6 beats, `question` ends with "?" and asks no prediction/advice, recap rules, `chain` only in
  this slot (1–4 steps, growing beat by beat; labels ≤ 30 chars); length 50–60 s (warn > 62 s, block > 66 s, < 40 s). Every link of the
  chain needs 2+ publishers like any fact; same SEBI and voice checks.
- **Look:** Newsroom; the `chain` scene stacks the steps top to bottom with yellow arrows, the newest step outlined.
  Hashtags #Explained #StockMarket #Finance #MoneyMatters #Shorts #StickBizBrief. Titles = the searched question.
- **Alarm:** cron-job.org **19:45 IST** with body `{"ref":"main","inputs":{"slot":"explain"}}` (the old `night` body also
  works: it is picked by time); GitHub backups at 19:20 / 19:50 / 20:15 IST (by time 18:20–21:05 = explain).

### Planned Shorts: IPO stages, market holidays, F&O list (4 Dec 2026)
The audit's best organic Short answered a searched question ("market closed tomorrow?": 1,536 views, 22 subscribers),
the F&O list changes Short was watched 74% of the way, and the closest competitor gets most views from one Short per
IPO stage. So `bot/planned.py` looks for stories we know are coming. **Since 4 Dec 2026 (evening) they have their own
Short, the 12:30 PM `ipo` slot** (owner: the 9 PM Short had two IPO stories and "no news"). That slot's research pack
has only these stories, as `P1`, `P2`… (with their own full articles) plus a "⭐ PLANNED story" note; on a day with
nothing planned the 12:30 run stops quietly: no issue, no alert, no Short. The **8 AM / 4 PM / 9 PM Shorts are news
only** and `checks.py` blocks one with more than 1 IPO story.

| Kind | When | Title idea |
|---|---|---|
| IPO opens | open date | "<IPO> IPO Opens Today: Price Band, Lot Size, Dates 📅" |
| IPO allotment | allotment date | "<IPO> IPO Allotment Status Out? ✅ How to Check" |
| IPO listing | listing date | "<IPO> IPO Listing Today: Premium or Discount? 📈" |
| IPO follow-up | 1st–2nd trading day after listing | "<IPO> Share Price After Listing: What Happened? 📊" |
| Market holiday | last trading day before an NSE/BSE holiday | "Stock Market Holiday Tomorrow? 📅 NSE, BSE Closed …" |
| F&O list changes | 2+ publishers report NSE adding/dropping F&O stocks (last 48 h) | "F&O List Changes: NSE Adds … Stocks 🔄" |

If several are due, the order is holiday, IPO listing, F&O, IPO allotment, IPO opens, follow-up; the first leads and
the next is the 2nd story; with only one planned story, the 2nd is the day's biggest IPO / primary-market news.
- **Bing dates are approximate:** on 4 Dec 2026, 8 of 18 articles had a Bing date exactly 8 h earlier than the
  publisher's own time (the rest −6 h to +9 h). Every Bing age window gets 9 h slack (`BING_SLACK_H` in planned.py),
  so fresh articles are no longer dropped as "too old"; what must be *today* is read from the article text.
  The commodity and closing-report searches ask for shorter windows so that, with the slack, they still cover ~1 day.
- **Sources (free, no login):** Bing News RSS search (India edition; direct publisher links + dates) and the
  publishers' own article pages. NSE/BSE APIs need a browser session and are not used. IPOs are found from the last
  10 days' IPO headlines; their open/close/allotment/listing dates are read from the articles (the date most
  publishers agree on wins, a tie goes to the later date, and the dates must run open ≤ close < allotment <
  listing; a missing allotment/listing date is inferred from the close date as T+1/T+3 and only triggers a story).
  Page stamps ("Updated on 4 Dec", "4 Dec 2026 | 02:24 PM") and headlines ("… Listing Expectations 4 Dec 2026") are
  not read as IPO dates (4 Dec 2026: they made Matangi Rubber "list today" when every article said 8 December). **Mainboard only:** an IPO whose headlines or articles call it SME (NSE Emerge, BSE SME) is skipped.
  "Prediction / should you apply" pages are never opened.
- **Holidays:** `data/market_holidays.json` — add each year's list from the NSE circular (published every December;
  the pack warns when the coming year is missing). A holiday announced at short notice is caught from the news.
- **Same rules as every story:** a planned story is "ready" only with 2+ publishers' articles, and every date,
  price band, subscription figure and listing price must be in 2+ publishers' texts (`checks.py`, unchanged).
  The dates the tracker found are only triggers. Still ~45 s, 2–3 stories, titles about the planned lead only, a
  closing `ask`. A stage one of the last 9 uploads already covered is skipped. If the tracker fails, the 12:30 Short
  is skipped that day (the news Shorts are not affected).
- **The draft** marks the story with `"planned": "<key>"` (e.g. `ipo:matangi-rubber:allotment`). `checks.py` then
  lets a new IPO stage lead even if the same IPO was in recent uploads (each stage is a new fact), warns when the pack
  had a planned lead and the draft ignored it, and blocks an unknown `planned` key.
- **SEBI:** any GMP (grey-market premium) mention must say in the same story that GMP is an unofficial, unregulated
  number (`checks.py` blocks it otherwise, also when only the hook/title mentions GMP); "apply karo", "should you
  apply" and sure-listing-gain wording are blocked.
- **Try it:** `python bot/planned.py pm` (today) or `python bot/planned.py night 2026-12-24` prints what a slot would
  get. Offline tests with a sample research pack (`tests/sample_pack/`): `python tests/test_planned.py`.

- **No-voiceover videos:** set `"voice_provider": "none"` in `script.json`. Each part then lasts as long as its caption
  takes to read (`"reading_cps"`, default 14 characters/second); captions, beats, music and sound effects follow that.
  A music file can be used instead of the generated bed: `"music": {"file": "<path to mp3>", "level": 1.0}` (credit it
  in the description if it is CC BY).

## The look
`config.json` → `"looks"` picks the renderer **per slot** from `"looks_from"` on (else `"look"` from `"look_from"`);
`build_script.py` writes it into `script.json` and `produce.yml` runs `bot/<look>.py`. Change one slot in `"looks"` to
switch it. Full description: [`docs/current_look.md`](docs/current_look.md).

| Look | Renderer | Used |
|---|---|---|
| **Newsroom** (B) | `bot/newsroom.py` + `bot/looks_common.py` | 8 AM, 4 PM, 9 PM news Shorts from 5 Dec 2026; 7 PM explainer from 6 Dec 2026 |
| **Cards** (C) | `bot/cards.py` + `bot/looks_common.py` | 12:30 PM IPO, 4:30 PM movers + 5:30 PM commodity Shorts from 5 Dec 2026 |
| Story Map | `bot/storymap.py` + `bot/flatdata.py` + `bot/editorial.py` | 1–4 Dec 2026; still the timing engine of B and C |
| Explainer v6 | `bot/explainer.py` (+ `bot/bg_gags.py` skits) | before that; still draws the Quote of the Day |

Newsroom (owner's pick, 4 Dec 2026): a real photo/clip fills the frame (one per segment, never repeated; picked in
`build_script.pick_bg` from the story's clip beat or keywords, credited in the description), red tag + story bar,
huge white/yellow headline, the beat's numbers as big bars/chips/tiles, bold word-by-word captions, "NEXT >" teaser,
end card with the pinned-comment question + SUBSCRIBE. Cards: light page, navy brand pill + story dots, one white card
per beat (kicker, navy headline, rounded bars / huge number / icon tiles / photo inset / gainers-losers rows), white
pill captions, mascot bottom-right, a glowing SUBSCRIBE button (red glow breathes, shine sweep, bell rings) on every
frame, recap cards + blue "your turn" card.

Story Map in one line: a roadmap of today's stories up front, a progress map with a little 3D man running to the next
story, chapter stamps, data beats on flat explainer pages (seesaw, dot grid, buildings + crate, step cards, calendar
cards, the mascot presenting), story beats on dark poster pages (kinetic narration type), a red thread through every
scene, "NEXT >" teasers, spoken Hinglish captions and a "map complete" recap — all aimed at keeping viewers to the end.

Preview any look on a finished run: `cd bot && STICKBIZ_OUT=../run STICKBIZ_SCRIPT=../run/script.json python newsroom.py preview 3 10 25`
(`cards.py` / `storymap.py` the same; add `STICKBIZ_ESTIMATE=1` before the voice exists)
(`part k n` renders one of n parts, as the workflow does).

## Tags and hashtags
`bot/trend_tags.py` re-ranks the tags Claude wrote by what is hot **right now**: Google Trends India, the most-covered
business headlines (Google News; ET Markets + Mint feeds if it refuses) and YouTube's most-watched Indian news
(publish step only, it needs the YouTube login). It runs when the script is built (your review shows a `TRENDING:` line
with the reason for each tag) and again just before upload. A trending term is added only when at least 60% of its
name/topic words appear in the day's stories, at most 3 of them, placed after Claude's own story tags. (Until 4 Dec one
shared word was enough, which let tags like "how china became superpower" onto market Shorts; misleading tags break
YouTube's spam policy.) The **lead
story's** tags come first, then the other stories' tags, each group by hype, so the first 3 hashtags (shown above the
title) are about the story the title is about (4 Dec 2026: an RBI title had 3 IPO hashtags), then the fixed core set
`#StockMarket #Nifty #Sensex #MarketNews #Shorts #StickBizBrief`. If a source is down, the post still goes out.

**Clean titles (owner, 15 Dec 2026):** the YouTube title holds only the title. `upload_youtube.clean_title` no longer adds
`#Shorts`; any hashtag in a title moves to the description, which always has `#Shorts`.
Since 4 Dec 2026 a 4th source: the tags on the **tracked competitors' best Shorts of the week** (`run/competitors.json`,
see below) — same 60% rule and the same cap of 3 added terms, so only their tags that describe our own stories get in. Advice-style tags ("apply or avoid", "buy", "target", "listing gain", "prediction", "tips") are never added from any source (SEBI).

## Daily 5 PM market wrap (video)
Owner, 19 Dec 2026. This is a normal 16:9 YouTube video, not a Short, on every NSE trading day after the 3:30–3:40
closing auction.
- **When:** timers Mon–Fri at 15:55 / 16:10 / 16:25 IST (`wrap.yml`). It posts at **5:00 PM** (`config.json` → `wrap`).
  Holidays come from `data/market_holidays.json`; **add each new year's NSE list there**. With no closing reports from
  2+ publishers, there is no video.
- **Research:** `bot/wrap_research.py` finds today's closing-bell reports (Bing News RSS, one article per publisher, only
  reports about today's close). NSE/BSE sites are not scraped.
- **Writing:** Claude writes `run/wrap_draft.json` from `prompts/write_wrap.md`: hook, intro, a 5-row rundown, 6–9
  sections with graphics (board, bars, movers, bignum, compare, doc, chain, dates, title, stamp), outro and a question.
- **News first, the close last** (owner, 20 Dec 2026): the hook and the sections cover the day's news first. The LAST
  section is always the closing board. Its line says both closes in one go with the right colour, e.g. "Nifty fifty
  25,728 par aur Sensex 83,654 par, hare nishaan mein band hue" ("laal" on a falling day). The checks block a board
  anywhere else, a missing colour word, and a colour that contradicts the % moves. The rundown's last row is THE CLOSE.
- **Straight to the matter** (owner, 20 Dec 2026): the intro is only the greeting ("Namaskar, aap dekh rahe hain StickBiz
  Brief…"), played over the on-screen rundown. The first fact follows 0.7 s later. There is no "aaj ki 5 baatein" teaser
  and there are no "pehle… / ab baat karte hain…" lead-ins; the checks send them back.
- **Checks** (`bot/wrap_checks.py`):
  - every number and name in every caption and graphic must be in 2+ publishers' reports;
  - SEBI: no advice, targets, levels or "kitne din chalegi" predictions;
  - no single-stock rupee prices (only % moves, index levels and ₹ crore flows);
  - own words: no 7-word run copied from a source article or headline;
  - voice text matches the caption;
  - length about 4–5 min (a slow news day only warns down to 2 min; under 2 min is sent back).
- **Test:** run "10 · Market wrap — write script" by hand with a past date. An OK on that issue makes a preview only.
- **Approval:** the review issue `[date-wrap] Market wrap for review` uses the same OK / SKIP / STOP / changes replies
  as the Shorts (`review.yml` routes `slot=wrap`).
- **Late days** (21 Dec 2026): the wrap can still be written, approved and posted until 21:00 (`wrap.max_late_minutes` in
  `config.json`); after 17:00 it posts as soon as the video is ready. The Shorts keep the 30-minute limit.
- **Video** (`wrap_produce.yml` → `bot/wrap/`):
  1. `build.py voice`: ElevenLabs Shyam, speed 1.12, cached per line, long pauses cut to 0.3 s.
     - **Owner, 20 Dec 2026:** index names are said as people say them, never translated ("Nifty fifty", "Nifty
       Midcap hundred", "Sensex thirty"). Closing levels and point moves are rounded DOWN when spoken (25,728.55 →
       25,728; 68.30 points → 68 points) so they are said in one go. Captions and boards keep the exact figures.
       This is `hindi_numbers.spoken_names`, so it applies to the Shorts too.
     - **Fix, 21 Dec 2026:** only a bare 4-digit number (`2026`) is read as a year. `2,000` with a comma used to crash
       the script step (the 21 Dec 4 PM Short was lost to it).
  2. `build.py show`: the timeline in `run/wrap/show.json`.
  3. `build.py kit`: titles, tags and a description with chapters.
  4. `mix.py`: music that is **fully silent while the voice speaks**, plus foley.
  5. `render.mjs`: headless Chrome draws `page.html`/`page.js` at 24 fps; ffmpeg encodes at −14 LUFS.
  6. A preview release, a wait until 5 PM, a STOP check, then `upload_youtube.py` (`kit.long` = no #Shorts, watch URL).
     It is not posted to Instagram.
- **Look:** a bright TV news package. A sting becomes the corner bug, then today's rundown (ticked off at the end), a
  lower-third strap, white chart panels and blurred photo backdrops (no readable tickers). A **SUBSCRIBE · COMMENT
  crawl** runs along the bottom edge from the sting to the end card (owner, 20 Dec 2026), with a red button and
  today's question scrolling. The disclaimer card and an
  end card with the question, SUBSCRIBE and the mascot close the video.
- **Code credits:** the package parts and `sfx.py` are adapted from Lemo-Opuscar's MIT-licensed code
  (`bot/wrap/THIRD_PARTY.md`). No Lemo style docs are in this repo.
- **Test locally:**

  ```
  STICKBIZ_RUN=run_wrap python bot/wrap_research.py --date YYYY-MM-DD
  python bot/wrap_checks.py
  python bot/wrap/build.py voice|show|kit
  python bot/wrap/mix.py
  node bot/wrap/render.mjs --still 5,30
  ```

  Rendering needs `npm i --no-save playwright` (or `CHROME_PATH` pointing to a headless Chrome).

## All workflows (as named in the Actions tab)
Numbered in the order things happen, so the Actions sidebar reads like the bot's day. Every workflow file opens
with a header: **what it does · when it starts · inputs · output · what runs next**. Each run is titled with what
it is for (e.g. "Make video & post · 2026-12-04-pm · TEST (preview only)"). The file names stay the same:
cron-job.org and the reply workflows start them by file name.

| Actions name | File | Starts | What it does → next |
|---|---|---|---|
| 1 · Daily Short — write script | `slot.yml` | cron-job.org 06:45 / 15:15 / 19:45 IST (+ GitHub timers as backup), or by hand | Research, Claude writes, checks → review issue + phone alert → **2** |
| 2 · Daily Short — your reply | `review.yml` | your comment on a review issue | OK → **3** · SKIP · STOP · changes (Claude revises) |
| 3 · Daily Short — make video & post | `produce.yml` | **2** after your OK | Voice, render on 4 machines, preview, post at slot time → result on the issue |
| 4 · Competitor dashboard (nightly) | `competitors.yml` | daily 23:00 IST | Public YouTube stats of `data/competitors.json` channels → `stats` branch page + phone alert (see below) |
| 5 · Quotes — find new (every 2 months) | `quotes_refresh.yml` | by hand only (schedule off since 17 Dec 2026: no Quote of the Day) | Claude proposes 20 verified Quote-of-the-Day lines (with Hindi) → review issue → **6** |
| 6 · Quotes — your reply | `quotes_reply.yml` | your comment on a quotes issue | `OK` / `drop 3 7` / `SKIP` → `quotes.json` |
| 7 · Style ideas (weekly) | `style_scout.yml` | Sundays 10:30 IST | Studies finance reels + your links on the pinned "📌 Style references" issue → 1–3 look ideas (nothing changes) |
| 8 · Instagram login renewal (weekly) | `instagram_refresh.yml` | Mondays 10:00 IST | Renews the Instagram token; alerts you only if you must act |
| 9 · Cleanup (weekly) | `cleanup.yml` | Sundays 02:00 IST | Deletes old preview releases, old slot files on `runs`, run records older than 30 days |
| 10 · Market wrap — write script | `wrap.yml` | Mon–Fri 15:55 / 16:10 / 16:25 IST, or by hand (optional date) | Closing reports, Claude writes the 4–5 min wrap, checks → review issue + phone alert → **2** |
| 11 · Market wrap — make video & post | `wrap_produce.yml` | **2** after your OK on a `[date-wrap]` issue | Voice, mix, headless-Chrome render, preview, post at 5:00 PM (YouTube only) |
| Setup · Instagram connection check | `instagram_check.yml` | by hand | Reads the account, posts nothing |
| Setup · YouTube upload test | `youtube_test.yml` | by hand | Uploads a private 5-second clip |

Comments on any issue start **2** and **6**; on issues they don't handle, the run shows as a grey "skipped" — normal.

## Competitor dashboard (free, no vidIQ credits)
`bot/competitors.py` reads public stats straight from the YouTube Data API with the bot's own YouTube login (its
`youtube.force-ssl` scope can read public data; a `YT_API_KEY` secret also works). About 3 API units per channel a
night out of the free 10,000 a day (each Short upload uses ~1,600), so it never gets in the way of posting.
- **Channels:** `data/competitors.json` — up to 8 including ours (one colour each). Set from the vidIQ search of
  4 Dec 2026: Vizu Stock Market Hints, StockBox, Market India Hub, Naren RKP, News Concept Vikas, IPO Guru,
  Invest With Sarthak. Swap one by pasting its channel id (starts with `UC`).
- **Every night** `competitors.yml` adds one row per channel to `history.json` (subscribers, views, videos), saves
  the latest 20 uploads with views/likes/comments in `latest.json`, and rebuilds `index.html`, all on the `stats` branch.
- **The page:** a table (subscribers, 7- and 30-day change, uploads in 7 days, average views/likes/comments and like
  rate of the latest 15 Shorts), subscriber growth in % since tracking began (one scale for small and big
  channels, hover for the real numbers), average views per Short, the week's top Shorts across all channels with each
  one's description opening and tags, and the competitors' most-used tags of the week ranked by views.
  **What each channel posts about** (since 4 Dec 2026): every upload of the last 30 days gets one topic from its
  title and tags (keyword rules in `TOPICS` in `bot/competitors_page.html`: IPOs & GMP, market today & outlook,
  stock lists & portfolios, company & stock news, gold/silver/oil, economy/RBI/policy, global & tech, money basics &
  business ideas, festivals, other), shown as a channel × topic share grid, a "which topics get views" table with
  each topic's best upload, and the latest uploads with their topic. A **channel filter** at the top filters every
  section: "All channels", one channel, or any mix to compare (from All, tap a channel to pick just it, then tap
  more to add or remove; kept in the link as `#ch=<id>,<id>`).
  Light/dark, works on a phone. (YouTube's API does not give another channel's spoken hook or captions; the title and
  first description line are the visible hook.)
- **The bot uses it every slot** (`bot/competitor_ideas.py`, called by `research.py` with the YouTube login): the
  competitors' 10 most-viewed Shorts of the last 7 days and their most-used tags go into the research pack as
  "IDEAS ONLY" and into `run/competitors.json`. Claude may pick a matching verified story and use the same searched
  words in its own title, and add up to 3 of their tags that describe our stories. Never their facts or numbers, never
  their advice styles ("apply or avoid", "stocks to buy"); `checks.py` blocks a title that is a ≥90% copy of a
  competitor title (shared search phrases like "Stock Market Holiday Tomorrow?" stay allowed). If the API is down,
  the slot runs without it.
- **One-time setup to view it:** repo → Settings → Pages → Build and deployment: *Deploy from a branch*, branch
  `stats`, folder `/ (root)` → Save. The dashboard is then at `https://<owner>.github.io/stickbiz-bot/` (public, like
  the repo; it only shows public YouTube numbers). Run the workflow once by hand (Actions → "4 · Competitor dashboard (nightly)" →
  Run workflow) to get the first day; the growth lines start from the second night.
- **Limits:** YouTube rounds subscriber counts to 3 significant figures (60,300), so a big channel's small daily
  change can show as 0; likes are missing when a creator hides them. History builds up from the first run (no backfill).
- **Phone alert** (since 4 Dec 2026): after each nightly refresh `competitors.py notify` sends an ntfy message
  (same `NTFY_TOPIC` as the bot) — your subscribers and the change since yesterday, the 3 competitors who gained most,
  the top competitor Short of the day and your best Short's views; tapping it opens the dashboard. If the refresh fails
  you get a "dashboard update failed" alert that opens the run log. (Pages may need a minute to show the new numbers.)
- Offline check: `python bot/competitors.py sample <folder>` writes 30 days of made-up data and the page;
  `python tests/test_competitors.py` tests fetch/save/render with fake API answers.

## One-time setup
1. **GitHub repository** — create a new **public** repo (unlimited free Actions minutes; secrets stay
   encrypted), push this folder, and enable Actions.
2. **Secrets** (repo → Settings → Secrets and variables → Actions → New repository secret):
   | Secret | How to get it |
   |---|---|
   | `CLAUDE_CODE_OAUTH_TOKEN` | On your PC: install Claude Code, run `claude setup-token`, sign in, copy the token |
   | `ELEVENLABS_API_KEY` | elevenlabs.io → Profile → API keys |
   | `NTFY_TOPIC` | your ntfy topic name (the same app as Fund Watch, or a new hard-to-guess topic) |
   | `YT_CLIENT_ID`, `YT_CLIENT_SECRET` | Google Cloud Console → new project → enable **YouTube Data API v3** → OAuth consent screen (External, add yourself as test user) → Credentials → OAuth client ID → **Desktop app** |
   | `YT_REFRESH_TOKEN` | On your PC: `python bot/youtube_auth.py <client_id> <client_secret>` → sign in with the channel's Google account → copy the printed token |
   | `IG_USER_ID`, `IG_ACCESS_TOKEN` | Instagram **Professional** account linked to a Facebook Page → developers.facebook.com → app with Instagram Graph API + `instagram_content_publish` → long-lived token (or a System User token from Business Settings, which does not expire) |
3. **YouTube audit** — until Google audits your API project, API uploads stay **private**. Request the audit:
   https://support.google.com/youtube/contact/yt_api_form . Until then, switch each Short to public in Studio.
4. **Alarm clock (required)** — GitHub's own schedules start hours late (often 3–8 h), so each slot is started by
   **cron-job.org** (time zone Asia/Kolkata): 3 jobs that `POST https://api.github.com/repos/<owner>/stickbiz-bot/actions/workflows/slot.yml/dispatches`
   with header `Authorization: Bearer <fine-grained token with Actions: read and write>` and body
   `{"ref":"main","inputs":{"slot":"am"}}` (`pm`, `explain`) at **06:45, 15:15 and 19:45** — use 24-hour times
   (15:15, not 3:15). A second job per slot ~10 minutes later is a safe backup: a slot that is already written stops
   itself. The GitHub schedules in `slot.yml` stay as a last-resort backup.
5. **Test** — Actions → "1 · Daily Short — write script" → Run workflow → slot `pm`, tick "Start now".
   You get the ntfy review message; reply `SKIP` the first time, then try a real `OK`.

## Failure safety (21 Dec 2026)
- Explainer recap rows written as plain text are turned into proper rows (`write.py tidy`); they used to crash the review page.
- If the script could not be built, `review.py` stops the run: you get the phone alert instead of a review page that cannot post.
- `produce.yml` alerts your phone when the voice, render or posting job fails.
- A failed phone alert (ntfy) is retried once and then only logged; it never stops a post (23 Dec 2026: it skipped the 4 PM Short).
- "You've hit your 5-hour limit" in the log = the Claude subscription is used up; later timer tries run after it resets.

## Changing things
- `config.json`: slot times, news cut-offs, late limit, voice, music, **looks** per slot / `looks_from`, your **holdings**
  (adds a disclosure line).
- `prompts/write_script.md`: the writing rules (tone, length, SEBI, own words). In each beat's `note`, the phrases in
  `*stars*` become the giant words / red boxes on screen.
- `media/`: add clips (`media/videos/<slug>.mp4`) or photos (`media/images/<slug>.jpg`) and a line in
  `media/credits.json`. Claude picks visuals from this library.
- New moves for the 3D man: `tools/render_runner_sprites.py` renders any action of the CC0 model in Blender to
  `media/toons/runner3d/` (run once on a PC; the frames are committed).

## Licences of bundled media
| What | Licence |
|---|---|
| 3D icons and skit sprites (`media/icons`, `media/toons`) | Microsoft Fluent Emoji — MIT |
| 3D man (`media/toons/runner3d`) | "Animated Human" by Quaternius — CC0 1.0 |
| Fonts (`media/fonts`): Anton, Poppins, Great Vibes, Space Mono, Bebas Neue | SIL Open Font License 1.1 |
| Photos / clips (`media/images`, `media/videos`) | per file in `media/credits.json` (CC BY / BY-SA / Pexels / CC0 / public domain — no NC or ND); credited in every description, CC ones marked "(edited)" with what was changed |
| Background music | generated in code (`bot/build_audio.py`), no third-party track |
| Sound effects (`media/sfx`) | whooshes, risers, impacts, stamps rendered with **earshot** (MIT, our own renders) + `tick`/`finish` from **uisfx** (CC0), remixed by `tools/remix_sfx.py`; no credit needed. Story Map cues: beat wipes, chapter stamps, recap ticks, map complete |
| Top bar + quote screen text | Poppins (OFL) in the Story Map look. The old explainer look (before 1 Dec 2026) used Windows' Segoe UI |
| Voice | ElevenLabs — commercial use needs a paid ElevenLabs plan |

Adding media: only CC0, public domain, CC BY, CC BY-SA, Pexels or Pixabay — never NC (non-commercial) or ND (no edits),
because every photo gets cropped, recoloured and overlaid.
