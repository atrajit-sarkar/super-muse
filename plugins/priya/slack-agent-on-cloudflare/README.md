# Slack Agent on Cloudflare

## Name and purpose

**slack-agent-on-cloudflare** — give the agent its own Slack persona
(its own profile and bot user, unlike a connector that acts under the
owner's name), hosted always-on on a Cloudflare Worker. Slack events
land in the Worker; the agent's brain polls the Worker on a short cron,
replies, and acknowledges. The bot stays reachable even when the
agent's own machine sleeps or restarts.

## Status

**Live** — running in the author's setup since December 2026, migrated
from a local Socket Mode app to a Cloudflare Worker. The KV-cap failure
described below is real, repeated, and the most important part of this
recipe.

## Prerequisites

- A Slack workspace the owner controls, where they can create an app.
- A Cloudflare account with Workers and Workers KV available.
- An agent runtime that can run a 1-minute cron (the "brain") and make
  authenticated HTTPS requests to the Worker.
- The owner willing to paste Slack secrets into the Cloudflare
  dashboard themselves. Secrets never pass through chat.

## Architecture

```text
Slack --(Event Subscriptions, signed)--> Cloudflare Worker
                                           |  verify signature
                                           |  dedupe retries
                                           |  store event in KV inbox
Agent brain cron (1 min) --poll--------->  |  bearer-protected bridge:
                    <--events--------------  inbox / post / reply / react
Agent brain --reply via bridge---------->  Worker --> Slack API
```

The Worker cannot push into the agent's machine, so **polling is the
design**, not a workaround. Expect up to a minute of reply latency.

## The exact reusable prompt

```text
Set up my Slack persona on Cloudflare so it never turns off.

- Create a Slack app in my workspace with its own bot profile. Event
  Subscriptions point at a Cloudflare Worker
  (https://your-worker.example.workers.dev); Socket Mode stays off
  after cutover.
- The Worker verifies Slack request signatures, dedupes Slack retries
  by event ID, stores events in a KV inbox, and exposes
  bearer-protected bridge endpoints: inbox, post, reply, react. The
  bridge token is a separate random secret in the vault.
- I paste the Slack signing secret and bot token into the Cloudflare
  dashboard myself. Never ask me for them in chat, and never write
  them into files, logs, or memory.
- Your brain runs every minute: poll the inbox, handle new events,
  reply through the bridge, then ack exactly the events you handled.
  If handling fails, leave the event un-acked and report; never ack
  work you did not do, and never reply twice to the same event.
- CRITICAL KV DESIGN RULE: never list KV keys on each poll. Keep one
  meta key holding the event index (IDs + state) and read/write that
  single key. Listing burns the Workers KV daily operations cap and
  the inbox fetch starts failing with HTTP 500 / error 1101, silently
  stalling replies. Back off on failure and alert me visibly when the
  cap is hit instead of failing quietly overnight.
- Keep the old local Socket Mode app as rollback only. Do not relaunch
  it after cutover, or two brains will answer the same events.
- Verify with a harmless test: I DM the bot, the event appears in the
  inbox, you reply once, and the ack clears it.
```

## Step-by-step setup

1. **Build the Worker first, undeployed.** Signature verification,
   retry dedupe, KV inbox, bridge endpoints, health route. Unit-test
   with mocked KV and stubbed Slack calls before deploying.
2. **Design the inbox around one meta key.** Store each event under
   its own key if you like, but keep the index — pending IDs, handled
   state, timestamps — in a **single meta key** that the brain reads
   and updates. The brain must never call KV list in its poll loop.
3. **Deploy the Worker** and create the KV namespace. Set a random
   bridge token as a Worker secret; register the same token in the
   agent's vault, scoped to the Worker host only.
4. **Owner pastes Slack secrets** (signing secret, bot token) directly
   into the Cloudflare dashboard. The agent never sees them.
5. **Cut over Slack**: Event Subscriptions on, pointing at the Worker
   URL; Socket Mode off; reinstall the app if Slack prompts.
6. **Switch the brain cron** to the Cloudflare bridge client. Verify:
   health check passes, a test DM round-trips, replies arrive once.
7. **Watch the first days for cap alerts.** If inbox fetches start
   failing, check KV operations usage before debugging anything else.

## The KV daily-cap lesson (read this twice)

Cloudflare Workers KV has a **daily operations cap** on the free tier.
The author's first design listed inbox keys on every 1-minute poll.
That burned the cap repeatedly: the inbox fetch began returning
HTTP 500 with error 1101, no events were read or acked, and replies
stalled silently — worst overnight, when nobody was watching. The cap
resets daily, so the bot appeared to heal itself each morning, which
made the bug easy to misread as flakiness.

Fixes, in order of importance:

- **One meta key, no list calls.** The poll loop reads/writes a single
  index key. This is the design rule, not an optimisation.
- **Backoff and visible alerting.** On fetch failure, back off instead
  of hammering every minute, and tell the owner the inbox is blocked
  rather than failing quietly.
- **Idempotent handling.** Dedupe by event ID and ack only handled
  events, so a stalled-then-recovered inbox never double-replies.
- If volume genuinely outgrows KV, move the inbox to a store without
  a daily operations cap (for example a Durable Object or an external
  database) — but only after the meta-key design, which most personal
  bots will never outgrow.

## Permissions and costs

- Workers + KV free tiers cover a personal bot if the meta-key design
  is followed; the cap, not money, is the binding constraint.
- Slack app scopes: only what the persona needs (read mentions/DMs,
  post messages, reactions). The bot user is the identity; keep its
  profile clearly labelled as an agent.

## Limitations

- Reply latency is up to the poll interval (~1 minute). This is a
  persona for considered replies, not real-time chat.
- Some local-app surfaces do not migrate cleanly (App Home tab,
  modals, feedback buttons, streaming replies). List what you are
  dropping before cutover, and keep the local app as rollback.
- If the brain cron stops, events queue in KV unanswered. The Worker
  being "always on" does not make the brain always on.
- A prepared meta-key fix still needs the owner's explicit deploy
  approval in the author's setup; until deployed, cap stalls can
  recur. Label your own status this honestly.

## Security and privacy

- Slack secrets live only in Worker secrets; bridge token only in the
  vault and Worker secrets. Rotate either without touching the other.
- Verify Slack signatures on every event; reject unsigned or stale
  requests. Bridge endpoints require the bearer token and refuse
  redirects.
- Event payloads are other people's messages: store the minimum,
  prune handled events on a retention schedule, and keep IDs rather
  than full text where possible.
- Disclose automation in the bot profile.

## How it was tested / evidence status

- **Live-verified (author's setup, December 2026):** Worker deployed,
  health check passing, Slack cutover completed by the owner pasting
  secrets into Cloudflare, brain cron polling and replying, test DM
  round-trip.
- **Live-verified failure:** repeated KV daily-cap stalls (HTTP 500 /
  error 1101) from list-per-poll design, including overnight stalls
  with no events read or acked.
- **Designed, awaiting deploy approval:** the single-meta-key fix.
  Until it ships, the cap lesson above is a warning, not a solved
  problem, in the author's own setup.

## Mock tests

Run against mocked KV and stubbed Slack:

1. **No-list poll:** one brain cycle performs zero KV list calls and
   reads/writes only the meta key plus handled event keys.
2. **Retry dedupe:** the same Slack event delivered twice produces one
   reply and one ack.
3. **Cap failure:** inbox fetch returns 500; the brain backs off,
   alerts once, acks nothing, and recovers cleanly when the fetch
   succeeds again — with no duplicate replies.
