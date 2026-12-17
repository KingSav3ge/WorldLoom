# Plan: the studio devlog and the press page (batch 6, task V, edition 4.2)

17 December 2026. Written on the engine side for Ian. Emergent builds it; the work order is
`EMERGENT_WORK_ORDER_BATCH_6_DEVLOG_PRESS.md` in this folder. Nothing here touches the engine or
any game rule, and nothing was changed in a repository.

## In one paragraph

The T!DEMarch Studios site gets two new pages. **The devlog** is a short, dated post for each
release, written for players from the release notes, saying what changed, what it means for play
and what is not working yet. **The press page** holds the studio logo and the WorldLoom icon to
download, a one-page fact sheet, a few real screenshots and a way to reach the studio. Both follow
one rule: the site says only what the game does today. A check in the site's own tests stops the
old claims (an "A.I. Game Master", spells, dice) from coming back.

## Why now

- The Kickstarter launches on Wednesday 27 January 2027 and runs 20 days. Backers and writers
  will look for proof that the game is real and moving. A devlog made from real releases is that
  proof, and it costs little because the release notes already exist.
- The audit of 13 December 2026 found the site describing a different game: a player who casts
  "Leyline Flare", an "A.I. Game Master", "dice rolls and combat rules" and "14 systems live".
  Batch 1's work order asked Emergent to fix the landing page. The new pages must not repeat it.

## The devlog

### What a post is

One post per release. Each has a title, the release it covers, the date, a two-line summary, and
three fixed parts:

1. **What changed** in plain words.
2. **What it means when you play.**
3. **Not working yet.** The honest list, shown in full with its figures (Ian's choice,
   17 December 2026: "Show it in full").

No rule codes, no file names, no test counts unless they tell a player something (for example
"the opening half hour went from 21 rough spots to none").

### Where posts come from

```
release notes (docs/releases/CHANGES_x.md)
        |
        v
player-facing draft, written with each release
(docs/releases/devlog/ in the WorldLoom repository)
        |
        v
Ian reads it and says yes          <- Ian's choice, 17 December 2026
        |
        v
Emergent's site shows it at /devlog
```

- From 4.2 on, every release thread writes the draft at the same time as the release notes, so a
  post never waits on someone remembering.
- The first three drafts (4.0, 4.1 and 4.1.1) are in `devlog/` in this folder, ready for Ian to
  read.
- The site reads the posts as plain text files. No editor, no separate log-in and no database are
  needed. A post goes live when its file is marked `published`.

### What the site shows

- `/devlog`: newest first, each with title, date, edition and the two-line summary.
- `/devlog/<name>`: the whole post.
- A feed address (`/devlog/feed.xml`) so readers and news sites can follow without an account.
- A "Devlog" link in the top bar and the footer, and the newest post's title on the landing page.

### Beyond releases

The audit also suggested a post now and then from real simulation runs, such as what happened to
the duchy over 25 years. The 4.0 and 4.1 drafts already carry a short duchy section. A longer
duchy post is worth writing when the 25-year run finishes; it is not part of this batch.

## The press page

One page at `/press` with five parts:

1. **Logos to download.** The studio badge Ian chose on 13 December 2026 (the Hearth and Sunrise
   one: a carved gold T! in a tide-dial ring over a sunrise sea) and the WorldLoom icon (gold star
   over the arched loom). Ready-made files are in `press-kit/` in this folder: a drawing file that
   scales to any size, and pictures at 2048, 512 and 192 pixels, plus the pair image with both
   names lettered.
2. **Fact sheet.** `press-kit/FACT_SHEET.md`. Every line on it is true of release 4.1.1 or of
   the approved Kickstarter. It also has a short "what WorldLoom is not" list.
3. **Screenshots.** Real captures of the build only. Twenty exist from the Kickstarter proof
   (`/mnt/project-files/kickstarter-proof/screenshots/`), taken of the Windows app's typed-command
   screen. My suggestion is to start with six of them and swap in Ian's own captures when he has
   them. No mock-ups and no AI-made pictures presented as the game.
4. **Kickstarter.** The same block the site already plans from batch 4 (before launch, live,
   ended), reused, not built twice.
5. **Contact.** A short form on the page (Ian's choice, 17 December 2026: "Form on the page").
   No address is shown. A press mailbox can be added later by changing one setting.

## Spelling and what may be said

- The studio is written **T!DEMarch Studios** everywhere a person reads it. The site today still
  shows T!DEMARCH in the top bar, the footer and the picture descriptions, and a style rule that
  forces capitals would undo the fix on screen. The work order lists the places.
- The site may not mention, as things the game has: an A.I. game master or any AI that runs the
  world, spells or magic, dice, a count of "systems live", multiplayer, voiced narration, or a
  release date. What is true: the Fulcrum Engine decides every outcome, and a player's words are an
  attempt that can fail.
- On AI: the build has no AI narration. 4.1.1 added an optional connection that can help read
  typed words; it is switched off and has not been tried live. The site says exactly that or says
  nothing.
- Ian's personal finances appear nowhere. The only money on the site is the campaign's own public
  facts: the goal, the tiers and the dates.

## Ian's choices (all three answered by card, 17 December 2026)

1. **Who lets a post go public.** "I approve each post". Nothing goes public without his yes.
2. **Whether posts carry the "Not working yet" part.** Answered 17 December 2026: "Show it in
   full".
3. **How the press reach the studio.** "Form on the page".

## Things I assumed, for Ian to correct

- The press page names the studio and "Saint John, New Brunswick, Canada", and does not name Ian
  or give a personal address. If he wants to be named as founder, it is one line.
- Posts are signed "T!DEMarch Studios", not by a person.
- Posts carry the real release dates (15, 16 and 17 December 2026), even though three in three
  days looks busy.
- Six starting screenshots: the first morning, a spoken line, the engine refusing an attempt in
  the dark, cooking, the household tab and the view after seven days.
- The devlog has no comments. Readers reply through the Kickstarter page or the contact route.
- The fact sheet's short description of the game is my wording, built from the brief and the
  release notes.

## What is not done

- Nothing is built. This is a plan, a work order, drafts and picture files.
- I read the studio site's code as it stood on the Emergent branch on 13 December 2026. If
  Emergent has changed it since without pushing, the file names in the work order may be out of
  date.
- The logo files were made in the cloud from the chosen drawing and checked by eye at 512 pixels.
  They have not been checked on the live site.
