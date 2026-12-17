# Work order for Emergent: play on when AI turns run out (batch 5 task S, edition 4.2)

17 December 2026. From the engine side, for Ian to hand over. Engine branch
`claude/project-thread-7v07sk` of `KingSav3ge/Fulcrum-Engine`. Full description:
`docs/engine/RISE_WORLD_API.md`, "Reader status", and `docs/engine/APP_CONTRACT.md`
(`fulcrum-reader-status-1`).

Standing rules, unchanged: the app decides nothing about the game world. The AI reads words and writes
prose; the engine alone decides what happens. No secrets in the repository.

## Ian's rules already adopted (11 December 2026)

- Every buyer has **400 AI turns a month**.
- Alpha Access has **1,200 standard turns and 30 premium-narrator turns a month** in its first year.
- Packs on top: standard 1,000 / 2,500 / 6,000 / 14,000 turns; premium narrator 160 / 350 / 800 / 1,450.
- Players are told about **turns**, never tokens.

## The promise to the player

**Running out of turns never stops a game.** Nothing is locked, nothing is lost, no screen is blocked.
With the AI off the engine's own reader reads what the player types, every listed action works as
before, and results are worded by the engine's own prewritten text. The engine is tested for this with no
key and the network shut (`FulcrumEngine/tests/test_ai_off.py`).

## What the engine now gives you

One call, `reader_status.status(...)`, for any kind of game. It returns one small data set:

| Field | Meaning |
| --- | --- |
| `ai` | `on` or `off`: whether the next line may go to the AI |
| `reason`, `reason_text` | why, as a code and as a sentence for the player |
| `turns` | the count you handed in: `left`, `allowance`, `renews` |
| `last_line` | who read the last line (`claude` or `rules`), and why, with a sentence |
| `playable`, `play_text` | always true, and a sentence saying how the game is being read now |
| `notice` | null, or one thing to tell the player once: `key`, `level`, `text` |

For the web and phone apps, which call the AI service themselves, call it like this before each line and
after each reply:

```
reader_status.status(app_reader=True,
                     enabled=<the player's AI switch>,
                     turns={"left": 37, "allowance": 400, "renews": "1 January"},
                     model=<the model name you use, optional>,
                     last=<{"source": "claude" or "rules", "reason": ..., "model": ...} for the last line, or None>)
```

The engine knows no account and counts nothing for you. It reports your number back and words the notice.

## What is yours to build

1. **Count turns per account, on the server.** One counter per account per allowance month, plus a
   separate balance for bought packs. The count must be kept on the server, never only in the browser or
   on the phone, and must be the same on every device signed in to the account (SignT!de).
2. **Take a turn only when the AI is actually used for a line.** One line the player sends is one turn,
   however many AI calls it takes (reading and narration together). A listed action pressed with no AI
   prose costs nothing. Reserve the turn before the call so two devices cannot spend the same one.
3. **Before each line, ask the engine for the status.** If `ai` is `off`, do not call the AI service at
   all. Send the line to the engine with no interpretation (the engine's own reader reads it) and show the
   engine's own text for the result. Do not show an error, a paywall, or a blocked input box.
4. **Show the status plainly.**
   - A small line near the input box using `play_text`, and the turns left from `turns.left`.
   - When `notice` is not null and you have not yet shown that `notice.key` this allowance month, show
     `notice.text` once, word for word, and remember the key on the server for that account and month.
   - On the settings or account page: `reason_text`, turns left, the allowance, and the renewal date.
   - After a line, if `last_line.reader` is `rules` while `ai` is `on` (the AI was slow or failed), show
     `last_line.reason_text` quietly beside the result. The game still played the line.
5. **If the AI call fails or is slow**, fall back in the same way as when turns are out: the engine's own
   reader and the engine's own text. Never leave the player waiting or without a result.
6. **Never let the AI's absence change an outcome.** The same line must give the same result in the world
   whether the AI or the engine's own reader read it correctly. Do not add any AI-only actions.
7. **Tests to add on your side:** a game played from start with the AI switched off; a game that crosses
   from 1 turn left to 0 in the middle of play; two devices spending the last turn at once; a failed AI
   call; and that each notice is shown once per month, not on every line.

## Ian's choices

Use the engine's `notice` as given; its wording may change without any work on your side.

- **When the player is told: decided.** Ian, 17 December 2026: a warning at 50 turns left, another at 10,
  and a notice at 0. The engine's `notice` already follows this.
- **The wording** of every sentence is the engine developer's draft, for Ian to edit.

These are the engine developer's readings, not yet confirmed by Ian. Build them so they are easy to change:

- A turn is one line sent with the AI in use (step 2).
- A failed or unused AI call gives the turn back.
- The monthly allowance is used before pack turns, and unused monthly turns do not carry over.
- The allowance month runs from the day of purchase, not the calendar month.
- Whether the "used up" notice also offers packs is not decided. Do not add a purchase prompt to it yet.

## Not in this work order

Premium-narrator turns and voiced narration are counted the same way under their own counters, but
nothing in the engine depends on them. The Windows app with the player's own key keeps its own limit on
the device (`requests` in the status) and has no account turns.
