# Third-party notices

Everything in this repository belongs to Ian Brent Cameron, trading as
T!DEMARCH Studios, under the proprietary licence in LICENSE. The only exceptions
are the third-party components and content listed below, which stay under their
own licences. Where a listed licence conflicts with LICENSE, the listed licence
governs that material.

## Fonts (WorldLoom local app)

Bundled in `WorldWard/` as `.woff2` files, with their licence texts in
`WorldWard/licenses/`. Every font is under the **SIL Open Font License 1.1**:

| Font | Licence text |
| --- | --- |
| Newsreader | `licenses/newsreader-OFL.txt` |
| Fraunces | `licenses/fraunces-OFL.txt` |
| Instrument Sans | `licenses/instrument-sans-OFL.txt` |
| IBM Plex Mono | `licenses/ibm-plex-mono-OFL.txt` |
| IM Fell English | `licenses/im-fell-english-OFL.txt` |
| IM Fell English SC | `licenses/im-fell-english-sc-OFL.txt` |

The fonts may be bundled and redistributed with the software, but they may not
be sold on their own.

## Python (Windows package)

The Windows package (`tools/package_windows.py`) includes the official CPython
for Windows (version pinned in the tool), published by the Python Software
Foundation under the **PSF License Agreement** and related licences. The full
text ships in the package at `WorldWard/runtime/python/LICENSE.txt`, along with
the licence files of the bundled `pip` and its vendored packages.

## SCP Foundation campaign drafts (Catalog)

`catalog/design/campaign_drafts/scp_foundation_v1/` adapts the SCP Foundation
setting and terminology created by the SCP Wiki community
(https://scp-wiki.wikidot.com/). That directory and anything derived from it are
licensed under **Creative Commons Attribution-ShareAlike 3.0 Unported**
(https://creativecommons.org/licenses/by-sa/3.0/), **not** under the proprietary
licence. Credits, sources and the changes made are in its `ATTRIBUTION.md` and
`source-guide.md`. Any game build that includes this material must show the
attribution to players and keep the material under CC BY-SA 3.0. The rest of
WorldLoom isn't affected, as long as the SCP material stays separate content.

## Research references (Catalog)

The research packets in `catalog/research/` cite published sources, including
these:

- Met Office climate averages;
- the UKCEH Land Cover Map;
- Agricultural Land Classification guidance;
- Forest Research;
- the Old World Drought Atlas;
- British Geological Survey publications;
- historical works listed in each packet's `SOURCES.md` or `sources.json`.

Facts and short quotations are cited for research only; the packets are not
redistributed datasets. `regions_first_v1/data/climate_normals.json` reproduces
some Met Office climate average values, which the Met Office generally publishes
under the UK **Open Government Licence v3.0**. If any of these values, or data
derived from any listed source, ships in the game, record that source's licence
here first and give the attribution it requires.

The Historical Grand Archive (`catalog/historical_details/`) carries its own
source and rights records inside the archive. Those records govern its contents.

## Web app (`Emergent/`)

### Front-end libraries

These libraries are bundled into the JavaScript sent to players' browsers. All
are under permissive licences that require keeping their copyright and licence
notices; the built bundle and this file do that.

| Package | Version | Licence |
| --- | --- | --- |
| @hookform/resolvers | 5.0.1 | MIT |
| @radix-ui/react-accordion | 1.2.8 | MIT |
| @radix-ui/react-alert-dialog | 1.1.11 | MIT |
| @radix-ui/react-aspect-ratio | 1.1.4 | MIT |
| @radix-ui/react-avatar | 1.1.7 | MIT |
| @radix-ui/react-checkbox | 1.2.3 | MIT |
| @radix-ui/react-collapsible | 1.1.8 | MIT |
| @radix-ui/react-context-menu | 2.2.12 | MIT |
| @radix-ui/react-dialog | 1.1.11 | MIT |
| @radix-ui/react-dropdown-menu | 2.1.12 | MIT |
| @radix-ui/react-hover-card | 1.1.11 | MIT |
| @radix-ui/react-label | 2.1.4 | MIT |
| @radix-ui/react-menubar | 1.1.12 | MIT |
| @radix-ui/react-navigation-menu | 1.2.10 | MIT |
| @radix-ui/react-popover | 1.1.11 | MIT |
| @radix-ui/react-progress | 1.1.4 | MIT |
| @radix-ui/react-radio-group | 1.3.4 | MIT |
| @radix-ui/react-scroll-area | 1.2.6 | MIT |
| @radix-ui/react-select | 2.2.2 | MIT |
| @radix-ui/react-separator | 1.1.4 | MIT |
| @radix-ui/react-slider | 1.3.2 | MIT |
| @radix-ui/react-slot | 1.2.0 | MIT |
| @radix-ui/react-switch | 1.2.2 | MIT |
| @radix-ui/react-tabs | 1.1.9 | MIT |
| @radix-ui/react-toast | 1.2.11 | MIT |
| @radix-ui/react-toggle | 1.1.6 | MIT |
| @radix-ui/react-toggle-group | 1.1.7 | MIT |
| @radix-ui/react-tooltip | 1.2.4 | MIT |
| @tanstack/react-query | 5.101.4 | MIT |
| axios | 1.20.0 | MIT |
| class-variance-authority | 0.7.1 | Apache-2.0 |
| clsx | 2.1.1 | MIT |
| cmdk | 1.1.1 | MIT |
| date-fns | 4.1.0 | MIT |
| dayjs | 1.11.13 | MIT |
| embla-carousel-react | 8.6.0 | MIT |
| framer-motion | 11.18.0 | MIT |
| input-otp | 1.4.2 | MIT |
| lodash | 4.18.1 | MIT |
| lucide-react | 0.516.0 | ISC |
| next-themes | 0.4.6 | MIT |
| prop-types | 15.8.1 | MIT |
| react | 19.0.0 | MIT |
| react-day-picker | 8.10.1 | MIT |
| react-dom | 19.0.0 | MIT |
| react-hook-form | 7.56.2 | MIT |
| react-is | 19.0.0 | MIT |
| react-resizable-panels | 3.0.1 | MIT |
| react-router-dom | 7.18.4 | MIT |
| recharts | 3.6.0 | MIT |
| sonner | 2.0.3 | MIT |
| swr | 2.3.8 | MIT |
| tailwind-merge | 3.2.0 | MIT |
| tw-animate-css | 1.4.0 | MIT |
| uuid | 11.1.1 | MIT |
| vaul | 1.1.2 | MIT |
| zod | 3.24.4 | MIT |

Their development tools (build, lint, test) are not shipped to players.

### Server libraries and services

The server (`Emergent/backend`, Python, listed in `requirements.txt`) runs on
the studio's host and is not distributed to players. Its libraries' licences
still apply, and their notices are kept there.

The web app also uses these outside services under their own terms:

- Emergent: hosting, Google sign-in, the AI model gateway and email delivery
  (Resend);
- OpenAI, Google (Gemini) and Anthropic (Claude): narration, images, speech and
  transcription;
- fal.ai: image-to-video;
- Stripe: payments.

Content generated through these services is subject to their terms. Players
are told about them in the Privacy Policy.

## Fulcrum Engine

The Fulcrum Engine (`FulcrumEngine/`) ships no third-party code beyond the
standard Python library.
