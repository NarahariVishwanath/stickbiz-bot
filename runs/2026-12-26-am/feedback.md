# Reviewer's request

OK post if it's late as well.

# Current draft

```json
{
 "hook": {"cap": "Trump ka naya order, $100 billion par khatra?", "voice": "Trump का नया order, $100 billion पर खतरा?",
  "head": ["TRUMP'S ORDER", "RISK FOR INDIA?"], "kicker": "Today's big story",
  "scene": {"type": "hook", "value": "$100 BN", "icon": "briefcase", "tone": "down", "label": "INDIA'S GCC INDUSTRY", "tape": "TRUMP × INDIA JOBS"}},
 "stories": [
  {"id": "offshoring", "tag": "US JOBS × INDIA", "headline": "Trump orders job review",
   "cap": "Trump ne jobs offshoring ki jaanch ka order diya. India ki $100 billion GCC industry par nazar.",
   "voice": "Trump ने jobs offshoring की जाँच का order दिया। India की $100 billion GCC industry पर नज़र।",
   "beats": [
    {"at": null, "head": ["JOBS GOING", "OVERSEAS?"], "kicker": "45-day review", "tone": "down", "note": "A *45-day study* will check how US firms move *white-collar jobs* abroad.", "scene": {"type": "clip", "image": "trump", "label": "ORDER ON 24 DEC"}},
    {"at": "India ki $100", "head": ["64% CENTRES", "ARE AMERICAN"], "kicker": "India's exposure", "tone": "down", "note": "GCCs are *global companies' own offices* here. Think tank GTRI says India should *stay out* of the debate.", "scene": {"type": "bignum", "icon": "office_building", "value": "64%", "tone": "down", "label": "US-OWNED GCCs IN INDIA"}}
   ],
   "sources": [
    {"publisher": "Business Standard", "title": "GTRI says India should stay out of US debate on offshoring of jobs", "link": "https://www.business-standard.com/economy/news/gtri-says-india-should-stay-out-of-us-debate-on-offshoring-of-jobs-126122500509_1.html"},
    {"publisher": "Hindu BusinessLine", "title": "GTRI says India should stay out of US offshoring debate, let American firms defend their interests", "link": "https://www.thehindubusinessline.com/news/national/gtri-says-india-should-stay-out-of-us-offshoring-debate-let-american-firms-defend-their-interests/article71856389.ece"},
    {"publisher": "Economic Times", "title": "GTRI tells India to stay out of US job debate", "link": "https://economictimes.indiatimes.com/news/economy/foreign-trade/gtri-urges-india-to-stay-out-of-trumps-us-offshoring-review-as-indian-gccs-face-uncertainty/articleshow/137040808.cms"}
   ],
   "summary": {"emoji": "💼", "line": "Trump orders a 45-day review of job offshoring; US firms own 64% of India's global capability centres."}},
  {"id": "amca", "tag": "AMCA FIGHTER JET", "headline": "Private team wins L1 bid",
   "cap": "Bharat Forge wala group fighter jet bid mein L1 bana. Pehli baar private-led team aage.",
   "voice": "Bharat Forge वाला group fighter jet bid में L1 बना। पहली बार private-led team आगे।",
   "beats": [
    {"at": null, "head": ["MADE IN INDIA", "FIGHTER JET"], "kicker": "AMCA programme", "tone": "up", "note": "For the *5th generation AMCA* jet, the group with *BEML* and *Data Patterns* will form a *new company.*", "scene": {"type": "icons", "items": [{"icon": "factory", "label": "BHARAT FORGE"}, {"icon": "gear", "label": "BEML"}, {"icon": "satellite", "label": "DATA PATTERNS"}], "arrows": false}}
   ],
   "sources": [
    {"publisher": "Hindu BusinessLine", "title": "DRDO asks Bharat Forge-led consortium to form SPV for AMCA prototype deal", "link": "https://www.thehindubusinessline.com/economy/logistics/drdo-asks-bharat-forge-led-consortium-to-form-spv-for-15000-cr-amca-prototype-deal/article71856587.ece"},
    {"publisher": "Economic Times", "title": "AMCA fighter: Bharat Forge-led group wins L1 bid", "link": "https://economictimes.indiatimes.com/news/defence/bharat-forge-led-consortium-selected-as-l1-bidder-for-indias-amca-fifth-generation-fighter-programme/articleshow/137039395.cms"}
   ],
   "summary": {"emoji": "✈️", "line": "A Bharat Forge-led group with BEML and Data Patterns is the L1 bidder for India's 5th generation AMCA fighter."}},
  {"id": "chips", "tag": "US × CHINA CHIPS", "headline": "China warns on chip bill",
   "cap": "Trump AI chip bill sign karne wale hain. China ne jawabi action ki warning di hai.",
   "voice": "Trump AI chip bill sign करने वाले हैं। China ने जवाबी action की warning दी है।",
   "beats": [
    {"at": null, "head": ["CHIP WAR", "HEATS UP?"], "kicker": "US vs China", "tone": "down", "note": "The bill *tightens China's access* to advanced AI chips, and China warns of *supply chain chaos.*", "scene": {"type": "flow", "from": {"icon": "classical_building", "label": "US CHIP BILL"}, "to": {"icon": "laptop", "label": "CHINA'S AI"}, "chip": "TIGHTER CURBS"}}
   ],
   "sources": [
    {"publisher": "Hindu BusinessLine", "title": "China urges Trump to block US chip bill, warns of 'resolute' countermeasures", "link": "https://www.thehindubusinessline.com/news/world/china-urges-trump-to-block-us-chip-bill-warns-of-resolute-countermeasures/article71856189.ece"},
    {"publisher": "BBC Technology", "title": "China warns of global economic chaos over US chip law", "link": "https://www.bbc.co.uk/news/articles/c9x22ny8pjpno?at_medium=RSS&at_campaign=rss"}
   ],
   "summary": {"emoji": "💻", "line": "Trump says he will sign a bill tightening AI chip exports; China warns of countermeasures."}},
  {"id": "quest", "tag": "QUEST GLOBAL IPO", "headline": "Big IPO papers filed",
   "cap": "Quest Global ne ₹10,766 crore ke IPO papers file kiye. Fresh issue ₹4,800 crore tak.",
   "voice": "Quest Global ने ₹10,766 crore के IPO papers file किए। Fresh issue ₹4,800 crore तक।",
   "beats": [
    {"at": null, "head": ["₹10,766 CR", "IPO FILED"], "kicker": "Carlyle-backed firm", "tone": "neutral", "note": "The rest is an *offer for sale*, where founders and investors *sell their shares.*", "scene": {"type": "compare", "icon": "money_bag", "left": {"label": "FRESH ISSUE", "value": "₹4,800 CR", "tone": "up"}, "right": {"label": "SHARE SALE", "value": "₹5,966 CR", "tone": "neutral"}}}
   ],
   "sources": [
    {"publisher": "Business Standard", "title": "Carlyle-backed Quest Global files draft papers for ₹10.7K crore listing", "link": "https://www.business-standard.com/markets/ipo/carlyle-backed-quest-global-files-draft-papers-for-10-7k-crore-listing-126122500815_1.html"},
    {"publisher": "Economic Times Markets", "title": "Carlyle-backed Quest Global files for $1.2 billion IPO", "link": "https://economictimes.indiatimes.com/markets/ipos/fpos/carlyle-backed-quest-global-files-for-1-2-billion-india-ipo/articleshow/137025838.cms"}
   ],
   "summary": {"emoji": "📄", "line": "Carlyle-backed Quest Global files for a ₹10,766 crore IPO, including a fresh issue of up to ₹4,800 crore."}},
  {"id": "cyber", "tag": "BANK CYBER ATTACK", "headline": "Bank security in focus",
   "cap": "Bank of Maharashtra cyber attack se banking security par sawaal.",
   "voice": "Bank of Maharashtra cyber attack से banking security पर सवाल।",
   "beats": [
    {"at": null, "head": ["HOW SAFE ARE", "OUR BANKS?"], "kicker": "Cyber attack", "tone": "down", "note": "The incident at *Bank of Maharashtra* has put *cyber security* at banks in focus.", "scene": {"type": "icons", "items": [{"icon": "bank", "label": "BANK"}, {"icon": "warning", "label": "CYBER ATTACK"}, {"icon": "shield", "label": "SECURITY"}], "arrows": true}}
   ],
   "sources": [
    {"publisher": "Business Standard", "title": "Pune police question 30 in Bank of Maharashtra cyber fraud probe", "link": "https://www.business-standard.com/india-news/pune-police-question-30-in-92-crore-bank-of-maharashtra-cyber-fraud-probe-126122500351_1.html"},
    {"publisher": "Mint Markets", "title": "Banking cyber attack: Bank of Maharashtra, Indian Bank, CSB, Bank of India", "link": "https://www.livemint.com/market/stock-market-news/banking-cyber-attack-bank-of-maharashtra-indian-bank-csb-bank-of-india-stocks-to-watch-when-market-opens-on-monday-11798197675883.html"}
   ],
   "summary": {"emoji": "🔐", "line": "The Bank of Maharashtra cyber attack case puts banking security in focus."}}
 ],
 "ask": {"cap": "India ki jobs par asar padega? Comment mein batao!", "voice": "India की jobs पर असर पड़ेगा? Comment में बताओ!"},
 "ticker": ["Trump orders a 45-day review of job offshoring", "Bharat Forge-led group is L1 bidder for AMCA fighter", "China warns of countermeasures over US chip bill", "Quest Global files for ₹10,766 crore IPO", "Bank of Maharashtra cyber attack puts security in focus"],
 "titles": ["Trump's Job Offshoring Order: Risk for India? 💼", "Trump vs India's GCC Jobs: What Changes? 🇮🇳", "US Job Offshoring Review: India's IT Jobs 💻"],
 "thumbnail_texts": ["INDIA JOBS RISK?", "TRUMP'S NEW ORDER", "$100 BN AT STAKE?"],
 "pinned_comment": "Will Trump's order affect jobs in India? Tell us in the comments 👇",
 "tags": "trump offshoring order,gcc india,it jobs india,us india news,amca fighter jet,bharat forge,quest global ipo,us china chip war,bank of maharashtra cyber attack,business news today,finance shorts,stock market shorts,stickbiz brief",
 "description_intro": "Trump's new jobs order, India's fighter jet bid and a big IPO filing: today's money news, fast ⚡"
}

```
