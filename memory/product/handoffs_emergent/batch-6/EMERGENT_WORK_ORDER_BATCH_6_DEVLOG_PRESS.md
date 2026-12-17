# Work order for Emergent: batch 6, studio devlog and press page (edition 4.2)

17 December 2026. From the engine side, for Ian to hand over. Two additions to the T!DEMarch
Studios site (`studio-site/` on the `Emergent` branch), plus the icon and spelling that go with
them. Read `DEVLOG_AND_PRESS_PLAN.md` in this folder first.

Standing rules, unchanged: the site decides nothing about the game and makes no engine call. No
secrets in the repository. Nothing on the site may describe something the game does not have
(part V4 makes that a test).

File names below are as the site stood on 13 December 2026 (branch tip 1d4dc5a). Names and
addresses are proposals; adjust and tell us.

Ian answered all three cards on 17 December 2026: he approves each post before it goes public,
posts show the "Not working yet" part in full with its figures, and the press reach the studio
through a form on the page. Each is one setting below. Build so that
changing the answer is a value, not a rebuild.

## Part V1. The devlog

### V1.1 Where posts live

Plain text files in the site's own source, one per post, for example
`studio-site/frontend/src/content/devlog/2026-12-15-worldloom-4-0.md`. No database, no editor
screen, no extra log-in. The first three are in `devlog/` in this folder; copy them in as they
are.

Each file starts with a short header:

```
---
title: "WorldLoom 4.0: reasons, a clock and a place to type"
slug: worldloom-4-0
edition: "4.0"
date: 2026-12-15
summary: "Two lines shown in the list."
status: draft
---
```

- `status` is `draft` or `published`. Only `published` posts are built into the public site, its
  list, its feed and its site map. Drafts must not be reachable by guessing the address.
- The body has up to three headed parts: "What changed", "What it means when you play" and "Not
  working yet". Add one setting, `SHOW_NOT_WORKING_YET`, set on (Ian, 17 December 2026: "Show it in full"). Show the part
  whole, figures included; do not shorten it. When the setting is off, the third part is left out
  of the page and the feed.
- From 4.2 on, the release threads write each draft into `docs/releases/devlog/` in the WorldLoom
  repository. Copy new ones from there at each release. Do not rewrite their wording; if a line
  reads badly, tell us and we change the source.

### V1.2 Pages

- **`/devlog`**: published posts, newest first. Each row: title, date in words (15 December
  2026), edition badge, the summary. No paging needed until there are more than twenty.
- **`/devlog/<slug>`**: the full post, with links to the next and previous posts and back to the
  list.
- **`/devlog/feed.xml`**: a standard feed of published posts (title, date, summary, link), made
  when the site is built.
- **Landing page**: one line above the footer, "Latest from the devlog", with the newest
  published post's title and date. Hide it when nothing is published.
- **Top bar and footer**: add "Devlog" and "Press". Today the top bar's links are `#anchors` that
  only work on the landing page (`Navbar.jsx`, and the smooth-scroll code in `App.js`). On the new
  pages they must go to `/#manifesto` and so on, and the smooth scrolling must not swallow
  ordinary links.

### V1.3 How a post is shown

- Render the text as written: headings, paragraphs, short lists, bold. No raw HTML from the post
  files.
- Same look as the rest of the site, but make the body easy to read: plain sentence case, a
  normal reading width, good contrast. No forced capitals on body text or titles (see V3).
- Each post page sets its own page title and sharing picture (the studio badge is fine).
- No comments, no reactions, no sign-up wall. Under each post, one line pointing to the waitlist
  or, once it is live, the Kickstarter.

### V1.4 Who publishes

Ian's choice (17 December 2026: "I approve each post"): a post goes public only when its file is
changed from `draft` to `published`, and that change is made only on Ian's say-so, post by post.
Nothing publishes itself with a release.

## Part V2. The press page

One page at **`/press`**, five parts, in this order.

### V2.1 Logos

Files are in `press-kit/` in this folder. Copy them into the site's public files.

| File | What it is |
| --- | --- |
| `TIDEMarch-Studios-logo.svg` | Studio badge, scales to any size |
| `TIDEMarch-Studios-logo-2048.png`, `-512.png`, `-192.png`, `-32.png` | Studio badge, clear corners |
| `WorldLoom-icon.svg` | WorldLoom icon, scales to any size |
| `WorldLoom-icon-2048.png`, `-512.png`, `-192.png` | WorldLoom icon, clear corners |
| `TIDEMarch-and-WorldLoom.jpg` | Both marks side by side with their names lettered |

- Show each mark on a dark and on a light panel with a download button beside it, and one "Download
  everything" button that gives a single zip of the folder plus the fact sheet.
- The badge has no lettering in it. Where the name appears next to it, it is typed text.
- Under the logos, the usage lines from the end of `press-kit/FACT_SHEET.md`.

### V2.2 Fact sheet

Show `press-kit/FACT_SHEET.md` as a page section: the table, "What it is", "True today", "What
WorldLoom is not" and "Honest state of things". Keep it as one text file in the site's source so
the release threads can update the two lines that change (Stage, Latest release) without touching
the page. Offer it as a download too.

Do not add to it. Lines marked "(Ian)" are shown only once he has confirmed them; until then
leave those rows out.

### V2.3 Screenshots

Real captures of the build only. Start with these six from
`/mnt/project-files/kickstarter-proof/screenshots/` (Ian has them): `03-first-morning.png`,
`04-speech.png`, `05-too-dark-engine-asks.png`, `14-cook.png`, `15-tab-household.png`,
`20-after-seven-days.png`. Each gets a one-line caption saying what is on screen and the edition
it was taken on. Replace them when Ian sends his own. No mock-ups, no concept art and no
AI-made pictures shown as the game.

### V2.4 Kickstarter

Reuse the block from batch 4, part E (before launch, live, ended). Do not build a second one.

### V2.5 Contact

One setting, `PRESS_CONTACT_MODE`, with three values. Set it to `form` (Ian, 17 December 2026: "Form on the page"); keep the other two so a mailbox can be added later:

- `mailbox`: show one address (a press mailbox on the studio's own web address, which Ian sets
  up). Never a personal address.
- `form`: a short form (name, outlet, email, message) that posts to the site's server. Store it
  beside the waitlist with the same care: the anti-spam guard already in `email_guard.py`, a
  limit on how often one sender can post, no marketing use of the address, and a line in the
  admin view. The address a message is forwarded to is a server setting, not in the source.
- `both`.

Press contacts are never added to the waitlist or any mailing list.

The page names the studio only. It does not name a person or give a home address unless Ian
says so.

## Part V3. Icon and spelling across the site

- **Icon.** Use the studio badge from `press-kit/` for the top bar, the footer, the browser-tab
  icon (`public/favicon.png`, `favicon.svg`) and the sharing picture, replacing
  `public/tidemarch-logo.webp` if that file is a different drawing.
- **Spelling.** The studio is written **T!DEMarch Studios**. Places that still show the old
  capitals: `Navbar.jsx` (the name, and the picture description "T!DEMARCH Studios logo"),
  `Footer.jsx` (the large background word, the name beside the logo, the picture description and
  the copyright line), `public/index.html` (page title and description), and the notes in
  `memory/`. Search the whole site for `DEMARCH`.
- **The capitals trap.** Several of those sit inside styles that force capitals (`uppercase`).
  That turns T!DEMarch back into T!DEMARCH on screen even when the text is right. Take the
  forcing off wherever the studio name appears, and check in the browser, not only in the source.
  The same goes for "STUDIOS" typed in capitals beside it: write "Studios".
- Web addresses, file names and ids keep whatever spelling they have. Only what a person reads
  changes. The full list is in `/mnt/project-files/tidemarch-spelling/TIDEMARCH_SPELLING_HANDOFF.md`.

## Part V4. The truth check

Add a test that runs with the site's build and fails if any text a visitor can read (page
source, post files, fact sheet, picture descriptions) contains one of these, in any mix of
capitals:

`game master`, `gamemaster`, `dungeon master`, `AI narrator` as a present feature, `cast `
followed by a capital word, `spell`, `leyline`, `dice`, `combat rules`, `systems live`,
`multiplayer`, `T!DEMARCH`, `WorldWard`.

- One allowed exception, a named line in the test and nowhere else: the fact sheet's "What
  WorldLoom is not" list.
- This also catches the landing page's old sample (`GameMasterCard.jsx`: "Cast Leyline Flare at
  the obsidian gate", "The A.I. Game Master") and `EngineShowcase.jsx` ("Dice rolls & combat
  rules", "14 systems live"). Those were batch 1's ask, part 3. If they are still there, this
  test will fail until they are replaced, which is the point.
- The list is a floor, not the whole rule. Anything new the site says about the game must be
  true of the latest release notes in `docs/releases/`. When unsure, ask us.

## How we will check it

1. `/devlog` lists three posts once they are marked `published`, newest first, and none while
   they are drafts. A draft's address gives "not found".
2. Each post reads the same as its source file, word for word.
3. The feed opens in a feed reader and lists the same posts.
4. `/press` shows both marks on dark and light, every download works, and the zip holds the
   files in the table plus the fact sheet.
5. With each `PRESS_CONTACT_MODE` the page shows the right thing; a form message reaches the
   admin view and the forwarding address, and is not on the waitlist.
6. The studio name reads T!DEMarch in the top bar, footer, tab title and every new page, at phone
   and desktop widths.
7. The truth check passes, and fails when "Game Master" is typed into any page.
8. The top-bar links work from `/devlog` and `/press` as well as from the landing page.
9. No secret, key or personal address is in the repository.

## Not part of this work

- Sign-in on the studio site (batch 3, step B3) and the backer claim pages (batch 4). The devlog
  and press page need no account.
- Comments, a newsletter, or a posting screen.
- Any engine change.
