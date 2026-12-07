# Provider configuration

## AI video, image and voice
No AI video vendor has been selected or connected in this repository. The current product creates the episode script, shot list, prompts and narration text, then accepts finished MP4s. See `generators/README.md` for the adapter contract. A vendor API, quota, billing permission and credentials must be selected separately. The application should pause if no provider is configured; it must never fabricate a completed video.

## YouTube
1. An adult channel owner creates a Google Cloud project and enables the YouTube Data API.
2. Create an OAuth desktop/web client for the owner-controlled channel and download its client JSON.
3. Store it locally at `secrets/youtube-client.json` (or set `YOUTUBE_CLIENT_SECRETS`).
4. Install optional requirements: `pip install -r requirements-publish.txt`.
5. Complete OAuth on the trusted machine. The resulting token is written to `secrets/youtube-token.json` (or `YOUTUBE_TOKEN_PATH`).
6. Keep `YOUTUBE_PRIVACY_STATUS=private` while testing. Do not set public until the authorized owner reviews the content and account settings.
7. The uploader declares `selfDeclaredMadeForKids=true` because this series is designed for young children. Review YouTube's current audience and synthetic-media rules for each upload.

Official references:
- https://developers.google.com/youtube/data/guides/uploading_a_video
- https://developers.google.com/youtube/data/reference/rest/v3/videos

## Instagram Reels
1. Use an Instagram professional account linked to a Facebook Page where required by the selected Meta API login flow.
2. Create/configure the Meta developer app and request the required publishing permissions.
3. Set `META_GRAPH_VERSION`, `INSTAGRAM_USER_ID` and `INSTAGRAM_ACCESS_TOKEN` in the secret manager.
4. Configure object storage and `PUBLIC_MEDIA_BASE_URL`. Meta must be able to fetch each video through its URL. A local PC file path is not sufficient.
5. Test with the adult account owner and keep public release disabled until verified.

Official reference:
- https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api
