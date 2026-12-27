"""AI-news videos: news -> trend check -> script -> voice -> video -> scheduled upload.

FORMAT=short (default) one Short; FORMAT=long a 5-minute widescreen roundup (AI track only).
python pipeline.py            live run
python pipeline.py --sample   offline render test (no keys, no network, no upload)
"""
import calendar, html, json, os, re, subprocess, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import visuals
from visuals import FPS, H, W

FEEDS = [
    "https://openai.com/news/rss.xml",
    "https://blog.google/technology/ai/rss/",
    "https://huggingface.co/blog/feed.xml",
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
    "https://arstechnica.com/ai/feed/",
    "https://www.technologyreview.com/topic/artificial-intelligence/feed",
    "https://venturebeat.com/category/ai/feed/",
    "https://www.wired.com/feed/tag/ai/latest/rss",
    "https://blogs.nvidia.com/feed/",
]
OUTLETS = {"openai.com": "OpenAI", "blog.google": "Google", "huggingface.co": "Hugging Face",
           "techcrunch.com": "TechCrunch", "theverge.com": "The Verge", "arstechnica.com": "Ars Technica",
           "technologyreview.com": "MIT Technology Review", "venturebeat.com": "VentureBeat",
           "wired.com": "Wired", "nvidia.com": "NVIDIA", "cnbc.com": "CNBC",
           "federalreserve.gov": "the Federal Reserve", "marketwatch.com": "MarketWatch",
           "nasa.gov": "NASA", "space.com": "Space.com", "sciencedaily.com": "ScienceDaily", "phys.org": "Phys.org",
           "universetoday.com": "Universe Today", "wikipedia.org": "Wikipedia",
           "rbi.org.in": "RBI", "sebi.gov.in": "SEBI", "economictimes.indiatimes.com": "The Economic Times",
           "livemint.com": "Mint", "business-standard.com": "Business Standard",
           "thehindubusinessline.com": "BusinessLine", "moneycontrol.com": "Moneycontrol"}
TRACK = os.getenv("TRACK") or "ai"
NICHES = {  # one entry per channel. hours = (morning Short, evening Short, long video) in New York time
    "ai": dict(voice="am_michael", hours=(12, 19, 14), days=(4,), cat="28", query="AI news", label="AI NEWS",
               tags="#AI #AInews #ArtificialIntelligence"),
    "markets": dict(voice="am_michael", hours=(18, 18, 18), days=(), cat="27", query="stock market today",
                    tags="#StockMarket #Finance"),
    "india": dict(voice="bm_george", hours=(8, 21, 19), days=(0, 2, 5), cat="27", query="share market india",
                  tz="Asia/Kolkata", region="IN", lang="en-IN", label="MONEY", market="India",
                  tags="#PersonalFinance #StockMarket #Nifty #SIP #India",
                  feeds=["https://www.rbi.org.in/pressreleases_rss.xml", "https://www.sebi.gov.in/sebirss.xml",
                         "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
                         "https://economictimes.indiatimes.com/wealth/rssfeeds/837555174.cms",
                         "https://www.livemint.com/rss/markets", "https://www.livemint.com/rss/money",
                         "https://www.business-standard.com/rss/markets-106.rss",
                         "https://www.thehindubusinessline.com/markets/feeder/default.rss",
                         "https://www.moneycontrol.com/rss/latestnews.xml"],
                  long="You write a 5-minute YouTube roundup of this week's Indian share market, economy and personal finance news for an "
                       "Indian audience, read aloud by a friendly host. Choose 5 DIFFERENT stories from SOURCES that matter most to ordinary "
                       "people's savings, jobs, loans, taxes or prices, biggest first.",
                  rules="Education only. Never tell anyone to buy, sell or hold any share, fund or crypto. No price predictions, tips or hype. "
                        "If the source reports a forecast or opinion, say who said it. Use rupees (₹) when the source does."),
    "space": dict(voice="am_adam", hours=(8, 16, 15), days=(1, 3, 5), cat="28", query="space news", label="SPACE",
                  tags="#Space #Astronomy #Science #NASA",
                  feeds=["https://www.nasa.gov/feed/", "https://www.space.com/feeds/all",
                         "https://www.sciencedaily.com/rss/space_time.xml", "https://phys.org/rss-feed/space-news/",
                         "https://arstechnica.com/space/feed/", "https://www.universetoday.com/feed"],
                  short="You write one YouTube Short about ONE space or astronomy story for a US audience.\n"
                        "Pick the story from SOURCES that is the most amazing or surprising to ordinary people.",
                  long="You write a 5-minute YouTube roundup of this week's space and astronomy news for a US audience, read aloud\n"
                       "by a friendly host. Choose 5 DIFFERENT stories from SOURCES that are the most amazing or surprising, biggest first.",
                  rules="Explain any big number with an everyday comparison only if the source gives that number."),
    "history": dict(voice="am_fenrir", hours=(10, 18, 16), days=(0, 2, 5), cat="27", query="history facts", label="HISTORY",
                    tags="#History #OnThisDay #WhatIf #Documentary",
                    short="You write one YouTube Short that tells ONE true historical event for a US audience and ends with a 'what if' question.\n"
                          "Pick the event from SOURCES with the most dramatic story or the biggest effect on life today.",
                    long="You write a 5-minute YouTube video of five true historical events for a US audience, read aloud by a friendly\n"
                         "storyteller. Choose 5 DIFFERENT events from SOURCES, most dramatic or most surprising first.",
                    rules="The closing question may ask 'what if' about the event, but never state invented facts, dates or outcomes."),
    "crime": dict(voice="am_onyx", hours=(12, 20, 19), days=(2, 4, 6), cat="24", query="true crime mystery", label="TRUE CRIME",
                  tags="#TrueCrime #Mystery #ColdCase #Documentary",
                  short="You write one YouTube Short about ONE historical true-crime case or mystery for a US audience.\n"
                        "Pick the case from SOURCES with the most intriguing story.",
                  long="You write a 5-minute YouTube video of five historical true-crime cases or mysteries for a US audience, read aloud by a\n"
                       "calm storyteller. Choose 5 DIFFERENT cases from SOURCES, most intriguing first.",
                  rules="Be respectful of victims. No graphic detail or gore. Never call anyone guilty unless the source says they were "
                        "convicted. Say plainly when a case is unsolved. Do not speculate about suspects."),
}
if TRACK not in NICHES:
    raise SystemExit(f"unknown TRACK: {TRACK}")
NICHE = NICHES[TRACK]
FEEDS = NICHE.get("feeds") or FEEDS
if TRACK == "markets":
    FEEDS = [
        "https://www.federalreserve.gov/feeds/press_all.xml",
        "https://www.cnbc.com/id/15839069/device/rss/rss.html",   # investing
        "https://www.cnbc.com/id/10000664/device/rss/rss.html",   # finance
        "https://www.cnbc.com/id/20910258/device/rss/rss.html",   # economy
        "https://feeds.marketwatch.com/marketwatch/topstories",
    ]
VOICE = os.getenv("VOICE") or NICHE["voice"]
# Every channel has its OWN ordered model list (plus its own API key), so one channel's traffic or an overloaded model never starves another channel.
# A name Google does not know simply fails fast and the next model is tried. Override per channel: GEMINI_MODELS_INDIA="a,b,c"
TRACK_MODELS = {"ai": ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-pro-latest"],  # only the "-latest" names are known to exist; others gave 404
                "india": ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-pro-latest"],
                "markets": ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-pro-latest"],
                "crime": ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-pro-latest"],
                "history": ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-pro-latest"],
                "space": ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-pro-latest"]}
MODELS = ([m.strip() for m in (os.getenv("GEMINI_MODELS_" + TRACK.upper()) or "").split(",") if m.strip()]
          or ([os.getenv("GEMINI_MODEL")] if os.getenv("GEMINI_MODEL") else []) + TRACK_MODELS.get(TRACK, TRACK_MODELS["ai"]))
FORMAT = os.getenv("FORMAT") or "short"
MODE = os.getenv("MODE") or ""  # "breaking" = a Short about a story that just broke out; "evergreen" = a search-friendly explainer
BREAKING_MIN = int(os.getenv("BREAKING_MIN") or 120)  # buzz score a story needs (3 outlets, or 120 Hacker News points)
QUESTION = ""
BLONG = MODE == "breaking" and FORMAT == "long"  # the detailed 3-minute video about a breaking story
FALLBACK_UTC = {"short": 99, "long": 99}  # off: breakout Shorts are extra, only for real breakouts (never a filler to reach a quota)  # if nothing broke out by then, cover the day's top story anyway so the channel never goes quiet
EVERGREEN_INDIA = [  # evergreen questions Indians search for (explained facts, never advice)
    {"q": "SIP vs FD: what is the difference?", "kw": ["sip", "fd", "fixed deposit", "mutual fund", "interest", "returns"]},
    {"q": "How does the repo rate change your home loan EMI?", "kw": ["repo", "rbi", "emi", "loan", "rate", "home loan"]},
    {"q": "How is income tax calculated in India?", "kw": ["tax", "income tax", "itr", "slab", "regime", "deduction"]},
    {"q": "What is GST and how does it affect what you pay?", "kw": ["gst", "tax", "council", "rate", "invoice"]},
    {"q": "How do UPI payments work?", "kw": ["upi", "npci", "payment", "digital", "qr", "transaction"]},
    {"q": "What is a CIBIL score and how does it work?", "kw": ["cibil", "credit score", "credit", "loan", "card"]},
    {"q": "Why do gold prices change in India?", "kw": ["gold", "silver", "price", "bullion", "import duty"]},
    {"q": "What are Sensex and Nifty, and why do they move?", "kw": ["sensex", "nifty", "market", "index", "stocks", "fii"]},
    {"q": "What does inflation mean for your monthly budget?", "kw": ["inflation", "cpi", "prices", "food", "rbi"]},
    {"q": "How does the stock market work in India?", "kw": ["sebi", "nse", "bse", "demat", "ipo", "stocks"]},
    {"q": "What is a mutual fund and how does it work?", "kw": ["mutual fund", "amfi", "nav", "sip", "equity", "debt fund"]},
    {"q": "How do bank deposits stay safe in India?", "kw": ["dicgc", "deposit", "bank", "insurance", "rbi"]},
]

EVERGREEN = [  # real questions people search for; each becomes one explainer built from recent reporting
    {"q": "Will AI take your job?", "kw": ["jobs", "layoff", "workers", "employment", "automation", "hiring"]},
    {"q": "What is an AI agent and how does it work?", "kw": ["agent", "agents", "autonomous", "assistant"]},
    {"q": "ChatGPT vs Gemini vs Claude: which AI should you use?", "kw": ["chatgpt", "gemini", "claude", "openai", "anthropic", "model"]},
    {"q": "Is AI a bubble?", "kw": ["bubble", "valuation", "investors", "funding", "spending", "revenue"]},
    {"q": "How do AI chips and data centers work?", "kw": ["chip", "gpu", "nvidia", "data center", "datacenter", "power"]},
    {"q": "Is AI safe? What the experts are worried about", "kw": ["safety", "risk", "regulat", "law", "ban", "alignment", "harm"]},
    {"q": "How can students use AI to study without cheating?", "kw": ["student", "school", "education", "college", "teacher", "learning"]},
    {"q": "Can you trust what AI tells you?", "kw": ["hallucinat", "accuracy", "wrong", "mistake", "misinformation", "deepfake"]},
    {"q": "How is AI changing health care?", "kw": ["health", "medical", "doctor", "drug", "hospital", "patients"]},
    {"q": "What are AI regulations and who writes the rules?", "kw": ["regulat", "law", "congress", "eu ", "policy", "government"]},
    {"q": "How do AI image and video generators work?", "kw": ["video", "image", "sora", "midjourney", "generator", "deepfake"]},
    {"q": "Which AI tools are actually worth using?", "kw": ["tool", "app", "launch", "feature", "free", "copilot"]},
]
if FORMAT not in ("short", "long") or (FORMAT == "long" and TRACK == "markets"):
    raise SystemExit("FORMAT must be short, or long on any channel except markets")
ET = ZoneInfo("America/New_York")
PUB_TZ = ZoneInfo(NICHE.get("tz", "America/New_York"))  # the audience's clock
SLOT = os.getenv("SLOT") or ("am" if datetime.now(PUB_TZ).hour < 13 else "pm")  # two Shorts a day
if os.getenv("PUBLISH_HOUR_ET"):
    PUBLISH_HOUR_ET = int(os.environ["PUBLISH_HOUR_ET"])
else:
    PUBLISH_HOUR_ET = NICHE["hours"][2 if FORMAT == "long" else (0 if SLOT == "am" else 1)]
OUT = Path("out")
HISTORY = Path(f"state/history_{TRACK}.json")


def outlet(link):
    from urllib.parse import urlparse
    host = urlparse(link).hostname or ""
    return next((name for domain, name in OUTLETS.items() if host == domain or host.endswith("." + domain)), "")


def retry(fn, tries=3, wait=20):
    for n in range(1, tries + 1):
        try:
            return fn()
        except Exception as e:
            print(f"attempt {n}/{tries} failed: {type(e).__name__}: {e}")
            if n == tries:
                raise
            time.sleep(min(wait * n, 45))  # long waits made an overloaded-Gemini day take half an hour


def load_history():
    base = {"dates": [], "links": [], "videos": []}
    try:
        return {**base, **json.loads(HISTORY.read_text())}
    except FileNotFoundError:
        return base
    # A damaged file raises on purpose: guessing could upload duplicates.


def save_history(history):
    HISTORY.parent.mkdir(exist_ok=True)
    tmp = HISTORY.with_suffix(".tmp")
    tmp.write_text(json.dumps(history, indent=1))
    tmp.replace(HISTORY)


# ---------- research ----------
WIKI = {"User-Agent": "youtube-channel-bot/1.0 (https://github.com/imnaveeeeen-pixel)"}
CRIME_CATEGORIES = ["Unsolved_murders_in_the_United_States", "Missing_person_cases_in_the_United_States",
                    "Mysterious_disappearances", "Unsolved_deaths", "Heists"]
GRAPHIC = re.compile(r"\b(gruesome|graphic|mutilat\w*|dismember\w*|beheaded|decapitat\w*|rape\w*|sexual\w*|torture\w*|gore|molest\w*)\b", re.I)


HEAVY = re.compile(r"\b(genocide|massacre|holocaust|terror\w*|suicide|rape\w*|slaughter\w*|lynch\w*|bomb\w*|shooting|shot dead)\b", re.I)


def wiki_item(page, lead="", year=None):
    link = (page.get("content_urls") or {}).get("desktop", {}).get("page")
    extract = html.unescape(page.get("extract") or "")
    title = (page.get("titles") or {}).get("normalized") or page.get("title")
    if not (link and extract and title):
        return None
    head = f"{year}: {lead}" if year else title
    return {"title": head[:150], "link": link, "summary": (f"{lead} {extract}" if lead else extract)[:900], "outlet": "Wikipedia"}


def history_items(seen):
    """Real events that happened on today's date (Wikipedia), each with its page summary."""
    import random, requests
    items = []
    for offset in (0, 1):
        day = datetime.now(ET).date() + timedelta(days=offset)
        r = requests.get(f"https://en.wikipedia.org/api/rest_v1/feed/onthisday/events/{day.month:02d}/{day.day:02d}",
                         timeout=30, headers=WIKI)
        r.raise_for_status()
        for e in r.json().get("events", []):
            for page in e.get("pages", [])[:1]:
                item = wiki_item(page, e.get("text", ""), e.get("year"))
                if (item and item["link"] not in seen and e.get("year") and 200 < len(item["summary"]) and e["year"] <= 2005
                        and not HEAVY.search(item["summary"])):
                    items.append(item)
    random.Random(datetime.now(ET).toordinal()).shuffle(items)
    return items[:14]


def crime_items(seen):
    """Older cases only (first year in the summary is 1990 or earlier), no graphic wording."""
    import random, requests, urllib.parse
    rnd = random.Random(time.time_ns())
    titles = []
    for cat in CRIME_CATEGORIES:
        try:
            r = requests.get("https://en.wikipedia.org/w/api.php", timeout=30, headers=WIKI, params={
                "action": "query", "list": "categorymembers", "cmtitle": "Category:" + cat, "cmlimit": 200,
                "cmnamespace": 0, "format": "json"})
            r.raise_for_status()
            titles += [m["title"] for m in r.json()["query"]["categorymembers"]]
        except Exception as e:
            print("category skipped:", cat, e)
    rnd.shuffle(titles)
    items = []
    for title in titles[:60]:
        try:
            r = requests.get("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title.replace(" ", "_")),
                             timeout=30, headers=WIKI)
            r.raise_for_status()
            item = wiki_item(r.json())
            years = [int(y) for y in re.findall(r"\b(1[5-9]\d\d|20[0-2]\d)\b", item["summary"])] if item else []
            if (item and item["link"] not in seen and len(item["summary"]) > 250 and years and min(years) <= 1990
                    and not GRAPHIC.search(item["summary"])):
                items.append(item)
        except Exception as e:
            print("page skipped:", title, e)
        if len(items) == 12:
            break
    return items


def fetch_news(seen):
    if TRACK == "history":
        return history_items(seen)
    if TRACK == "crime":
        return crime_items(seen)
    import feedparser, requests
    items, cutoff = [], time.time() - (20 if MODE == "breaking" else 21 * 24 if MODE == "evergreen" else 24 if TRACK == "markets" else 72 if FORMAT == "long" else 48) * 3600
    for url in FEEDS:
        try:  # one broken feed must never stop the run
            r = requests.get(url, timeout=30, headers={"User-Agent": "ai-news-bot/1.0"})
            r.raise_for_status()
            count = 0
            for e in feedparser.parse(r.content).entries:
                stamp = e.get("published_parsed") or e.get("updated_parsed")
                link, title = e.get("link"), e.get("title")
                if not (stamp and link and title) or calendar.timegm(stamp) < cutoff or link in seen:
                    continue
                summary = html.unescape(re.sub("<[^>]+>", " ", e.get("summary", "")))
                if TRACK == "space" and len(summary) < 120:
                    continue  # too thin to write a true story from
                items.append({"title": title, "link": link, "summary": summary[:900], "outlet": outlet(link)})
                count += 1
                if count == (10 if MODE == "evergreen" else 4 if FORMAT == "long" else 5):
                    break
        except Exception as e:
            print("feed skipped:", url, e)
    if TRACK == "ai" and items:
        rank_breakout(items)
    return items


STOP = set("the and for with from that this are was were will has have its new says say how why what who can after over into about more than out you your".split())


def keywords(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP}


CONFLICT = re.compile(r"\b(quits?|resign\w*|fired|sues?|sued|lawsuit|leak\w*|warns?|banned?|blocks?|blocked|secret\w*|whistleblow\w*|admits?|exposed|crackdown|scandal|backlash|refus\w*|walks? out)\b", re.I)


def rank_breakout(items):
    """Float the stories that are breaking out to the top: many outlets covering the same news, plus Hacker News points."""
    import requests
    try:
        r = requests.get("https://hn.algolia.com/api/v1/search_by_date", timeout=30, params={
            "tags": "story", "query": "AI", "hitsPerPage": 80,
            "numericFilters": f"points>60,created_at_i>{int(time.time() - 72 * 3600)}"})
        hits = [(h.get("title") or "", h.get("points") or 0, h.get("url") or "") for h in r.json().get("hits", [])]
    except Exception as e:
        print("Hacker News check skipped:", e)
        hits = []
    keys = [keywords(x["title"]) for x in items]
    yt = []  # what US viewers are watching on YouTube right now: fresh AI-news videos and how fast they gain views
    if os.getenv("YT_API_KEY"):
        try:
            since = (datetime.now(timezone.utc) - timedelta(hours=18)).strftime("%Y-%m-%dT%H:%M:%SZ")
            found = youtube_get("search", part="snippet", q="AI news", type="video", order="viewCount", regionCode="US",
                                relevanceLanguage="en", publishedAfter=since, maxResults=25)
            stats = youtube_get("videos", part="snippet,statistics", id=",".join(v["id"]["videoId"] for v in found.get("items", [])))
            for v in stats.get("items", []):
                age = max((datetime.now(timezone.utc) - datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))).total_seconds() / 3600, 1)
                yt.append((keywords(v["snippet"]["title"]), int(v["statistics"].get("viewCount", 0)) / age, v["snippet"]["title"]))
        except Exception as e:
            print("YouTube trend check skipped:", e)
    for i, x in enumerate(items):
        outlets = {items[j]["outlet"] for j in range(len(items)) if j != i and len(keys[j] & keys[i]) >= 3}
        points = max([p for t, p, u in hits if (u and u.split("?")[0] == x["link"].split("?")[0]) or len(keywords(t) & keys[i]) >= 3] or [0])
        match = max([(v, t) for k, v, t in yt if len(k & keys[i]) >= 3] or [(0, "")])
        yt_boost = int(min(60 + match[0] / 10, 200)) if match[0] >= 150 else 0  # a US video on this story gaining 150+ views an hour
        launch = 80 if len(outlets) >= 1 and re.search(r"OpenAI|Google|Anthropic|Meta\b|Microsoft|Apple|Nvidia|xAI|Amazon|Gemini|ChatGPT|Claude", x["title"]) and re.search(r"launch|unveil|introduc|releas|debut|rolls? out|announce|offers|claims", x["title"], re.I) else 0  # a big-company product launch covered by several outlets
        x["buzz"] = len(outlets) * 40 + points + yt_boost + launch
        x["buzz_note"] = f"{len(outlets) + 1} outlets, {points} Hacker News points" + (f", YouTube video taking off ({match[0]:.0f} views/hour): {match[1][:50]}" if yt_boost else "")
        # our best Short so far was a person in conflict with a big company ("engineer quits over weapons"): nudge that kind of story up
        x["rank"] = x["buzz"] + (30 if CONFLICT.search(x["title"]) else 0)
    items.sort(key=lambda x: -x["rank"])
    for x in items[:5]:
        print(f"breakout {x['buzz']:>4}  {x['title'][:80]}  ({x['buzz_note']})")
    return items


def youtube_get(path, **params):
    import requests
    r = requests.get(f"https://www.googleapis.com/youtube/v3/{path}", params=params, timeout=30,
                     headers={"x-goog-api-key": os.environ["YT_API_KEY"]})  # key stays out of URLs and logs
    if not r.ok:
        raise RuntimeError(f"YouTube {path} returned {r.status_code}")
    return r.json()


HOOKS = {  # the experiment: each video tries one opening style, and the winners get used more
    "question": "open with a direct question the viewer cannot help answering",
    "shock": "open with the single most surprising fact from the story as one short punchy line",
    "stakes": "open with what the viewer could gain or lose, in one line that starts with 'You'",
    "myth": "open by naming a common belief and saying it is wrong or has changed",
    "story": "open in the middle of the action, like 'This morning, ...'",
}
ARM = None
ARM_SCORES = {}


def my_stats(history, limit=40):
    """Views for our own public videos on this channel (needs YT_API_KEY). Scheduled videos are not public yet and are skipped."""
    mine = [v for v in history["videos"] if v.get("track", "ai") == (("long" if FORMAT == "long" else TRACK))][-limit:]
    if not mine or not os.getenv("YT_API_KEY"):
        return []
    rows = youtube_get("videos", part="snippet,statistics", id=",".join(v["id"] for v in mine)).get("items", [])
    arms = {v["id"]: v.get("arm") for v in mine}
    return [{"id": r["id"], "title": r["snippet"]["title"], "arm": arms.get(r["id"]), "published": r["snippet"]["publishedAt"],
             "views": int(r["statistics"].get("viewCount", 0)), "likes": int(r["statistics"].get("likeCount", 0)),
             "comments": int(r["statistics"].get("commentCount", 0))} for r in rows]


def choose_arm(history):
    import random
    mine = [v for v in history["videos"] if v.get("arm")][-30:]
    tried = {a: sum(1 for v in mine if v["arm"] == a) for a in HOOKS}
    if len(ARM_SCORES) >= 2 and random.random() > 0.35:  # mostly use the style that is winning
        return max(ARM_SCORES, key=ARM_SCORES.get)
    return min(HOOKS, key=lambda a: (tried[a], random.random()))  # otherwise try the least-tested style


def report(history):
    """Print how each hook style performs, and the best videos."""
    stats = my_stats(history, 90)
    if not stats:
        return print("No public videos with statistics yet (or YT_API_KEY is missing).")
    out = [f"## {TRACK} {FORMAT}: {len(stats)} public videos", "", "| Hook style | Videos | Average views |", "|---|---|---|"]
    for arm in HOOKS:
        views = [s["views"] for s in stats if s["arm"] == arm]
        out.append(f"| {arm} | {len(views)} | {sum(views) // len(views) if views else '-'} |")
    out += ["", "Best videos:"] + [f"- {s['views']} views, {s['likes']} likes: {s['title']} ({s['arm'] or 'no style'})"
                                     for s in sorted(stats, key=lambda s: -s["views"])[:5]]
    text = "\n".join(out)
    print(text)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(text + "\n\n")


def research(history):
    """Optional: what is popular now, and which of our own videos did best."""
    trends, winners = [], []
    if not os.getenv("YT_API_KEY"):
        print("No YT_API_KEY: cannot learn from views yet. Add it as a GitHub secret.")
        return trends, winners
    try:
        since = (datetime.now(timezone.utc) - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ")
        found = youtube_get("search", part="snippet", q=NICHE["query"], type="video", videoDuration="medium" if FORMAT == "long" else "short",
                            order="viewCount", regionCode=NICHE.get("region", "US"), relevanceLanguage=NICHE.get("lang", "en")[:2],
                            publishedAfter=since, maxResults=25)
        ids = ",".join(x["id"]["videoId"] for x in found.get("items", []))
        if ids:
            rows = youtube_get("videos", part="snippet,statistics", id=ids).get("items", [])
            mine = {v["id"] for v in history.get("videos", [])}
            rows = [v for v in rows if v["id"] not in mine]
            now_ = datetime.now(timezone.utc)
            def velocity(v):  # views per hour since upload: a fresh video with fast views beats an old one with many
                age = max((now_ - datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))).total_seconds() / 3600, 2)
                return int(v["statistics"].get("viewCount", 0)) / age
            rows.sort(key=velocity, reverse=True)
            trends = [f'{v["snippet"]["title"]} ({v["statistics"].get("viewCount", 0)} views, {velocity(v):.0f}/hour)' for v in rows[:12]]
            titles = [v["snippet"]["title"] for v in rows[:12]]
            if titles:
                n = len(titles)
                pats = {"a number in the title": sum(bool(re.search(r"\d", t)) for t in titles), "a question": sum("?" in t for t in titles),
                        "ALL-CAPS word": sum(bool(re.search(r"\b[A-Z]{3,}\b", t)) for t in titles),
                        "a company name (OpenAI, Google, Nvidia, Meta, Apple, Microsoft, Anthropic)": sum(bool(re.search(r"OpenAI|Google|Nvidia|NVIDIA|Meta|Apple|Microsoft|Anthropic|ChatGPT|Gemini|Claude|Grok|xAI", t)) for t in titles)}
                trends.append("PATTERN of the fastest-growing US videos right now: " + "; ".join(f"{k} in {c} of {n}" for k, c in pats.items() if c))
            print("trending videos used for guidance:", len(rows[:12]))
        stats = my_stats(history)
        winners = [s["title"] for s in sorted(stats, key=lambda s: -s["views"])[:5]]
        old = [s for s in stats if s["arm"] and (datetime.now(timezone.utc) - datetime.fromisoformat(s["published"].replace("Z", "+00:00"))).days >= 1]
        for arm in HOOKS:
            views = [s["views"] for s in old if s["arm"] == arm]
            if len(views) >= 2:
                ARM_SCORES[arm] = sum(views) / len(views)
        print("hook style scores:", {a: round(v) for a, v in ARM_SCORES.items()})
    except Exception as e:
        print("trend check skipped:", e)
    return trends, winners


FMT_SHORT_AI = os.getenv("TRACK", "ai") == "ai"  # the US channel's Shorts are written at about 18 seconds

# ---------- script ----------
PROMPT = """You write one YouTube Short about ONE AI news story for a US audience.
Pick the story from SOURCES that most affects ordinary people's jobs, money, phones,
school or safety. TRENDS shows what viewers are watching now: use it to choose the
topic and title style, never as a source of facts and never copy a title.
OUR_BEST lists our own most viewed titles: lean toward what worked.
Rules: use ONLY facts from the chosen source; say who claims it if it is a company claim;
do not copy sentences; no invented numbers, no fear-mongering, no promise the video
does not keep. American English.
Write like an upbeat friend talking to one person: use "you", contractions, vivid verbs.
WHAT WORKS ON OUR CHANNEL (from our analytics): (1) a person in conflict with a company (quits, sues, warns, leaks) and (2) "you can now do X" launches of a feature a viewer can use; viewers are working adults, so stress what it means for their job, phone, money or privacy; name the product or company in the title so search finds it. Most viewers swipe away in the first two seconds: hook must open with the surprise or a question, never with a company name or a setup.
VIRAL RULES (28-day Studio data: the five best Shorts got 996, 772, 644, 546 and 446 views; four of the five were about GOOGLE/GEMINI and all five had a person in the story: a child or teen harmed, schools, an engineer who quit, a whistleblower. Our weakest 10 (12 to 62 views) were company or lab stories with no person: a bank warning, a CEO "blasts", researchers "caught", a chip policy, a feature list). CHOOSE by this ladder and take the highest rung that has a story: (1) a named person hurt by AI, or a named person who quits, sues, leaks or warns; (2) something that changes the viewer's own money, job, school, phone or privacy THIS week; (3) a "you can now do X" feature a viewer can try today; (4) a big claim, only if a number or a name makes it concrete. Among equal stories prefer the one about a household name viewers already search for (Google, Gemini, ChatGPT, YouTube, Android, iPhone, Tesla, Nvidia, Meta, Amazon). Skip pure company, policy, lab-research, opinion ("X blasts Y") and earnings stories with no person or personal stake. TITLE: "who + what happened + what it means for you", 45-65 chars, one household name plus one human or stake, one concrete detail (a number, a place, a person). Never use the words bombshell, shocking, game-changer, insane, secret, or "you won't believe". HOOK: the first spoken words name the person or the stake in plain words ("A teenager...", "Your phone...", "Google just..."), a household name is fine if a human is in the same sentence. RETENTION: only 33-46% of viewers stay past the first seconds, so (a) the hook is the single most surprising fact, said in at most 8 words, with the answer withheld; (b) at about the halfway point add ONE re-hook sentence that restarts curiosity ("But here is the part nobody mentions."); (c) every sentence adds one new fact, cut anything that could be removed; (d) never reveal the ending before the last sentence; (e) the last line names a side the viewer can argue ("Team A or Team B?") and echoes the hook's first words so the Short loops.
SHORT AND FAST: our viewers swipe away too early (only 33-46% stay), so the whole Short must run about 18 seconds, so the total is about 48 words. hook: at most 8 words, concrete, spoken first; it must open a question or a surprise that is only answered at the very end. body: 26-32 words (count them, never fewer than 24), very short sentences, no filler, one idea, the single most important fact first:
what happened, why it matters to the viewer. closer: at most 12 words: first the payoff that answers the hook (a last twist), then ask for the viewer's opinion in ONE
specific question ("Smart move or scary?"), tell them to comment it, and like and subscribe. The last words should flow back into the hook so the Short loops.
MOOD is how the presenter reacts to this news: one of excited, shocked, worried, angry, thinking, happy, sad, neutral.
thumb_main: the ONE thing this is about, 1-3 words, printed huge on the cover (a company, product or person, or a striking claim); thumb_sub: 2-4 words on why it matters.
Return JSON: {{"title": "under 70 chars", "thumb_main": "", "thumb_sub": "", "hook": "", "body": "", "closer": "", "mood": "", "source_id": 0, "images": ["", "", "", ""]}}
images: 4 stock-photo search phrases of 2-4 words, one each for hook, what happened, why it
matters, closer. Show objects or places that fit the story. No people's names, brands or logos.
TRENDS:
{trends}
OUR_BEST:
{winners}
RECENT_TITLES (do not repeat their pattern): {past}
SOURCES:
{sources}"""


MARKETS_PROMPT = """You write one YouTube Short that EXPLAINS one US stock market or finance story
to a beginner in the US. Education only. Pick the story from SOURCES that matters most to
ordinary people's savings, jobs, loans or prices. TRENDS and OUR_BEST guide topic and title
style only, never facts.
Rules: use ONLY facts and numbers from the chosen source. Never tell anyone to buy, sell or
hold anything. No price predictions, no tips, no hype or fear. If the source reports a
forecast or opinion, say who said it. You may define one finance term in plain words.
Do not say "today" unless the source does. American English, friendly, use "you".
hook: at most 11 words. body: 55-75 words (count them, never fewer than 50): what happened, one term explained simply,
why it matters to the viewer. closer: at most 14 words, a question plus a reason to subscribe.
MOOD is how the presenter reacts to this news: one of excited, shocked, worried, angry, thinking, happy, sad, neutral.
thumb_main: the ONE thing this is about, 1-3 words, printed huge on the cover (a company, product or person, or a striking claim); thumb_sub: 2-4 words on why it matters.
Return JSON: {{"title": "under 70 chars", "thumb_main": "", "thumb_sub": "", "hook": "", "body": "", "closer": "", "mood": "", "source_id": 0, "images": ["", "", "", ""]}}
images: 4 stock-photo search phrases of 2-4 words, one each for hook, what happened, why it
matters, closer. Show objects or places that fit the story. No people's names, brands or logos.
TRENDS:
{trends}
OUR_BEST:
{winners}
RECENT_TITLES (do not repeat their pattern): {past}
SOURCES:
{sources}"""

EVERGREEN_PROMPT = """You write a 9-minute evergreen YouTube explainer for a US audience that answers ONE question people
type into search engines and AI assistants, read aloud by a friendly host.
QUESTION: {question}
Use ONLY the facts in SOURCES (recent reporting). Choose 6 DIFFERENT sources, each supporting one part of the answer.
title: under 62 characters, starts with the main search phrase from the QUESTION, honest, no clickbait lies.
intro: 40-60 words. The FIRST TWO SENTENCES state the direct answer plainly, so a search engine or AI assistant could quote it; then promise what the video covers.
For each story (one section of the answer): mood (one of excited, shocked, worried, angry, thinking, happy, sad, neutral), headline (at most 8 words, the sub-question or claim the section answers),
image (2-4 plain words for a visual, no brand or people names) and narration of 190-240 words (never fewer than 170): say 'according to <outlet name>' at least once, explain in plain words, one concrete detail, and finish with 'What this means for you:' and a practical takeaway (explained reasoning, no new facts or numbers).
outro: 30-45 words: a one-sentence recap of the answer and a specific question for the comments.
faq: exactly 3 items {{"q": ..., "a": ...}}: questions people really ask about the topic, each answer under 40 words, using only facts from your narration.
Rules: say who claims it when it is a company claim; do not copy sentences; no invented numbers; never say how many sections there are; no fear-mongering.
American English, upbeat friend talking to one person: "you", contractions, short sentences. Do not read out web addresses.
Return JSON: {{"title": "", "intro": "", "stories": [{{"source_id": 0, "headline": "", "mood": "", "image": "", "narration": ""}}], "outro": "", "faq": [{{"q": "", "a": ""}}]}}
TRENDS:
{trends}
OUR_BEST:
{winners}
RECENT_TITLES (do not repeat their pattern): {past}
SOURCES:
{sources}"""

BREAKING_LONG_PROMPT = """You write a detailed 3-minute YouTube video about ONE breaking AI story for a US audience, read aloud by a
friendly host. SOURCES are reports about this same story (the first is the main one). Use ONLY facts in the sources; say who claims it when it is a company claim;
do not copy sentences; no invented numbers; no fear-mongering; American English, upbeat friend talking to one person: "you", contractions, short sentences. Do not read out web addresses.
title: under 70 characters, specific, honest, starts with the main subject.
intro: 25-45 words: what just happened, and why you should care.
Exactly 3 sections (stories): 1 "What happened" (the facts, who, when), 2 "The details" (context, numbers, what each side says), 3 "What it means for you" (practical reasoning for jobs, money, phones, school or safety: no new facts or numbers).
For each: source_id (any source that supports it, repeats allowed), mood (one of excited, shocked, worried, angry, thinking, happy, sad, neutral), headline (at most 6 words, shown on screen),
image (2-4 plain words) and narration of 130-170 words (never fewer than 115).
outro: 20-35 words: a specific question for the comments and a reason to subscribe.
thumb_main: the ONE thing this is about, 1-3 words, as it would be printed huge on a cover (for example a product, company or person name); thumb_sub: 2-4 words on why it matters.
Return JSON: {{"thumb_main": "", "thumb_sub": "", "title": "", "intro": "", "stories": [{{"source_id": 0, "headline": "", "mood": "", "image": "", "narration": ""}}], "outro": ""}}
TRENDS:
{trends}
OUR_BEST:
{winners}
RECENT_TITLES (do not repeat their pattern): {past}
SOURCES:
{sources}"""

LONG_PROMPT = """You write a 9-minute YouTube news roundup about AI for a US audience, read aloud by a
friendly host. Choose 6 DIFFERENT stories from SOURCES (prefer different outlets) that matter most to
ordinary people's jobs, money, phones, school or safety, with the biggest story first. Sources tagged BREAKING OUT are being covered everywhere right now: lead with them. TRENDS shows what
viewers watch now: use it for topic and title style, never as facts, never copy a title.
OUR_BEST lists our own most viewed titles: lean toward what worked.
Rules: use ONLY facts from each story's own source; say who claims it when it is a company claim;
do not copy sentences; no invented numbers; never say how many stories there are; no fear-mongering;
no promise the video does not keep. American English, upbeat friend talking to one person: "you",
contractions, vivid verbs, short sentences. Do not read out web addresses.
title: under 70 chars, specific and curious, true to the stories, and naming the subjects of the top 2 or 3 stories (not only one) so it covers what the video is about. intro: 40-60 words, a hook that teases
the top two stories, no greeting fluff. For each story: mood (one of excited, shocked, worried, angry, thinking, happy, sad, neutral: how the presenter reacts), headline (at most 8 words, shown on screen) and
image (2-4 plain words to search a stock photo: a concrete visual, no brand names, no people names) and narration of 190-240 words (count them, never fewer than 170): what happened, one plain-words detail, why it matters to the
viewer, and to finish a short section that starts with 'What this means for you:' giving a practical takeaway (what to watch, try or ignore). The takeaway is explained reasoning, not new facts or numbers. outro: 30-45 words, a specific question for the comments and a reason to subscribe.
Return JSON: {{"title": "", "intro": "", "stories": [{{"source_id": 0, "headline": "", "mood": "", "image": "", "narration": ""}}], "outro": ""}}
TRENDS:
{trends}
OUR_BEST:
{winners}
RECENT_TITLES (do not repeat their pattern): {past}
SOURCES:
{sources}"""

ADVICE = re.compile(r"\b(you should (buy|sell|invest)|(buy|sell) (now|this|these|today|before)|guaranteed|"
                    r"can't lose|risk[- ]free|will (soar|skyrocket|crash|double|moon)|price target of mine|"
                    r"get rich)\b", re.I)


def niche_prompt(base, key):
    """Reuse the AI prompts for every other channel: swap the opening and add the channel's own rules."""
    intro = NICHE.get(key)
    if not intro:
        return base
    text = intro + " " + base[base.index("TRENDS shows"):]
    return text.replace("Rules: use ONLY", f"Rules: {NICHE.get('rules', '')} Use ONLY", 1)


def extra_rules():
    """Rules added to every prompt: plain explanations, the hook experiment, and the channel's language."""
    text = ("\nEXTRA RULES: Explain it simply, as if to a smart 12-year-old. No jargon: if a technical word is unavoidable, explain it in "
            "plain words right away. One idea per sentence. Use a small everyday comparison when it helps.")
    if MODE == "breaking":
        text += ("\nBREAKING: this story broke in the last few hours. The hook states what just happened in its first words and makes clear it is "
                 "happening now. Also add JSON keys thumb_main (the ONE thing this is about, 1-3 words) and thumb_sub (2-4 words on why it matters), for the cover picture. Explain it simply, as if to a friend who knows nothing about AI. Stay careful: report only what the source says, and say who claims it.")
    if TRACK == "ai" and FORMAT == "short":
        text += ("\nWINNING PATTERN (our best Short so far got 3x the views of the rest): a real person or company in conflict, told as a story. "
                 "Hook = the surprising claim most people believe, then the twist (for example 'You think big tech keeps your safety first? One engineer just walked out'). "
                 "Name who did what in the first sentence, give one clear reason it matters to the viewer, and end with a question that makes people argue in the comments.")
    if ARM:
        text += f"\nHOOK STYLE for this video: {HOOKS[ARM]}."
    lang = NICHE.get("language")
    if lang:
        text += (f"\nLANGUAGE: Write title, hook, body, closer (for the roundup: title, intro, every headline and narration, outro) entirely in "
                 f"simple, natural, spoken {lang}, in {lang} script, the way a friendly local presenter talks. Write English names and terms in "
                 f"{lang} letters. Keep numbers as digits. Keep the JSON keys, mood, and image search phrases in English. Also add a key "
                 f'"english": an English translation of everything you wrote (for the roundup, add "english" inside each story with a one-sentence '
                 f"English summary of its narration).")
    return text


MONEY_SHORT_STYLE = ("SHORT AND FAST: the whole Short must run about 25 seconds, so the total is about 65 words. hook: at most 9 words, concrete, spoken first; "
    "it must open a question or a surprise that is only answered at the very end. body: 38-48 words (count them, never fewer than 36): what happened, "
    "one finance term explained in plain words if needed, why it matters to the viewer's money. closer: at most 13 words: first the payoff that answers the hook "
    "(a last twist), then ask for the viewer's opinion in ONE specific question, tell them to comment it, and like and subscribe. The last words should flow back into the hook so the Short loops.")


def money_prompt():
    text = MARKETS_PROMPT
    a, b = text.index("hook: at most 11 words"), text.index("MOOD is how")
    text = text[:a] + MONEY_SHORT_STYLE + "\n" + text[b:]
    if TRACK == "markets":
        return text
    return (text.replace("US stock market or finance story\nto a beginner in the US", "Indian share market, economy or personal finance story\nto a beginner in India")
            .replace("American English, friendly, use \"you\".",
                     "Simple, clear Indian English, friendly, use \"you\". Short sentences of at most 14 words, everyday words an Indian viewer says (paisa, salary, EMI, kharcha-style plain talk is fine in English letters only when it is a common word), no idioms, no British or American slang. Write money in rupees (\u20b9) and use lakh and crore the way Indians say them, but only numbers that are in the source. "
                     "Link it to everyday life in India (salary, EMI, FD, SIP, UPI, gold, petrol, rent, GST) when the source supports it. "
                     "Winning pattern: a real RBI, SEBI, bank or government decision that changes what an ordinary person pays or earns, told as a story with one clear 'what it means for you'. "
                     "No stock tips, no 'buy' or 'sell' language, no predictions: if you cannot say it without advice, pick another story.")
            .replace("American English", "Simple, clear Indian English"))


GOOGLE = re.compile(r"\b(google|gemini|android|pixel|deepmind|alphabet|waymo|chromebook|youtube)\b", re.I)


def google_focus(items):
    """Our Google stories got about 8x the views of the rest, so the noon Short leads with one whenever a fresh Google story exists."""
    if TRACK != "ai" or FORMAT != "short" or MODE or SLOT != "am":
        return ""
    ids = [i for i, x in enumerate(items) if GOOGLE.search(x["title"] + " " + x["summary"])]
    if not ids:
        return ""
    print("google focus: sources", ids)
    return (f"\nTODAY'S FOCUS: for this Short choose a story about Google, Gemini, Android, Pixel, YouTube or DeepMind. Candidate sources: {ids}. "
            "Prefer one with a person or a conflict (an engineer quits, a lawsuit, a leak, a warning) or a 'you can now do X' feature. "
            "Only if none of them fits the rules, pick another source.")


AI_COMIC_SHORT_PROMPT = """You write one punchy YouTube Short for UrDailyAi about ONE AI news story for a US audience.
Rhythm (tight, fast, no fluff — like a viral comic explainer):
1) Hook (at most 9 words): start in the middle of a surprise or everyday moment, never a company press release.
2) Twist (1 short line): the unexpected catch, jump, or reaction ("Wait a second...").
3) The trick / insight (1-2 short lines): explain what happened and why it affects ordinary people's jobs, money, phones, school or privacy. Use plain words, contractions, and "you".
4) Simple rule (1 short line): one practical takeaway the viewer can remember today.
5) Closer (at most 14 words): ask ONE specific comment question + hit like & subscribe, flowing back into the hook so the Short loops.

Pick the story from SOURCES that most affects ordinary people. TRENDS shows what viewers watch now (topic & title style only, never facts). OUR_BEST lists our own best titles.
Rules: use ONLY facts and numbers from the chosen source; say who claims it if it is a company claim; do not copy sentences; no invented numbers, no fear-mongering. American English.
Total length: about 25-35 seconds. hook: at most 9 words. body: 40-58 words (never fewer than 36, never more than 75). closer: at most 14 words.
MOOD is how the host reacts: one of excited, shocked, worried, angry, thinking, happy, sad, neutral.
thumb_main: 1-3 words for the cover. thumb_sub: 2-4 words on why it matters. cta_comment: 2-3 words describing what viewers should comment.
Return JSON: {{"title": "under 70 chars", "thumb_main": "", "thumb_sub": "", "cta_comment": "", "hook": "", "body": "", "closer": "", "mood": "", "source_id": 0, "images": ["", "", "", ""]}}
images: 4 simple comic-object prompts of 2-4 words (no people names, brands or logos).
TRENDS:
{trends}
OUR_BEST:
{winners}
RECENT_TITLES (do not repeat their pattern): {past}
SOURCES:
{sources}"""


def write_script(items, trends, winners, past, model):
    import requests
    sources = "\n".join(f"[{i}] ({x.get('outlet') or 'web'}){' [BREAKING OUT: ' + x['buzz_note'] + ']' if x.get('buzz', 0) >= 40 else ''} {x['title']} - {x['summary']}"
                        for i, x in enumerate(items))
    use_comic_short = TRACK == "ai" and FORMAT == "short" and not MODE and os.getenv("COMIC_STYLE", "0") == "1"
    base = (EVERGREEN_PROMPT if MODE == "evergreen" else BREAKING_LONG_PROMPT if BLONG
            else money_prompt() if TRACK in ("markets", "india") and FORMAT == "short"
            else AI_COMIC_SHORT_PROMPT if use_comic_short
            else niche_prompt(LONG_PROMPT, "long") if FORMAT == "long" else niche_prompt(PROMPT, "short"))
    if MODE == "evergreen" and TRACK == "india":
        base = (base.replace("for a US audience", "for an Indian audience")
                .replace("American English, upbeat friend talking to one person:", "Simple, clear Indian English, upbeat friend talking to one person; write money in rupees and use lakh and crore the way Indians say them, but only numbers that are in the sources; no stock tips, no buy or sell language, no predictions; explain how it works, never what to buy:"))
    prompt = base.format(trends="\n".join(trends) or "none", winners="\n".join(winners) or "none",
                           past=past, sources=sources, question=QUESTION) + extra_rules() + google_focus(items)
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"responseMimeType": "application/json"}},
        timeout=120)
    r.raise_for_status()
    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])


def numbers(text):
    return set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))


def check_script(script, items):
    """Quality gate: nobody reviews the video, so refuse anything doubtful."""
    for key in ("title", "hook", "body", "closer"):
        if not isinstance(script.get(key), str) or not script[key].strip():
            raise ValueError(f"missing {key}")
    sid = script.get("source_id")
    if type(sid) is not int or not 0 <= sid < len(items):
        raise ValueError("unknown source")
    if len(script["title"]) > 90 or len(script["hook"].split()) > 13 or len(script["closer"].split()) > 26:
        raise ValueError("title, hook or closer too long")
    words = len(script["body"].split())
    if not (24 if FMT_SHORT_AI else 35) <= words <= 110:
        raise ValueError(f"body length out of range ({words} words)")
    if TRACK in ("markets", "india") and ADVICE.search(" ".join(str(script.get(k, "")) for k in ("title", "hook", "body", "closer", "english"))):
        raise ValueError("sounds like financial advice or a prediction")
    if NICHE.get("language") and not (isinstance(script.get("english"), str) and len(script["english"]) > 20):
        raise ValueError("missing english translation")
    if TRACK == "crime" and GRAPHIC.search(" ".join(script[k] for k in ("title", "hook", "body", "closer"))):
        raise ValueError("too graphic for advertisers")
    source = items[sid]["title"] + " " + items[sid]["summary"]
    used = numbers(" ".join(script[k] for k in ("title", "hook", "body", "closer")))
    if used - numbers(source):
        raise ValueError(f"numbers not found in source: {used - numbers(source)}")


def check_long(script, items):
    """Same idea as check_script, for the roundup: every story must stay inside its own source."""
    for key in ("title", "intro", "outro"):
        if not isinstance(script.get(key), str) or not script[key].strip():
            raise ValueError(f"missing {key}")
    stories = script.get("stories")
    if not isinstance(stories, list) or not (3 if BLONG else 5 if TRACK == "ai" else 4) <= len(stories) <= (3 if BLONG else 7):
        raise ValueError("wrong number of stories")
    seen, allowed, total = set(), set(), len(script["intro"].split()) + len(script["outro"].split())
    for s in stories:
        if not isinstance(s, dict) or not all(isinstance(s.get(k), str) and s[k].strip() for k in ("headline", "narration")):
            raise ValueError("story missing headline or narration")
        sid = s.get("source_id")
        if type(sid) is not int or not 0 <= sid < len(items) or (sid in seen and not BLONG):
            raise ValueError("unknown or repeated source")
        seen.add(sid)
        words = len(s["narration"].split())
        if len(s["headline"].split()) > 10 or not (115 if BLONG else 140 if TRACK == "ai" else 80) <= words <= (200 if BLONG else 290):
            raise ValueError(f"headline or narration length out of range ({words} words)")
        source = items[sid]["title"] + " " + items[sid]["summary"]
        if numbers(s["headline"] + " " + s["narration"]) - numbers(source):
            raise ValueError("numbers not found in a story's source")
        allowed |= numbers(source)
        total += words
    if len(script["title"]) > 90 or not 20 <= len(script["intro"].split()) <= 90 or not 12 <= len(script["outro"].split()) <= 70:
        raise ValueError("title, intro or outro length out of range")
    if not (400 if BLONG else 900 if TRACK == "ai" else 650) <= total <= 2000:
        raise ValueError(f"total length out of range ({total} words)")
    if MODE == "evergreen":
        faq = script.get("faq")
        if not (isinstance(faq, list) and 2 <= len(faq) <= 4 and all(isinstance(f, dict) and isinstance(f.get("q"), str) and isinstance(f.get("a"), str)
                                                                    and 3 <= len(f["a"].split()) <= 60 for f in faq)):
            raise ValueError("faq missing or malformed")
        if len(script["title"]) > 70:
            raise ValueError("title too long for search")
        if numbers(" ".join(f["a"] for f in faq)) - allowed:
            raise ValueError("numbers in faq not found in sources")
    if NICHE.get("language") and not all(isinstance(s.get("english"), str) for s in script["stories"]):
        raise ValueError("missing english translation")
    if TRACK == "india" and ADVICE.search(json.dumps(script)):
        raise ValueError("sounds like investment advice or a prediction")
    if TRACK == "crime" and GRAPHIC.search(json.dumps(script)):
        raise ValueError("too graphic for advertisers")
    if numbers(" ".join((script["title"], script["intro"], script["outro"]))) - allowed:
        raise ValueError("numbers in intro, outro or title not found in sources")


def make_script(items, trends, winners, past):
    attempt = iter(range(10))

    def once():  # alternate models, so one overloaded model cannot block the run
        script = write_script(items, trends, winners, past, MODELS[next(attempt) % len(MODELS)])
        (check_long if FORMAT == "long" else check_script)(script, items)
        return script
    return retry(once, tries=10, wait=8)


# ---------- stock photos ----------
DEFAULT_PHOTOS = {
    "ai": ["computer circuit board", "server room lights", "laptop on desk", "city skyline night"],
    "markets": ["stock market chart screen", "wall street building", "us dollar bills", "piggy bank savings"],
    "space": ["night sky stars", "telescope observatory", "rocket launch", "planet surface"],
    "history": ["old library books", "ancient ruins", "vintage map", "old photograph"],
    "india": ["indian rupee notes", "mumbai skyline", "stock market chart screen", "piggy bank savings"],
    "crime": ["dark street night", "police tape", "detective desk lamp", "old newspaper"],
}


def find_photo(query, orientation, used, dest):
    """One stock photo from Pexels, or Pixabay when only that key exists. Returns (path, credit) or None."""
    import requests
    from PIL import Image
    pexels, pixabay = os.getenv("PEXELS_API_KEY"), os.getenv("PIXABAY_API_KEY")
    pick = datetime.now(timezone.utc).toordinal()
    found = []
    if pexels:  # if this key is rejected, fall through to Pixabay instead of giving up
        try:
            r = requests.get("https://api.pexels.com/v1/search", timeout=30, headers={"Authorization": pexels},
                             params={"query": query, "orientation": orientation, "per_page": 15})
            r.raise_for_status()
            found = [(x["id"], x["src"]["large2x"], "Pexels") for x in r.json().get("photos", []) if ("p", x["id"]) not in used]
        except Exception as e:
            print("Pexels failed:", type(e).__name__, getattr(getattr(e, "response", None), "status_code", ""))
    if not found and pixabay:
        try:
            r = requests.get("https://pixabay.com/api/", timeout=30, params={
                "key": pixabay, "q": query, "image_type": "photo", "safesearch": "true", "per_page": 15,
                "orientation": "vertical" if orientation == "portrait" else "horizontal", "min_width": 900})
            r.raise_for_status()
            found = [(x["id"], x["largeImageURL"], "Pixabay") for x in r.json().get("hits", []) if ("x", x["id"]) not in used]
        except Exception as e:
            print("Pixabay failed:", type(e).__name__, getattr(getattr(e, "response", None), "status_code", ""))
    if not found:
        return None
    pid, url, credit = found[pick % min(len(found), 5)]
    data = requests.get(url, timeout=60)
    data.raise_for_status()
    dest.write_bytes(data.content)
    with Image.open(dest) as check:
        check.verify()
    used.add(("p" if credit == "Pexels" else "x", pid))
    return str(dest), credit


def fetch_photos(script):
    """Photos per scene (4 for a Short, one per segment for the roundup). Any failure = animated background."""
    if not (os.getenv("PEXELS_API_KEY") or os.getenv("PIXABAY_API_KEY")):
        return [None] * (len(script["segs"]) if script.get("segs") else 4), []
    long = bool(script.get("segs"))
    count = len(script["segs"]) if long else 4
    wanted = [s.get("image", "") for s in script["stories"]] if long else script.get("images")
    if long:
        wanted = [""] + wanted + [""]
    wanted = wanted if isinstance(wanted, list) else []
    paths, credits, used = [None] * count, set(), set()
    OUT.mkdir(exist_ok=True)
    for i in range(count):
        mine = wanted[i] if i < len(wanted) and isinstance(wanted[i], str) else ""
        for query in [q for q in (mine.strip()[:60], DEFAULT_PHOTOS[TRACK][i % 4]) if q]:
            try:
                got = find_photo(query, "landscape" if long else "portrait", used, OUT / f"photo{i}.jpg")
                if got:
                    paths[i] = got[0]
                    credits.add(got[1])
                    break
            except Exception as e:
                print("photo skipped:", query, type(e).__name__)
    return paths, sorted(credits)


# ---------- voice ----------
def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], check=True, capture_output=True, text=True)
    return float(out.stdout)


def speak(text, path, rate_override=None, real_words=False):
    """Locked narrator (audio/voice_identity.json). Returns (start_second, word) pairs."""
    import numpy as np
    import soundfile as sf
    import tts
    audio, words, start, rate = [], [], 0.0, 24000
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    for sentence in sentences:
        if real_words:
            samples, rate, bwords = tts.synth(sentence, rate_override=rate_override, return_words=True)
            for wt, ww in bwords:
                words.append((start + wt, ww))
            length = len(samples) / rate
        else:
            samples, rate = tts.synth(sentence, rate_override=rate_override)
            length = len(samples) / rate
            parts = sentence.split()  # caption timing is estimated from word length
            weights = [len(w) + 2 for w in parts]
            done = 0
            for word, weight in zip(parts, weights):
                words.append((start + length * done / sum(weights), word))
                done += weight
        audio.append(samples)
        start += length
    sf.write(str(path), np.concatenate(audio), rate)
    if duration(path) < 8:
        raise RuntimeError("voice file too short")
    return words


def even_timings(text, total):
    words = text.split()
    return [(i * total / len(words), w) for i, w in enumerate(words)]


# ---------- video ----------
def render(script, audio, words):
    import soundfile as sf
    OUT.mkdir(exist_ok=True)
    total = duration(audio)
    use_comic = TRACK == "ai" and os.getenv("COMIC_STYLE", "0") == "1"
    if script.get("segs"):
        if not (150 if BLONG else 240 if TRACK == "ai" else 150) <= total <= 1080:
            raise ValueError(f"roundup is {total:.0f} seconds long")
        if use_comic:
            from comic import renderer as comic_renderer
            return comic_renderer.render_long(script["segs"], audio, words, OUT, title=script.get("title", ""), models=MODELS)
        import longform
        return longform.render(script["segs"], audio, words, OUT)
    if total > 60:
        raise ValueError("video longer than 60 seconds")
    if use_comic:
        from comic import renderer as comic_renderer
        return comic_renderer.render_short(script, audio, words, OUT, models=MODELS)
    if not words:
        words = even_timings(" ".join(script[k] for k in ("hook", "body", "closer")), total)
    samples, rate = sf.read(str(audio), dtype="float32")
    mixed = OUT / "mixed.wav"
    try:  # a whoosh on every picture change, so the sound follows the new fast pacing
        import direct
        cuts = [c["start"] for c in direct.chunks(words, total, False)][1:]
    except Exception:
        cuts = visuals.scene_starts(script, words)[1:]
    sf.write(str(mixed), visuals.add_whooshes(samples, rate, cuts), rate)
    final = OUT / "final.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(mixed), "-c:v", "libx264", "-preset", "veryfast",
         "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k",
         "-ar", "48000", "-shortest", str(final)],
        stdin=subprocess.PIPE)
    for img in visuals.frames(script, words, visuals.loudness(samples, rate, total), total):
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    if ff.wait() != 0 or not final.exists() or final.stat().st_size < 50_000:
        raise RuntimeError("video render failed")
    return final


# ---------- upload ----------
LEAD = 62  # every video is uploaded as private and goes public at least this many minutes later, so you can check it first


def publish_time(now):
    forced = os.getenv("PUBLISH_AT")  # manual catch-up runs can name an exact time (UTC, ISO format)
    if forced:
        t = datetime.fromisoformat(forced.replace("Z", "+00:00"))
        if t > now + timedelta(minutes=LEAD):
            return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if MODE == "breaking":  # news is only worth something while it is fresh
        return (now + timedelta(minutes=LEAD + (15 if FORMAT == "long" else 0))).strftime("%Y-%m-%dT%H:%M:%SZ")
    local = now.astimezone(PUB_TZ)
    target = local.replace(hour=PUBLISH_HOUR_ET, minute=0, second=0, microsecond=0)
    if target <= local + timedelta(minutes=LEAD):
        target = local + timedelta(minutes=LEAD + 5)  # late run: still a full hour to check it before it goes public
        if target.hour >= 23 or target.hour < 7:  # never publish in the middle of the US night
            target = (target + timedelta(days=1 if target.hour >= 23 else 0)).replace(hour=9, minute=0, second=0, microsecond=0)
    return target.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def send(request):
    """Resumable upload: retry the same session, so a network blip cannot create a second video."""
    from googleapiclient.errors import HttpError
    response, failures = None, 0
    while response is None:
        try:
            _, response = request.next_chunk()
            failures = 0
        except (HttpError, OSError) as e:
            if isinstance(e, HttpError) and e.resp.status < 500:
                raise
            failures += 1
            if failures > 6:
                raise
            time.sleep(2 ** failures)
    print("Uploaded to channel:", response.get("snippet", {}).get("channelTitle", "unknown"))
    return response["id"]


def stamp(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def side_products():
    """Optional side shop: only products whose link the owner has filled in products/products.json are mentioned."""
    try:
        items = json.loads((Path(__file__).parent / "products" / "products.json").read_text())
    except Exception:
        return ""
    live = [x for x in items if str(x.get("url", "")).startswith("https://")]
    if not live:
        return ""
    lines = ["", "Side project, totally optional: digital guides made by the channel"]
    lines += [f"{x['title']} (${x['price']}): {x['blurb']} {x['url']}" for x in live]
    return "\n".join(lines) + "\n"


def describe(script, source_name, marks):
    """Plain text. Links appear only in the optional side-products block of AI Shorts."""
    if script.get("segs"):
        lines = [script["segs"][0]["text"], "", "In this video:"]
        for seg, at in zip(script["segs"], marks):
            lines.append(f"{stamp(at)} {'Intro' if seg['kind'] == 'intro' else 'Wrap-up' if seg['kind'] == 'outro' else seg['title']}")
        if script.get("faq"):  # short question-and-answer pairs: easy for search and AI assistants to quote
            lines += ["", "Quick answers:"]
            for f in script["faq"]:
                lines += [f"Q: {f['q']}", f"A: {f['a']}"]
            lines += [f"Updated {datetime.now(timezone.utc).strftime('%B %Y')}."]
        outlets = sorted({s["outlet"] for s in script["segs"] if s["outlet"]})
        lines += ["", "Stories are summarized from reporting by " + ", ".join(outlets) + "." if outlets else "",
                  "Voice and visuals are made with AI and automation."
                  + (" Stock photos: " + " and ".join(script["credits"]) + "." if script.get("credits") else ""),
                  "", NICHE["tags"]]
        lines[-1:-1] = ["Topics: " + ", ".join(video_keywords(script)[:8]) + "."]
        return "\n".join(lines)
    text = script["hook"] + "\n\n"
    if source_name:
        text += f"Reported by {source_name}.\n"
    text += "Voice and visuals are made with AI and automation."
    if script.get("credits"):
        text += "\nStock photos: " + " and ".join(script["credits"]) + "."
    return text + ("\nEducation only, not financial advice.\n" if TRACK in ("markets", "india") else "\n") + (side_products() + "\n" if TRACK == "ai" else "") + NICHE["tags"] + " #Shorts"


def video_keywords(script):
    """Search keywords (YouTube tags): the channel's topics plus the names and phrases in this video, so the right viewers find it."""
    base = [t.strip("#") for t in NICHE["tags"].split()]
    lead = [script["search"]] if script.get("search") else []  # the exact phrase people search for goes first
    text = " ".join([script.get("title", ""), script.get("hook", ""), script.get("intro", "")] +
                    [s.get("headline", "") for s in script.get("stories", [])])
    known = ["OpenAI", "Anthropic", "Claude", "ChatGPT", "Gemini", "Google", "Nvidia", "Microsoft", "Copilot", "Meta", "Llama", "Apple",
             "Amazon", "Tesla", "xAI", "Grok", "DeepSeek", "Sora", "Midjourney", "Perplexity", "Mistral", "Intel", "AMD", "Samsung", "Huawei",
             "Waymo", "Siri", "Alexa", "GPU", "AI agents", "robots", "chips", "data centers", "regulation", "jobs", "startup", "IPO"]
    found = [k for k in known if re.search(r"\b" + re.escape(k) + r"\b", text, re.I)]
    found += [n for n in dict.fromkeys(re.findall(r"\b([A-Z][a-z]+[A-Z][A-Za-z]*|[A-Z]{3,})\b", text)) if n not in found]
    extra = {"ai": ["AI news", "AI news today", "artificial intelligence", "latest AI news", "AI updates", "tech news", "ChatGPT", "OpenAI"],
             "india": ["share market", "personal finance India", "mutual funds"]}.get(TRACK, [])
    tags, size = [], 0
    for t in lead + found + extra + base:
        t = t[:30]
        if t.lower() in {x.lower() for x in tags} or size + len(t) + 3 > 450:
            continue
        tags.append(t)
        size += len(t) + 3
    return tags


def upload(video, script, source_name="", marks=(), thumb=None):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        token_uri="https://oauth2.googleapis.com/token")
    clean = lambda s: s.replace("<", "").replace(">", "")
    body = {
        "snippet": {"title": clean(script["title"])[:90], "description": clean(describe(script, source_name, marks)),
                    "categoryId": NICHE["cat"], "tags": video_keywords(script), "defaultLanguage": NICHE.get("lang", "en-US"), "defaultAudioLanguage": NICHE.get("lang", "en-US")},
        "status": {"privacyStatus": "private", "publishAt": publish_time(datetime.now(timezone.utc)),
                   "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    youtube = build("youtube", "v3", credentials=creds)
    video_id = send(youtube.videos().insert(part="snippet,status", body=body,
                    media_body=MediaFileUpload(str(video), chunksize=4 * 1024 * 1024, resumable=True)))
    if thumb:  # needs a phone-verified channel; failing must never undo the upload
        try:
            youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
        except Exception as e:
            print("thumbnail skipped:", type(e).__name__, e)
    return video_id


def sample():
    OUT.mkdir(exist_ok=True)
    script = {"hook": "This sample shows your new video design", "title": "Sample",
              "body": "Captions appear three words at a time and the spoken word turns yellow. " * 5,
              "closer": "Would you watch this? Subscribe for tomorrow.", "track": TRACK}
    audio = OUT / "sample.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=24000:cl=mono", "-t", "30", str(audio)], check=True)
    print(render(script, audio, []))


def breaking_check():
    """Cheap test run every 15 minutes: is there a story worth a Short and a 3-minute video right now? Writes GitHub outputs."""
    history = load_history()
    now = datetime.now(PUB_TZ)
    today = now.date().isoformat()
    go = {}
    for kind_b in ("short", "long"):
        n = sum(1 for d in history["dates"] if d.startswith(f"{today}:brk-{kind_b}"))
        last = history.get(f"last_brk_{kind_b}")
        if n >= 2 or (last and (datetime.now(timezone.utc) - datetime.fromisoformat(last)).total_seconds() < 3 * 3600):
            go[kind_b] = False
            continue
        floor = 0 if n == 0 and datetime.now(timezone.utc).hour >= FALLBACK_UTC[kind_b] else BREAKING_MIN
        seen = set(history.get("breaking_long_links" if kind_b == "long" else "links", []))
        items = fetch_news(seen)
        go[kind_b] = any(x.get("buzz", 0) >= floor for x in items)
    print("breaking check:", go)
    out = os.getenv("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as f:
            f.write(f"short={str(go['short']).lower()}\nlong={str(go['long']).lower()}\nany={str(any(go.values())).lower()}\n")


def main_chameleon_ai(history, now, today, done, dry):
    """Ur Daily AI Adaptive Chameleon pipeline: KAI host + unique visuals per script + 14-day dedupe + real WordBoundary sync."""
    from chameleon import ai_scripts, renderer as ch_renderer, router as ch_router
    import meta

    is_long = FORMAT == "long"
    short_type = (os.getenv("SHORT_TYPE") or "").strip().lower()
    if not is_long and short_type not in ("evergreen", "news"):
        short_type = "evergreen" if SLOT == "am" else "news"

    style_log = history.get("style_log", [])
    past_kind = "long" if is_long else "ai"
    past_titles = [v["title"] for v in history.get("videos", []) if v.get("track", "ai") == past_kind][-8:]

    picked_topic = None
    source_item = None
    used_links = []
    source_name = ""
    mode_tag = "doc" if is_long else short_type

    if is_long:
        picked_topic = ai_scripts.pick_evergreen_topic("long", history)
        print("chameleon long topic:", picked_topic["topic"])
        profile = ch_router.choose_style(picked_topic["topic"], picked_topic.get("angle", ""), style_log=style_log, is_long=True)
        prompt = ai_scripts.AI_EVERGREEN_LONG_PROMPT.format(
            topic=picked_topic["topic"], angle=picked_topic.get("angle", ""), past=past_titles,
            search=picked_topic.get("search") or picked_topic["topic"],
        )
        script = None
        for attempt in range(4):
            cand = ai_scripts.generate_json(prompt, MODELS[attempt % len(MODELS):] + MODELS[:attempt % len(MODELS)])
            try:
                ai_scripts.check_long(cand)
                script = cand
                script["search"] = picked_topic.get("search") or ""
                break
            except Exception as e:
                print(f"chameleon long quality gate retry {attempt + 1}: {e}")
        if script is None:
            raise RuntimeError("chameleon long script failed quality gate 4 times")
    else:
        candidates = []
        if short_type == "news":
            seen = set(history.get("links", []))
            raw_items = fetch_news(seen)
            candidates = [x for x in raw_items if not ai_scripts.is_duplicate_event(x, history)]
            print(f"chameleon news candidates after 14-day event dedupe: {len(candidates)} of {len(raw_items)}")
            if not candidates:
                print("no fresh non-duplicate news today -> switching cleanly to conceptual evergreen Short")
                short_type = "evergreen"
                mode_tag = "evergreen"

        if short_type == "news":
            pool = candidates[:8]
            sources_txt = "\n".join(
                f"[{i}] ({x.get('outlet') or 'web'}){' [BREAKING OUT]' if x.get('buzz', 0) >= 40 else ''} {x['title']} - {x['summary']}"
                for i, x in enumerate(pool)
            )
            profile = ch_router.choose_style(pool[0]["title"], pool[0].get("summary", ""), style_log=style_log, is_long=False)
            prompt = ai_scripts.AI_NEWS_SHORT_PROMPT.format(
                story_type=profile["story_type"],
                hook_archetype=profile["hook_archetype"],
                past=past_titles,
                sources=sources_txt,
            )
            script = None
            for attempt in range(4):
                cand = ai_scripts.generate_json(prompt, MODELS[attempt % len(MODELS):] + MODELS[:attempt % len(MODELS)])
                try:
                    sid = cand.get("source_id")
                    if type(sid) is not int or not 0 <= sid < len(pool):
                        raise ValueError("source_id out of range")
                    ai_scripts.check_short(cand, source_item=pool[sid])
                    script = cand
                    source_item = pool[sid]
                    break
                except Exception as e:
                    print(f"chameleon news quality gate retry {attempt + 1}: {e}")
            if script is None:
                raise RuntimeError("chameleon news script failed quality gate 4 times")
            used_links = [source_item["link"]]
            source_name = source_item.get("outlet", "")
            # Re-route using the chosen script's actual text so style truly matches the story
            chosen_txt = " ".join(script[k] for k in ("hook", "setup", "rehook_1", "proof", "rehook_2", "final_answer"))
            profile = ch_router.choose_style(script["title"], chosen_txt, style_log=style_log, is_long=False)
        else:
            picked_topic = ai_scripts.pick_evergreen_topic("shorts", history)
            print("chameleon evergreen short topic:", picked_topic["topic"])
            profile = ch_router.choose_style(
                picked_topic["topic"],
                picked_topic.get("hook_hint", ""),
                style_log=style_log,
                is_long=False,
                story_type_hint=picked_topic.get("story_type", ""),
            )
            prompt = ai_scripts.AI_EVERGREEN_SHORT_PROMPT.format(
                topic=picked_topic["topic"],
                hook_hint=picked_topic.get("hook_hint", ""),
                hook_archetype=profile["hook_archetype"],
                past=past_titles,
            )
            script = None
            for attempt in range(4):
                cand = ai_scripts.generate_json(prompt, MODELS[attempt % len(MODELS):] + MODELS[:attempt % len(MODELS)])
                try:
                    ai_scripts.check_short(cand, source_item=None)
                    script = cand
                    break
                except Exception as e:
                    print(f"chameleon evergreen quality gate retry {attempt + 1}: {e}")
            if script is None:
                raise RuntimeError("chameleon evergreen script failed quality gate 4 times")

    print(
        f"CHAMELEON PROFILE -> engine={profile['engine']} palette={profile['palette_name']} "
        f"hook={profile['hook_archetype']} opener={profile['opener_layout']} bed={profile['music_bed']}"
    )

    OUT.mkdir(exist_ok=True)
    audio = OUT / "voice.wav"
    script["track"] = "ai"
    script["credits"] = []
    script["_style_log"] = style_log

    marks = ()
    if is_long:
        segs = ai_scripts.build_long_segments(script)
        script["segs"] = segs
        spoken_text = " ".join(s["text"] for s in segs)
        words = speak(spoken_text, audio, rate_override="-3%", real_words=True)
        # Compute chapter start timestamps cleanly
        marks, c_idx = [], 0
        for s in segs:
            marks.append(words[min(c_idx, max(len(words) - 1, 0))][0] if words else 0.0)
            c_idx += len(s["text"].split())
        video = ch_renderer.render_long(segs, audio, words, OUT, title=script["title"], profile=profile, models=MODELS)
        thumb = ch_renderer.render_cover(
            (script.get("thumb_main") or script["title"][:18]).strip(),
            (script.get("thumb_sub") or "DEEP DIVE").strip(),
            OUT, profile, is_long=True,
        )
    else:
        spoken_text = " ".join(script[k] for k in ("hook", "setup", "rehook_1", "proof", "rehook_2", "final_answer"))
        words = speak(spoken_text, audio, rate_override="+4%", real_words=True)
        video = ch_renderer.render_short(script, audio, words, OUT, profile=profile, models=MODELS)
        thumb = ch_renderer.render_cover(
            (script.get("thumb_main") or script["title"][:16]).strip(),
            (script.get("thumb_sub") or "UR DAILY AI").strip(),
            OUT, profile, is_long=False,
        )

    if dry:
        import shutil
        tag = os.getenv("DRY_TAG") or datetime.now(timezone.utc).strftime("%H%M%S")
        dest = Path("ready"); dest.mkdir(exist_ok=True)
        shutil.copy(video, dest / f"{tag}.mp4")
        if thumb:
            shutil.copy(thumb, dest / f"{tag}_cover.jpg")
        (dest / f"{tag}.txt").write_text(
            "TITLE:\n" + script["title"][:90] + "\n\nDESCRIPTION:\n" + describe(script, source_name, marks)
            + f"\n\nCHAMELEON: {json.dumps(ch_router.log_entry(profile, script['title'], 'long' if is_long else mode_tag))}\n"
        )
        return print("CHAMELEON DRY RUN done:", tag)

    pub_at = publish_time(datetime.now(timezone.utc))
    video_id = upload(video, script, source_name, marks, thumb)

    if is_long:
        meta_caption = f"{script['title']}\n\n{script['intro']}\n\n#AI #ArtificialIntelligence #UrDailyAI"
        meta.queue(video, meta_caption, pub_at, platforms=("fb",), title=script["title"])
    else:
        meta_caption = f"{script['title']}\n\n{script['hook']}\n\n#AI #AInews #ArtificialIntelligence #Tech"
        meta.queue(video, meta_caption, pub_at, platforms=("fb", "ig"))

    # Save history & anti-repetition state
    history["dates"] = (history.get("dates", []) + [done])[-160:]
    if used_links:
        history["links"] = (history.get("links", []) + used_links)[-300:]
    if source_item:
        sigs = ai_scripts.prune_signatures(history.get("story_signatures", []))
        sigs.append(ai_scripts.make_story_signature(source_item["title"], source_item.get("summary", "")))
        history["story_signatures"] = sigs
    if picked_topic:
        hk = "evergreen_long_used" if is_long else "evergreen_short_used"
        history[hk] = (history.get(hk, []) + [picked_topic["topic"]])[-80:]
    history["style_log"] = (history.get("style_log", []) + [ch_router.log_entry(profile, script["title"], "long" if is_long else mode_tag)])[-20:]
    history["videos"] = (history.get("videos", []) + [{
        "id": video_id,
        "title": script["title"],
        "track": "long" if is_long else "ai",
        "mode": mode_tag,
        "engine": profile["engine"],
        "palette": profile["palette_name"],
        "hook_archetype": profile["hook_archetype"],
    }])[-90:]
    save_history(history)
    print("Scheduled (Chameleon + KAI) https://youtu.be/" + video_id)


def main():
    if "--sample" in sys.argv:
        return sample()
    if "--report" in sys.argv:
        return report(load_history())
    if "--sources" in sys.argv:  # check the news sources only: needs no keys, uploads nothing
        found = fetch_news(set())
        print(f"{TRACK}: {len(found)} items")
        for x in found[:6]:
            print("-", x["outlet"], "|", x["title"][:90], "|", len(x["summary"]), "chars")
        return sys.exit(0 if found else "no items found")
    history = load_history()
    now = datetime.now(PUB_TZ)
    today = now.date().isoformat()
    if MODE == "breaking":
        kind_b = "long" if FORMAT == "long" else "short"
        n = sum(1 for d in history["dates"] if d.startswith(f"{today}:brk-{kind_b}"))
        last = history.get(f"last_brk_{kind_b}")
        if n >= 2:
            return print("Enough breaking videos today.")
        if last and (datetime.now(timezone.utc) - datetime.fromisoformat(last)).total_seconds() < 3 * 3600:
            return print("A breaking video went out recently.")
        done = f"{today}:brk-{kind_b}{n + 1}"
    elif MODE == "evergreen":
        done = f"{today}:evergreen"
    elif TRACK == "markets":
        done = f"{today}:markets"  # one a day, as before
    elif FORMAT == "long":
        done = f"{today}:long"
        if now.weekday() not in NICHE["days"] and os.getenv("GITHUB_EVENT_NAME") != "workflow_dispatch":
            return print("Not a roundup day for this channel.")
    else:
        done = f"{today}:{SLOT}"
    DRY = bool(os.getenv("DRY_RUN"))  # make the video and cover but upload nothing: the owner schedules it by hand
    if not DRY and (done in history["dates"] or (done == f"{today}:am" and today in history["dates"])):  # plain date = older format
        return print("Already uploaded for this slot.")
    if TRACK == "ai" and os.getenv("CHAMELEON_STYLE", "0") == "1" and MODE != "breaking":
        return main_chameleon_ai(history, now, today, done, DRY)
    if TRACK == "ai" and not MODE and FORMAT != "long" and not DRY:
        last_b = history.get("last_brk_short")  # a breakout Short just went out: it takes this slot's place
        if last_b and (datetime.now(timezone.utc) - datetime.fromisoformat(last_b)).total_seconds() < 4 * 3600:
            history["dates"].append(done)
            save_history(history)
            return print("A breakout Short just went out, so this regular slot is skipped.")
    key = "evergreen_links" if MODE == "evergreen" else "breaking_long_links" if BLONG else "long_links" if FORMAT == "long" else "links"
    items = fetch_news(set(history.get(key, [])))
    if MODE == "breaking":
        floor = BREAKING_MIN
        if n == 0 and datetime.now(timezone.utc).hour >= FALLBACK_UTC[kind_b]:
            floor = 0  # nothing broke out today: still cover the top story so the channel keeps posting
        top = [x for x in items if x.get("buzz", 0) >= floor][:1]
        if not top:
            return print("No breaking story right now.")
        if BLONG:  # add other reports on the same story for depth
            words_top = {w for w in re.findall(r"[a-z0-9]{4,}", top[0]["title"].lower())}
            related = [x for x in items if x is not top[0] and len(words_top & set(re.findall(r"[a-z0-9]{4,}", x["title"].lower()))) >= 2]
            items = top + related[:3]
        else:
            items = top
    global QUESTION
    if MODE == "evergreen":
        covered = history.get("evergreen_used", [])
        def covers(t):
            return [x for x in items if any(k in (x["title"] + " " + x["summary"]).lower() for k in t["kw"])]
        EG = EVERGREEN_INDIA if TRACK == "india" else EVERGREEN
        pool = [t for t in EG if t["q"] not in covered] or EG
        topic = max(pool, key=lambda t: len(covers(t)))  # the question with the most relevant reporting, so sections stay on topic
        QUESTION = topic["q"]
        hits = covers(topic)
        items = (hits + [x for x in items if x not in hits])[:12]
        print("evergreen question:", QUESTION, "| relevant sources:", len(hits))
    if len(items) < (6 if FORMAT == "long" and not BLONG else 1):
        sys.exit("Not enough fresh news from the feeds.")  # fail loudly so GitHub emails you
    global ARM
    trends, winners = research(history)
    import direct
    direct.DEFAULT_MODELS = MODELS  # this channel's own model list for the scene director too
    direct.TREND_NOTE = "\n".join(trends[:8])
    ARM = choose_arm(history)
    print("hook style:", ARM)
    kind = "long" if FORMAT == "long" else TRACK
    past = [v["title"] for v in history["videos"] if v.get("track", "ai") == kind][-7:]
    script = make_script(items, trends, winners, past)
    OUT.mkdir(exist_ok=True)
    audio = OUT / "voice.wav"
    script["track"] = TRACK
    import doodle
    mood = lambda m: m if m in doodle.MOODS else "neutral"
    if FORMAT == "short":
        m = mood(script.get("mood"))
        script["moods"] = ["shocked" if m in ("shocked", "worried", "angry") else "excited", m, "thinking", "happy"]
    else:
        for s in script["stories"]:
            s["mood"] = mood(s.get("mood"))
    marks, thumb, name = (), None, ""
    if FORMAT == "long":
        import longform
        longform.LABEL = NICHE.get("label", "NEWS")
        longform.TITLE = script["title"]
        script["segs"] = longform.segments(script, items)
        script["credits"] = []  # the cartoon scenes are drawn by the code, so no stock photos are needed
        words = speak(" ".join(s["text"] for s in script["segs"]), audio)
        marks = longform.starts(script["segs"], words)
        used = [items[s["source_id"]]["link"] for s in script["stories"]]
        try:
            if TRACK == "ai" and os.getenv("COMIC_STYLE", "0") == "1":
                from comic import renderer as comic_renderer
                thumb = comic_renderer.render_thumbnail(script["title"], OUT, badge="BREAKING AI" if MODE == "breaking" else "WEEKLY AI", breaking=MODE == "breaking")
            else:
                import scenes
                if MODE == "breaking":
                    main_, sub_ = (script.get("thumb_main") or "").strip(), (script.get("thumb_sub") or "").strip()
                    if not main_:
                        main_, sub_ = scenes.split_headline(script["title"])
                    thumb = scenes.breaking_thumbnail(main_, sub_, OUT, seed=len(script["title"]))
                else:
                    thumb = scenes.thumbnail(script["title"], NICHE.get("label", "NEWS"), OUT, seed=len(script["title"]), kind="robot", topics=None if MODE == "evergreen" else [s["headline"] for s in script["stories"]])
        except Exception as e:
            print("thumbnail skipped:", type(e).__name__, e)
    else:
        script["photos"], script["credits"] = [None] * 4, []
        words = speak(" ".join(script[k] for k in ("hook", "body", "closer")), audio)
        used = [items[script["source_id"]]["link"]]
        name = items[script["source_id"]].get("outlet", "")
        try:
            import scenes
            main_, sub_ = (script.get("thumb_main") or "").strip(), (script.get("thumb_sub") or "").strip()
            if not main_:
                main_, sub_ = scenes.split_headline(script["title"])
            if TRACK == "ai" and os.getenv("COMIC_STYLE", "0") == "1":
                from comic import renderer as comic_renderer
                thumb = comic_renderer.render_cover(main_, sub_, OUT, NICHE.get("label", "AI NEWS"), mood=script.get("mood", "shocked"), breaking=MODE == "breaking")
            else:
                thumb = scenes.short_cover(main_, sub_, OUT, NICHE.get("label", "NEWS"), seed=len(script["title"]), mood=script.get("mood", "shocked"), breaking=MODE == "breaking")
        except Exception as e:
            print("thumbnail skipped:", type(e).__name__, e)
    import visuals
    visuals.use_theme(TRACK)
    if NICHE.get("language") == "Telugu":
        import glob
        found = (glob.glob("/usr/share/fonts/**/NotoSansTelugu-Bold.ttf", recursive=True)
                 or glob.glob("/usr/share/fonts/**/NotoSansTelugu*.ttf", recursive=True)
                 or glob.glob("/usr/share/fonts/**/*elugu*.ttf", recursive=True))
        if found:
            visuals.FONT = found[0]
        else:
            print("No Telugu font installed: captions would show empty boxes")
    video = render(script, audio, words)
    if DRY:
        import shutil
        tag = os.getenv("DRY_TAG") or datetime.now(timezone.utc).strftime("%H%M%S")
        dest = Path("ready"); dest.mkdir(exist_ok=True)
        shutil.copy(video, dest / f"{tag}.mp4")
        if thumb:
            shutil.copy(thumb, dest / f"{tag}_cover.jpg")
        clean = lambda t: t.replace("<", "").replace(">", "")
        (dest / f"{tag}.txt").write_text(
            "TITLE:\n" + clean(script["title"])[:90] + "\n\nDESCRIPTION:\n" + clean(describe(script, name, marks)) +
            "\n\nTAGS:\n" + ", ".join(video_keywords(script)) + "\n\nSuggested go-live: 12:00 PM or 7:00 PM New York time\n"
            "Tick: Altered or synthetic content = Yes. Audience: not made for kids.\n")
        history[key] = (history.get(key, []) + used)[-300:]  # so the next Short picks a different story
        save_history(history)
        return print("DRY RUN done:", tag)
    video_id = upload(video, script, name, marks, thumb)
    if FORMAT == "short" and TRACK == "ai":
        import meta
        meta.queue(video, f"{script['title']}\n\n{script['hook']}\n\n#AI #AInews #ArtificialIntelligence #Tech", publish_time(datetime.now(timezone.utc)))
    if MODE == "evergreen":
        history["evergreen_used"] = (history.get("evergreen_used", []) + [QUESTION])[-60:]
    if MODE == "breaking":
        history[f"last_brk_{kind_b}"] = datetime.now(timezone.utc).isoformat()
    history["dates"] = (history["dates"] + [done])[-120:]
    history[key] = (history.get(key, []) + used)[-300:]
    history["videos"] = (history["videos"] + [{"id": video_id, "title": script["title"], "track": kind, "arm": ARM,
                                                         **({"topics": [s["headline"] for s in script["stories"]]} if script.get("stories") else {}),
                                                         **({"breaking": True} if MODE == "breaking" else {})}])[-90:]
    save_history(history)
    print("Scheduled https://youtu.be/" + video_id)


if __name__ == "__main__":
    if "--breaking-check" in sys.argv:
        breaking_check()
    else:
        main()
