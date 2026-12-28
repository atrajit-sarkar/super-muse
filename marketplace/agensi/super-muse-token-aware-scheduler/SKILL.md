---
name: super-muse-token-aware-scheduler
description: Recommend a safe polling interval for an existing metered background agent job using reported usage, next reset time and prior pacing state. Use for quota-aware recurring checks, not real-time alerts or account management.
license: MIT
---

# Super Muse: Token-Aware Scheduler

Review one existing, non-time-critical recurring job. Produce a recommendation; this skill never creates, modifies or runs a schedule. It does not retrieve usage from a provider, connect to an account, send messages, or purchase tools.

## Workflow

1. Identify the job and ask for (or use explicitly supplied, current, read-only) usage percent, reset timestamp, current interval, and current local time. Read the input contract in `references/input.md`. Do not use a guessed number or an inferred reset. If the job must meet a response-time commitment, check that both intervals satisfy it before recommending a change.
2. Read prior pacing state if supplied for this same job, plan and local timezone. Use no state on the first review. Do not combine state from separate jobs or different allowance periods without evidence.
3. Run `scripts/recommend.py` as shipped using Python 3.9+ with the JSON object on standard input. If executing a temporary copy, supply only that JSON; the script is self-contained and needs no other files. Use data-only stdin, not interpolated shell code. If Python is unavailable, explain the decision rules and label the result as a manual recommendation, not a tested script result.
4. Report current and recommended interval, usage, reset, reason, and estimated checks per 24 hours. Explain that this is a wake-count estimate, not measured token savings. For an unchanged or invalid reading, say why and what information is missing. Never present a recommendation as an applied change.
5. Return the proposed state for the next review. Retain it only if the owner chooses to store it and, if a change was separately authorized, the actual interval has been verified. Repeat reads in the same local day should not trigger a second recommendation unless the prior action was not committed.

## Decision policy

Defaults: fast 10 min, slow 20 min, high water 80%, low water 20%, hold 12 hours.

- Missing/invalid reading: preserve actual interval; ask for fresh evidence.
- A future reset no more than 12 hours away: hold current interval. A past reset does not prove a rollover.
- Otherwise usage at least 80%: recommend slow.
- Below 80%, keep fast if already fast. Return from slow to fast below 20% or with verified rollover (new period ID, or old reset passed and a later future reset reported).
- From slow at 20–79%, absent that evidence, stay slow. If state is missing/stale, rebuild it with a recovery flag; on a later local date, with usage below 80% and a reset more than 12 hours away, recommend fast once. High usage clears this flag; hold preserves it.
- An interval outside the configured pair is not silently overwritten. Ask the owner to reconcile it.

The defaults follow the Super Muse Token-Aware Check Scheduler pattern. This edition deliberately separates decisions from execution: real schedule edits, notifications, locks and retry handling remain the responsibility of the host and require appropriate authorization. Daily checks can miss a sudden increase in usage; this cannot guarantee a quota lasts.

## Example

Given usage 83%, a fresh reset three days away and a 10-minute current interval, the recommendation is 20 minutes (144 to 72 wakes/day). The schedule is unchanged until the owner separately applies it.
