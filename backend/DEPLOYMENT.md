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
- Use a single backend worker if relying on the current in-memory admin session store. Sessions expire after the configured TTL and are revoked on logout, but are not shared across workers and are invalidated by process restart. For multi-worker or horizontally scaled deployment, move sessions to a shared store before launch.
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


## Devlog email preferences

- Devlog emails are sent only to waitlist entries with `devlog_updates: true`. New registrations default to opted out; visitors must actively select the optional email-updates checkbox.
- Existing waitlist entries are not automatically opted in. They must explicitly opt in before receiving devlog mailouts.
- Each mailout includes a single-use unsubscribe link. The backend stores only a SHA-256 hash of its random token; the token is revoked after use.
- Configure `SITE_URL` to the canonical HTTPS website origin so unsubscribe links resolve correctly.
- Do not run a devlog mailout until the live privacy notice accurately describes the optional updates and retention practices.
