# Work order for Emergent: batch 4, backers (edition 4.1)

17 December 2026. From the engine side, for Ian to hand over. One addition in three parts: the
backer claim link, what each tier unlocks on the account, and the studio site's Kickstarter
section. Read `BACKER_CLAIM_LINK_PLAN.md` in this folder first.

Standing rules, unchanged: the app decides nothing about the game. No secrets in the repository.
This work touches only the account server, the account page and the studio site. The engine is
not involved and no engine call is added: a saved game holds nothing about who owns it, what they
pledged or how many turns they have.

Depends on batch 3, part B: step B1 (confirm the email address, forgot-password) must be in place
before anything is attached to an account, and step B3 (the studio site signs in against the
account server) before the site's "ended" state links to the claim page.

Ian answered all three cards on 16 December 2026 (see C2, part D and part E). Keep those values
as settings read from one table, so a later change is a value and not a rebuild.

## Part C. The backer list and the claim link

### C1. What is stored

Names are proposals; adjust and tell us.

- **`pledges`**: one row per pledge. `pledge_id` (yours), `source` (`kickstarter-stage-1`),
  `source_backer_ref` (Kickstarter's backer number or id from the report), `backer_name`,
  `pledge_email` (from the survey answer when given, else the report), `tier` (one of the six
  codes in C2), `credits_name` (null means "leave me out"), `state` (`unclaimed`, `claimed`,
  `revoked`), `claimed_by` (account id or null), `claimed_at`, `imported_at`, `import_batch`.
- **`claim_codes`**: `pledge_id`, the code **stored scrambled one-way** (never in the clear after
  the email is made), `issued_at`, `used_at`, `superseded_by`.
- **`claim_events`**: every load, send, claim attempt, claim, resend, re-issue and move, with
  time, who did it and why. Nothing is ever changed without a line here.

Do not store postal addresses, payment details or anything else from the report. Drop unused
columns at load time.

The code itself: at least 20 random characters from a set without look-alikes (no 0/O, 1/I/l),
shown in groups of five so it can be typed. One live code per pledge.

### C2. Tiers and what they unlock

One data table, not code. Each tier includes the ones below it.

| Tier code | Name | Price (CA$) | Limit | Entitlements |
| --- | --- | --- | --- | --- |
| `early_supporter` | Early Supporter | 10 | none | `demo`, `credits`, `turns_standard_once: 400`, and for one year `turns_standard_monthly: 100` (Ian, 16 December 2026) |
| `founding_player` | Founding Player | 20 | none | + `full_game`, `turns_standard_monthly: 400` |
| `alpha_access` | Alpha Access | 45 | none | + `alpha_builds`, and for the first year after AI narration launches `turns_standard_monthly: 1200`, `turns_premium_monthly: 30` |
| `storyteller` | Storyteller | 90 | 40 | + `personal_reward: story` |
| `living_legend` | Living Legend | 200 | 15 | + `personal_reward: named_character` |
| `portrait_place` | Portrait & Place | 400 | 8 | + `personal_reward: portrait_and_place` |

Card 1 is answered. Assumed for it, pending Ian's correction: the Early Supporter year counts from
the day AI narration launches, the one-off 400 never expire and are spent after that month's 100,
and after the year the monthly turns stop. A higher tier's monthly allowance replaces the 100, it
does not add to it; the one-off 400 is kept by every tier.

Assumed, pending Ian's correction: after the Alpha tier's first year the account returns to 400
standard turns a month.

### C3. Loading the backer report (admin only)

- An admin page, behind the admin role from B3: upload Kickstarter's backer report (CSV).
- **Do not hard-code the report's columns.** Nobody on this side has seen a real export yet. Show
  the file's headers and let the admin match them to: backer reference, name, email, reward, and
  the two survey answers (claim email, credits name). Remember the matching for next time.
- Match the reward column to a tier by a mapping the admin confirms on screen.
- **Preview before saving:** counts per tier, rows with no email, rows with an Apple private relay
  address (flag them: ordinary email will not reach them), duplicate emails, unreadable rows.
- Loading the same report twice changes nothing. A later report adds new backers (late pledges)
  and never alters a claimed pledge.
- The uploaded file is not kept after loading, and is never written to a log.

### C4. Sending the claim emails

- One email per pledge: what they backed, one button, the code in typed form underneath, the help
  page link, and the line that the studio never asks for a password or card number by email.
- Link shape: `https://<account site>/claim#<code>`. The code goes after the `#` so it does not
  reach server logs, proxies or analytics. The page reads it and posts it.
- Send in small batches with the mail service's own limits; record each send and each bounce in
  `claim_events`. The admin page lists bounced and never-opened-claim pledges for a resend.
- The sending address and mail service keys come from the hosting settings. Ian supplies the
  address.
- Before the real send: a "send me a test" button, and a dry run that lists who would be mailed.

### C5. The claim page

1. Not signed in: show "Sign in or create an account to claim", keep the code in the page only
   (not in a cookie that outlives the session), and come back here after sign-in.
2. Signed in with a confirmed email: show the tier, what it unlocks, the credits name with a box
   to change it or opt out, and a **Claim** button. Nothing attaches until the button is pressed.
3. On Claim: one transaction marks the code used and the pledge claimed. A second press, or a
   second browser, gets "already claimed" and never a second attachment.
4. Used, superseded or unknown code: one plain message that does not say which, with the help link.

### C6. The two backups

- **Same email.** When a signed-in account's confirmed email equals an unclaimed pledge's
  `pledge_email` (compare trimmed and lower-cased), the account page shows "We found your pledge"
  with the same Claim button. Never attach silently, and never before the email is confirmed.
- **Typed code.** A "Have a backer code?" box on the account page that leads to step 2 of C5.

### C7. When it goes wrong

- **Resend my link**: a public form taking an email. It always answers "if that email has a
  pledge, we have sent the link", and only ever sends to the email on the pledge.
- **Re-issue** (admin): makes a new code for a pledge and retires the old one, optionally to a
  corrected email. For Apple relay backers the admin copies the link to send by Kickstarter message.
- **Move** (admin): detaches a claimed pledge and issues a fresh code, with a reason recorded.
- **Account deleted**: its pledges return to `unclaimed` under the original `pledge_email`.
- **Rate limits**: per address and per account on code attempts and on the resend form. Lock a
  pledge's code entry for 15 minutes after five wrong tries, as sign-in already does.

### C8. Proposed calls

For you to adjust and tell us; nothing on the engine side depends on these.

- `POST /api/backers/claim/preview` (signed in): body `{code}`; reply `{tier, tier_name,
  entitlements[], credits_name}` or one generic refusal.
- `POST /api/backers/claim` (signed in, confirmed email): body `{code, credits_name}`; reply the
  account's rewards as in the next call.
- `GET /api/account/rewards` (signed in): `{pledges[], entitlements, turns: {standard: {monthly,
  left, resets_on}, premium: {...}, packs: {...}, starts: "when AI narration launches" | date},
  alpha: {available, edition, download_url}, personal_rewards[], found_pledge}`.
- `POST /api/backers/resend`: body `{email}`; always the same reply.
- Admin: `POST /api/admin/backers/import/preview`, `POST /api/admin/backers/import`,
  `POST /api/admin/backers/send`, `POST /api/admin/backers/{pledge_id}/reissue`,
  `POST /api/admin/backers/{pledge_id}/move`, `GET /api/admin/backers` (filter by tier and state).

## Part D. Rewards on the account

- **Account page, "Your rewards"**: tier name, what it includes in plain words, turns left this
  month and the reset date, packs left, the Alpha download when owed, the credits name with an
  edit box, and each personal reward with its state.
- **Turns.** Counted by the account server at the point where it makes the AI call, never in the
  game and never in a save. Reuse the existing billing rules where they already count use.
  - Spend order: monthly allowance first, then bought packs. Packs never expire.
  - Monthly reset on the first day of the calendar month (assumed; Ian may change it).
  - Unused monthly turns at the reset (Ian's rule, 16 December 2026: "Half of unused turns are
    saved a month, if 2 months pass then on the third month this is only a quarter and on the 4
    none."). Keep each month's grant as its own bucket. At each reset, a bucket that has seen one
    reset keeps half of what was unused in it at its first reset; at its second reset it keeps a
    quarter of that same original unused amount, or what is left of it if less; at its third it is
    emptied. Round down to whole turns. Spend the oldest bucket first, then the new month's grant,
    then the one-off turns, then packs. With no play, 400 a month tops out at 700. The fractions
    (1/2, 1/4, 0) are settings. The rule does not touch one-off turns or packs. The reading of the
    rule and the rounding and order are ours, pending Ian's correction.
  - A player using their own Claude key spends no turns.
  - At zero turns the game carries on with plain commands. Say so in one line; never block play.
  - AI narration is not live. Until Ian switches it on, show the allowance with "starts when AI
    narration launches". The Alpha tier's year counts from that switch, per account, not from the
    claim date.
- **Alpha download.** Only for accounts with `alpha_builds`. A short-lived download link made at
  the moment of the click; never a permanent public address. The page says which edition it is
  and warns that Windows may show a warning for an unsigned installer. The installer itself is
  released by the engine side when the sign-in link is working (Ian's rule of 14 December).
- **Credits.** An admin export of `credits_name` for claimed and unclaimed pledges (opt-outs left
  out), sorted by tier then name, for the studio to place in the game's credits.
- **Personal rewards.** Status only: `we_will_write`, `in_progress`, `done`, set by the admin. No
  form in this batch.
- **Phone and Windows.** The phone app shows the same "Your rewards" block read from
  `GET /api/account/rewards`. The Windows app needs nothing new: it links to the account (B4) and
  plays offline; claiming always happens in the browser.

## Part E. The studio site's Kickstarter section

- One section with four states, switched by the admin: `before_launch`, `live`, `ended_funded`,
  `ended_not_funded`. Contents per state are in the plan. Texts and links are settings.
- Dates (settings, not code): launch Wednesday 27 January 2027, 20 days, ends 16 February 2027.
  Take the exact end time from the campaign page once it is live.
- Countdown in `live` is worked out from the end time in the visitor's own time zone.
- Money raised (Ian's choice, 16 December 2026): show Kickstarter's own embedded project card in
  the `live` state. Take the embed code from the campaign page's own share or embed option once
  the campaign is live; we could not confirm from Kickstarter's help pages that it is still
  offered. If it is not, show the button and days left only and tell Ian. Do not scrape the
  campaign page and do not use a third-party widget service. Load the card only in the `live`
  state, lazily, in a sandboxed frame, and keep the plain button beside it so the section works
  if the card is blocked.
- The waitlist stays as it is. The backer list is never merged into the waitlist or any
  newsletter. A "keep me posted" tick box on the claim page is off by default.
- A claim help page (plain text, linked from every claim email and from the section).
- No third-party trackers are added for this section, apart from what Kickstarter's own card loads.

## Done when

- A test report of 200 made-up backers across all six tiers loads with a correct preview, and
  loading it twice changes nothing.
- Each test backer's link claims once; a second use, a second browser and a wrong code are
  refused with the same plain message.
- An account with the pledge's confirmed email is offered the pledge without the link; an
  unconfirmed one is not.
- An Apple relay row is flagged at load, and its link can be copied by the admin.
- "Your rewards" is right for every tier on web and phone, including "starts when AI narration
  launches".
- Deleting an account returns its pledge to unclaimed; the same backer can claim it again.
- The four site states show correctly at 360 points wide and on a desktop.
- No code, email or report line appears in any log. No secret is in the repository.
- Tests use made-up backers only. A real backer report never enters a repository or a test.

## What this side still owes you

- The sending address, the site addresses and the Kickstarter links, from Ian.
- The Windows installer for the Alpha download, once the sign-in link (B4) is working.
