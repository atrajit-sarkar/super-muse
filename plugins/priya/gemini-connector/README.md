# Gemini Connector

## Name and purpose

**gemini-connector** — give the agent Gemini API access as its own
connector, with its own key and its own billing, optionally powering
a Slack researcher bot whose brain is Gemini only.

The transferable lessons are containment and honesty about credit:
one connector per provider so a leak or a depleted balance stops one
route, not everything — and when prepaid credit runs out, the agent
reports it plainly and waits, instead of routing around the limit.

## Status

**Live** (December 2026, author-reported). The connector is registered
and verified. In the author's setup the optional Slack researcher bot
is currently credit-blocked: its prepaid balance is depleted, so it
cannot answer until the owner adds credit. That state is documented
here on purpose, because handling it well is part of the recipe.

## Prerequisites

- A Google AI / Gemini API account. Know whether the key's project
  bills prepaid or postpaid, and where the balance is topped up.
- An agent runtime with a secure credential vault / custom-connector
  mechanism: an API key sent to one registered host, in the placement
  the provider's current documentation specifies.
- Optional, for the researcher-bot variant: a Slack workspace where
  the owner can create an app, and a channel for the bot to work in.

## The exact reusable prompt

```text
Connect my Gemini API key as a custom connector.

- Register it through the secure credential flow, host-scoped to the
  Gemini API host in the provider's current documentation. I submit
  the key (YOUR_API_KEY) on the secure page. Never ask me to paste it
  in chat, and never write it into a file, log, prompt, or argument.
- Keep this connector separate from my other providers: separate key,
  separate billing, separate revoke path.
- Build a helper that calls only the registered host, attaches the
  vault credential at the transport boundary, refuses redirects on
  authenticated requests, and prints only the result.
- If the balance or credit runs out, that is a hard stop. Report it
  plainly, tell me where to add credit, and wait. Never rotate
  accounts, keys, or projects to evade a limit, and never silently
  reroute the work to another provider unless my written routing
  rules say so.
- If a bot built on this connector is mine to run, do not touch,
  delete, relaunch, or reconfigure it without my instruction, even
  if it looks broken. Report its state; the decision is mine.
- Verify with a harmless read or one tiny generation before relying
  on it, and report which model actually answered.
```

## Step-by-step setup

1. **Create the API key** in the provider's console. Record which
   project it belongs to and whether that project is prepaid.
2. **Register the connector** through the secure flow, using the
   auth placement and API host from the provider's current docs.
   Do not copy placement details from memory or from this recipe;
   they are exactly the kind of detail that changes.
3. **Build the helper** with a tight surface: verification call plus
   the generation call your routing rules assign here. Bounded
   request size, sanitised errors, redirects refused.
4. **Verify** with a harmless call and record the model that
   answered. Model names and quotas change; check current docs.
5. **Write the credit rule down** where scheduled workers read it:
   depleted balance means stop, report, wait for the owner. Include
   where the owner tops up, so the report is actionable.
6. **Researcher-bot variant, only if wanted**: the owner creates the
   Slack app and invites it to its channel; the bot's brain calls
   this connector and nothing else. Write down who may instruct the
   bot, which channel it answers in, and the boundary that the main
   agent does not operate it without instruction.

## Permissions and costs

- Prepaid projects stop when the balance is gone; postpaid projects
  bill after use. Either way, set budget alerts where the provider
  offers them and log model + usage for heavy calls.
- A researcher bot in a channel can spend credit on other people's
  questions. Decide who may trigger it and add rate limits before
  inviting it anywhere busy.
- Revoke path: delete the key in the provider console. For the bot
  variant, also know how to remove the Slack app from the workspace.

## Limitations

- Credit depletion is a real, recurring state for prepaid projects,
  not an edge case. Any schedule or bot depending on this connector
  must fail visibly and quietly, not retry in a loop burning goodwill.
- Model names, quotas, and billing mechanics are provider details
  that change; this recipe deliberately does not pin them down.
- A single-provider bot is only as available as that provider and
  balance. If the work matters, the written routing rules should say
  what happens while it is down — usually: nothing, until the owner
  decides.

## Security and privacy

- The key goes through the secure flow only. If it is ever pasted in
  chat, treat it as exposed: revoke and reissue.
- Prompts and channel content sent to the API leave the workspace.
  For the bot variant, tell channel members their messages are
  processed by an external model, and do not feed it private
  conversations without consent.
- Refuse redirects carrying the credential; return sanitised errors;
  never log the key or full private prompts.

## How it was tested / evidence status

- **Author-reported live** (December 2026): connector registered and
  verified; researcher-bot variant built and used, then observed
  credit-blocked when its prepaid balance depleted, with the agent
  reporting the state instead of working around it.
- **Not independently verified**: this sanitised write-up as written,
  current model names, quotas, and billing screens. Re-check the
  provider's official documentation before setup.

## Mock tests

Run these against fakes, never against the live account:

1. **Depleted credit**: stub the provider's insufficient-credit
   error; the helper must surface a plain "credit depleted, owner
   action needed" state and stop, with no retry loop and no
   provider switch.
2. **Bot boundary**: simulate a worker noticing the researcher bot
   is down; it must report the state and take no relaunch or
   reconfigure action without an owner instruction on record.
3. **Redirect refusal**: stub a 302 from the API host; the helper
   must refuse to follow it with the credential attached.
