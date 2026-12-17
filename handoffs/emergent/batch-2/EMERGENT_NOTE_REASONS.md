# Note for Emergent: the "Why did that happen?" panel (batch 2, edition 4.1)

14 December 2026. Engine branch `claude/project-thread-9581lx` of `KingSav3ge/Fulcrum-Engine`. Not released yet.

## What the engine now gives

For every result the player sees in the first Rise, the reason the engine recorded when it decided it.
The full field list and promises are in `docs/engine/APP_CONTRACT.md` under "Reasons"
(`fulcrum-reasons-1`); an example is in `docs/engine/RISE_WORLD_API.md` under "Why did that happen?".

With the host patch `host-reasons.patch` in this folder (5 lines in `WorldWard/gameplay_views.py`, the
same place as the People data), the game view carries `view.reasons`:

- `results[]`, oldest first. Match an entry to what is on screen by `result_id`: it is the receipt's id,
  or `conversation:<request id>` for something said.
- Each entry: `decided_by` (`kind`: `you`, `rule` or `character`, with `name` when a character decided),
  `because[]` (plain sentences, in order), `chance` (`text`, one sentence, or null), `recorded`, `note`.

## What to build

1. A "Why?" control on each result in the story and the Timeline. Tapping it opens a small panel.
2. In the panel: a heading from `decided_by` ("Your choice", "The rules of this campaign", or
   "Steward Elin decided"), then the `because` sentences as a short list, then `chance.text` when it is
   not null.
3. When `recorded` is false, show `note` as it is. Never show an empty panel, and never write a reason
   in the app or ask AI for one.
4. A refused action: the engine now carries the reason with the refusal (`.why` on the error the engine
   raises, one entry of the same shape). The host needs a few lines to pass it out with its
   "action unavailable" answer; ask for that patch when you start this.

## Rules

- Show the engine's sentences as they are. Do not reword them, and do not work out odds in the app.
- The designer chose words only for chance (14 December 2026). The engine sends the
  right sentence, so show `chance.text` and nothing else about chance. A
  living-duchy command's `result` holds exact odds and draws: do not show those.
- The first Rise has no chance in it, and every entry there says so.
