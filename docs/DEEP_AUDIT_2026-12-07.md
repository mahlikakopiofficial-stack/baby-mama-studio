# Deep project audit — 2026-12-07

## Verification performed

- GitHub Actions CI run: [47877175508](https://github.com/mahlikakopiofficial-stack/baby-mama-studio/actions/runs/47877175508) — passed.
- Python compile check: passed.
- Episode catalogue validation: passed — 100 episodes, 7+ characters, 100 episode-specific story outlines.
- Pytest: passed — 16 tests.
- Earlier failing pre-production test was traced to `folder.relative_to(ROOT)` rejecting a test output directory outside the repository. The preparation script now safely records an absolute path for external/custom output directories and a repository-relative path for normal outputs.

## Implemented and verified in the repository

- 100-episode catalogue and story seed data.
- Story/script pack generation, six-scene shotlists and scene prompts.
- Character bible and a combined SVG character reference sheet.
- Provider-neutral scene/character prompt manifests.
- Optional Edge TTS voice track and SRT subtitle generation.
- FFmpeg assembly script and FFprobe-based technical video checks.
- Local dashboard, API, worker and job queue.
- YouTube and Instagram publishing adapters, disabled by default.
- Catalogue, API, story, worker, scene, quality and assembly tests.

## Remaining blockers before a publishable pilot

1. **Animated scene generation is not integrated.** The repository prepares prompts/manifests but does not call a video provider or create MP4 scene clips.
2. **Per-character reference images are not yet generated.** The combined SVG exists, but the individual PNG paths referenced by per-character manifests are planned outputs and currently marked missing.
3. **Narration has not been generated and listened to on the target Windows PC.** Edge TTS is an online service; install optional dependencies, verify connectivity, pronunciation, timing and the SRT before production.
4. **Assembly needs real input clips.** The FFmpeg script requires six scene MP4s plus voiceover. Its vertical output is currently cropped from the landscape master; review framing carefully and ideally generate/reframe a separate vertical edit so important action is not cut off.
5. **Subtitles are exported as SRT but are not burned into the MP4 by the current assembly script.** Add/verify caption styling and safe-area placement before public release.
6. **No complete pilot has passed human creative review.** Check character consistency, scene-to-scene continuity, story uniqueness, audio mix, pacing, captions, thumbnail and mobile readability.
7. **Publishing is not connected or verified.** YouTube OAuth files and Meta/Instagram credentials are not configured. Instagram also requires an externally reachable HTTPS media URL. Keep private/unlisted tests first.
8. **Cloud production hosting is not deployed.** The current setup is local-first; production requires persistent database/media storage, HTTPS, secrets management, backups and monitoring.
9. **Audience and disclosure review remains necessary.** Confirm YouTube's Made for Kids designation and applicable synthetic-media disclosures for each upload. An adult account owner must handle account authorization and approve any paid services or public publishing.

## Safe defaults confirmed

- Provider calls during catalogue preparation: 0.
- Paid generation: disabled.
- Publishing: disabled.
- Automatic publishing: disabled.
- YouTube upload privacy default: private.

## Recommended release gate

Do not generate a large batch or enable publishing yet. Complete one pilot episode end-to-end: generate approved character references, generate six distinct clips, create/review narration, assemble 16:9 and a separately reviewed 9:16 cut, add readable captions, run FFprobe QA, and have the account owner review private test uploads. Only after that should the workflow be scaled to the remaining episodes.
