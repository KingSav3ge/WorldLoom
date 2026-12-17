# Work order for Emergent: batch 1 (edition 4.0)

14 December 2026, from the engine side, for Ian to hand to Emergent.

Standing rule: the app never decides outcomes. It shows what the engine returns, and AI only interprets words and writes prose. Everything below is display only.

Field details are in `docs/engine/RISE_WORLD_API.md` in the release.

## 1. Show the time of day (web and phone)

The engine has had a 24-hour clock since release 3.5.9.10. Neither app asks for it yet.

- When a first Rise game is created, add `"clock_profile": "clock-1"` to the setup choices, beside `needs_profile`. Without it the game has no time of day, and a game cannot gain a clock later.
- Show `clock.text` (for example "06:00") and `clock.part` (morning, afternoon, evening, night) on the Play screen.
- On each result, show when it happened (`clock` on receipts) and, for conversations, how long it took (`duration_seconds`). Talk takes 2 seconds a word.
- Games started before this have null clock fields. Show nothing for them rather than "00:00".

Done when: a new Rise game opens at 06:00, the time moves after actions and conversations, and an old game shows no clock and no error.

## 2. Show relationship in the People tab (web)

The People tab says "Not recorded yet". From edition 4.0 each person in the people data carries `relationship`: `{standing, label, events[]}`, a number from -100 to 100 with a label of cold, neutral, friendly or close, and the events that moved it.

- Read `view.people` (schema `fulcrum-people-1`) instead of building the list in the app.
- Show the label, and the events as a short history ("lent you grain, +10").
- Where `sections.relationship.available` is false (1415 starts), show the engine's `note`.
- "Elin lends 2 grain portions" is now marked as a deed, not speech: use each entry's `kind` (`words`, `deed`, `record`) for the label instead of "Said".

Done when: Elin and Oren show a standing that changes after a loan or a finished debt, and a 1415 game shows the note.

## 3. Make the studio site describe the real game

The Kickstarter is under review, and backers will compare the page with the demo.

- **Sample play.** Replace "Cast Leyline Flare at the obsidian gate", the oath and the "Fulcrum Core" exchanges with real exchanges from Rise, such as asking Steward Elin for grain or taking Oren's deal, with the engine's actual result text. Ian can supply or approve the wording.
- **Who decides.** The headline "where AI becomes the narrative fulcrum" and "The A.I. Game Master" say the AI runs the world. The rule is the opposite. Suggested plain line: "The Fulcrum Engine decides what happens. AI only tells the story." Final wording is Ian's.
- **Real systems.** Replace "dice rolls and combat rules" and "14 systems live" with what exists today: food and goods counted to the gram, families and households, wages and work, councils, weather and harvests, a 24-hour clock.
- Keep the look. Only the claims change.

Done when: nothing on the page promises magic, combat or an AI that decides outcomes, and Ian has approved the new wording.

## Coming from the engine in this batch (no action yet)

- A `places` area in the Chronicle, readable scene titles, and separate Timeline, Personal and People entries. A note will say when to remove the "Coming soon" markers in `frontend/src/pages/Chronicle.jsx` and `mobile/app/chronicle/[cid].tsx`.
- `docs/engine/APP_CONTRACT.md`: one page listing every data set the apps rely on, with a promise that a change means a new version name, never a silent edit. A copy is beside this file (`APP_CONTRACT.md`). Two rules for the apps from it: ignore fields you do not know, and treat null as "not recorded".

## Later batches, for planning

Batch 2: privacy and unsubscribe wording on the waitlist, the phone app's read-me, "Why did that happen?" on each result. Batch 3: Household and People on the phone, and one sign-in across Windows, phone, web and the studio site.
