# SignT!de: one sign-in for WorldLoom and T!DEMarch Studios (the plan)

17 December 2026. Batch 3, task M. For Ian to read and to hand to Emergent with the work order
(`EMERGENT_WORK_ORDER_BATCH_3.md` in this folder). Emergent builds this. The engine needs no change:
it never sees an account, and a saved game holds nothing about who owns it.

## Where things stand today

Checked on 17 December 2026 against the `Emergent` branch of `KingSav3ge/WorldLoom` (tip `1d4dc5a`,
13 December) and the released 4.0.

| Place | Account today | What is missing |
| --- | --- | --- |
| Web app | Email and password, or Google. One account server (Emergent's backend). Signed in for 7 days. Five wrong tries lock the account for 15 minutes. | No "forgot my password". No check that the email is real. Shortest password is 6 characters. No way to sign out everywhere or delete the account. |
| Phone app | The same account server and the same account as the web app. Email and password only. | No Google button. The same gaps as the web app. |
| Studio site | No player accounts. A separate server with a waitlist (email, role, a "Weaver Pass" code) and one shared admin password. | Everything: it does not know the game's accounts at all. |
| Windows app | None. It plays from saves on the computer, with no internet needed. | Everything, and whether it should need an account at all is Ian's choice (card 2). |

So two of the four places already share one account. The work is to bring the studio site and the
Windows app to that same account, and to close the gaps that matter before strangers sign up.

## The proposal in one paragraph

Keep the account server that the web and phone apps already use, and make it the one account for
everything. Nothing new is created and nobody who has an account today loses it. The studio site
sends people to that server to sign in. The Windows app links to the account through the browser,
so a password is never typed into the game. The shared sign-in is named **SignT!de** (Ian, 16 December 2026, 9:34 PM Halifax: 'The shared Sign-in
can be named.... "SignT!de'). He also set the studio's spelling style to T!DEMarch on the same evening.

## How each place signs in

1. **Web app.** As now, plus the missing pieces in step 1 below.
2. **Phone app.** As now, plus the same pieces, plus the Google button (Ian kept Google, card 1).
3. **Studio site.** A "Sign in" button that goes to the account server and comes back signed in. If
   the studio site and the web app sit under one web address family (for example `play.` and `www.`
   of the same name), signing in on one signs you in on the other. Ian needs to tell Emergent the
   two addresses. A waitlist entry joins the account with the same email once that email has been
   confirmed, and the Weaver Pass shows on the account page. The shared admin password is replaced
   by an admin role on an ordinary account.
4. **Windows app.** A "Link this computer" button. The app shows a short code and opens the browser
   at the account page. The player signs in there and approves the code. The app then holds a
   key for that computer only, kept in Windows' own protected store, and the account page lists
   linked computers with an "unlink" button. After linking, the app works without internet.
   Ian's choice (card 2): the link is required once, at the first start, and the app then plays
   offline. My assumptions, for Ian to correct: the link lasts until the computer is unlinked from the
   account page; an unlinked computer finds out the next time it is online and then asks to be linked
   again; games already saved on the computer are never deleted or locked away by this.

## Steps, in order

| Step | What | Waits on |
| --- | --- | --- |
| 1 | Close the gaps on the existing account server: forgot-password by email, confirm the email address at sign-up, sign out everywhere, delete my account and download my data, a list of signed-in devices. | Nothing: card 1 is answered (email and password, forgot-password, Google) |
| 2 | Phone app: the new screens from step 1, and Google if kept. | Step 1 |
| 3 | Studio site signs in against the account server. Waitlist entries join accounts by confirmed email. Admin by role. | Step 1, and the two web addresses from Ian |
| 4 | Windows app: "Link this computer" through the browser. | Nothing: card 2 is answered (link once, then offline). This is the last piece the Windows installer is waiting for. |
| 5 | Games follow the account: manual sync and per-device auto-sync, newest save wins, the other copy offered as a second save (Ian's rule, below). | Engine-side work on moving a saved game safely; a later batch. |
| 6 | Backer claim link and Kickstarter rewards on the account (batch 4, already agreed on 11 December). | Steps 1 and 3 |

## Safety rules for whoever builds it

- No passwords, keys or secrets in any repository or work order. Keys live in the hosting service's
  own settings.
- Passwords stay scrambled one-way, as they are today. The Windows app and the studio site never
  see a password.
- A confirmed email is required before a waitlist entry or a backer pledge is joined to an account,
  so nobody can claim another person's place by typing their address.
- A linked computer or phone can be unlinked from the account page, and that takes effect at once.
- Deleting an account and getting a copy of one's data must work before public sign-ups. Ian is in
  New Brunswick, so Canada's privacy law applies, and backers will be worldwide.
- Sign-in emails say plainly that the studio never asks for a password or card number by email
  (the waitlist email already does).

## What I assumed, for Ian to correct

- A longer shortest password (10 characters) and the 7-day sign-in length: Emergent's to propose,
  Ian's to approve. Neither is a game rule.
- Google sign-in on the web app goes through a service run by Emergent. If the apps ever move off
  Emergent's hosting, Google sign-in would have to be set up again under the studio's own name.
  Email sign-in would move without trouble. This is one reason email stays
  the main way in.

## Ian's three choices

They are on cards in the thread "Plan one sign-in and phone Household and People":

1. Which ways people can sign in. **Chosen by Ian on 16 December 2026, 8:41 PM Halifax: email and
   password with a forgot-password link, and Google sign-in.** The same on web and phone, so the phone
   gains the Google button.
2. Whether the Windows app needs an account. **Chosen by Ian on 16 December 2026, 8:46 PM Halifax:
   link once, then offline.** The first start needs internet and an account; after that the app plays
   offline.
3. Whether games follow the account between devices. Answered with his own rule:

**Ian's rule, 16 December 2026, 8:49 PM Halifax, in his words:** "Online devices sync if you manually sync or
enable auto-sync on devices that are turned on, your offline devices or devices that are turned off or
don't have the setting enabled won't sync. Bypassing the clash of which offline copy wins further by
date-reading. Newest dated save takes precedence, can offer the player to make a second save for the
playthrough to follow a different path another time."

My reading, for Ian to correct: games do follow the account. Each device has a "Sync now" button and an
auto-sync setting that is off until the player turns it on. A device that is offline, switched off, or has
auto-sync off is left alone. When two copies of the same game differ, the one saved most recently (by the
real date and time of the save) becomes the game, and the player is offered the other copy as a second
save, to follow that path another time. Nothing is ever thrown away without that offer.

This is step 5. It needs engine-side work first (carrying a saved game safely between devices, and
telling two copies of one game apart), so it is planned for a later batch and does not hold up sign-in
or the Windows installer.
