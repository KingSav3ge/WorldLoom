# Phase 1 journeys

- id: JRN-1
  steps: Open the preview URL, sign in as admin, open the Library.
  expected: The Library shows the 1415 and Rise start cards. The engine status shows no failure banner.

- id: JRN-2
  steps: As a signed-in player, start a 1415 game (Quick), take one listed action, open Chronicle.
  expected: The story feed shows the engine's committed result. Chronicle lists that record.

- id: JRN-3
  steps: Engine host is stopped, then the player tries an action on Play.
  expected: A visible error appears. No new story entry is added.

- id: JRN-4
  steps: A player with a paid plan period redeems a gift of 1 month, then the admin refunds part of it (billing_rules tests).
  expected: Stored gift time equals the exact expected seconds. No rounding to days.

- id: JRN-5
  steps: Stripe webhook delivers charge.refunded for a Narrator Plan subscription invoice.
  expected: That subscription payment shows as refunded (or partially refunded) on the Billing page. An unmatched event is logged.

- id: JRN-6
  steps: Admin partly refunds a purchase, then refunds again for the rest.
  expected: The second refund succeeds. The status becomes refunded. A third refund attempt is rejected with a message saying nothing remains to refund.

- id: JRN-7
  steps: Admin attempts a refund larger than the remaining amount.
  expected: Rejected with a clear message. Nothing changes.

- id: JRN-8
  steps: The player shares a storybook, copies the link, moves the campaign to Trash, opens the link signed out.
  expected: The link shows "not found". The public API returns 404.

- id: JRN-9
  steps: Restore the campaign from Trash, then reopen the same link.
  expected: The storybook shows again. (interpreted)

- id: JRN-10
  steps: With Stripe configured, open the Store and buy the Narrator Plan.
  expected: Only Stripe checkout is offered. A direct call to the simulated checkout endpoint is rejected, and the plan record is unchanged.

- id: JRN-11
  steps: Trigger an engine refresh while polling the library endpoint.
  expected: Zero failed requests. The new host runs on a second port before the switch. A failing trial leaves the old host serving.

- id: JRN-12
  steps: Open the footer link "About and credits".
  expected: The page lists front-end libraries with their licences and the outside services used (e.g. Stripe, OpenAI/Anthropic/Gemini via Emergent, fal.ai, Emergent auth/storage).

- id: JRN-13
  steps: Open sign-up, the footer and the Stripe checkout step, then click "Terms of Use" and "Privacy Policy" in each.
  expected: Each link opens a page reading "Terms coming before launch".
