# Studio Website Production Deployment Checklist

This checklist applies to the T!DEMarch Studios website and its FastAPI backend.

## Required backend environment

Set these values in the backend hosting provider's secret/environment configuration. Do not commit credentials or a populated `.env` file.

| Variable | Requirement |
|---|---|
| `MONGO_URL` | Required MongoDB connection string. Use a production database with backups and restricted network access. |
| `DB_NAME` | Required production database name. |
| `ADMIN_PASSWORD` | Required, unique, high-entropy admin password. Do not reuse an account password. |
| `ADMIN_SESSION_TTL_SECONDS` | Optional; defaults to 3600 seconds (minimum enforced: 300 seconds). |
| `SITE_URL` | Canonical public website origin, e.g. `https://tidemarch.com`; used in email links. |
| `CORS_ORIGINS` | Required comma-separated list of exact frontend origins, e.g. `https://tidemarch.com,https://www.tidemarch.com`. Do not use `*`. |
| `EMERGENT_EMAIL_KEY` | Required if welcome emails and devlog mailouts are expected to work. Store as a secret. |
| `INTEGRATION_PROXY_URL` | Optional email integration endpoint override. |

The backend intentionally does not default to wildcard CORS. If `CORS_ORIGINS` is omitted, browser requests from another origin will be blocked. Configure the exact production origin(s) before launch.

## Required frontend environment

| Variable | Requirement |
|---|---|
| `REACT_APP_BACKEND_URL` | Public backend base URL, without the trailing `/api` path (the frontend appends `/api`). Use HTTPS in production. |

Build the frontend with the production backend URL. Do not expose backend secrets through `REACT_APP_*` variables; frontend build variables are public.

## Before enabling public traffic

- Put the API behind a TLS-terminating production host and confirm HTTP redirects to HTTPS.
- Configure provider-level rate limiting / bot protection for `POST /api/waitlist`, `POST /api/press/contact`, and `POST /api/admin/login`. Application-level in-memory throttling is not sufficient for multi-worker or multi-instance deployments.
- Admin sessions are stored in MongoDB as SHA-256 token hashes with an indexed expiry timestamp. They are shared across backend workers and survive process restarts until expiry; logout revokes the server-side session. MongoDB TTL cleanup is asynchronous, while every request checks the expiry timestamp.
- Restrict MongoDB network access, enable automated backups, and test a restore.
- Verify email delivery using a controlled test address. Confirm SPF, DKIM, and DMARC for the sending domain with the email provider.
- Confirm the live Kickstarter campaign URL before the campaign opens. The site intentionally has no generic Kickstarter homepage link configured.
- Test waitlist registration, duplicate-address behavior, welcome email, press contact submission, admin login/session expiry/logout, and CSV export in the deployed environment.
- Check browser console/network errors, mobile layouts, metadata/social previews, and all navigation/download links.
- Confirm privacy policy, terms, contact details, and any required consent/retention language are published before collecting real visitor data.

## Security notes

- Duplicate waitlist submissions no longer return the existing record or Weaver Pass. The response is deliberately generic to avoid account enumeration and passcode disclosure.
- Admin CSV export uses proper CSV quoting and prefixes spreadsheet formula-like values to reduce formula injection risk.
- Admin sessions have a server-side expiry and an explicit logout/revocation endpoint. Current session storage is process-local; see the single-worker requirement above.
- Contact form field sizes are bounded. Provider-level abuse controls remain a launch requirement.


## Analytics and third-party development tooling

- The production page does not load the Emergent-hosted PostHog analytics/session-recording snippet. Analytics remains disabled until the studio chooses a provider, publishes an accurate privacy notice, and implements any required consent controls.
- The frontend no longer downloads Emergent visual-editing or overlay packages during dependency installation. These were development-only integrations; the standalone site build and local development workflow use the repository's own CRACO configuration.


## Admin session storage

Admin bearer tokens are never stored in plaintext in MongoDB. The backend stores only SHA-256 hashes, checks the expiry timestamp on every authenticated request, and uses a MongoDB TTL index to clean up expired session records. Configure database access controls and backups as part of the production setup.
