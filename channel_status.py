"""Which of our videos are live, their views, and whether the custom thumbnail is showing. Needs the YT_API_KEY secret."""
import io, json, os, re
from pathlib import Path

import requests
from PIL import Image

key = os.environ["YT_API_KEY"]
videos = json.loads(Path("state/history_ai.json").read_text())["videos"]
ids = [v["id"] for v in videos]
rows = {}
for i in range(0, len(ids), 50):
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", timeout=30,
                     params={"part": "snippet,status,statistics,contentDetails", "id": ",".join(ids[i:i + 50]), "key": key})
    print("API", r.status_code, r.text[:150] if r.status_code != 200 else "")
    for it in r.json().get("items", []):
        rows[it["id"]] = it
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
ch = requests.get("https://www.googleapis.com/youtube/v3/channels", timeout=30,
                  params={"part": "snippet,statistics,brandingSettings", "mine": "false", "forHandle": "@UrDailyAi", "key": key}).json().get("items", [])
if ch:
    c = ch[0]
    print("CHANNEL:", c["snippet"].get("title"), "| country:", c["snippet"].get("country", "not set"), "| default language:", c["snippet"].get("defaultLanguage", c.get("brandingSettings", {}).get("channel", {}).get("defaultLanguage", "not set")),
          "| subscribers:", c["statistics"].get("subscriberCount"), "| total views:", c["statistics"].get("viewCount"), "| videos:", c["statistics"].get("videoCount"))
else:
    print("CHANNEL: handle lookup returned nothing")
print(f"\n{len(rows)} of {len(ids)} videos are public (the rest are scheduled, private or deleted)\n")
shorts, longs = [], []
for v in videos:
    it = rows.get(v["id"])
    if not it:
        print(f"NOT PUBLIC YET  {v['id']}  {v['title'][:60]}")
        continue
    st, dur = it["statistics"], it["contentDetails"]["duration"]
    m = re.match(r"PT(?:(\d+)M)?(?:(\d+)S)?", dur)
    secs = int(m.group(1) or 0) * 60 + int(m.group(2) or 0)
    views, likes, comments = int(st.get("viewCount", 0)), int(st.get("likeCount", 0)), int(st.get("commentCount", 0))
    custom = "?"
    try:  # our covers have a red badge at the top left; YouTube's own frames do not
        img = Image.open(io.BytesIO(requests.get(f"https://i.ytimg.com/vi/{v['id']}/maxresdefault.jpg", timeout=30).content)).convert("RGB")
        px = img.resize((1280, 720)).getpixel((50, 70))
        custom = "yes" if px[0] > 180 and px[1] < 90 and px[2] < 100 else "no"
    except Exception:
        pass
    pub = datetime.fromisoformat(it["snippet"]["publishedAt"].replace("Z", "+00:00"))
    age_h = max((datetime.now(timezone.utc) - pub).total_seconds() / 3600, 1)
    when = f"{pub.astimezone(ZoneInfo('America/New_York')):%a %H:%M} ET / {pub.astimezone(ZoneInfo('Asia/Kolkata')):%H:%M} IST"
    print(f"LIVE {v['id']} | live {when}, {age_h/24:.1f} days, {views/age_h:.1f} views/hour | {it['snippet'].get('defaultAudioLanguage', '-')} |", end=" ")
    print(f"{v['id']} | {views:>5} views {likes:>3} likes {comments:>2} comments | {secs//60}:{secs%60:02d} | custom thumbnail: {custom} | {it['snippet']['title'][:55]}")
    (shorts if secs <= 62 else longs).append(views)
print()
if shorts:
    print(f"SHORTS: {len(shorts)} public, {sum(shorts)} total views, average {sum(shorts)/len(shorts):.0f}, best {max(shorts)}")
if longs:
    print(f"LONG VIDEOS: {len(longs)} public, {sum(longs)} total views")

# is any of our videos on YouTube's public "most popular" charts right now?
mine = set(ids)
for region in ("US", "IN"):
    seen, found = 0, []
    for cat in (None, "28"):
        token = None
        for _ in range(4):
            params = {"part": "id", "chart": "mostPopular", "regionCode": region, "maxResults": 50, "key": key}
            if cat:
                params["videoCategoryId"] = cat
            if token:
                params["pageToken"] = token
            r = requests.get("https://www.googleapis.com/youtube/v3/videos", params=params, timeout=30)
            if r.status_code != 200:
                break
            data = r.json()
            seen += len(data.get("items", []))
            found += [it["id"] for it in data.get("items", []) if it["id"] in mine]
            token = data.get("nextPageToken")
            if not token:
                break
    print(f"MOST POPULAR chart {region}: looked at {seen} videos, ours on it: {sorted(set(found)) or 'none'}")
