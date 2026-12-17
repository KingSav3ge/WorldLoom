# "Link this computer" (account link for the local app)

Ian's choice, 16 December 2026: **link once, then offline.** The first start needs
internet and an account; after that the app plays offline.

This is **switched off** unless the host is started with a link settings file. With no
settings file nothing changes: no request leaves the computer and no game is held back.

## Switching it on (only once the account server exists)

Set the Windows user variable `WORLDLOOM_LINK_CONFIG` (or pass `--link-config`) to a
settings file kept outside the game folder and outside the saves folder, for example
`%LOCALAPPDATA%\WorldLoom\link.json`:

```json
{
  "schema_version": 1,
  "enabled": true,
  "server": "https://THE-ACCOUNT-SERVER-ADDRESS",
  "required": true,
  "private_dir": "C:\\Users\\NAME\\AppData\\Local\\WorldLoom\\link"
}
```

- `server` must be an `https://` address with no path. It is the only address the app
  will call, show or open for linking.
- `required`: when true, new games wait until the computer is linked. Saved games
  always open.
- Optional: `open_browser` (default true) and `recheck_hours` (default 24: how often an
  online computer asks whether its link still stands).
- The file holds no key. A file with any unknown field is refused, and a settings file
  that cannot be read holds new games back rather than quietly switching linking off.

## Where things are kept

| What | Where | Ever in a save, a log or a page? |
| --- | --- | --- |
| The link key (the server's device token) | Windows Credential Manager, for this Windows user, on this computer only. On other systems an owner-only file in `private_dir`. | Never |
| The device code of a link in progress | Memory only, gone when the host stops | Never |
| Account display name, computer name, dates | `private_dir\link-state.json` | Shown on the link page only |

## What the app does

1. `POST {server}/api/devices/link/start` with `{device_name, app_edition}`. The computer's
   Windows name is sent so the player can recognise it on the account page; the link page
   says so before the player presses the button.
2. Shows the short code and the account page address (and opens it in the browser).
3. `POST {server}/api/devices/link/poll` with `{device_code}`, no faster than the server's
   `interval`, until `pending` becomes `refused`, `expired` or `{device_token, account}`.
4. When online, at most once per `recheck_hours`: `GET {server}/api/devices/me` with
   `Authorization: Bearer <device token>`. Only a clear answer (401, 403, 404, 410, or
   `{"linked": false}`) unlinks the computer. No answer, or a server fault, changes nothing.

Local pages and calls: `/link`, `GET /api/link/status`, and `POST /api/link/start`,
`check`, `cancel`, `forget`, `recheck_now` (local session required, empty body).

The account never reaches the Engine, a saved game holds nothing about who owns it, and
linking decides no outcome in play.
