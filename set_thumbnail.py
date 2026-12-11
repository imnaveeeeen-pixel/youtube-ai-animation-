"""Put a new custom thumbnail on a video that is already uploaded. Usage: python set_thumbnail.py <video_id> [kind]"""
import json, os, sys
from pathlib import Path

import scenes

vid = sys.argv[1]
videos = json.loads(Path("state/history_ai.json").read_text())["videos"]
found = [v for v in videos if v.get("id") == vid]
title = found[0]["title"] if found else os.environ.get("TITLE", "AI News This Week")
long = (found[0].get("track") == "long") if found else True
print("title:", title, "| long:", long)
out = Path("out"); out.mkdir(exist_ok=True)
topics = (found[0].get("topics") if found else None)
if "?" in title:  # question titles (evergreen explainers) get the question layout instead of a list of topics
    topics = None
if long and not topics and "?" not in title:  # the chapter list in the video's own description names every story
    import html, re, requests
    text = ""
    key = os.environ.get("YT_API_KEY")
    if key:
        r = requests.get("https://www.googleapis.com/youtube/v3/videos", params={"part": "snippet", "id": vid, "key": key}, timeout=30)
        print("API status:", r.status_code, r.text[:120] if r.status_code != 200 else "")
        items = r.json().get("items") if r.status_code == 200 else None
        text = items[0]["snippet"]["description"] if items else ""
    else:
        print("no YT_API_KEY secret in this run")
    try:
        if text:
            raise StopIteration
        page = requests.get(f"https://www.youtube.com/watch?v={vid}", headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US"}, timeout=30).text
        m = re.search(r'"shortDescription":"(.*?)","isCrawlable"', page, re.S)
        text = json.loads('"' + m.group(1) + '"') if m else ""
    except StopIteration:
        pass
    except Exception as e:
        print("could not read chapters:", e)
    try:
        topics = [re.sub(r"^\d+:\d+(:\d+)?\s+", "", l).strip() for l in text.splitlines() if re.match(r"^\d+:\d+", l.strip())]
        topics = [t for t in topics if t.lower() not in ("intro", "wrap-up")]
    except Exception as e:
        print("could not read chapters:", e)
print("topics:", topics)
main_, sub_ = os.environ.get("MAIN", "").strip(), os.environ.get("SUB", "").strip()
if main_ or (found and found[0].get("breaking")):
    if not main_:
        main_, sub_ = scenes.split_headline(title)
    path = scenes.breaking_thumbnail(main_, sub_, out, seed=len(title))
else:
    path = scenes.thumbnail(title, "AI NEWS", out, seed=len(title), kind="robot", topics=topics or None)
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=creds)
yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(path), mimetype="image/jpeg")).execute()
print("thumbnail set for", vid)
