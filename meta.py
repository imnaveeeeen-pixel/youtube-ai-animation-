"""Also post each Short to Instagram (Reel + Story) and Facebook (Page video + Page story). Best effort: never breaks the YouTube upload.

Needs three secrets (see get_meta_token.py): META_PAGE_TOKEN, FB_PAGE_ID, IG_USER_ID. Any missing one -> skipped.

Flow: pipeline.py calls queue() right after the YouTube upload (it only saves the video and the time). The workflow's
separate "post" job then runs `python meta.py post-pending`, which waits until the YouTube go-live time and posts.
`python meta.py check` is a read-only test of the three secrets.
"""
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone

import requests

API = "https://graph.facebook.com/v21.0"
OUT = "meta_out"
MAX_WAIT = 140 * 60  # matches workflow timeout (160 min) so IG/FB Story wait right until YT go-live


def _paused():
    """Kill switch: the workflows set META_POSTING=off to stop all Instagram and Facebook posting. Set it to on to resume."""
    return os.getenv("META_POSTING", "on").strip().lower() == "off"


def _check(r):
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code} {r.text[:300]}")
    return r.json()


def _ts(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()


def instagram_video(video, token, ig_id, media_type, caption=None):
    """media_type REELS or STORIES: make the container, upload the file, wait for processing, publish."""
    size = os.path.getsize(video)
    data = {"media_type": media_type, "upload_type": "resumable", "access_token": token}
    if media_type == "REELS":
        data.update(caption=caption or "", share_to_feed="true")
    box = _check(requests.post(f"{API}/{ig_id}/media", timeout=60, data=data))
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


def instagram_reel(video, caption, token, ig_id):
    return instagram_video(video, token, ig_id, "REELS", caption)


def instagram_story(video, token, ig_id):
    return instagram_video(video, token, ig_id, "STORIES")


def facebook_video(video, caption, token, page_id, publish_at=None, title=None):
    data = {"description": caption, "access_token": token}
    if title:
        data["title"] = title[:100]
    if publish_at:  # schedule for the same moment as the YouTube video
        when = int(_ts(publish_at))
        if when > time.time() + 15 * 60:
            data.update(published="false", scheduled_publish_time=str(when))
    with open(video, "rb") as f:
        return _check(requests.post(f"{API}/{page_id}/videos", timeout=900, data=data, files={"source": f}))["id"]


def facebook_story(video, token, page_id):
    """Page video story: start -> upload the bytes -> finish."""
    start = _check(requests.post(f"{API}/{page_id}/video_stories", timeout=60, data={
        "upload_phase": "start", "access_token": token}))
    with open(video, "rb") as f:
        _check(requests.post(start["upload_url"], data=f, timeout=600, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(os.path.getsize(video))}))
    return _check(requests.post(f"{API}/{page_id}/video_stories", timeout=120, data={
        "upload_phase": "finish", "video_id": start["video_id"], "access_token": token})).get("post_id", start["video_id"])


def _ids():
    return tuple(os.getenv(k) for k in ("META_PAGE_TOKEN", "FB_PAGE_ID", "IG_USER_ID"))


def _try(name, fn):
    try:
        result = fn()
        print(f"{name}: {'posted ' + str(result) if result else 'no account id, skipped'}")
    except Exception as e:  # a failure here must never hide the YouTube upload or stop the other posts
        print(f"{name} failed: {e}")


def queue(video, caption, publish_at, platforms=("fb", "ig"), title=None):
    """Called by pipeline.py after the YouTube upload: save the video, target platforms, and go-live time."""
    if _paused():
        return print("Instagram/Facebook posting is switched off (META_POSTING=off), skipping.")
    if not os.getenv("META_PAGE_TOKEN"):
        return print("Instagram/Facebook not set up yet, skipping.")
    os.makedirs(OUT, exist_ok=True)
    shutil.copyfile(video, f"{OUT}/video.mp4")
    with open(f"{OUT}/job.json", "w") as f:
        json.dump({"caption": caption, "publish_at": publish_at, "platforms": list(platforms), "title": title}, f)
    print("Meta queued", list(platforms), "for", publish_at)


def post_pending():
    if _paused():
        return print("Instagram/Facebook posting is switched off (META_POSTING=off), skipping.")
    if not os.path.exists(f"{OUT}/job.json"):
        return print("Nothing queued for Instagram/Facebook.")
    token, page, ig = _ids()
    if not token:
        return print("Instagram/Facebook not set up yet, skipping.")
    job = json.load(open(f"{OUT}/job.json"))
    video, caption, when = f"{OUT}/video.mp4", job["caption"], job["publish_at"]
    platforms = set(job.get("platforms") or ["fb", "ig"])
    title = job.get("title")
    if "fb" in platforms and page:  # Facebook can schedule natively, so send it right away
        _try("Facebook video", lambda: facebook_video(video, caption, token, page, when, title=title))
    # Long-form videos post to Facebook Page only — skip sleeping & IG/Story uploads!
    if "ig" not in platforms:
        return print("Facebook-only post complete (no IG wait needed).")
    wait = min(max(_ts(when) - time.time() + 30, 0), MAX_WAIT)  # +30 s so YouTube is already public
    print(f"Waiting {int(wait // 60)} min for the go-live time {when}")
    time.sleep(wait)
    if ig:
        _try("Instagram Reel", lambda: instagram_reel(video, caption, token, ig))
        _try("Instagram Story", lambda: instagram_story(video, token, ig))
    if "fb" in platforms and page:
        _try("Facebook Story", lambda: facebook_story(video, token, page))


def check():
    """Read-only test of the three secrets. Prints names and token details, never the token itself."""
    token, page, ig = _ids()
    for name, val in (("META_PAGE_TOKEN", token), ("FB_PAGE_ID", page), ("IG_USER_ID", ig)):
        print(f"{name}: {'set' if val else 'MISSING'}")
    if not (token and page and ig):
        return sys.exit(1)
    bad = 0
    for label, path, fields in (("Facebook Page", page, "name,id"), ("Instagram account", ig, "username,id")):
        try:
            print(label + ":", _check(requests.get(f"{API}/{path}", timeout=60, params={"fields": fields, "access_token": token})))
        except Exception as e:
            bad += 1
            print(label, "FAILED:", e)
    try:
        d = _check(requests.get(f"{API}/debug_token", timeout=60, params={"input_token": token, "access_token": token}))["data"]
        print("Token valid:", d.get("is_valid"), "| type:", d.get("type"), "| never expires:" , d.get("expires_at") == 0,
              "| expires_at:", d.get("expires_at"))
        scopes = set(d.get("scopes", []))
        need = {"instagram_basic", "instagram_content_publish", "pages_show_list", "pages_read_engagement", "pages_manage_posts"}
        print("Permissions missing:", sorted(need - scopes) or "none")
        if need - scopes:
            bad += 1
    except Exception as e:
        print("Could not read token details:", e)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    {"check": check, "post-pending": post_pending}[sys.argv[1]]()
