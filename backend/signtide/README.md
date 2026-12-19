# S!gnT!de (step 1: core)

Shared sign-in for the WorldLoom web app, mobile app, Windows app and the
T!DEMarch Studios site. This step hardens the existing `/api/auth/*` routes and adds
`/api/signtide/*`. The existing routes keep their request and response shapes.

## What changed
- Passwords are hashed with argon2id. Legacy bcrypt hashes still verify and are
  re-hashed the next time the user signs in. The minimum length is 8 and the maximum is 256.
- Email verification: registering sends a single-use link valid for 24 hours. Users carry
  `email_verified_at`, and `/auth/me` reports `email_verified`.
- Password reset: a single-use link valid for 30 minutes. A successful reset ends every session.
- Refresh sessions: `/auth/login` and `/auth/register` also open a rotating refresh session.
  Web and studio clients get it in the httpOnly `signtide_refresh` cookie (path `/api/signtide`).
  Mobile and Windows clients send `X-SignTide-Client: mobile|windows` and get `refresh_token` in the body.
  Each refresh returns a new token. Replaying an old token revokes the whole session family.
  Only SHA-256 digests of tokens are stored.

## Routes
| Route | Body | Notes |
| --- | --- | --- |
| `POST /api/signtide/token/refresh` | `{refresh_token?}` | With a body token: returns `{token, refresh_token, user}`. With the cookie: sets both cookies and returns `{user}` |
| `POST /api/signtide/signout` | `{refresh_token?}` | Revokes the session family |
| `POST /api/signtide/email/verify` | `{token}` | |
| `POST /api/signtide/email/resend` | `{email}` | Always `{ok:true}` |
| `POST /api/signtide/password/forgot` | `{email}` | Always `{ok:true}` |
| `POST /api/signtide/password/reset` | `{token,new_password}` | |

## Environment (never committed)
| Variable | Purpose |
| --- | --- |
| `JWT_SECRET` | Access-token signing key. Already required; moves to asymmetric keys and JWKS in a later step. |
| `SIGNTIDE_PUBLIC_URL` | Base address for emailed links (`/verify`, `/reset`). If unset, no link email is sent. It is never taken from request headers. |
| `SIGNTIDE_REQUIRE_VERIFIED` | `1` blocks password sign-in until the email is confirmed. Defaults to `0` until the web and mobile clients have verify screens. |
| `SIGNTIDE_REFRESH_DAYS` | Refresh session lifetime (default 30). |
| `SIGNTIDE_ACCESS_MINUTES` | Access-token lifetime (default 10080, seven days). Set to `15` once every client refreshes silently; the web app does, the phone app does not yet. |

## Web app
The web app keeps no token in page storage. It relies on the httpOnly cookies, calls
`/api/signtide/token/refresh` once when a request answers 401, and has `/verify` and `/reset`
pages for the emailed links. Link emails are limited to one per purpose per minute.
Google sign-in still goes through Emergent's hosted service (Ian, 19 December 2026:
"proxy for now, own later").

Before setting `SIGNTIDE_REQUIRE_VERIFIED=1`: set `SIGNTIDE_PUBLIC_URL` to the web app's
address and confirm a verification email arrives. Accounts made before this change are
unconfirmed; they are asked to confirm at their next sign-in and can have the link sent again there.

## Tests
`python -m pytest -n 0 tests/test_signtide_core.py` uses an in-memory Mongo
(`mongomock-motor`) and needs no server.
