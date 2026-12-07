# Architecture

## Services
- **FastAPI** serves the dashboard, episode catalogue, job queue, media uploads, QA routes and optional publish routes.
- **SQLite** persists episode/job state for the single-instance starter deployment.
- **Worker** claims queued jobs transactionally and creates script, shot-list and narration files.
- **Media handoff** accepts the finished 16:9 and 9:16 MP4 deliverables from a separately authorized generation/editor service.
- **FFprobe quality gate** checks file presence, streams, orientation, aspect ratio, dimensions and duration targets.
- **Publishing adapters** provide optional YouTube resumable upload and Instagram Reels Graph API calls.

## Lifecycle
`queued → scripting → awaiting_assets → review_required → ready → publishing → published`

Processing failures enter `failed`. Both output formats must be present and pass the technical checks before the job reaches `ready`. Duplicate job/platform publish requests are blocked by a unique database key.

## Cloud evolution
This Docker starter is suitable for one API and one worker sharing a persistent mounted volume. Before scaling horizontally, migrate SQLite to managed PostgreSQL and media to private object storage. Instagram requires a public URL that Meta can fetch; expose only individual media objects, preferably with time-limited signed URLs. Put the API behind HTTPS and authentication. Never expose the entire media bucket.

## Limits
This is not an unlimited video-generation service. The video generation adapter is not yet connected. Cloud infrastructure, DNS, managed storage, provider credentials and social account OAuth must be configured separately.
