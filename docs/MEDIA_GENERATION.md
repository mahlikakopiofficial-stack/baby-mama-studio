# Media generation

The production pack now contains a unique outline and script for each episode, six scene prompts, a voice-line file, a short-form script and social copy.

## AI voices
The optional `edge-tts` integration can produce `voiceover.mp3`, separate line segments and `subtitles.srt`. It uses an online speech service, so it requires an internet connection and the service may change. The voices are AI-generated performances for fictional characters. Review the entire result before use.

## Animation
The app does not yet submit video-generation requests automatically. A responsible adult owner must select the video model and service, read its current schema and rate, and explicitly approve a spending limit before connecting its credentials. The Higgsfield developer API is separately billed from website plans and uses a prepaid API balance. Do not put credentials in this repo.

After generating six scenes, edit the footage with the narration and subtitles into a 16:9 master (3–5 minutes) and a separate 9:16 short (15–60 seconds). Upload both to the dashboard for FFprobe checks.


## Narration and social packaging
The voice track uses the same configured narrator voice for consistency, with a slightly upbeat rate and gentle pitch lift. Review the generated audio and subtitles for pronunciation, pacing and clarity before use. Story packs include a curiosity-led opening, YouTube title/description/tags, Instagram caption/hashtags and vertical-edit notes. Keep captions readable and avoid placing important action near the edges of a vertical frame. Confirm YouTube's audience designation and all platform settings with the adult account owner.

## Scene and character prompt pipeline (implemented)

Each newly generated episode pack now exports:
1. A separate character-reference prompt for every character in that episode.
2. Six separate scene prompt JSON files, each tied to its own story beat and duration.
3. Explicit reference-image paths so the same approved character designs can be supplied to every scene.
4. A manifest that records provider status, missing reference images and ungenerated outputs.

The pipeline is provider-neutral and local: it writes prompt files only, makes zero external generation requests and incurs no provider charges. Expected reference images belong under the episode pack's `assets/characters/` folder; generated scene clips belong under `assets/scenes/`. Do not mark either as generated until the files exist and have been reviewed.

## Recommended production sequence

1. Export one episode pack and inspect the character prompt files.
2. Generate one clean reference image for each recurring character, then approve the designs for continuity.
3. Generate the six scene clips using the exact matching character reference images and the scene-specific prompt JSON.
4. Review all six clips for character consistency, safe child-friendly action, visual quality and story accuracy.
5. Assemble the clips with the narration and subtitles into the landscape master and a separately edited vertical short.
6. Run the existing FFprobe quality checks before any account owner considers publishing.

No video-generation provider has been connected in this change. Do not add credentials to GitHub or enable paid generation without the responsible adult account owner selecting the provider and approving a spending limit.
