# One-time setup (about an hour, on a computer)

There are TWO YouTube channels (AI news, US markets) run from one Google Cloud project
and one GitHub repository.

1. **Channels**: create two YouTube channels with different names, and for each set country to United States only if true for you
   (otherwise keep India), and verify it by phone.
2. **Google Cloud** (console.cloud.google.com): new project, enable "YouTube Data API v3".
3. **Consent screen**: External, then **Publish app (In production)**. In Testing mode the
   login expires after 7 days and uploads stop.
4. **Credentials**: Create OAuth client ID, type Desktop app, download as `client_secret.json`.
5. Run `pip install google-auth-oauthlib` then `python get_token.py ai`, then `python get_token.py markets`. Pick the matching channel each time,
   click past the "unverified app" warning, copy the values.
6. **Gemini key**: create one at aistudio.google.com.
6b. **Trend check (recommended)**: in the same Google Cloud project, Credentials > Create API key,
   restrict it to YouTube Data API v3, and save it as the secret YT_API_KEY.
6c. **Stock photos**: create a free key at pexels.com/api and save it as the secret
   PEXELS_API_KEY. Without it, videos use animated backgrounds.
7. **GitHub**: new private repository. Add `pipeline.py`, `visuals.py`, `requirements.txt` and
   `.github/workflows/ai-shorts.yml`, `ai-long.yml` and `markets-channel.yml`. Never upload `client_secret.json`.
8. Repo Settings > Secrets and variables > Actions: add GEMINI_API_KEY, YT_CLIENT_ID,
   YT_CLIENT_SECRET, YT_REFRESH_TOKEN_AI, YT_REFRESH_TOKEN_MARKETS.
9. Actions tab: run ai-shorts, ai-long, then markets-channel. Check each log says the right channel name. In YouTube Studio check the video is
   scheduled, listen to it, and confirm it turns public at the set time.

## Settings
- AI video: daily, 12:00 US Eastern. Markets video: weekdays, 18:00 US Eastern.
- Daylight saving is handled. Env PUBLISH_HOUR_ET overrides the publish hour.
- Voice: am_michael (US male, open Kokoro model). Env VOICE: am_fenrir or am_puck are other US male voices.

## When it stops
GitHub emails you on a failed run.
- `invalid_grant`: redo step 5.
- Gemini 404 or 429: change GEMINI_MODEL or check the quota.
- Voice model error: delete the Actions cache so the model downloads again.
- Video stays private after its time: check the project's API status; YouTube may require an audit.

## Goal: 20k US subscribers (weekly, 15 minutes)
In YouTube Studio > Analytics check: viewed vs swiped away, average percentage viewed,
subscribers gained per video, and the share of viewers in the United States.
- Many swipes: change the hook style in PROMPT.
- People leave midway: shorten the body.
- Views but no subscribers: add your own take, or a recurring series.
Change one thing at a time and give it at least two weeks. Reply to comments yourself.

## Instagram and Facebook (optional, Shorts only)
1. Instagram: Settings > Account type > switch to Professional (Creator). Facebook: create a Page. In Instagram Settings > Linked accounts, link the Page.
2. developers.facebook.com > My Apps > Create App > type Business. Add the "Facebook Login for Business" or Instagram product. Roles must show you as Admin (development mode is enough for your own accounts).
3. Graph API Explorer: pick your app, Generate Access Token with permissions instagram_basic, instagram_content_publish, pages_show_list, pages_read_engagement, pages_manage_posts, business_management. Copy the token.
4. Run: `python get_meta_token.py APP_ID APP_SECRET THAT_TOKEN`. It prints FB_PAGE_ID, META_PAGE_TOKEN, IG_USER_ID.
5. Add those three as GitHub Actions secrets with the same names. Done: every Short then also goes to Instagram Reels (right away) and the Facebook Page (scheduled with the YouTube time).

## More channels (space, history, true crime)
For each extra channel: run `python get_token.py space` (or history / crime), sign in to the Google account that owns that channel and pick it, then save the printed token as the GitHub secret `YT_REFRESH_TOKEN_SPACE` (or _HISTORY / _CRIME). Until that secret exists the channel's workflows skip quietly. Everything else (Gemini key, client id/secret, photo keys) is shared.
`python make_workflows.py` regenerates the per-channel workflow files. Run the "check-sources" workflow to test the news sources without any keys.
