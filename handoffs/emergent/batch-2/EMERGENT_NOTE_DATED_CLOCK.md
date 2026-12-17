# Note for Emergent: the clock in dated starts (1415 and the others)

14 December 2026. Engine branch `claude/project-thread-2yjy2i` of KingSav3ge/Fulcrum-Engine (batch 2, task I).
Full description: `docs/engine/RISE_WORLD_API.md`, "The 24-hour clock", and `docs/engine/APP_CONTRACT.md`.

## To turn it on

When a dated game is created, add `"clock_profile": "clock-2"` to the `character` object, beside
`opening_id`. Example: `{"kind": "new", "name": "...", "species": "human", "opening_id": "quay-delivery-v1",
"clock_profile": "clock-2"}`. No host change is needed: the host already passes `character` to the engine.
A game created without it is exactly as before. A game cannot gain the clock later.

`clock-1` stays the first Rise's profile. Each kind of game refuses the other's profile.

## What to show

- Time now: `clock.of_game(state)` (the host can pass it on beside the scene). Same form as in Rise:
  `text` "HH:MM", `text_seconds`, `part`, `day`.
- After each scene action: `outcome.clock` (when it ended), `outcome.began_clock` (when it began) and
  `outcome.elapsed_seconds` (how long it took).
- After speech: `elapsed_seconds`, `duration_seconds`, `clock`, as in Rise. Talking takes 2 seconds a word.
- People tab: entries now carry `at_clock` and `first_met_clock`.
- Before the game is created: each entry of `playable_openings` has `clock_profiles["clock-2"]` with
  `opens_at` and `action_seconds`. If the clock is on, show these lengths, not `durations`.

## The rules are Ian's

Ian adopted the action sizes and the 06:00 opening hour on 14 December 2026. A later change would be a new
profile name; read the lengths from the game, never hard-code them.
