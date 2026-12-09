"""Daily AI-news Short: news -> trend check -> script -> voice -> video -> scheduled upload.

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
]
TRACK = os.getenv("TRACK") or "ai"
if TRACK == "markets":
    FEEDS = [
        "https://www.federalreserve.gov/feeds/press_all.xml",
        "https://www.cnbc.com/id/15839069/device/rss/rss.html",   # investing
        "https://www.cnbc.com/id/10000664/device/rss/rss.html",   # finance
        "https://www.cnbc.com/id/20910258/device/rss/rss.html",   # economy
        "https://feeds.marketwatch.com/marketwatch/topstories",
    ]
elif TRACK != "ai":
    raise SystemExit(f"unknown TRACK: {TRACK}")
VOICE = os.getenv("VOICE") or "am_michael"
MODELS = [os.getenv("GEMINI_MODEL") or "gemini-flash-latest", "gemini-flash-lite-latest"]
PUBLISH_HOUR_ET = int(os.getenv("PUBLISH_HOUR_ET") or (18 if TRACK == "markets" else 12))
OUT = Path("out")
HISTORY = Path(f"state/history_{TRACK}.json")


def retry(fn, tries=3, wait=20):
    for n in range(1, tries + 1):
        try:
            return fn()
        except Exception as e:
            print(f"attempt {n}/{tries} failed: {type(e).__name__}: {e}")
            if n == tries:
                raise
            time.sleep(wait * n)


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
def fetch_news(seen):
    import feedparser, requests
    items, cutoff = [], time.time() - (24 if TRACK == "markets" else 48) * 3600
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
                items.append({"title": title, "link": link, "summary": summary[:900]})
                count += 1
                if count == 5:
                    break
        except Exception as e:
            print("feed skipped:", url, e)
    return items


def youtube_get(path, **params):
    import requests
    r = requests.get(f"https://www.googleapis.com/youtube/v3/{path}", params=params, timeout=30,
                     headers={"x-goog-api-key": os.environ["YT_API_KEY"]})  # key stays out of URLs and logs
    if not r.ok:
        raise RuntimeError(f"YouTube {path} returned {r.status_code}")
    return r.json()


def research(history):
    """Optional: what is popular now, and which of our own videos did best."""
    trends, winners = [], []
    if not os.getenv("YT_API_KEY"):
        return trends, winners
    try:
        since = (datetime.now(timezone.utc) - timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ")
        found = youtube_get("search", part="snippet", q="stock market today" if TRACK == "markets" else "AI news", type="video", videoDuration="short",
                            order="viewCount", regionCode="US", relevanceLanguage="en",
                            publishedAfter=since, maxResults=25)
        ids = ",".join(x["id"]["videoId"] for x in found.get("items", []))
        if ids:
            rows = youtube_get("videos", part="snippet,statistics", id=ids).get("items", [])
            rows.sort(key=lambda v: int(v["statistics"].get("viewCount", 0)), reverse=True)
            trends = [f'{v["snippet"]["title"]} ({v["statistics"].get("viewCount", 0)} views)' for v in rows[:12]]
        mine = ",".join(v["id"] for v in history["videos"] if v.get("track", "ai") == TRACK)
        mine = ",".join(mine.split(",")[-40:])
        if mine:
            rows = youtube_get("videos", part="snippet,statistics", id=mine).get("items", [])
            rows.sort(key=lambda v: int(v["statistics"].get("viewCount", 0)), reverse=True)
            winners = [v["snippet"]["title"] for v in rows[:5]]
    except Exception as e:
        print("trend check skipped:", e)
    return trends, winners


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
hook: at most 11 words, concrete, spoken first. body: 55-75 words (count them, never fewer than 50), short sentences:
what happened, why it matters to the viewer. closer: at most 14 words, ends with a
specific question and a reason to subscribe.
Return JSON: {{"title": "under 70 chars", "hook": "", "body": "", "closer": "", "source_id": 0, "images": ["", "", "", ""]}}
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
Return JSON: {{"title": "under 70 chars", "hook": "", "body": "", "closer": "", "source_id": 0, "images": ["", "", "", ""]}}
images: 4 stock-photo search phrases of 2-4 words, one each for hook, what happened, why it
matters, closer. Show objects or places that fit the story. No people's names, brands or logos.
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


def write_script(items, trends, winners, past, model):
    import requests
    sources = "\n".join(f"[{i}] {x['title']} - {x['summary']}" for i, x in enumerate(items))
    prompt = (MARKETS_PROMPT if TRACK == "markets" else PROMPT).format(trends="\n".join(trends) or "none", winners="\n".join(winners) or "none",
                           past=past, sources=sources)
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
    if len(script["title"]) > 90 or len(script["hook"].split()) > 13 or len(script["closer"].split()) > 18:
        raise ValueError("title, hook or closer too long")
    words = len(script["body"].split())
    if not 35 <= words <= 110:
        raise ValueError(f"body length out of range ({words} words)")
    if TRACK == "markets" and ADVICE.search(" ".join(script[k] for k in ("title", "hook", "body", "closer"))):
        raise ValueError("sounds like financial advice or a prediction")
    source = items[sid]["title"] + " " + items[sid]["summary"]
    used = numbers(" ".join(script[k] for k in ("title", "hook", "body", "closer")))
    if used - numbers(source):
        raise ValueError(f"numbers not found in source: {used - numbers(source)}")


def make_script(items, trends, winners, past):
    attempt = iter(range(10))

    def once():  # alternate models, so one overloaded model cannot block the run
        script = write_script(items, trends, winners, past, MODELS[next(attempt) % len(MODELS)])
        check_script(script, items)
        return script
    return retry(once, tries=6, wait=25)


# ---------- stock photos ----------
DEFAULT_PHOTOS = {
    "ai": ["computer circuit board", "server room lights", "laptop on desk", "city skyline night"],
    "markets": ["stock market chart screen", "wall street building", "us dollar bills", "piggy bank savings"],
}


def fetch_photos(script):
    """One Pexels photo per scene. Any failure just means an animated background instead."""
    key = os.getenv("PEXELS_API_KEY")
    paths, credits, used = [None] * 4, [], set()
    if not key:
        return paths, credits
    import requests
    from PIL import Image
    wanted = script.get("images")
    wanted = wanted if isinstance(wanted, list) else []
    OUT.mkdir(exist_ok=True)
    for i in range(4):
        mine = wanted[i] if i < len(wanted) and isinstance(wanted[i], str) else ""
        for query in [q for q in (mine.strip()[:60], DEFAULT_PHOTOS[TRACK][i]) if q]:
            try:
                r = requests.get("https://api.pexels.com/v1/search", timeout=30, headers={"Authorization": key},
                                 params={"query": query, "orientation": "portrait", "per_page": 15})
                r.raise_for_status()
                found = [x for x in r.json().get("photos", []) if x["id"] not in used]
                if not found:
                    continue
                photo = found[datetime.now(timezone.utc).toordinal() % min(len(found), 5)]
                data = requests.get(photo["src"]["large2x"], timeout=60)
                data.raise_for_status()
                path = OUT / f"photo{i}.jpg"
                path.write_bytes(data.content)
                with Image.open(path) as check:
                    check.verify()
                paths[i] = str(path)
                used.add(photo["id"])
                credits.append(f'{photo["photographer"]}: {photo["url"]}')
                break
            except Exception as e:
                print("photo skipped:", query, type(e).__name__)
    return paths, credits


# ---------- voice ----------
def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], check=True, capture_output=True, text=True)
    return float(out.stdout)


def speak(text, path):
    """US voice from the open Kokoro model, run locally. Returns (start_second, word) pairs."""
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    models = Path(os.getenv("KOKORO_DIR") or "models")
    tts = Kokoro(str(models / "kokoro-v1.0.onnx"), str(models / "voices-v1.0.bin"))
    audio, words, start, rate = [], [], 0.0, 24000
    for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
        samples, rate = tts.create(sentence, voice=VOICE, speed=1.08, lang="en-us")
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
    if total > 60:
        raise ValueError("video longer than 60 seconds")
    if not words:
        words = even_timings(" ".join(script[k] for k in ("hook", "body", "closer")), total)
    samples, rate = sf.read(str(audio), dtype="float32")
    mixed = OUT / "mixed.wav"
    sf.write(str(mixed), visuals.add_whooshes(samples, rate, visuals.scene_starts(script, words)[1:]), rate)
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
def publish_time(now):
    local = now.astimezone(ZoneInfo("America/New_York"))
    target = local.replace(hour=PUBLISH_HOUR_ET, minute=0, second=0, microsecond=0)
    if target <= local + timedelta(minutes=15):
        target = local + timedelta(minutes=20)  # late run: publish shortly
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


def upload(video, script, source_link):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                        client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                        token_uri="https://oauth2.googleapis.com/token")
    clean = lambda s: s.replace("<", "").replace(">", "")
    body = {
        "snippet": {"title": clean(script["title"])[:90],
                    "description": clean(f"{script['hook']}\n\nSource: ") + source_link
                                   + "\n\nMade with AI voice and automation."
                                   + ("\nEducation only, not financial advice.\n#StockMarket #Finance #Shorts"
                                      if TRACK == "markets" else "\n#AI #AInews #Shorts"),
                    "categoryId": "27" if TRACK == "markets" else "28", "defaultLanguage": "en-US", "defaultAudioLanguage": "en-US"},
        "status": {"privacyStatus": "private", "publishAt": publish_time(datetime.now(timezone.utc)),
                   "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    if script.get("credits"):
        extra = "\n\nPhotos provided by Pexels: https://www.pexels.com\n" + "\n".join(script["credits"])
        body["snippet"]["description"] += clean(extra)
    youtube = build("youtube", "v3", credentials=creds)
    return send(youtube.videos().insert(part="snippet,status", body=body,
                media_body=MediaFileUpload(str(video), chunksize=4 * 1024 * 1024, resumable=True)))


def sample():
    OUT.mkdir(exist_ok=True)
    script = {"hook": "This sample shows your new video design", "title": "Sample",
              "body": "Captions appear three words at a time and the spoken word turns yellow. " * 5,
              "closer": "Would you watch this? Subscribe for tomorrow.", "track": TRACK}
    audio = OUT / "sample.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=24000:cl=mono", "-t", "30", str(audio)], check=True)
    print(render(script, audio, []))


def main():
    if "--sample" in sys.argv:
        return sample()
    history = load_history()
    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    done = today if TRACK == "ai" else f"{today}:{TRACK}"
    if done in history["dates"]:
        return print("Already uploaded today.")
    items = fetch_news(set(history["links"]))
    if not items:
        sys.exit("No fresh news from any feed.")  # fail loudly so GitHub emails you
    trends, winners = research(history)
    script = make_script(items, trends, winners, [v["title"] for v in history["videos"] if v.get("track", "ai") == TRACK][-7:])
    OUT.mkdir(exist_ok=True)
    audio = OUT / "voice.wav"
    script["track"] = TRACK
    script["photos"], script["credits"] = fetch_photos(script)
    words = speak(" ".join(script[k] for k in ("hook", "body", "closer")), audio)
    link = items[script["source_id"]]["link"]
    video_id = upload(render(script, audio, words), script, link)
    history["dates"] = (history["dates"] + [done])[-120:]
    history["links"] = (history["links"] + [link])[-300:]
    history["videos"] = (history["videos"] + [{"id": video_id, "title": script["title"], "track": TRACK}])[-90:]
    save_history(history)
    print("Scheduled https://youtu.be/" + video_id)


if __name__ == "__main__":
    main()
