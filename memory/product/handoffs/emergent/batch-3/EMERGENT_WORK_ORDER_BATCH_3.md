# Work order for Emergent: batch 3 (edition 4.1)

17 December 2026. From the engine side, for Ian to hand over. Two additions: Household and People
on the phone, and one sign-in everywhere. Part A can start now. Part B can start too: only step B5 waits, on engine-side work
(see `ONE_SIGN_IN_PLAN.md` in this folder), except step B1, which is needed whatever he picks.

Standing rules, unchanged: the app decides nothing and works nothing out. It shows the engine's
values word for word. No AI on these screens. No secrets in the repository. The engine's promises
are in `docs/engine/APP_CONTRACT.md` of `KingSav3ge/Fulcrum-Engine`.

## Part A. Household and People on the phone

### A0. First, two things the phone screens depend on

1. **Bring the embedded engine up to 4.0.** The `Emergent` branch still carries 3.5.9.9 (checked at
   tip `1d4dc5a`). The people data with standing numbers and clock times is in 4.0 (WorldLoom main
   `5c79bab`, files say `4.0.0`). Use the normal refresh path.
2. **Start new Rise games with the clock** (already asked in the batch 1 work order): send
   `"clock_profile": "clock-1"` in the setup choices when the game is created. Without it every
   time of day on these screens is empty, and a game can never gain a clock later.

### A1. Where the data comes from

Both data sets already arrive in the reply the phone fetches for the Play screen,
`GET /api/ww/campaigns/{cid}`. No new engine call is needed.

| Screen | Field in the reply | Data set | Size after one game day |
| --- | --- | --- | --- |
| Household | `household` (the same as `view.settlement.household`) | `fulcrum-household-1` | about 5 KB |
| People | `view.people` | `fulcrum-people-1` | about 16 KB |

- Use the engine's `view.people` for the People screen, on the phone **and on the web**. The web
  app's own list (`backend/people.py`, built before the engine published people data) should be
  retired in favour of it, so both apps show the same thing. The engine's version has what the
  web list could not: when each thing was said, what is owed between you, and the standing number.
- Load with the Play screen and on pull-to-refresh. Do not poll: players may be on a phone hotspot.
- The stores (grain, timber, seed), camp, work in progress and latest provision still come from
  `view.settlement`, as on the web Household tab. In 4.1 the sheet itself also says what the
  household holds, in a new field `stores` (`stores.items[]` with `text` ready to show, what is set
  aside and why, and `stores.carried[]`), with `sections.stores`, `sections.age` and `sections.job`
  carrying the note to show when a part is empty. Details: `EMERGENT_NOTE_STORES_AND_PACK.md` in
  this folder. Show `stores` when it is present and fall back to `view.settlement` when it is not.

### A2. Layout

Play gets three parts, as on the web: **Story**, **Household**, **People**. On a phone a row of
three segments under the header is suggested; the story feed must stay alive underneath (reading
aloud and narration keep going), as on the web. Follow `mobile/notes/design_guidelines.json`. Ian's
standing wish: made for a phone, not a shrunken web page.

### A3. Household screen: what to show

From `household`:

- **People of the household** (`members[]`): `name`, a "You" mark where `player` is true, whether
  they are with you (`here`), and `needs` when it is not null: hungry, tired, soaked (with
  `soaked_seconds_left` as a length of time), and work since rest against the limit
  (`work_seconds_since_rest` of `work_seconds_limit`, shown as hours and minutes, never as seconds).
  `needs` is null for someone who is not with you: say "Not with you", not "fine".
- **What is owed** (`ledger.debts[]`): to whom (`to_name`), what kind (`kind_text`), what it was
  for (`for.quantity`, `for.unit`, `for.material`), work done against work owed (`done_seconds` of
  `owed_seconds`, as hours and minutes), `status_text`, since when (`since_clock`) and by when
  (`due_clock`, often null: show nothing).
- **Goods in and out** (`ledger.entries[]`, newest last; `ledger.entries_total` says how many there
  are in all): time (`at_clock`), `direction_text`, `quantity`, `unit`, `material`, with whom
  (`with_name`), and `why` when it is not null.
- **Health, skills, animals**: each has `sections.<name>`. When `available` is false, show its
  `note` in the engine's words. Do not show an empty list. The first Rise has none of the three.
- **Coin** (`ledger.money`): null in the first Rise. Show nothing, and show `sections.ledger.note`,
  which says debts are owed in work.
- A game with no sheet (`household` is null, as in 1415 today): say the engine publishes no
  household sheet for this game, as the web tab does.

### A4. People screen: what to show

From `view.people`:

- **List** (`people[]`, already in order of first meeting): `name`, `role` when not null, a
  "Household" mark where `in_household`, "Here" where `here` is true, first met
  (`first_met_how_text` and `first_met_clock`), and the standing (`relationship.standing` with
  `relationship.label`) when `relationship` is not null.
- **One person**:
  - Standing: the number, the label, and each event that changed it (`relationship.events[]`:
    `event_text`, `change` with its sign, `standing_after`, `at_clock`). Show
    `sections.relationship.note` once; it says the number is shown only and decides nothing. When
    `relationship` is null, say "Not recorded".
  - What you know (`known[]`, `known_total`): the `text` word for word, marked by `source`
    (told, seen, reported) and `kind` (words, a deed, a record), with `at_clock`. `times` above 1
    means the same thing was repeated: show "×3, last at" with `last_at_clock`.
  - What you said to them (`said_to[]`): `text` and `at_clock`.
  - Between you (`obligations[]`): `kind_text`, `direction_text`, `status_text`, an "open" mark from
    `open`, `since_clock`, `due_clock`. A grant also has `site`, `rights_text[]` and
    `suspended_rights_text[]`. A debt has the same work fields as in the Household ledger.
- **Empty and unavailable**: use `sections.known`, `sections.obligations` and
  `sections.relationship` the same way as the household sections. In a 1415 game there are fewer
  records, `here` is null (show nothing) and `relationship` is null.
- The player's own character is not in the list. Household members are, from the start.

### A5. Words and times

- **Words.** The fields ending in `_text` (`kind_text`, `status_text`, `direction_text`,
  `rights_text`, `suspended_rights_text`, `event_text`, `first_met_how_text`) are new in 4.1:
  Fulcrum-Engine branch `claude/project-thread-9o5386`, in release with batch 3. Until the
  embedded engine has them, fall back to the code with its underscores turned to spaces, exactly as
  the web Household tab does today. Never show an id (`elin`, `founder`, `oren-home`): use the
  `name`, `to_name`, `with_name`, `from_name` fields.
- **Times.** Every dated entry has a clock stamp beside it (`at_clock`, `since_clock`, and so on):
  `day` (0 is the first day), `text` ("07:05") and `part` (morning, afternoon, evening, night).
  Show "Day 1, 07:05". When the stamp is null the game has no clock: show nothing.
- **Null** always means "no value": show nothing or a dash, never a zero.

### A6. Done when

- On a phone 360 points wide, a three-day Rise game started with the clock shows both screens with
  no cut-off text, no ids, no underscores and no bare seconds.
- A 1415 game shows People with its fewer records and the plain "no household sheet" message.
- A game from before 4.0 opens without errors, with empty times.
- Pull-to-refresh updates both screens; nothing polls.
- The web People tab reads `view.people` and matches the phone.
- Losing the connection shows the existing "No reply from the server" message and a retry.

## Part B. One sign-in ("SignT!de")

Ian's names, 16 December 2026: the shared sign-in is called **SignT!de** wherever a player sees it
(buttons, the account page, emails), and the studio's name is now written **T!DEMarch Studios**.

Read `ONE_SIGN_IN_PLAN.md` first. Summary of the work, in order:

- **B1 (start now). Close the gaps on the account server**, for web and phone: forgot-password by
  email; confirm the email address at sign-up; sign out everywhere; a list of signed-in devices;
  delete my account; download my data; a longer shortest password (10 characters proposed, Ian to
  approve). The web already has a place reserved for the forgot-password link.
- **B2 (start now).** Ian chose the ways to sign in on 16 December 2026: email and password with a
  forgot-password link, and Google. Make them the same on web and phone: the phone gains the Google
  button.
- **B3. Studio site.** Sign in against the same account server; one sign-in covers both sites when
  they share a web address family (Ian will give the two addresses). Join a waitlist entry to the
  account with the same confirmed email and show the Weaver Pass on the account page. Replace the
  shared admin password with an admin role on an account.
- **B4 (start after B1). Windows app: link once, then offline** (Ian's choice, 16 December 2026).
  The first start needs internet and an account; after that the app plays offline. "Link this
  computer": the app shows a short code and opens the browser at the account page; the player
  signs in there and approves; the app keeps a key for that computer only, in Windows' protected
  store; the account page lists linked computers with "unlink". The game never asks for a
  password. Your side is the account server. Proposed calls, for you to adjust and tell us:
  - `POST /api/devices/link/start` (no sign-in): body `{device_name, app_edition}`; reply
    `{device_code, user_code, verify_url, expires_in, interval}`. The user code is short and typed
    or shown on the approval page; it expires in about 10 minutes.
  - An approval page at `verify_url` for a signed-in player: shows the computer's name and the code,
    with Approve and Refuse.
  - `POST /api/devices/link/poll` (no sign-in): body `{device_code}`; reply `pending`, `refused`,
    `expired`, or `{device_token, account: {user_id, name}}` once approved. One use only.
  - `GET /api/devices/me` with the device token: says whether the link still stands, so an unlinked
    computer finds out the next time it is online.
  - `GET /api/devices` and `DELETE /api/devices/{id}` for the signed-in player's account page.
  - Device tokens are long random values stored scrambled on the server, one per computer, never a
    password and never the web sign-in token. Limit attempts on the code.
  The change in the local Windows app (asking for the link at first start, keeping the key,
  checking when online) comes from the engine side as a patch, built against these calls. Tell us
  if you change a name or a field.
- **B5 (later batch, do not start).** Games follow the account. Ian's rule of 16 December 2026: a
  "Sync now" button and a per-device auto-sync setting; devices that are offline, off or have the
  setting off are left alone; when two copies differ the most recently saved one wins and the
  player is offered the other as a second save. It needs engine-side work first (a safe way to
  carry a saved game, and to tell two copies of one game apart). A work order will follow.

Safety rules are listed in the plan. The short form: no secrets in the repository, a confirmed
email before anything is joined to an account, and unlinking takes effect at once.

## What the engine side still owes you

- The 4.1 release with the `_text` fields and the household's holdings on the sheet.
- The local-app patch for "Link this computer", built against the calls in B4.
