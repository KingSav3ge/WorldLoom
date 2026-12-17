# Note for Emergent: the Windows app's side of "Link this computer"

17 December 2026. Batch 4, task Q. This is the local-app patch promised in
`EMERGENT_WORK_ORDER_BATCH_3.md`, step B4. It is built and tested against a stand-in server that
follows the B4 calls exactly as proposed. It stays switched off until your account server exists.

## What the Windows app will send you

| Call | From the app | What it expects back |
| --- | --- | --- |
| `POST /api/devices/link/start` | `{"device_name": "<Windows computer name, up to 64 characters>", "app_edition": "4.1.0"}` | 200 with `{device_code, user_code, verify_url, expires_in, interval}` |
| `POST /api/devices/link/poll` | `{"device_code": "..."}` | `{"status": "pending"}`, `{"status": "refused"}`, `{"status": "expired"}` (a bare JSON word is also accepted), or 200 with `{"device_token": "...", "account": {"user_id": "...", "name": "..."}}` |
| `GET /api/devices/me` | header `Authorization: Bearer <device_token>` | 200 (optionally `{"linked": true, "account": {"name": "..."}}`) while the link stands; 401, 403, 404 or 410, or `{"linked": false}`, once it is unlinked |

## Limits the app enforces, so please stay inside them

- `verify_url` must be on the same `https://` address as the account server itself (same host and
  port). Anything else is refused and never shown or opened.
- `user_code`: 3 to 24 letters, digits, spaces or hyphens. `device_code`: 8 to 512 printable
  characters. `device_token`: 20 to 4096 printable characters, no spaces.
- `expires_in`: 30 to 3600 seconds. `interval`: 1 to 60 seconds. The app never polls faster.
- Replies are JSON, at most 64 KB. The app follows no redirects on these calls, so that the device
  token can never be carried to another address.
- `account.name` is the only account detail the app keeps or shows. `user_id` is not stored.
- The app checks `/api/devices/me` at most once every 24 hours while it is online. If the server
  cannot be reached, or answers with a fault (5xx), the computer stays linked.

Tell us if you change a name, a field or a status word, and we will change the app to match.

## Switching it on

One settings file on the player's computer names your server address
(`WorldWard/LINK_SETUP.md` in the patch has the details). No key or secret goes in it. Until that
file exists the app sends you nothing.
