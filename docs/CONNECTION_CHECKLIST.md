# Connection checklist

Use this checklist when configuring the studio. Keep public publishing disabled until every required item is verified.

## 1. App
- [ ] Deploy the API behind HTTPS.
- [ ] Set `APP_ENV=production`.
- [ ] Set a strong, unique `DASHBOARD_API_KEY`.
- [ ] Replace the local SQLite database with managed PostgreSQL before running multiple instances.
- [ ] Configure persistent private media storage and backups.

## 2. Video and voice generation
- [ ] Select an AI image/video/voice provider separately.
- [ ] Confirm that the provider offers an API and that the intended account is allowed to use it.
- [ ] Configure a spending/credit limit and stop-on-quota behavior.
- [ ] Store provider credentials in the cloud secret manager.
- [ ] Implement/test the provider adapter; the current repository does not yet call a video-generation API.
- [ ] Generate one test scene and verify Baby Mama and Baby Papa character continuity.
- [ ] Generate one landscape master and one separate vertical cut.

## 3. YouTube
- [ ] Adult channel owner creates the Google Cloud project and enables YouTube Data API.
- [ ] Adult channel owner completes OAuth authorization.
- [ ] Store OAuth client and token files outside Git.
- [ ] Keep privacy set to `private` while testing.
- [ ] Verify child-directed audience declaration and all synthetic-media disclosures that apply.
- [ ] Test one upload and verify its status in YouTube Studio.

## 4. Instagram
- [ ] Adult account owner uses an eligible professional account.
- [ ] Configure the Meta app and publishing permissions.
- [ ] Set Graph API version, Instagram user ID and access token in secrets.
- [ ] Configure object storage and a publicly reachable, object-specific media URL.
- [ ] Verify the Reel container finishes processing before the publish step.
- [ ] Test one post with the account owner.

## 5. Release
- [ ] Both the full and vertical video pass quality checks.
- [ ] Script, visuals, music and narration are reviewed.
- [ ] No personal information or private family media is included.
- [ ] Set `AUTO_PUBLISH=true` to arm the chosen platform list.\n- [ ] Set `PUBLISHING_ENABLED=true` only after explicit adult account-owner approval.\n- [ ] Confirm the dashboard reports automatic publishing ready before enabling public release.
