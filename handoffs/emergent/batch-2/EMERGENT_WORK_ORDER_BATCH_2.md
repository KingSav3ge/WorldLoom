# Work order for Emergent: batch 2 (edition 4.1)

14 December 2026, from the engine side, for Ian to hand to Emergent after batch 1.

Standing rule: the app never decides outcomes. Everything below is display only. Field details are in `docs/engine/APP_CONTRACT.md` and `docs/engine/RISE_WORLD_API.md` in the release. Ignore fields you do not know, and treat null as "not recorded".

## 1. "Why did that happen?" on each result (web and phone)

The engine now publishes its recorded reason for each result (`fulcrum-reasons-1`, `view.reasons`; receipts carry `why`).

- Let the player tap a result to see the reason, in the engine's own words.
- Chance is told in words only (Ian's choice, 14 December 2026). Do not show numbers or dice.
- Where the engine says no reason was recorded, say so plainly.
- Details: `EMERGENT_NOTE_REASONS.md` beside this file.

## 2. Time of day in dated starts such as 1415

Dated starts can now have the clock: add `"clock_profile": "clock-2"` to the character choices when the game is created, beside `opening_id`. Then show the time as in Rise. Details: `EMERGENT_NOTE_DATED_CLOCK.md` beside this file. Games started without it show no clock.

## 3. Waitlist wording on the studio site

Add a short privacy note and unsubscribe wording to the sign-up form and its emails. Ian should check it against Canada's anti-spam law before it goes live.

## 4. Phone app read-me

`mobile/README.md` is still the blank Expo template. Replace it with a few lines: what the app is, that it only talks to the WorldLoom web service, and how to run it.

## From batch 1, if not yet done

Show the time of day in Rise, show relationship in the People tab, remove the "Coming soon" markers for Places (see `/batch-1/EMERGENT_NOTE_PLACES_SCENES_TABS.md`), and make the studio site describe the real game.
