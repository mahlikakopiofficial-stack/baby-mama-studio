# Local video assembly

This step assembles already-generated scene clips. It does not generate animation and
does not upload or publish anything.

## Required files

Inside one episode production folder:

- `scene_generation_manifest.json`
- Every scene MP4 at the exact `output_asset` path listed in the manifest
- `voiceover.mp3` generated and reviewed locally

Optional: `subtitles.srt` is kept beside the renders as a separate subtitle file.

## Run on Windows

Install FFmpeg and ensure `ffmpeg` is available in PowerShell's PATH. Then:

```powershell
python scripts/assemble_episode.py storage/preproduction/BM-001
```

The script creates:

- `renders/BM-001-master-16x9.mp4`
- `renders/BM-001-short-9x16.mp4`

The vertical cut is center-cropped from the landscape master. Review framing manually;
important faces or action near the sides may need a separately edited vertical version.
Run the app's quality check on both outputs. Assembly never publishes.

## Safe operating defaults

- No provider API is called.
- No paid credits are used.
- No social platform upload is attempted.
- Keep `PUBLISHING_ENABLED=false` and `AUTO_PUBLISH=false`.
- Have the responsible adult account owner review any account credentials or publishing setup.
