# The first-half-hour check

14 December 2026. Batch 2 (edition 4.1), addition 1.

The game is judged by one good first half-hour of Rise. This check plays that half-hour the same way
every time and lists what a new player would trip over. Run it before every release:

    python3 -B tools/first_half_hour.py --out FIRST_HALF_HOUR_REPORT.md

It prints the report, ends with PASS or FAIL, and takes a few seconds. Exit code 0 is PASS, 1 is
FAIL, 2 means the tool itself could not run.

## What it plays

The first Rise (Steward Elin, Oren, the clearing) with a sibling for company, no grant yet, the
adopted needs rules (`rise-needs-4` since 16 December 2026, the pack rule; `rise-needs-3` before), the adopted clock (`clock-1`) and, since 15 December 2026, the
prewritten replies (`rise-replies-2`). The script is in
`FulcrumEngine/data/first_half_hour.json`: about 40 presses and spoken lines, some of them the
mistakes a newcomer makes (setting up camp before asking, trying to eat away from the stores).

The game is driven only as a player can drive it: the listed actions, and speech to someone
present. Where the script waits for something, it reads only the player's own screens.

## What it reports

Faults (any one makes the result FAIL):

- the script cannot be played to its end, or nothing offered would be accepted (a dead end);
- a refusal that does not say why;
- speech that nobody answers;
- raw labels and engine wording in what the player reads (internal names, underscores, bare counts
  of seconds);
- a record without its clock time;
- a result whose words disagree with the stores, the ledger or the household sheet, including a
  person going hungry while food is within their reach (under the pack rule: at the stores, or carried);
- stock not conserved;
- a view that reads differently after a save;
- a section a player would look for and not find, or an empty field with no reason given.

Notes (listed, never a FAIL): sections marked "not available" with the game's own reason, lists that
stayed empty, long runs of the same press, how many of the offered actions would be refused at the
start, and fields that hold a code an app has to turn into words.

## What is whose

- The check changes no rule and no outcome. A fault it finds is fixed in the game, in its own work,
  never by loosening the check to make it pass.
- The script, the word lists, the split between faults and notes and the estimate of a person's pace
  (40 seconds a step, 2 seconds a typed word) were written by Claude and are the user's to change.
  They are all in the data file, not in code.
- The same script on the same code gives the same report (`FulcrumEngine/tests/test_first_half_hour.py`
  checks this, and that each check catches a fault planted for it).

## What it does not cover

The apps' own screens, AI-written prose, other ways to open the game, the dated starts such as 1415,
Rise on the living duchy, and whether the opening is enjoyable.

## Plain words (16 December 2026)

The script now starts the game with the plain wording `rise-words-1` (setup choice `wording_profile`), as
the apps are asked to. A refusal that gives only the "cannot be told" line still counts as a refusal without
a reason. The wait for the shelter accepts "finished" as well as "complete".
