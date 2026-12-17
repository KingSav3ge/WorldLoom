# Note for Emergent: plain words in the first Rise (batch 3, task J)

Engine branch `claude/project-thread-qicbut` (Fulcrum-Engine), for the 4.1 release.

**One change in the apps:** when a first Rise is created, send `"wording_profile": "rise-words-1"` in the setup choices, beside `clock_profile` and `reply_profile`. Without it the game reads exactly as before.

With it, no field or shape changes. Only text changes:

- A refused attempt's message now gives the reason (for example "You need to be at the clearing. Nothing changed and no time passed."). Show the message as it is; do not replace it with a general error.
- Results no longer contain counts of seconds or engine wording. Speech is shown as "You say:" followed by the words.
- The action list descriptions are plain. In the engine they come from `settlement_runtime.actions_for(state)`; ids and titles are unchanged. If the host reads `ACTIONS` directly for descriptions, switch to `actions_for(state)`.

Details: `docs/engine/RISE_WORLD_API.md`, "Plain words", and `docs/engine/APP_CONTRACT.md`.
