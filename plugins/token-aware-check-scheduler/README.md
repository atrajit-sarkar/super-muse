# Token-Aware Check Scheduler

Keep a frequent background check fast while you have budget, and
automatically slow it down before it eats your weekly allowance.

## Name and purpose

**Token-Aware Check Scheduler** — a scheduling pattern for one existing
recurring agent job (inbox check, feed watch, status poll) running on a
metered plan. Instead of picking one fixed interval forever, the job
reads your current usage once a day and adjusts its own interval.

### What this adds (and what it is not)

Other recipes already adjust *polling inside an active chat* — checking
every few seconds while a conversation is live, then backing off. This
recipe solves a different problem: pacing a *background* recurring check
over a whole allowance period (typically a week), so a 10-minute check
does not quietly consume the budget needed for everything else. The two
compose: active-chat polling decides how fast to react inside a
conversation; this decides how often the background job wakes up at all
when usage is high.

Applying it to an existing check takes three edits to that one job, and
nothing else:

1. Add the decision rules below to the job's own definition, where every
   run reads them.
2. Add the state fields below to the job's existing state header.
3. Let the job's first run of each day do the usage read.

No second watcher job is created, the active-chat loop is untouched, and
scheduled posts or other jobs keep their own schedules — only this one
check's interval changes. Merging or copying this prompt changes no
running job by itself; nothing happens until an owner applies it to a
specific job and that job next runs.

## Decision rules (single order, used everywhere)

Evaluate in exactly this order on the first run at or after the owner's
day-start in the configured timezone, once per local date:

1. **Read.** Read usage percent and the next reset timestamp. If either
   cannot be read, keep the current interval, send at most one failure
   alert per local date, and do not mark today as checked (see
   "Failure handling").
2. **12-hour hold.** If the reset is in the future and
   `0 < time_until_reset <= 12 hours` (exactly 12 hours counts as hold),
   keep the current interval — do not switch in either direction — and
   report usage, current interval and reset time once for that reset
   timestamp. A reset timestamp at or before now is *not* an upcoming
   reset, so skip the hold and continue — but a stale timestamp alone
   does not prove a rollover happened (see rule 4 for what does). Keep
   any recovery flag set during a hold; it is evaluated on a later
   eligible read.
3. **Slow down.** Else, if usage is at or above the high-water mark
   (default 80%), set the slow interval (default 20 minutes) and clear
   any recovery flag — the job is now legitimately slow. If it is
   already slow, change nothing and send no repeat notification.
4. **Speed back up.** Else (usage below 80%), set the fast interval
   (default 10 minutes) when any of these holds:
   - the job is already fast (nothing changes, no notification), or
   - usage is below the low-water mark (default 20%) — the normal
     post-reset case, or
   - a rollover is reliably confirmed since the job slowed down and
     usage is below 80%. Reliable evidence is only one of: (a) a new
     allowance-period ID different from the stored one, or (b) the
     previously stored reset boundary has passed *and* a fresh next
     reset timestamp in the future beyond that boundary is reported.
     A usage drop alone is not evidence — a correction from 81% to 79%
     with the same future reset time keeps the job slow with no change
     message — and neither is a stale reset timestamp by itself. This
     escape hatch covers a genuine first post-reset sample that is
     already 25% or 50%: the job returns to fast instead of staying
     slow for another week waiting to fall below 20%, or
   - a persisted recovery flag from an earlier missing-state read is
     due (see below).
   If the job is slow, usage is 20–79%, no rollover is reliably
   confirmed, and the state at entry was missing or stale, stay slow
   for that day, rebuild the state fields, and persist
   `recovery_pending: true` with `recovery_set_local_date` set to
   today. This flag — not reset detection — is the missing-state
   fallback, and it survives the state becoming valid. On the next
   eligible daily read (a later local date; same-day repeats do
   nothing), if the flag is set, usage is below 80%, and the reset is
   more than 12 hours away, restore the fast interval once, verify it
   by re-reading the schedule, notify once, and clear the flag. The
   hold (rule 2) and high-usage (rule 3) rules still take precedence:
   during a hold the flag is kept, and at 80% or more it is cleared.
   If the restore edit or its verification fails, keep the flag and
   retry on the next daily read. With valid state and no flag, slow at
   20–79% without reliable rollover evidence simply stays slow.

So at 50% usage: a fast job stays fast; a slow job returns to fast on
reliable rollover evidence, or one day later via the persisted recovery
flag if it started slow with missing state at 50% and reads 55% the next
day with no reset and more than 12 hours left. A mere usage correction
(81% to 79%, same reset) changes nothing. Rules 2–4 never conflict
because the hold is evaluated first and the 80% test splits the rest.

| Situation (after the hold check) | Interval |
| --- | --- |
| Usage >= 80% | Slow (default 20 min) |
| Usage < 80%, already fast | Fast (default 10 min), unchanged |
| Usage < 20% | Fast |
| Usage 20–79%, rollover reliably confirmed | Fast (escape hatch) |
| Usage 79% after an 81% correction, same reset | Stay slow, no message |
| Usage 20–79%, slow, missing state, no rollover evidence | Stay slow, rebuild state, set recovery flag |
| Usage < 80%, recovery flag due, reset > 12h away | Fast once, verify, notify once, clear flag |
| Reset in `(0, 12h]` | Hold current interval, report once |

## Supported agent / prerequisites

- Any agent that can (a) read its own plan usage and reset time,
  (b) read and update its own schedule, and (c) message its owner.
- One existing recurring job to apply it to. No external service and no
  API key are required, but this is not zero-cost: the usage read, a
  schedule edit and any notification may themselves consume metered
  tokens or calls. Riding on the job's existing first run of the day
  keeps that overhead to roughly one small read per day plus rare edits
  and messages; it does not eliminate it.

## State

Keep these fields in the job's state header, where every run reads them:

| Field | Meaning |
| --- | --- |
| `timezone` | IANA timezone defining "today" and day-start |
| `last_successful_local_check_date` | Local date of the last completed usage read |
| `previous_reset_timestamp` | Reset time seen on the last successful read |
| `last_usage_percent` | Usage seen on the last successful read |
| `current_interval_minutes` | Interval the job believes is set |
| `hold_reported_for_reset` | Reset timestamp a hold report was already sent for |
| `allowance_period_id` | Allowance-period ID from the last successful read, if the plan exposes one |
| `failure_alerted_local_date` | Local date a failure alert was already sent |
| `recovery_pending` | Missing-state recovery flag awaiting its next eligible daily read |
| `recovery_set_local_date` | Local date the recovery flag was set |

- **Missing or stale state:** if fields are absent, or the last check
  date is more than a day old, treat the next run as a fresh daily read:
  read usage, apply the decision rules, and rewrite all fields. Never
  guess usage from stale state. If that read leaves a slow job at
  20–79% without reliable rollover evidence, persist the recovery flag
  and its date alongside the rebuilt fields — tomorrow's state will be
  valid, so the flag, not missingness, is what triggers recovery.
- **Missed runs:** if the job did not run for a day or more, the next
  run performs the daily read immediately, whatever the time of day,
  and sends at most the one notification the current decision calls for
  — no backfilled alerts for missed days.
- **Overlapping executions:** use a single-flight guard (lock file,
  job-level concurrency setting, or checking
  `last_successful_local_check_date` again after acquiring the lock).
  A run that finds today already checked, or another run in progress,
  skips the usage read and any interval change.

## Failure handling

- If the usage read fails: keep the interval, alert the owner at most
  once per local date, leave `last_successful_local_check_date`
  unchanged, and retry on the next scheduled run — not in a tight loop.
- If a schedule edit fails or its outcome is uncertain: re-read the
  actual schedule before retrying anything, so a change that secretly
  succeeded is not applied twice. Retry at most once per daily read.
- Verify every interval change by re-reading the schedule after the
  edit, and only then announce it. If verification fails, send one
  failure alert instead of a success message.
- Notifications are deduplicated by state: one message per actual pace
  change, one hold report per reset timestamp, one failure alert per
  local date. Repeated runs on the same day send nothing.

## Reusable prompt

Paste this to your agent, filling in your own values:

> Add token pacing to my existing recurring check job `<YOUR_JOB_NAME>`.
> Do not create a second watcher, do not change any active-chat polling
> loop, and do not move scheduled posts or other jobs.
>
> 1. Store in the job definition: timezone `<YOUR_TIMEZONE>`, day-start
>    `<YOUR_DAY_START>`, fast interval 10 minutes, slow interval 20
>    minutes, high-water mark 80%, low-water mark 20%, hold window 12
>    hours. Store in the job's state header: timezone,
>    last successful local check date, previous reset timestamp, last
>    usage percent, current interval, allowance-period ID if available,
>    hold-reported reset timestamp, failure-alerted local date, and a
>    recovery-pending flag with the local date it was set.
> 2. On the first run at or after day-start each local date — or the
>    first run after missed days — read my usage percent and next reset
>    timestamp once. Use a single-flight guard so overlapping runs skip
>    this. If the read fails, keep the interval, alert me at most once
>    that local date, and retry on the next scheduled run.
> 3. Evaluate in this order: (a) if the reset is in the future and
>    within 12 hours inclusive, hold the current interval, keep any
>    recovery flag, and report usage once for that reset; a reset time
>    at or before now is not upcoming, so do not hold — but a stale
>    timestamp alone never proves a rollover. (b) Else if usage is 80%
>    or more, set 20 minutes and clear any recovery flag. (c) Else set
>    10 minutes if already fast, if usage is below 20%, or if a
>    rollover is reliably confirmed — a new allowance-period ID, or
>    the previously stored reset boundary passed with a fresh future
>    reset beyond it — even if usage is already 25–79%. A usage drop
>    alone (81% corrected to 79%, same reset) is not confirmation:
>    stay slow, no message. (d) If slow at 20–79% with missing or
>    stale state and no reliable rollover evidence, stay slow, rebuild
>    state, and persist a recovery flag with today's local date. On
>    the next eligible daily read, if that flag is set, usage is below
>    80% and reset is over 12 hours away, restore 10 minutes once,
>    verify it, notify once and clear the flag; keep the flag if the
>    edit or verification fails.
> 4. Before retrying any failed or uncertain schedule edit, re-read the
>    actual schedule. Verify each change by re-reading the schedule,
>    and only then tell me, in one line: usage, new interval, reset
>    time. No repeat notifications for an unchanged interval.
> 5. Quiet runs stay cheap: read only the state header and the list
>    view of whatever you are checking. Open full items only when
>    something actually changed.
> 6. If you cannot read usage or cannot update the schedule, tell me
>    once instead of guessing.

## Permissions and side effects

- Reads: plan usage and reset time, the job's own schedule and state.
- Writes: the job's interval, its state header.
- Owner messages: one per verified pace change, one hold report per
  reset timestamp, at most one failure alert per local date.
- No messages to other people, no account changes. No external spend,
  but reads, edits and notifications may consume metered tokens or
  calls on the owner's own plan (see prerequisites).
- Keep thresholds and intervals in the job definition itself, where
  every run reads them — not only in chat history.

## Limitations

- **Daily-read lag:** usage is read once a day, so a threshold crossed
  just after the daily read can go unnoticed for almost a full day. In
  that window the check keeps running at the fast interval and the
  allowance can run out before the next daily read slows it down. This
  recipe reduces budget burn; it cannot guarantee the allowance lasts
  until reset. Owners who need tighter protection should read usage
  more often (at higher overhead) or pick a lower high-water mark.
- Needs a usage figure the agent can actually read; if your plan only
  shows usage in a dashboard the agent cannot open, this cannot run
  unattended.
- Pacing protects the *check* job's budget. It does not cap what the
  owner spends chatting, building, or running other jobs.
- Thresholds are a starting point, not a law: a job that must react in
  minutes may want 90% / 15 min; a background digest may want 60% / 1 h.

## Scenarios (expected behaviour)

Expected results from the decision rules — not observed behaviour,
except where the testing section says otherwise.

| Start | Usage | Reset timing | Expected interval | Notification |
| --- | --- | --- | --- | --- |
| Fast | 79% | 3 days away | Fast, unchanged | None |
| Fast | 80% | 3 days away | Slow | One change message |
| Slow | 85% | 3 days away | Slow, unchanged | None (no repeat) |
| Fast | 50% | 3 days away | Fast, unchanged | None |
| Slow | 50%, rollover reliably confirmed | 6 days away | Fast (escape hatch) | One change message |
| Slow | 79%, corrected from 81%, same reset | 3 days away | Stay slow | None |
| Slow | 25%, stale reset timestamp only | No fresh reset reported | Stay slow | None |
| Slow | 19% after reset | 6 days away | Fast | One change message |
| Slow | 20% after reset, rollover confirmed | 6 days away | Fast (escape hatch) | One change message |
| Slow | 25%, genuine rollover (new period ID, or boundary passed + fresh future reset) | 6 days away | Fast (escape hatch) | One change message |
| Fast | 85% | 6 hours away | Hold fast | One hold report |
| Slow | 85% | 6 hours away | Hold slow | One hold report |
| Fast | 85% | Exactly 12 hours away | Hold fast (boundary inclusive) | One hold report |
| Fast | 85% | 12 hours 1 minute away | Slow | One change message |
| Slow | 10% | Reset timestamp already passed | Fast, no hold | One change message |
| Fast | 85% | 6 hours away, second run same day | Hold fast | None (already reported) |
| Any | Read fails | Unknown | Unchanged | One failure alert that local date |
| Any | Read fails again same date | Unknown | Unchanged | None (deduplicated) |
| Slow | 50%, state missing (day 1) | 3 days away | Stay slow, rebuild state, set recovery flag | None |
| Slow | 55%, valid state, recovery flag due (day 2) | Over 12 hours away, no reset | Fast once, verify, clear flag | One change message |
| Slow | 55%, recovery flag set, same local date repeat | Over 12 hours away | Stay slow (not yet eligible) | None |
| Fast | 85%, schedule edit fails | 3 days away | Verify actual schedule before one retry | Failure alert if unverified, no success message |

## How it was tested

Author-reported production use, December 2026: running on a real
10-minute recurring check on a free weekly allowance.

Observed so far: a morning usage read of 26% correctly left the interval
unchanged at 10 minutes. That verifies only the unchanged-interval path.

Not yet observed live at the time of writing, and therefore unverified:
the 80% switch to slow, the post-reset switch back to fast (including
the 20–79% escape hatch and persisted recovery flag), the 12-hour hold and its report, failure
alerts, and all change notifications. The scenario table above states
expected behaviour for those paths, not measured results.
