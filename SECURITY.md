# Security policy

- Never commit `.env`, OAuth tokens, client-secret JSON, API keys, access tokens, private media or personal information.
- Use production mode with a strong `DASHBOARD_API_KEY`.
- Expose the dashboard only behind HTTPS and an authenticated reverse proxy.
- Store credentials in the hosting provider's secret manager.
- Keep object storage private and expose only individual media URLs needed by an authorized platform.
- Use minimum necessary OAuth scopes and rotate accidentally exposed credentials immediately.
- Do not put private user or child data in issue reports.
