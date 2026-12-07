# Local video assembly

The local studio assembles the six generated scene clips into two distinct deliverables. It does not generate animation or publish to social accounts.

## Required episode files

The episode production folder must contain:

- `scene_generation_manifest.json` with exactly six scene entries
- Six scene MP4 files at each entry's `output_asset` path
- `voiceover.mp3` and `subtitles.srt` for the full episode
- `short_voiceover.mp3` and `short_subtitles.srt` for the vertical Short

Generate both voice tracks from the dashboard's **Generate voice** control. The short track is synthesized separately from `short_script.txt`.

## Dashboard workflow

1. Create one episode job and wait until its story pack is ready.
2. Generate the voice tracks and listen to the episode narration.
3. Generate six scene MP4s using the episode's scene prompts and consistent character reference images.
4. Upload Scene 1 through Scene 6 in that job card.
5. Select **Assemble episode + Short**.
6. Review both output files and the QA report.

## Command-line workflow

With FFmpeg on PATH:

```powershell
python scripts/assemble_episode.py storage/<job-id>
```

The script creates:

- `renders/<episode-id>-master-16x9.mp4` — the full episode with full-episode captions
- `renders/<episode-id>-short-9x16.mp4` — a separate six-beat vertical cut, built from seven seconds of each scene, with its own narration and captions

The Short is not a crop of the full-length episode. Its independent voice track and subtitle timings are required. Review the crop, safe areas, dialogue timing, caption readability and audio mix manually.

## Technical release gates

- Full episode: 16:9 landscape and 180–300 seconds.
- Short/Reel: 9:16 vertical and 15–60 seconds.
- Both exports must contain video and audio streams.
- A duration or aspect-ratio failure blocks QA; lower-than-target resolution is reported as a warning.

## Safe defaults

- No paid video-provider API is called by local assembly.
- No credits are spent by local assembly.
- No social platform upload is attempted by assembly.
- Publishing remains disabled by default.
- Public release and platform authorization remain the responsibility of the authorized adult account owner.
