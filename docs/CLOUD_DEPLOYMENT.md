# Cloud deployment and free-first limits

## Current state
The repository is cloud-ready as a Docker-based starter, but it is **not deployed**. No cloud account, domain, database, object store or secrets were supplied to this project. The default application uses a local SQLite file and local media directory; those must be replaced with managed persistent services before production deployment.

## Cloud components required
1. **Application service:** deploy the Docker image from this repository and expose HTTPS only.
2. **Worker:** run a dedicated worker process connected to the same durable queue/database. Do not rely on an in-memory queue.
3. **Database:** managed PostgreSQL for production; SQLite is for a single-instance local trial.
4. **Media storage:** private object storage for large video files. Store metadata/keys in the database, not MP4s in Git.
5. **Public media delivery:** time-limited, object-specific URLs for the Instagram publishing workflow.
6. **Secrets:** use the cloud provider secret manager for API keys and OAuth data.
7. **Monitoring:** logs, health checks, backup policy, usage alerts and a way to pause all publishing.

## Free-first deployment warning
Free services are suitable for a preview, not a dependable daily video production system. For example, Render's free web services spin down after 15 minutes without incoming traffic and have an ephemeral filesystem; changes such as local SQLite files and uploaded videos are lost on restart or redeploy. Render also documents that background workers are not among the service types that support its free instance tier. See:
- https://render.com/docs/free
- https://render.com/docs/service-types
- https://render.com/docs/disks

A free preview deployment can demonstrate the dashboard and episode catalogue, but it should not be used for the always-on worker or long-lived media storage. A production setup needs durable database/storage and reliable worker compute, which may incur costs. Do not connect a billing account or upgrade without the responsible adult account owner reviewing the costs.

## Deployment sequence
1. Choose the cloud provider and region.
2. Provision managed PostgreSQL and private object storage.
3. Configure secret variables from `.env.example` in the provider dashboard; never upload secret files to GitHub.
4. Build and deploy the API.
5. Deploy the worker separately with access to the same durable queue.
6. Run `GET /health` and confirm `GET /api/configuration` reports the expected state.
7. Upload one private test asset and verify the media quality gate.
8. Complete platform OAuth with the adult account owner.
9. Keep `PUBLISHING_ENABLED=false` until the full workflow has been tested with private/unlisted content and the owner has authorized publication.
