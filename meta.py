"""Also post each Short to Instagram (Reels) and Facebook (Page). Best effort: never breaks the YouTube upload.

Needs three secrets (see get_meta_token.py): META_PAGE_TOKEN, FB_PAGE_ID, IG_USER_ID. Any missing one -> skipped.
"""
import os
import time
from datetime import datetime

import requests

API = "https://graph.facebook.com/v21.0"


def _check(r):
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code} {r.text[:300]}")
    return r.json()


def instagram_reel(video, caption, token, ig_id):
    size = os.path.getsize(video)
    box = _check(requests.post(f"{API}/{ig_id}/media", timeout=60, data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption, "share_to_feed": "true",
        "access_token": token}))
    with open(video, "rb") as f:
        _check(requests.post(box["uri"], data=f, timeout=600, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)}))
    for _ in range(40):  # Instagram needs a moment to process the video
        status = _check(requests.get(f"{API}/{box['id']}", timeout=60, params={
            "fields": "status_code,status", "access_token": token}))
        if status.get("status_code") == "FINISHED":
            break
        if status.get("status_code") == "ERROR":
            raise RuntimeError("Instagram could not process the video: " + str(status))
        time.sleep(15)
    else:
        raise RuntimeError("Instagram processing timed out")
    return _check(requests.post(f"{API}/{ig_id}/media_publish", timeout=60, data={
        "creation_id": box["id"], "access_token": token}))["id"]


def facebook_video(video, caption, token, page_id, publish_at=None):
    data = {"description": caption, "access_token": token}
    if publish_at:  # schedule for the same moment as the YouTube video
        when = int(datetime.fromisoformat(publish_at.replace("Z", "+00:00")).timestamp())
        if when > time.time() + 15 * 60:
            data.update(published="false", scheduled_publish_time=str(when))
    with open(video, "rb") as f:
        return _check(requests.post(f"{API}/{page_id}/videos", timeout=900, data=data, files={"source": f}))["id"]


def share(video, caption, publish_at=None):
    token, page, ig = (os.getenv(k) for k in ("META_PAGE_TOKEN", "FB_PAGE_ID", "IG_USER_ID"))
    if not token:
        return print("Instagram/Facebook not set up yet, skipping.")
    for name, fn in (("Instagram", lambda: instagram_reel(video, caption, token, ig) if ig else None),
                     ("Facebook", lambda: facebook_video(video, caption, token, page, publish_at) if page else None)):
        try:
            result = fn()
            print(f"{name}: {'posted ' + str(result) if result else 'no account id, skipped'}")
        except Exception as e:  # a failure here must never hide the YouTube upload
            print(f"{name} failed: {e}")
