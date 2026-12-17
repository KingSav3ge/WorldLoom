# Note for Emergent: a saved game follows the account (batch 4 task O)

17 December 2026. Engine branch `claude/project-thread-u4dbct` of Fulcrum-Engine, for edition 4.1.
Full description: `docs/engine/RISE_WORLD_API.md`, "A saved game between devices", and
`docs/engine/APP_CONTRACT.md` (`fulcrum-carry-1`).

## Ian's rule (16 December 2026)

Devices sync when the player presses "Sync now", or by an auto-sync setting on that device. A device that
is offline, switched off, or has auto-sync off is left alone. When two devices hold different copies of
one game, the copy with the latest real date and time of its last save becomes the game, and the player is
offered the other copy as a second save, to follow that path another time.

## What the engine now does (module `save_carry.py`)

- Gives every game an identity card (`new_identity`), and stamps it at each save (`stamp`).
- Packs a saved game and its card into one checked file (`pack`), and checks and opens it (`unpack`,
  `inspect`). A damaged or foreign file is refused with a sentence for the player; nothing is taken from it.
- Tells two copies apart (`compare`): the same, one played further, two different paths, or different
  games; says which to take and whether to offer the other as a second save.
- Makes the card for a second save (`second_save`), and says when a playthrough is at its limit.

The engine uses no account, no network and no secret. It never reads inside the save.

## What is yours to build

1. Keep the identity card with each game, whole, exactly as the engine returns it. Call `new_identity` when
   a game is created (and once for each existing game), `stamp` at every save.
2. Server: store one packed file per game per account, with its card readable beside it. Only the signed-in
   owner may send or fetch it. The file's check finds damage; it does not prove who sent it.
3. "Sync now" and the per-device auto-sync setting (off until the player turns it on).
4. On sync, for each game: `inspect` the server's file, `compare(mine, theirs)`, then do what it says:
   - `take: "theirs"`: `unpack`, replace the local copy, keep the card from `received`.
   - `take: "mine"`: `pack` the local copy and send it.
   - `offer_second_save: true`: before replacing, ask the player whether to keep the other copy as a second
     save. On yes, store it under the card from `second_save(card, how many this playthrough already has)`.
     If that returns nothing, the playthrough is at its limit: ask which second save to replace, or to let
     this copy go.
   - Show `reason` to the player as it is. Do not work out a winner in the app.
5. A refused file: show `text`, keep the local copy untouched, log `detail`.

## Second saves: up to 3 (Ian, 16 December 2026)

One playthrough may keep up to 3 second saves. The number is in the engine's `data/save_carry.json`; the
app should read the answer from `second_save`, never hold its own copy of the number.
