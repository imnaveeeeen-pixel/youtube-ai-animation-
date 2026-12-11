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
path = scenes.thumbnail(title, "AI NEWS THIS WEEK" if long else "AI NEWS", out, seed=len(title), kind="robot")
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
creds = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
                    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token")
yt = build("youtube", "v3", credentials=creds)
yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(path), mimetype="image/jpeg")).execute()
print("thumbnail set for", vid)
