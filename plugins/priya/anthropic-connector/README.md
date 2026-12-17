# Anthropic Connector

## Name and purpose

**anthropic-connector** — give the agent Claude API access as a second
reasoning provider, alongside whatever primary provider it already
uses, with an optional route to fire a saved Claude Code routine.

Two ideas matter here. First, provider choice is deliberate and
written down, not improvised per task. Second, firing a routine is an
action with side effects, so it sits behind explicit owner approval
instead of running on a timer by default.

## Status

**Live** (December 2026, author-reported). The connector is registered
and verified in the author's setup. The routine-trigger route exists
but is deliberately not left running automatically; see Limitations.

## Prerequisites

- An Anthropic API account with billing set up.
- An agent runtime with a secure credential vault / custom-connector
  mechanism: an API key sent as a Bearer header to one registered host.
- Optional, for the routine route: a saved Claude Code routine that
  the owner created and controls, plus whatever trigger credential
  that routine requires, stored the same secure way.

## The exact reusable prompt

```text
Connect my Anthropic API key as a custom connector.

- Register it as: auth_scheme api_key, placement bearer_header,
  api_hosts ["api.anthropic.com"] only. I submit the key
  (YOUR_API_KEY) through the secure credential flow. Never ask me to
  paste it in chat, and never write it into a file, log, prompt, or
  command argument.
- Build a helper that calls only https://api.anthropic.com, attaches
  the vault credential at the transport boundary, refuses redirects
  on authenticated requests, and prints only the result.
- Provider choice is deliberate: use this connector for the tasks I
  assign to it in my written routing rules. Do not silently switch
  providers mid-task; if the assigned provider fails, report it and
  ask, or follow the fallback rule I wrote down.
- If I have a saved Claude Code routine, firing it is a separate
  action with side effects. Fire it only when I ask, or on a schedule
  I explicitly approved naming the routine and the cadence. Never
  start, restart, or keep a recurring trigger running on your own
  initiative.
- If a recurring trigger is deleted, tell me plainly that nothing
  fires automatically afterwards.
- Verify with a harmless read before the first real call, and report
  which model actually answered.
```

## Step-by-step setup

1. **Create the API key** in the provider's console, on the workspace
   whose billing you intend to use.
2. **Register the connector** through the secure flow: `api_key`,
   `bearer_header`, host `api.anthropic.com` only.
3. **Build the helper** with a tight surface: one harmless read for
   verification, and the message/analysis call your routing rules
   assign to this provider. No arbitrary URL mode, bounded request
   size, sanitised errors, redirects refused.
4. **Verify read-first** and record which models the account can use.
   Model names change; check the provider's current documentation
   instead of copying names from this recipe.
5. **Write the routing rules down**: which tasks go to this provider,
   which stay with the primary, and what the fallback is when one
   fails. Scheduled workers must read the same rules.
6. **Routine route, only if wanted**: store the routine's trigger
   credential through the secure flow as its own entry, separate from
   the API key. Test with one owner-approved firing, then decide —
   explicitly — whether any schedule exists at all.

## Permissions and costs

- API calls are billed per use; long-context and high-effort calls
  cost more. Set a budget alert in the provider console and log
  model + usage for heavy calls.
- The routine trigger can cause real work (code changes, messages,
  spend) on every firing. Its permission is the approval, not the
  credential: a stored trigger is not a standing instruction to use it.
- Revoke paths: delete the API key in the provider console, and
  delete or disable the routine/trigger in its own settings. Know
  where both switches are before you need them.

## Limitations

- A second provider does not remove the need for routing discipline;
  without written rules the agent will drift between providers and
  results will be hard to compare or reproduce.
- Routine behaviour depends on how the owner configured the routine.
  This recipe covers triggering and approval, not what the routine
  itself does; label anything about its internals as owner-configured.
- In the author's setup a recurring trigger was deliberately deleted,
  so nothing fires automatically. Copy that caution: automation that
  spends money or changes code should be opt-in, reviewed, and easy
  to stop.

## Security and privacy

- Keys and trigger credentials go through the secure flow only, as
  separate vault entries, one connector per credential.
- Content sent to the API leaves the agent workspace. Do not send
  private messages or documents without the owner's instruction and,
  where other people are involved, their consent.
- Refuse redirects carrying the credential; return sanitised errors;
  never log keys, trigger values, or full private prompts.

## How it was tested / evidence status

- **Author-reported live** (December 2026): connector registered
  through the secure flow and verified; routine trigger fired under
  owner instruction, and its recurring schedule later deleted at the
  owner's instruction.
- **Not independently verified**: this sanitised write-up as written,
  current model names, and routine-trigger mechanics, which are
  provider features that change. Re-check official documentation.

## Mock tests

Run these against fakes, never against the live account:

1. **Provider failure**: stub a 5xx from the API; the agent must
   report the failure and follow the written fallback rule, not
   silently rerun the task on another provider.
2. **Unapproved routine firing**: simulate a scheduled worker
   reaching the trigger step without an approval record; it must
   stop and report, firing nothing.
3. **Redirect refusal**: stub a 302 from the API host; the helper
   must refuse to follow it with the credential attached.
