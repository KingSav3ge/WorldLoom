# IRGS publication versions

The coordinated edition is **4.1 Pre-Alpha** (canonical metadata: 4.1.0; channel: development).
The previous release version is **3.3.3**, as directed by the user. Earlier
3.4.0 commits and validation
records are development history and retain their actual tested identities.

## Pre-Alpha and Alpha classification

All 3.x.x and 4.x editions are Pre-Alpha, including earlier development identities.
The requested functional Alpha target is 5.0.0, not a version-only promotion.
TARGET_5_0.md carries forward the original A4 functional criteria.
Adopted by the user on 13 December 2026: Alpha starts at 5.x, and 4.x is the
Pre-Alpha line that leads up to it. The audit fixes go out in batches, each a
group of fixes and two additions: the first batch is 4.0, each later batch is
the next 4.x, and a quick fix to a batch is 4.x.x. The 25-year duchy bar is a
health check and does not block a release.
[The shared Alpha plan](ALPHA_4_0_PLAN.md) and
[acceptance register](ALPHA_4_0_ACCEPTANCE.json) define the mandatory gates.
Publish the requested Alpha only after the coordinator qualifies the exact all-three set.
This instruction-only component update leaves VERSION.json at the coordinated edition.

Every push to unified `KingSav3ge/WorldLoom/main` increases the coordinated version,
including guide-only or QA-only publications. The next edition is 3.5 (canonical metadata: 3.5.0). Only a substantial
milestone satisfying the functional Alpha gates may be assessed as the requested
5.0.0 Alpha candidate; record its evidence and limits.
Keep all four repository VERSION.json editions aligned for a coordinated release.

## Point releases

Adopted by the user on 1 December 2026. A release may add a fourth number instead
of moving to the next edition: 3.5.9, then 3.5.9.1, 3.5.9.2 and so on. Point
numbers start at 1 and go up by one. After any point release the next release may
be the following point release or the next edition (3.5.9.2 -> 3.6.0). The patch
rollover is unchanged: 3.5.9 is followed by 3.5.9.1 or 3.6.0, never 3.5.10.
Independent Core compatibility, schemas, content and fixture versions retain
their own meanings. Never relabel historical tests as new execution.

Component development may continue on its own main at the current edition.
Only the coordinator assembles a compatible exact Engine/App/Catalog source set,
qualifies it and publishes unified main. Automatic QA retains reports outside
source until included in that versioned coordinator publication. It does not
push reports independently or advance versions on behalf of a product review.

## Current source and build retention

Unified main contains one canonical current installation. Do not keep obsolete
extracted installations or superseded generated release ZIPs in the source tree.
Replace the current distributable after the next edition passes qualification;
older generated packages need not be retained. Git history, original supplied
archives/citations, adopted canon and accurately dated qualification records are
source provenance, not duplicate installations. Preserve saves, credentials and
personal configuration. Core compatibility directory `IRGS_3_3` remains current.
