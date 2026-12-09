# WorldWard 3.5.9.7 Pre-Alpha: licensing

There's no change to play. Every repository and the packages now carry the
studio's licence.

- **Proprietary licence** (the user's decision, 9 December 2026). WorldWard,
  the Fulcrum Engine, the app and the Catalog are copyright Ian Brent Cameron,
  trading as T!DEMARCH Studios, all rights reserved. Each repository now has a
  `LICENSE` and a `THIRD_PARTY_NOTICES.md`. The repositories stay public: the
  licence allows people to view the code but grants no right to use it.
- **Third-party material keeps its own licences:**
  - fonts: SIL OFL 1.1;
  - the Python bundled in the Windows package: PSF License;
  - the web app's 57 front-end libraries: MIT, Apache 2.0 and ISC;
  - the SCP Foundation drafts: CC BY-SA 3.0, kept as separate content with
    their credits.

  Research sources are listed, with a rule to record each one's licence before
  any data derived from it ships in the game.
- **Player terms (drafts):** `docs/legal/TERMS_OF_USE_DRAFT.md` and
  `docs/legal/PRIVACY_POLICY_DRAFT.md`. The privacy draft was written from what
  the web app actually stores and sends. Both are marked as drafts for legal
  review, with placeholders for the age limit, jurisdiction, retention periods
  and contacts.
- **Rules for every agent:** `docs/legal/LICENSING.md`.
- **Emergent:** its work order now covers a credits page, linking the terms and
  privacy policy (shown only after legal review), SCP attribution, and checking
  new dependencies.

## Checks

- Engine: release verification.
- App: unit suite and 168 interface checks.
- Catalog: verification passed.
- Four browser qualifiers, run from a fresh clone.
