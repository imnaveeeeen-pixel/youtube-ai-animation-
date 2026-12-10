"""Turn a short Facebook token into a Page token that does not expire, and print your Page and Instagram ids.

python get_meta_token.py APP_ID APP_SECRET SHORT_USER_TOKEN
"""
import sys

import requests

API = "https://graph.facebook.com/v21.0"
app_id, secret, short = sys.argv[1:4]
long = requests.get(f"{API}/oauth/access_token", params={
    "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": secret,
    "fb_exchange_token": short}, timeout=60).json()["access_token"]
pages = requests.get(f"{API}/me/accounts", params={
    "access_token": long, "fields": "name,id,access_token,instagram_business_account"}, timeout=60).json()
for p in pages.get("data", []):
    print("\nPage:", p["name"])
    print("FB_PAGE_ID =", p["id"])
    print("META_PAGE_TOKEN =", p["access_token"])
    print("IG_USER_ID =", (p.get("instagram_business_account") or {}).get("id", "(no Instagram linked to this Page)"))
if not pages.get("data"):
    print("No Pages found:", pages)
