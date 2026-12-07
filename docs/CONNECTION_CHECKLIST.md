# Connection checklist

Keep public publishing disabled until every required item is verified. Account permissions, OAuth, payment and public-release decisions must be handled by the responsible adult account owner.

## 1. App and hosting
- [ ] Install Docker Desktop or Python 3.11+ and FFmpeg for local use.
- [ ] For cloud use, deploy the API and a persistent worker behind HTTPS.
- [ ] Set a strong, unique `DASHBOARD_API_KEY` in the deployment secret manager.
- [ ] Use managed PostgreSQL and durable private media storage before production.
- [ ] Configure backups, logs, health checks and an emergency publishing stop switch.

## 2. Scripts, voice and animation
- [x] 100 episode-specific story outlines and script generation are committed.
- [ ] Install `requirements-media.txt` (Docker installs it automatically) to enable online AI voice generation.
- [ ] Generate and listen to the pilot MP3 and review the SRT captions.
- [ ] Select a video-generation provider and exact model; verify its current API schema, output limits and cost.
- [ ] The adult account owner approves any API balance or spending cap before the video API is connected.
- [ ] Generate a consistent character reference and test six scenes.
- [ ] Edit the scene footage and voice into one 16:9 master and one separate 9:16 vertical cut.

## 3. YouTube
- [ ] Adult channel owner creates the Google Cloud project and enables YouTube Data API.
- [ ] Adult channel owner completes OAuth authorization.
- [ ] Store OAuth client and token files outside Git.
- [ ] Keep privacy set to `private` while testing.
- [ ] Verify made-for-kids audience declaration and synthetic-media disclosures.
- [ ] Test one upload and verify its status in YouTube Studio.

## 4. Instagram
- [ ] Adult account owner uses an eligible Instagram professional account.
- [ ] Configure the Meta app and the currently required publishing permissions.
- [ ] Set Graph API version, Instagram user ID and access token in server-side secrets.
- [ ] Configure object storage and an object-specific media URL that Meta can fetch.
- [ ] Verify the Reel container finishes processing before publishing.
- [ ] Test one post with the adult account owner.

## 5. Release
- [ ] Both the full and vertical video pass the technical QA check.
- [ ] Script, visuals, music, narration and captions have been reviewed.
- [ ] No private family media or personal information is included.
- [ ] Keep `AUTO_PUBLISH=false` while testing.
- [ ] Only the responsible adult account owner may authorize `AUTO_PUBLISH=true` and `PUBLISHING_ENABLED=true` after credentials, private test uploads and release checks are verified.
- [ ] Confirm the dashboard reports automatic publishing ready before a public release.

The repository is not deployed to cloud hosting, and animated footage is not yet generated. Passing CI verifies code and catalogue tests, not external account setup or successful public posting.
