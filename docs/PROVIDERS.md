# Provider configuration

## Voice generation
Install optional dependencies with `pip install -r requirements-media.txt` and install FFmpeg. The dashboard uses the community-maintained `edge-tts` package to request speech from Microsoft's online Edge TTS service. It creates an MP3 voice track, individual speech segments and SRT subtitles. This is a third-party wrapper, not a guaranteed or permanent Microsoft API. It requires an internet connection; voice names and availability can change. Check choices with `edge-tts --list-voices`. The default voices are configurable with `VOICE_BABY_MAMA`, `VOICE_BABY_PAPA` and `VOICE_NARRATOR`.

The lines are generated voices for fictional characters, not recordings of children. Review pronunciation, pacing and age suitability before release.

## AI video
No paid video-generation API key is stored or configured. The episode production pack includes character continuity text and a separate scene prompt for each scene. The actual animation footage must still be generated with a separately authorized provider and edited into final MP4s.

Higgsfield's developer API is separate from its website plans and uses a prepaid API balance. Do not enter an API key or trigger paid generation without the responsible adult account owner choosing the exact model, reviewing the current model API schema and price, and setting a spending cap. Keep all credentials in a server-side secret manager, never in GitHub or browser code. See `docs/MEDIA_GENERATION.md`.

## YouTube
1. An adult channel owner creates a Google Cloud project and enables the YouTube Data API.
2. Create an OAuth client for the owner-controlled channel.
3. Keep the client JSON and OAuth token outside Git at the configured paths.
4. Install `requirements-publish.txt` and complete OAuth on the trusted owner-controlled device.
5. Keep `YOUTUBE_PRIVACY_STATUS=private` while testing.
6. The uploader declares the channel audience as made for kids. The owner must review current audience and synthetic-media rules.

Official references:
- https://developers.google.com/youtube/data/guides/uploading_a_video
- https://developers.google.com/youtube/data/reference/rest/v3/videos

## Instagram Reels
1. An adult account owner connects an eligible Instagram professional account and Meta developer app.
2. Configure the exact Meta publishing permissions and app review required for that account.
3. Set `META_GRAPH_VERSION`, `INSTAGRAM_USER_ID` and `INSTAGRAM_ACCESS_TOKEN` as server-side secrets.
4. Configure object storage and `PUBLIC_MEDIA_BASE_URL`; Meta must be able to retrieve each video at its URL. A local PC path is not sufficient.
5. Test with the adult account owner before any public release.

Official reference: https://www.postman.com/meta/instagram/documentation/6yqw8pt/instagram-api
