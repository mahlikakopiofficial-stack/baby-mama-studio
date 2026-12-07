# Full-series pre-production and episode readiness

## Prepare the entire catalogue before generating any video

From the repository root on Windows:

```powershell
pip install -r requirements-dev.txt -r requirements-media.txt
python scripts/prepare_all_episodes.py
```

The command creates/refreshes `storage/preproduction/BM-001` through `BM-100`
and writes `storage/preproduction/preproduction_readiness.json`.

Each episode pack contains:

- Full six-scene screenplay and shot list
- Dialogue/narration lines and short-form script
- Social metadata and render manifest
- One character-reference prompt per character in that episode
- Six distinct scene prompts, each with its character-reference paths
- A scene-generation manifest that tracks missing images and video clips

The command validates catalogue IDs, character IDs, unique story seeds, required
files, six-scene completeness and safe provider defaults. A nonzero exit code means
the report contains errors that should be fixed before video generation.

## Per-episode production order

1. Review the story and shot list for that episode.
2. Generate its character reference images once; review identity, outfit and accessories.
3. Generate each of its six scene clips using the corresponding character references.
4. Check that all six clips exist at the exact paths in that episode's manifest.
5. Generate/review narration and subtitles.
6. Assemble the landscape master and vertical cut using `scripts/assemble_episode.py`.
7. Run both technical quality checks and manually review story continuity, sound, captions,
   framing and child-friendly content.
8. Only the responsible adult account owner should configure platform credentials and decide
   whether to publish.

## Important boundaries

Pre-production validation is not video generation. This repository currently has no connected
video-generation provider, so it cannot create the actual animated MP4 scene files by itself.
Do not paste account secrets into GitHub. Paid provider access, billing and social account
authorization require the responsible adult account owner. Publishing remains disabled.
