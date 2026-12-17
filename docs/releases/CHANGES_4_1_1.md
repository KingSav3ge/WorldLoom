# WorldLoom 4.1.1 Pre-Alpha: the T!DEMarch spelling and the Claude connection

A quick follow-up to 4.1. On 16 December 2026 the user was asked whether these
two finished pieces should go into a quick 4.1.1 or wait for 4.2, and answered
"1.1". No game rule changes. Village runs give the same results as 4.1.

## The studio's name is spelled T!DEMarch

- The user's choice of 16 December 2026. Licence, read-me, notices, brand and
  legal documents, the installer's publisher lines and the engine documents now
  use the new spelling. Text only.
- `docs/TIDEMARCH_SPELLING_HANDOFF.md` lists what Emergent and Codex still have
  to change on their side (`Emergent/` is unchanged here). The spelling of the
  legal name is still an open question with the user.

## The user's own Claude key can be connected

- Requested by the user on 16 December 2026 ("connect my Claude API to
  WorldLoom", then "Build it").
- **Proposing an action:** Claude can pick one of the actions the engine listed
  for the player's own words, or decline. The player still reviews it.
- **Reading typed words in the living Rise:** Claude can turn what the player
  typed into an attempt. The engine reviews and plays that attempt exactly as
  it does the rule-based reader's. If Claude is off, slow, refused, over budget
  or answers in the wrong shape, the rule-based reader reads the words instead.
- Claude never decides what happens. Only the engine commits a result.
- It is off unless the operator sets it up (`WorldWard/OPERATOR_SETUP.md`). The
  key is read from the server's environment only. It is never in the source,
  in a save, in a log or in anything sent to the model.

## Checks

- Engine suite: 1,482 tests pass (1 skip) in Fulcrum-Engine and 1,466 pass
  (7 skips) in the joined set.
- Local app host tests: 340 pass (7 skips).
- Village runs unchanged (7 / 19 / 216 deaths); first-half-hour check passes.

## Known limits

- No live call to Claude was made in testing, because no key exists in the
  cloud. It needs a live check on the user's computer.
- The reader's numbers (limits, default model, request budget) are the
  developer's, kept for the user's review in `data/claude_reader.json`.
- The known limits of 4.1 stand.
