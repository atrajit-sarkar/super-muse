# Input and output

Supply one JSON object to the included Python script (UTF-8 stdin). Example:

```json
{
  "now": "2027-01-02T09:00:00+09:00",
  "usage_percent": 83,
  "next_reset": "2027-01-05T09:00:00+09:00",
  "current_interval_minutes": 10,
  "period_id": "example-week-1"
}
```

Use ISO 8601 timestamps with explicit UTC offset (or Z). The offset in `now` determines the local date; it should represent the owner's chosen timezone at that instant. Percent is a numeric 0–100, not a fraction. Interval minutes must be positive integers. `period_id` is optional, a non-empty opaque identifier for the allowance period, never an account ID or secret. Inputs are one current snapshot, not a history.

Optional `policy`: object with any of `fast_minutes`, `slow_minutes`, `high_percent`, `low_percent`, `hold_hours`. Fast must be less than slow; 0 <= low < high <= 100; hold must be positive. Defaults 10, 20, 80, 20, 12. Choose policy before reviewing; if changing it, discard prior state.

Optional `state`: use the previous output's `proposed_state` for this job/plan/timezone/policy only after verifying any separately approved interval change. No state is committed by this program. Field meanings:

- last_check_date: ISO local date of last accepted advice.
- previous_reset: normalized UTC timestamp.
- previous_period_id: optional allowance identifier.
- recovery_pending / recovery_set_date: missing-state recovery flag and date.
- hold_reported_reset: reset boundary already reported by the owner, if any.

The result has `status` (recommend, unchanged, hold, already-reviewed, or invalid), `reason`, current/recommended minutes, usage and reset, optional daily wake counts, `rollover_confirmed`, and `proposed_state`. Missing/malformed data returns invalid (exit 2) rather than changing any setting. A rollover is inferred only from the documented evidence, not a percent drop. Report hold once per reset if the owner tracks the returned state. Same-day accepted advice returns already-reviewed; do not pass accepted state if the proposed edit was rejected or failed. If a scheduler applies advice externally, read back the actual interval and handle retries and concurrency there.

All examples are synthetic. Script runs offline, uses Python standard library, reads only stdin and writes only stdout; no networking, filesystem access, dependencies, credentials, account lookups or Agensi paid tools. Run `python3 recommend.py --self-test` to exercise representative cases. The script does not assert compatibility with any specific live provider.
