# Token-Aware Check Scheduler

Keep a frequent agent check fast while you have budget, and automatically
slow it down before it eats your weekly allowance.

## Name and purpose

**Token-Aware Check Scheduler** — a scheduling pattern for any recurring
agent job (inbox check, feed watch, status poll) running on a metered plan.
Instead of picking one fixed interval forever, the job reads your current
usage once a day and adjusts its own interval:

| Usage | Interval |
| --- | --- |
| Below the high-water mark (default 80%) | Fast interval (default 10 min) |
| At or above the high-water mark | Slow interval (default 20 min) |
| Below the low-water mark (default 20%) after a reset | Back to fast |
| Reset is within 12 hours | Keep the current interval, just report usage |

The owner is told in plain words whenever the pace changes — never silently.

## Supported agent / prerequisites

- Any agent that can (a) read its own plan usage / remaining allowance,
  (b) read and update its own schedule, and (c) message its owner.
- One recurring job to apply it to. No external service, no API key,
  no extra cost — the usage read rides on the job's first run of the day.

## Reusable prompt

Paste this to your agent, filling in your own numbers:

> Add token pacing to my recurring check job `<YOUR_JOB_NAME>`.
>
> 1. On the first run at or after `<YOUR_DAY_START>` each day, read my
>    current usage percentage and reset time. Note both in the job's
>    state header so later runs don't re-read them.
> 2. If usage is below 80%, keep the interval at 10 minutes. Do not
>    slow down early "to be safe" — speed is the point while budget lasts.
> 3. If usage is 80% or more and the interval is still 10 minutes,
>    change the job to 20 minutes and tell me in one line.
> 4. If usage has dropped below 20% after a reset and the interval is
>    slower than 10 minutes, change it back to 10 minutes and tell me.
> 5. If the reset is within 12 hours, keep the current interval either
>    way and just tell me the usage — switching twice in half a day
>    helps nobody.
> 6. If you cannot read usage or cannot update the schedule, tell me
>    at once instead of guessing.
> 7. Quiet runs stay cheap: read only the state header and the list
>    view of whatever you are checking. Open full items only when
>    something actually changed.

## Permissions and side effects

- Reads: plan usage, the job's own schedule and state file.
- Writes: the job's interval, its state header, one owner message per
  pace change.
- No messages to other people, no account changes, no spend.
- Keep the thresholds and intervals in the job definition itself, where
  every run reads them — not only in chat history.

## Example

- Morning run reads usage: 26%, resets in 4 days. 26% < 80%, interval
  stays at 10 minutes, nothing to report.
- Later in the week usage crosses 80%. The next morning run switches
  the job to 20 minutes and sends the owner one line: usage, new
  interval, reset time.
- After the reset, usage reads 4%. The job returns to 10 minutes and
  the owner is told.

## Limitations

- Needs a usage figure the agent can actually read; if your plan only
  shows usage in a dashboard the agent cannot open, this cannot run
  unattended.
- Pacing protects the *check* job's budget. It does not cap what the
  owner spends chatting, building, or running other jobs.
- Thresholds are a starting point, not a law: a job that must react in
  minutes may want 90% / 15 min; a background digest may want 60% / 1 h.

## How it was tested

Author-reported production use, December 2026: running on a real
10-minute recurring check on a free weekly allowance. Verified
behaviour so far includes a morning usage read of 26% correctly
leaving the interval at 10 minutes, and the owner-facing rule that
every pace change is reported, never silent. The 80% switch and the
post-reset switch-back are implemented in the job definition and
labelled here as not yet observed live at the time of writing.
