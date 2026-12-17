# Try before you sign up (the plan)

17 December 2026. Batch 5, task T, for edition 4.2. For Ian to read and to hand to Emergent with the
work order (`EMERGENT_WORK_ORDER_BATCH_5_GUEST.md` in this folder). Emergent builds this. The engine
needs no change (see "What the engine already gives" below).

## What the player gets

Someone who follows a link to WorldLoom (from the Kickstarter page, the studio site or a friend) can
press **"Try it now"** and be in the first Rise within a minute, with no email, no password and no
payment. They play as a guest. When they sign up with SignT!de, or sign in to an account they already
have, the game they were playing is in their account, exactly where they left it. Nothing is replayed
and nothing is lost.

## Where things stand today

Checked on 17 December 2026 against the `Emergent` branch of `KingSav3ge/WorldLoom` (tip `1d4dc5a`,
13 December; nothing newer has been pushed there).

- Every screen and every call of the web and phone apps needs a signed-in account. There is no guest
  of any kind.
- Each game on the server belongs to one account. A game with no owner cannot exist.
- The web and phone apps do not hold the game on the device: the engine runs on Emergent's server.
  So a guest's game must live on that server too, under a temporary guest pass.
- The Windows app is different: on 16 December 2026 Ian chose "link once, then offline", so its first
  start needs an account. **Guest play is therefore planned for the web and phone apps only.** If Ian
  wants a guest start on Windows as well, that changes his earlier choice and is a separate piece.

## How it works

1. **Try it now.** The app asks the server for a guest pass. The server makes a guest record with no
   email, no name and no password, and the device keeps the pass. A guest is offered one thing: start
   the first Rise.
2. **Playing.** The guest's game is an ordinary first Rise on the new rules (the same setup choices a
   signed-in player gets in 4.1: clock, needs, replies, plain words). The engine does not know or care
   that the player is a guest.
3. **The limit.** When the guest reaches the limit Ian chooses (card 1), the game stops taking new
   actions and says so plainly, with a "Sign up to carry on" button. The game is kept. Everything
   already seen stays readable.
4. **Signing up.** The guest record becomes the account: it gains the email and password (or Google),
   and the game is already there. The game is given its saved-game identity card at that moment, so
   from then on it follows the account between devices like any other game (Ian's sync rule of
   16 December 2026).
5. **Signing in to an account that already exists.** The guest's game is packed with the engine's
   saved-game carrying (`fulcrum-carry-1`), checked, and taken into that account as a game of its own
   beside the games already there. The engine's comparison confirms it is a different game from the
   others, so nothing is overwritten, and a second try never makes a second copy.
6. **Never signing up.** An unclaimed guest game is removed after the time Ian chooses (card 3). The
   guest record holds nothing personal, so nothing else has to be cleaned up.

## What the engine already gives (no engine change)

I checked whether anything is missing on the engine side, for example a "guest" mark inside the save.
Nothing is, and I recommend against such a mark:

- A saved game holds nothing about who owns it, and that is a standing promise to the apps. Who is a
  guest is the account server's knowledge, where it can be trusted. A mark inside the save would be
  out of date the moment the player signs up.
- The saved-game carrying released in 4.1 does the move as it is. I tried the exact steps on engine
  main (`de0d9c3`): identity card, stamp, pack, check, compare. A guest's game against an account's
  other games comes back "These are different games; both are kept", and the same game sent twice
  comes back "Both devices hold the same save".
- The limit can be read from the engine's clock, which every new first Rise carries: the day number
  and the time of day. The app shows and compares the engine's own number and works nothing out.
- The first Rise is fully playable with no AI today (the first-half-hour check plays it that way).

So there is no engine branch for this task.

## Ian's three choices (cards in the thread "Plan try before you sign up")

1. **How long a guest may play.** For scale: the checked first half-hour of the first Rise covers
   game day 1 from 06:00 to about 20:00, in 43 actions.
   **Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 2 of 4, "To the end of game day 3"):** a guest plays to the end of game day 3, then the game pauses until they sign up.
2. **AI for guests.** Each AI turn costs the studio money (my estimate of 11 December: about
   US$0.012 a turn, not measured), and a guest has paid nothing and can be a robot.
   **Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 2 of 3, "20 AI turns, once"):** each guest gets 20 AI turns in all, never refilled. By my estimate that is about
   US$0.24 a guest, or US$240 for every 1,000 guests who use them all. After the 20 the game plays on
   without AI.
3. **How long an unclaimed guest game is kept.** **Chosen by Ian on 17 December 2026, 9:30 AM Halifax (decision card, option 3 of 3, "30 days"):** 30 days after it was last played.

All three are answered and are also in the work order.

## What I assumed, for Ian to correct

None of these is a game rule; all are about the account side.

- A guest may start the first Rise only: not the living-duchy Rise and not the dated starts.
- One guest game at a time on a device.
- Held back from guests beside their 20 AI turns: pictures, portraits and video (they cost money),
  sharing a story, following other stories, buying anything, syncing between devices and second
  saves. All of these appear the moment the guest signs up.
- At the limit the game is paused, never deleted, and signing up lifts the limit at once.
- Signing up is free. Whether a free account is itself limited before someone buys the game is a
  separate price decision and is not settled here.
- A guest game counts no AI turns against anyone's monthly allowance.
- To keep robots out: at most 3 new guest passes an hour and 10 a day from one internet address.
  These two numbers are mine.

## Safety and privacy

- A guest record holds no email, no name and no password. The guest pass is a random key kept on the
  device; losing it (clearing the browser) loses the guest game, and the "Try it now" screen says so.
- A guest pass can only reach its own guest game. It cannot reach any account.
- The move into an existing account happens only after that account's sign-in has succeeded, and the
  guest pass is cancelled as part of the same step.
- No secrets in any repository or work order.

## Order of work

| Step | What | Waits on |
| --- | --- | --- |
| G1 | Guest pass and guest record on the account server | Nothing |
| G2 | Guests may start and play one first Rise | G1 |
| G3 | The limit, and what is held back | G2 (cards answered) |
| G4 | Sign up: the guest becomes the account | G1, and batch 3 step B1 (confirmed email) |
| G5 | Sign in to an existing account: the game moves over | G4, and the embedded engine at 4.1 or later |
| G6 | Unclaimed guest games removed | G1 (card answered) |
| G7 | "Try it now" on the web app, the phone app and the studio site | G2 |
