# S!gnT!de (step 1: core)

Shared sign-in for the WorldLoom web app, mobile app, Windows app and the
T!DEMarch Studios site. This step hardens the existing `/api/auth/*` routes and adds
`/api/signtide/*`. The existing routes keep their request and response shapes.

## What changed
- Passwords are hashed with argon2id. Legacy bcrypt hashes still verify and are
  re-hashed the next time the user signs in.
- New passwords (sign-up and reset) follow Ian's rule of 17 December 2026: at least 10 characters
  with a number and a symbol, or at least 8 with two numbers and two symbols. A symbol is anything
  that is not a letter, a digit or a space. Existing passwords keep working.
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
| `JWT_SECRET` | Signs access tokens (HS256) while no signing key is set, and still checks older tokens afterwards. Also used for unsubscribe links. |
| `SIGNTIDE_SIGNING_KEY` | EC P-256 private key in PEM (a one-line value with `\n` is accepted). When set, access tokens are signed ES256 and the public key is published at `/api/signtide/jwks.json`. Make one with `openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256`. |
| `SIGNTIDE_ISSUER` | Optional `iss` claim for access tokens, for example the account server's address. |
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

## Sign-ins on the account
| Route | Notes |
| --- | --- |
| `GET /api/signtide/sessions` | The account's live sign-ins: client, device text, dates, and which one is this browser. No token. |
| `POST /api/signtide/signout-everywhere` | Ends every sign-in, this one included. |

Signing out everywhere, and a password reset, raise the account's `token_version`. Access tokens
carry the version they were issued under (`ver`), so tokens already handed out stop working at
once, not when they expire. Tokens issued before this change count as version 0.

## Your data and deleting the account
| Route | Notes |
| --- | --- |
| `GET /api/signtide/account/export` | A JSON file of what this server holds for the account: details, sign-ins, linked computers, games, story results (first 5,000), purchases, gifts bought, wishlist, shares, follows, file records, emails sent (subject and date, not the body). No password hash or token. |
| `POST /api/signtide/account/delete` | `{password}`, or `{confirm_email}` for an account with no password (Google). |

Deleting follows the app's no-hard-delete rule. The account record is replaced by a stub
(`email: "deleted:<user_id>"`, name "Deleted player", `deleted_at`), so the address can be used
for a new account. Every sign-in ends at once, computers are unlinked, shares are closed, games
are marked deleted, and the address and body are wiped from the email log. Kept: orders, payments,
plans and gifts (they carry the account id only).

Deletion is refused (409) for the admin account, for an account with a creator payout record,
and while a Stripe plan is still renewing.

Not done by this call, and worth knowing before public sign-ups:
- The engine's saved-game files stay on the host (the app's own "delete forever" leaves them too).
- The Stripe customer record stays at Stripe. Remove it in the Stripe dashboard on request.
- Pictures and clips already in object storage are not removed.

## Checking a token from another service
Once `SIGNTIDE_SIGNING_KEY` is set, another backend (the studio site) can check an access token
with the published key alone: fetch `/api/signtide/jwks.json`, pick the key whose `kid` matches
the token's header, verify ES256, and check `exp` (and `iss` if set). The token does not show
whether the account has since signed out everywhere; for that, ask `/api/auth/me` with it.
Setting the key signs nobody out. There is one signing key at a time: to replace it, expect
ES256 tokens issued under the old key to stop working (players are refreshed or sign in again).

## Link this computer (Windows app)
The account server's side of `WorldWard/device_link.py` on `main`, built to the calls and limits in
`handoffs/emergent/batch-4/EMERGENT_NOTE_LINK_THIS_COMPUTER.md`.

| Route | Who | Notes |
| --- | --- | --- |
| `POST /api/devices/link/start` | the app | `{device_name, app_edition}` → `{device_code, user_code, verify_url, expires_in: 600, interval: 5}`. 503 until `SIGNTIDE_PUBLIC_URL` is set. |
| `POST /api/devices/link/poll` | the app | `{device_code}` → `{status: pending\|refused\|expired}`, or once only `{device_token, account: {user_id, name}}` |
| `GET /api/devices/me` | the app, `Authorization: Bearer <device token>` | `{linked: true, account: {name}}`, or 401 once unlinked |
| `GET /api/devices/link/{user_code}` | signed-in player | The computer's name, for the approval page (`/link?code=…` in the web app) |
| `POST /api/devices/link/approve`, `/refuse` | signed-in player | `{user_code}` |
| `GET /api/devices`, `DELETE /api/devices/{device_id}` | signed-in player | List and unlink; unlinking takes effect at once |

- `verify_url` is built from `SIGNTIDE_PUBLIC_URL`, which must be the same address the Windows app
  is given as its `server`, or the app refuses to show it.
- The device token only answers `/api/devices/me`. It is not a sign-in and opens no account data.
  Only digests of the device code and device token are stored.
- An account may try 10 wrong codes per 10 minutes. One network address may start 10 links per
  10 minutes (the address is the last `X-Forwarded-For` entry, which the nearest proxy adds).
- Signing out everywhere and a password reset leave computers linked; unlink them on the Settings page.

## Tests
`python -m pytest -n 0 tests/test_signtide_core.py tests/test_signtide_devices.py tests/test_signtide_http.py tests/test_signtide_keys.py tests/test_signtide_account.py`
uses an in-memory Mongo (`mongomock-motor`) and needs no server.
