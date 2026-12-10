"""Run ONCE on your own computer to get the YouTube refresh token.
pip install google-auth-oauthlib ; put client_secret.json (Desktop app) beside this file."""
import sys
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

if len(sys.argv) != 2 or sys.argv[1] not in ("ai", "markets", "space", "history", "crime", "india"):
    raise SystemExit("usage: python get_token.py ai   (then again)   python get_token.py markets   (also: space, history, crime)")
print(f"Sign in and pick your {sys.argv[1].upper()} channel.")
flow = InstalledAppFlow.from_client_secrets_file(
    str(Path(__file__).with_name("client_secret.json")),
    scopes=["https://www.googleapis.com/auth/youtube.upload"])
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("YT_CLIENT_ID =", creds.client_id)
print("YT_CLIENT_SECRET =", creds.client_secret)
print(f"YT_REFRESH_TOKEN_{sys.argv[1].upper()} =", creds.refresh_token)
