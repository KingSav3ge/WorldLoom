# Backer claim link and the Kickstarter tie-in: the plan

17 December 2026. Batch 4, task P. For Ian to read and to hand to Emergent with the work order
(`EMERGENT_WORK_ORDER_BATCH_4_BACKERS.md` in this folder). Emergent builds this. The engine needs
no change: it never sees an account, a pledge or a turn allowance.

## The plan in one paragraph

When the campaign ends, every backer gets one email with one button. Pressing it opens the
WorldLoom account page, the backer signs in or makes an account with any email they like, and
their pledge is attached to that account. From then on the account knows what they backed: the
demo, the full game, Alpha builds, their monthly AI turns and their name in the credits. A backer
who never sees the email is still covered, because signing up with the same email they gave
is enough, and a short code can be typed by hand as the last resort. The studio site gets a
Kickstarter section that changes with the campaign: before launch, while live, and after.

## Dates this has to meet

| Date | What happens | What must be ready |
| --- | --- | --- |
| Now | The Kickstarter pre-launch page is up | Studio site section, "before launch" state |
| Wednesday 27 January 2027 | Campaign launches, 20 days | Studio site section, "live" state |
| Tuesday 16 February 2027 | Campaign ends (27 January plus 20 days) | Studio site section, "ended" state |
| About two weeks later | Kickstarter collects pledges; backer emails become visible to the studio | Backer survey sent; backer list loaded; claim emails sent |
| Before the first Alpha build | Alpha backers need somewhere to download it | Claim page, account page with rewards and Alpha download |
| June 2027 | The demo | Everything here working for every tier |

The claim page depends on the one sign-in work from batch 3 (forgot-password and confirming the
email address), so that comes first.

## How a pledge reaches an account

1. **The campaign ends.** Kickstarter only shows the studio backers' email addresses after a
   successful end. During the campaign it shows names, amounts and rewards only.
2. **The backer survey goes out**, through Kickstarter's own Pledge Manager (no outside service,
   no extra fees). It asks two things: the email the claim link should go to, and the name to
   show in the credits (or "leave me out").
3. **Ian downloads the backer report** from Kickstarter and loads it on an admin page of the
   account server. The page shows what it read before anything is saved: how many backers at each
   tier, and any rows it could not understand.
4. **Each pledge gets its own claim code** and the list of what it unlocks.
5. **Each backer is emailed their link.** A Kickstarter update tells everyone to look for it and
   links to a help page on the studio site.
6. **The backer presses the link**, signs in or creates an account, sees what they are about to
   claim, and presses "Claim". The code is used up.
7. **Backup one: the same email.** A backer who signs up alone with the email on their pledge, and
   confirms that email, is shown "We found your pledge" and claims it with one button.
8. **Backup two: the typed code.** The account page has a "Have a backer code?" box. The code is
   the same one that is inside the link.
9. **Still stuck?** A "resend my link" form (it only ever sends to the email on the pledge), and
   after that Ian can re-issue a link from the admin page.

Some backers pledge through Apple with a hidden email address. Those addresses only work for
messages sent inside Kickstarter, which is why the survey asks for the email to use, and why the
last resort for them is a personal Kickstarter message from Ian with their link.

## What each tier unlocks

From the tiers in the campaign handoff and the turn allowances Ian adopted on 11 December 2026.
Each tier includes the ones below it.

| Tier | Price | Limit | The account gains |
| --- | --- | --- | --- |
| Early Supporter | CA$10 | none | The demo. Name in the backer credits. 400 AI turns once, and 100 AI turns every month for one year (Ian, 16 December 2026). |
| Founding Player | CA$20 | none | The full game for good, when it launches. 400 AI turns every month. |
| Alpha Access | CA$45 | none | Alpha builds before the demo, downloaded from the account page. 1,200 AI turns and 30 premium-narrator turns every month for the first year after AI narration launches. |
| Storyteller | CA$90 | 40 | A human-written story from their idea, in the launch library. |
| Living Legend | CA$200 | 15 | Themselves as a named character in a campaign. |
| Portrait & Place | CA$400 | 8 | A commissioned portrait, and they name a settlement, inn or landmark. |

How the turns work on the account:

- A turn is one thing the player writes and the narrated answer. The account page says "turns",
  never tokens.
- The allowance is counted by the account server, never by the game engine. The game stays fully
  playable with no turns left, because the engine reads plain commands itself.
- Bought packs (the ladder adopted on 11 December) sit beside the monthly allowance and never
  expire. The monthly allowance is spent first, so a pack is never used up while free turns remain.
- A player who plays with their own Claude key spends none of these turns.
- The allowance lasts as long as the AI narration service runs, as the campaign page says.
- AI narration is not live yet. Until it is, the account page shows the allowance as "starts when
  AI narration launches", and the Alpha tier's first year starts on that day, not on the claim day.

The three personal rewards (story, named character, portrait and place) are 63 people at most. The
account page shows the reward and its state ("we will write to you", "in progress", "done"), and
Ian sets the state from the admin page. The conversation itself happens by email. No form is
built for it in this batch.

## The studio site's Kickstarter section

One section on the T!DEMARCH Studios site that changes with the campaign. Ian switches the state
from the admin page; nothing switches by itself except the countdown.

| State | When | What visitors see |
| --- | --- | --- |
| Before launch | Now to 27 January 2027 | What WorldLoom is in two lines, the launch date, and a "Notify me on launch" button that goes to the Kickstarter pre-launch page. The existing waitlist form stays. |
| Live | 27 January to 16 February 2027 | A "Back WorldLoom on Kickstarter" button, days left, and the six tiers in short. |
| Ended, funded | After 16 February 2027 | "Thank you", then "Backed us? Claim your rewards" with a button to the claim help page, and the demo date. |
| Ended, not funded | Only if it happens | A plain thank-you and the waitlist form. No claim wording. |

The claim help page says, in plain words: where the email comes from, what to do if it has not
arrived, that any email can be used for the account, and that the studio never asks for a
password or card number by email.

While the campaign is live, the section also shows Kickstarter's own embedded card with the
live total (Ian's choice, 16 December 2026), if Kickstarter still offers it.

## Rules that keep backers safe

- One pledge attaches to one account. One account can hold more than one pledge.
- A claim code works once. After it is used, only Ian (from the admin page) can move the pledge.
- Kickstarter's rules say backer details are for delivering rewards and writing to backers about
  them, and must be kept private. So the backer list is never added to the newsletter or waitlist.
  A backer joins the newsletter only by ticking a box themselves.
- Only what is needed is kept: name, email, tier, pledge number, credits name. No addresses, no
  payment details.
- Deleting an account frees nothing for anyone else: the pledge goes back to "unclaimed" under the
  backer's own email, and only they can claim it again.
- No passwords, keys or secrets in any file or repository. The backer report itself is never
  committed anywhere.
- Nothing in the app, the site or the emails mentions personal finances. Everything is about the game.

## What I assumed, for Ian to correct

These are mine, not adopted rules. Each is easy to change before Emergent builds.

1. **A link that has not been used can be passed on**, which lets a backer give their pledge to a
   friend. This was in the 11 December write-up, but Ian confirmed only the claim link itself.
2. **A claim link never expires.** Backers paid, so the reward waits for them.
3. **After the Alpha tier's first year**, the account goes back to the Founding Player allowance
   of 400 turns a month. The campaign text says "for the first year" and nothing about after.
4. **The monthly allowance is spent before any bought pack.**
5. **The month starts on the first day of each calendar month**, for everyone.
6. **Personal rewards are arranged by email**, with only a status line on the account page.
7. **The player-facing name** stays "T!DEMARCH account", as provisionally used in the sign-in plan.
8. **Late backers** (people who pledge after the campaign through Kickstarter's late pledges, if
   Ian switches them on) are loaded the same way from a later download of the report. Whether to
   offer late pledges at all is still Ian's to decide before the campaign ends.

## Ian's choices

Three cards in the thread "Plan the backer claim link", all answered:

1. AI turns for the CA$10 tier. **Chosen by Ian on 16 December 2026, 9:25 PM Halifax, in his words:
   "400 turns once and 100 turns every month for 1 year."** At full use that is about US$1.45 per
   backer in all (my estimate, not measured). My reading, for Ian to correct: the year starts the
   day AI narration launches, like the Alpha tier's year; the 400 do not expire; after the year the
   monthly turns stop.
2. What happens to monthly turns that are not used. **Ian's rule, 16 December 2026, 9:26 PM
   Halifax, in his words: "Half of unused turns are saved a month, if 2 months pass then on the
   third month this is only a quarter and on the 4 none."** My reading, for Ian to correct: of the
   turns left over from a month, half carry into the next month, a quarter of the original amount
   carries into the month after that, and nothing is left in the month after that. Example on 400 a
   month with no play at all: month two has 400 + 200 = 600, month three has 400 + 200 + 100 = 700,
   and it never goes above 700 (one and three-quarter months' worth). Details that are mine: halves
   are rounded down to whole turns; saved turns are spent oldest first, before the new month's
   turns; the rule covers monthly allowances only, not the one-off 400 or bought packs.
3. Whether the studio site shows the money raised. **Chosen by Ian on 16 December 2026, 9:26 PM
   Halifax: Kickstarter's embedded card**, which shows the live total with no upkeep. I could not
   confirm from Kickstarter's own help pages that the card is still offered. If it is not, the
   section falls back to the button and days left, and Ian is told.

## What Ian needs to give Emergent

- The web addresses of the studio site and the game's account page (already asked for in the
  sign-in plan).
- The email address the claim emails are sent from, on the studio's own domain.
- The link to the Kickstarter pre-launch page, and the campaign link once it is live.
- After the campaign: the backer report, loaded by Ian himself on the admin page. It is never
  sent to Emergent or put in a repository.

## Sources

Read on 17 December 2026 (Kickstarter's help pages as stored on 14 and 15 December):

- [What information can I see about my backers?](https://help.kickstarter.com/en-us/articles/16236601-what-information-can-i-see-about-my-backers) (emails only after a successful end, hidden Apple addresses, keep backer details private)
- [How can I get my backers' information to fulfill rewards?](https://help.kickstarter.com/en-us/articles/16236402-how-can-i-get-my-backers-information-to-fulfill-rewards) (Pledge Manager, backer survey, backer report)
- The campaign handoff, "WorldLoom Kickstarter Stage 1 handoff" (tiers, allowances, packs): https://claude.ai/artifact/L8Mr2ujB5sKbcFMxUmaR7N
- `ONE_SIGN_IN_PLAN.md` in `/mnt/project-files/batch-3/`.

The exact columns of Kickstarter's backer report were not seen: no campaign has ended yet. The
work order has Emergent build the loading step so the columns are matched on screen, not assumed.
