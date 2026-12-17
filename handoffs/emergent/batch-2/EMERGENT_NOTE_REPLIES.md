# Note for Emergent: prewritten replies from Elin and Oren

15 December 2026. Engine branch `claude/project-thread-kw3tsb` of Fulcrum-Engine, for edition 4.1.

Ian's rule: for now, the prewritten responses speak for Oren and Elin. No AI speaks for them. He chose
all three kinds of reply together: they show they heard you, they answer by topic, and they say what to ask.

What the app does:

1. When a first Rise game is created, send `"reply_profile": "rise-replies-2"` in the setup choices,
   beside `"clock_profile": "clock-1"`. A game created without it never gets replies.
2. After the player speaks to Elin or Oren, the result carries
   `reply: {speaker, speaker_name, text, receipt_id, profile, parts[]}`. Show `text` under the player's
   own words, labelled with `speaker_name`.
3. `parts[]` lets you style the pieces if you wish: `heard` (always), `topic` (the person's own words on
   grant, food, footpath, work, moving or repair) and `pointer` (a hint at what to ask them next).
4. Nothing else is needed: the same words are already in the receipts (id `reply:<request id>`, with
   speaker lines and a clock stamp), so the Timeline shows them.

A reply is words only. It never grants, lends or agrees to anything; those still come from the listed
actions. Details: `docs/engine/RISE_WORLD_API.md`, "Prewritten replies".
