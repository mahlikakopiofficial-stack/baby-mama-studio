# Deep project audit — 2026-12-07 (updated)

## Latest verification

- GitHub Actions run [47881033567](https://github.com/mahlikakopiofficial-stack/baby-mama-studio/actions/runs/47881033567): **success**.
- Python compile check: passed.
- Catalogue validation: passed — 100 episodes, 7+ characters, 100 episode-specific story outlines.
- Pytest: **21 passed**, one dependency deprecation warning.
- Earlier failures were investigated from GitHub Actions logs and fixed before the latest successful run.

## Implemented in the repository

- 100-episode catalogue with individual story seeds, six-scene scripts, shotlists, prompts and social copy.
- Character bible and combined SVG reference sheet.
- Per-episode character prompt manifests and individual PNG reference upload controls for all seven cast members.
- Six scene MP4 upload controls; uploads update the scene-generation manifest and scene prompt status.
- Optional Edge TTS generation creates separate full-episode and short-form narration tracks, each with its own SRT timing.
- FFmpeg assembly creates a captioned 16:9 episode and a distinct six-beat 9:16 Short from the six scene clips, with its own short narration and captions.
- Dashboard one-click assembly action and secure downloads for both rendered outputs.
- FFprobe QA requires landscape output to be 16:9 and 180–300 seconds, and vertical output to be 9:16 and 15–60 seconds. Invalid duration or aspect ratio blocks release.
- Local dashboard, API, worker, SQLite job queue, Windows setup helper and production-pack download.
- YouTube and Instagram adapters remain disabled by default with duplicate-publish protection.

## Still requires external media or account-owner action

1. **Actual character art:** individual PNG references must still be generated using an image-generation tool and uploaded to the episode. The repository contains prompts and upload wiring, not finished realistic character images.
2. **Actual animation:** six real scene MP4s must be generated using a selected video-generation service and uploaded. Local FFmpeg assembles footage; it does not create animation.
3. **Voice review:** Edge TTS tracks have not been listened to on the target Windows PC. Check pronunciation, timing, emotional delivery and captions before accepting the pilot.
4. **Creative quality:** the separate vertical cut uses seven seconds from each of six scene clips. It is technically assembled, but pacing, crop, story comprehension and the payoff need human review. Music and sound effects are not automatically added.
5. **Pilot review:** no completed MP4 pilot has yet passed human review for visual continuity, story quality, audio mix, captions, thumbnail and mobile readability.
6. **Publishing setup:** YouTube OAuth and Meta/Instagram credentials are not connected or tested. Instagram media hosting must also be configured if that platform is used.
7. **Hosting:** the current system is local-first. Cloud operation would require persistent storage, HTTPS, secrets management, backups and monitoring.
8. **Release decisions:** audience designation and synthetic-media disclosures must be reviewed for each upload. An authorized adult account owner must handle platform authorization, paid services and any public release.

## Safe defaults

- Catalogue and prompt preparation make no provider calls and spend no credits.
- Paid generation is not enabled.
- Publishing and automatic publishing remain disabled.
- YouTube privacy defaults to private.
- Technical QA blocks out-of-spec video durations and aspect ratios.

## Release decision

The **local software workflow is implemented and CI-verified**, but the series is **not yet production-complete** because generated character images, animated scene footage, a human-reviewed pilot and authorized publishing setup do not exist yet. Do not mass-produce the 100 episodes or enable public publishing until one pilot has passed the complete review.
