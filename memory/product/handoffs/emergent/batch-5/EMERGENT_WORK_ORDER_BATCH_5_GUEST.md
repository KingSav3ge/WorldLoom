# Work order for Emergent: batch 5, try before you sign up (edition 4.2)

17 December 2026. From the engine side, for Ian to hand over. One addition: a guest can start a first
Rise with no account, and the game moves into the account when they sign up or sign in. Read
`TRY_BEFORE_YOU_SIGN_UP_PLAN.md` in this folder first.

Standing rules, unchanged: the app decides nothing about the game and works nothing out. It shows the
engine's values word for word. No secrets in the repository. The engine's promises are in
`docs/engine/APP_CONTRACT.md` of `KingSav3ge/Fulcrum-Engine`. The engine is not changed by this work
and no engine call is added: a saved game holds nothing about who owns it or whether they are a guest.

Depends on: the embedded engine at 4.1 or later (the saved-game carrying `fulcrum-carry-1` is in 4.1;
the `Emergent` branch was still at 3.5.9.9 on 13 December), and batch 3 step B1 (confirm the email
address) for step G4.

Scope: web app, phone app and the studio site's button. Not the Windows app (Ian chose "link once,
then offline" for it on 16 December 2026).

Names below are proposals; adjust and tell us.

## Settings (one table, read at run time)

Ian's choices are values, not code. Keep them in one settings table so a later change is a value and
not a rebuild.

| Setting | Value | Whose |
| --- | --- | --- |
| `guest_play_limit_days` | **3** (whole game days; empty would mean no limit). Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 2 of 4, "To the end of game day 3"). The engine counts the first day as 0, so a guest plays days 0, 1 and 2, which the player sees as days 1 to 3 | Ian |
| `guest_ai_turns` | **20** (a one-off number for each guest, never refilled; 0 would mean none). Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 2 of 3, "20 AI turns, once") | Ian |
| `guest_keep_days` | **30** (real days since the game was last played). Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 3 of 3, "30 days") | Ian |
| `guest_passes_per_hour_per_address` | 3 | Claude's number, for Ian's review |
| `guest_passes_per_day_per_address` | 10 | Claude's number, for Ian's review |
| `guest_games_at_once` | 1 | Claude's assumption |

## G1. Guest pass and guest record

- `POST /api/auth/guest`: makes a row in `users` with `role: "guest"`, a fresh `user_id`, no email,
  no name, no password, `created_at`, `last_played_at`. Returns a guest pass in the same form as the
  ordinary sign-in token (`type: "guest"` inside it), so `get_current_user` resolves it and every
  existing game call keeps working unchanged.
- The pass lasts `guest_keep_days` and is renewed each time the guest plays. That is 30 days (Ian's choice).
- Refuse with a plain sentence when the address is over the two rate settings.
- `GET /api/auth/me` returns `role: "guest"` so the apps know which screens to show.

## G2. What a guest may call

Allow for `role: "guest"`:

- `POST /api/ww/rise/preview` and `POST /api/ww/rise/create`, for the first Rise template only, and
  only while the guest has fewer than `guest_games_at_once` games. Send the same setup choices a
  signed-in player gets on 4.1 (clock `clock-1`, the needs, replies and wording profiles): the limit
  in G3 reads the clock, and a game started without the clock can never gain one.
- `GET /api/ww/campaigns`, `GET /api/ww/campaigns/{cid}`, the engine calls
  `/campaigns/{cid}/engine/{family}/{op}`, results, chronicle.

Refuse for a guest, with the sentence "Sign up to use this. Your game comes with you." and nothing
changed: the dated starts and the living-duchy Rise, paint, portrait, animate, sharing and following
stories, the store and anything in `commerce.py` and `payments.py`, sync and second saves, creator
pages. `narrate` and `suggest` follow `guest_ai_turns` (G3).

The simplest safe way: one check at the top of each refused route (or one dependency,
`require_account`), so a new route is closed to guests unless someone opens it on purpose.

## G3. The limit and AI for guests (settled: to the end of game day 3; 20 AI turns, once)

- **The play limit.** Before passing a guest's `prepare` or `execute` to the engine, read the game's
  clock from the view (`view.clock.day`, where 0 is the first day; `fulcrum-clock-1`). If
  `guest_play_limit_days` is set and `view.clock.day >= guest_play_limit_days`, do not call the engine.
  Reply with status 402 and
  `{"guest_limit": true, "text": "This is as far as a guest can play. Sign up to carry on: your game comes with you."}`.
  Reading the game (`GET`, results, chronicle) always stays open.
- Do not stop an action half-way and do not change the game: the check happens before the engine is
  asked, so the game is whole and continues from the same moment after sign-up.
- Show the limit before it bites: from the start, a quiet line such as "Guest game: playable to the
  end of day 3" using the setting, and the engine's own clock text beside it. Do not work out
  "time left" in the app.
- **AI.** Count a guest's AI turns on the guest record. When `guest_ai_turns` is 0 or used up, do not
  call any AI service for a guest; the game plays on with the engine's own reader and words (the
  batch 5 work order for "play on when AI turns run out" describes what to show). A guest's turns
  are never taken from, or added to, an account's monthly allowance.

## G4. Sign up: the guest becomes the account

When a guest registers (email and password, or Google) with an email that has no account:

1. Update the guest's own `users` row in place: set the email, the password hash or Google link,
   `role: "player"`. Keep the `user_id`. The game does not move, because its owner never changes.
2. Give the game its saved-game identity card if it has none: `save_carry.new_identity(device=...)`,
   then `save_carry.stamp(card, parts)`. Keep the card whole beside the game, as in the batch 4 note
   `EMERGENT_NOTE_SAVED_GAME_SYNC.md` (step 1 there). From here the game syncs like any other.
3. Cancel the guest pass and issue an ordinary sign-in.
4. The confirm-your-email step from batch 3 (B1) applies as for any new account. The game stays
   playable while the email waits to be confirmed; the limit is lifted at sign-up.

## G5. Sign in to an existing account: the game moves over

When a guest signs in to an account that already exists (after that sign-in has fully succeeded):

1. For the guest's game, make sure it has a stamped identity card (as G4 step 2).
2. `blob = save_carry.pack(parts, card, name=..., kind="rise", edition=...)`.
3. `info = save_carry.inspect(blob)`. For each game the account already holds that has a card, call
   `save_carry.compare(account_card, info["identity"])`:
   - `relation: "same"` for any of them: this game is already in the account (a repeated request).
     Do nothing more for it.
   - `different-games` for all of them (the expected answer): go on.
   - Anything else: treat it exactly as a sync arrival under the batch 4 note, step 4.
4. `parts, manifest = save_carry.unpack(blob)`; store the game under the account's `user_id` with the
   card from `save_carry.received(info["identity"], device=...)`. Move the game's results and
   chronicle rows with it. A `CarryError` means nothing is moved: show its `text`, keep the guest
   game as it was, log `detail`.
5. Only after step 4 has succeeded: delete the guest record and cancel the guest pass.
6. Tell the player in one line: "Your guest game is now in your account."

Do steps 4 and 5 so that a failure half-way leaves either the guest game or the account game, never
neither. A repeat of the whole request must be harmless (step 3 guarantees no second copy).

If the account is one whose plan limits how many games it may hold, the guest game is still taken:
never lose a game at this step.

## G6. Unclaimed guest games (settled: kept 30 days)

A daily job: for each `role: "guest"` record whose `last_played_at` is older than `guest_keep_days`,
delete its games for good (the same path as "delete forever") and then the record. On the "Try it
now" screen and in the guest game's menu, say plainly: "A guest game is kept for N days after you
last play. Sign up to keep it."

## G7. Screens

- **Web and phone, signed-out start screen:** a "Try it now" button beside "Sign in" and "Sign up".
  One line under it: "No account needed. A guest game lives on this device's pass: sign up to keep it."
- **While a guest:** a small "Guest" mark in the header with a "Sign up to keep your game" button.
  Only the first Rise is offered; other starts show as "with an account".
- **At the limit:** the sentence from G3, the story so far still readable, and the sign-up button.
- **Studio site:** a "Try it now" button that opens the web app's guest start. Nothing else on the
  site changes.
- Guests may be on a phone hotspot: no extra polling for any of this.

## Checks to hand back

1. A guest starts a first Rise, plays, closes the browser, comes back within the pass's life and is
   in the same game.
2. A guest signs up: same game, same moment, same clock reading; the game now has an identity card.
3. A guest signs in to an account with two games: the account then has three; the two are unchanged.
4. Step 3 sent twice: still three games.
5. A damaged packed file in G5 (flip one byte in a test): nothing moves, the guest game still plays.
6. A guest at the limit cannot act, can read, and can act again straight after signing up.
7. A guest pass cannot open any account's game, and cannot call any refused route.
8. A guest's 21st AI turn makes no call to any AI service, and the game plays on. With `guest_ai_turns` set to 0 in a test, a full guest session makes no AI call at all.
9. An unclaimed guest game is gone after `guest_keep_days`, and the record with it.

## Ian's answers

All three cards are answered.

- Card 1, how long a guest may play: **to the end of game day 3.** Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 2 of 4, "To the end of game day 3"). The game pauses when the engine's clock reaches the fourth day; nothing is lost and signing up lifts the limit.
- Card 2, AI for guests: **20 AI turns, once.** Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 2 of 3, "20 AI turns, once"). Each guest gets 20 AI turns in all, never refilled; after that the game plays on without AI. Pictures and video stay held back.
- Card 3, how long an unclaimed guest game is kept: **30 days after it was last played.** Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 3 of 3, "30 days").
