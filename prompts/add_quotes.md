# StickBiz Brief — find new "Thought of the Day" quotes

Every Short ends with a Quote of the Day: the card shows the English quote, and the host reads it **in Hindi**.
Read `quotes.json` (the quotes we already have). Then write `run/new_quotes.json` with **20 new quotes**: a JSON list of
`{"text": "...", "by": "...", "hi": "...", "by_hi": "..."}`. Do NOT write anything else.

## Rules
- **Correct attribution only.** Use WebSearch/WebFetch (Wikiquote, Britannica, the original book or speech) to confirm
  that each person really said or wrote it. If a quote is commonly misattributed or "attributed" or disputed, skip it.
  Proverbs are fine with `"by": "Proverb"` (or "Hindi proverb", "Japanese proverb"...).
- **Mix:** about half Indian (Gita, Upanishads, Kabir, Tulsidas, Rahim, Chanakya only if the source is solid, Vivekananda,
  Tagore, Gandhi, Kalam, Hindi proverbs), half world (philosophers, scientists, writers, leaders).
- **Themes:** learning, patience, discipline, hard work, saving, honesty, time, courage, starting small, consistency.
- **Never market advice or hype:** nothing about buying, selling, getting rich quick, luck, gambling, risk-taking,
  "fortune favours the bold", or any stock/investing tip. No religion-vs-religion, politics or living politicians.
- **Short:** `text` at most 110 characters (it must fit the card). No duplicates or near-duplicates of `quotes.json`.
- **`hi`:** a natural, simple spoken Hindi version in Devanagari (how a friendly Indian anchor would say it, not formal
  Sanskritised Hindi). For Hindi/Sanskrit originals (Kabir, Gita...) use the well-known original line or a simple Hindi
  rendering. Numbers in Hindi words. Max ~120 characters.
- **`by_hi`:** the name in Devanagari (e.g. "बेंजामिन फ्रैंकलिन", "कबीर", "कहावत").
- Add a short `"source"` field per quote with where you confirmed it (e.g. "Wikiquote: Seneca, On the Shortness of Life").
