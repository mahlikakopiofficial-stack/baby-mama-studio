# AI media generator integration

The application currently generates the complete episode story pack (script, scene prompts and narration draft), queues production jobs and accepts finished media files. It does **not** call a video-generation vendor yet: no vendor or API plan has been selected or authorized.

To add a generator safely, implement a provider adapter that accepts:
- the episode record from `seed/episodes.json`;
- character references and continuity rules from `seed/characters.json`;
- scene prompts from the generated `shotlist.json`;
- output requirements: one landscape master (16:9) and a separately edited vertical cut (9:16).

The adapter should return local/managed-storage paths and provider job IDs, enforce the account's credit limits, persist each provider request, retry transient errors with backoff, and stop without spending when quota or billing is unavailable. Never place provider API keys in GitHub. Configure them through the hosting provider's secret manager after an adult account owner authorizes the service.

The current dashboard marks video generation as **not configured**. This is intentional; a placeholder must never pretend that a video has been created.
