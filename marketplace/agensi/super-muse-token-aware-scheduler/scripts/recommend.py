"""Super Muse advisory pacing engine. MIT; no network or writes."""
import json
import math
import sys
from datetime import date, datetime, timedelta, timezone

DEFAULT = dict(fast_minutes=10, slow_minutes=20, high_percent=80,
               low_percent=20, hold_hours=12)


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be ISO 8601 with an offset")
    d = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if d.tzinfo is None or d.utcoffset() is None:
        raise ValueError("timestamp needs an explicit UTC offset")
    return d


def utc(d):
    return d.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def number(value, name, lo, hi):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or not lo <= value <= hi):
        raise ValueError(name + " is out of range")
    return value


def minutes(value, name):
    if type(value) is not int or not 1 <= value <= 10080:
        raise ValueError(name + " must be an integer from 1 to 10080")
    return value


def period(value):
    if value is not None and (not isinstance(value, str) or not value.strip()
                              or len(value) > 128):
        raise ValueError("period_id must be null or a short nonempty string")
    return value


def local_date(value):
    if not isinstance(value, str):
        raise ValueError("date must be YYYY-MM-DD")
    return date.fromisoformat(value)


def optional_date(value):
    return None if value is None else local_date(value)


def invalid(message, actual=None):
    return dict(status="invalid", reason=message, current_interval_minutes=actual,
                recommended_interval_minutes=actual, proposed_state=None,
                applied=False)


def evaluate(data):
    actual = None
    try:
        if not isinstance(data, dict):
            raise ValueError("input must be an object")
        actual = minutes(data.get("current_interval_minutes"), "current_interval_minutes")
        allowed = {"now", "usage_percent", "next_reset", "current_interval_minutes",
                   "period_id", "policy", "state"}
        if set(data) - allowed:
            raise ValueError("unexpected input fields")
        p = data.get("policy", {})
        if not isinstance(p, dict) or set(p) - set(DEFAULT):
            raise ValueError("invalid policy fields")
        p = dict(DEFAULT, **p)
        fast, slow = minutes(p["fast_minutes"], "fast_minutes"), minutes(p["slow_minutes"], "slow_minutes")
        high = number(p["high_percent"], "high_percent", 0, 100)
        low = number(p["low_percent"], "low_percent", 0, 100)
        hold = number(p["hold_hours"], "hold_hours", 0.001, 168)
        if not (fast < slow and low < high):
            raise ValueError("fast must be below slow and low below high")
        if actual not in (fast, slow):
            raise ValueError("actual interval is outside policy; reconcile before reviewing")
        now = timestamp(data.get("now"))
        today = now.date()
        reset = timestamp(data.get("next_reset"))
        reset_stamp = utc(reset)
        use = number(data.get("usage_percent"), "usage_percent", 0, 100)
        current_id = period(data.get("period_id"))

        old = data.get("state")
        if old is None:
            old = {}
        if not isinstance(old, dict):
            raise ValueError("state must be an object")
        state_fields = {"last_check_date", "previous_reset", "previous_period_id",
                        "recovery_pending", "recovery_set_date", "hold_reported_reset"}
        if set(old) - state_fields:
            raise ValueError("unexpected state fields")
        checked = optional_date(old.get("last_check_date"))
        if checked and checked > today:
            raise ValueError("prior review date is in the future")
        old_reset = timestamp(old["previous_reset"]) if old.get("previous_reset") else None
        old_id = period(old.get("previous_period_id"))
        flag = old.get("recovery_pending", False)
        if type(flag) is not bool:
            raise ValueError("recovery_pending must be boolean")
        flag_date = optional_date(old.get("recovery_set_date"))
        if flag and (flag_date is None or flag_date > today):
            raise ValueError("invalid recovery flag date")
        reported = utc(timestamp(old["hold_reported_reset"])) if old.get("hold_reported_reset") else None
        fresh_state = checked is not None and (today - checked).days <= 1 and old_reset is not None
        rollover = bool((old_id is not None and current_id is not None and old_id != current_id)
                        or (old_reset is not None and old_reset <= now < reset and reset > old_reset))
        seconds = (reset - now).total_seconds()

        target = actual
        status = "unchanged"
        reason = "within policy"
        report_hold = False

        # Proposed state is only committed by the owner after accepting advice.
        if checked == today:
            status, reason, next_state = "already-reviewed", "accepted review already recorded today", old
        else:
            if 0 < seconds <= hold * 3600:
                status, reason = "hold", "upcoming reset within hold window"
                report_hold = reported != reset_stamp
                if report_hold:
                    reported = reset_stamp
            elif use >= high:
                target, reason, flag, flag_date = slow, "high usage threshold reached", False, None
            elif actual == fast or use < low or rollover:
                target, flag, flag_date = fast, False, None
                reason = ("already fast" if actual == fast else
                          "usage below low threshold" if use < low else "allowance rollover confirmed")
            elif flag and flag_date < today and seconds > hold * 3600:
                target, reason, flag, flag_date = fast, "missing-state recovery due", False, None
            elif not fresh_state and not flag:
                flag, flag_date = True, today
                reason = "prior state missing or stale; retain slow interval and record recovery flag"
            else:
                reason = "retain slow interval; no verified rollover or eligible recovery"
            if target != actual:
                status = "recommend"
            next_state = dict(last_check_date=today.isoformat(), previous_reset=reset_stamp,
                              previous_period_id=current_id, recovery_pending=flag,
                              recovery_set_date=flag_date.isoformat() if flag_date else None,
                              hold_reported_reset=reported)
        return dict(status=status, reason=reason, current_interval_minutes=actual,
                    recommended_interval_minutes=target, usage_percent=use,
                    next_reset=reset_stamp, rollover_confirmed=rollover,
                    report_hold=report_hold, current_daily_wakes=round(1440 / actual, 2),
                    recommended_daily_wakes=round(1440 / target, 2),
                    proposed_state=next_state, applied=False)
    except (ValueError, TypeError, OverflowError, KeyError) as exc:
        return invalid(str(exc), actual)


def self_test():
    base = dict(now="2027-01-02T09:00:00+09:00", next_reset="2027-01-05T09:00:00+09:00",
                usage_percent=79, current_interval_minutes=10, period_id="p1")
    prev = dict(last_check_date="2027-01-01", previous_reset=base["next_reset"],
                previous_period_id="p1", recovery_pending=False, recovery_set_date=None,
                hold_reported_reset=None)
    count = 0

    def check(expected, status=None, **changes):
        nonlocal count
        result = evaluate(dict(base, **changes))
        assert result["recommended_interval_minutes"] == expected, (changes, result)
        if status:
            assert result["status"] == status, (changes, result)
        assert result["applied"] is False
        count += 1
        return result

    check(10, "unchanged")
    check(20, "recommend", usage_percent=80)
    check(20, "unchanged", usage_percent=85, current_interval_minutes=20, state=prev)
    check(20, "unchanged", current_interval_minutes=20, state=prev)
    check(10, "recommend", current_interval_minutes=20, usage_percent=19, state=prev)
    check(10, "recommend", current_interval_minutes=20, usage_percent=50, state=prev, period_id="p2")
    check(10, "recommend", current_interval_minutes=20, usage_percent=50,
          state=dict(prev, previous_reset="2027-01-02T08:00:00+09:00"))
    check(20, "unchanged", current_interval_minutes=20, usage_percent=25,
          next_reset="2027-01-02T08:00:00+09:00", state=prev)
    h = check(10, "hold", usage_percent=85, next_reset="2027-01-02T21:00:00+09:00")
    assert h["report_hold"]
    check(20, "recommend", usage_percent=85, next_reset="2027-01-02T21:01:00+09:00")
    check(10, "already-reviewed", usage_percent=85, state=h["proposed_state"])
    check(20, "hold", current_interval_minutes=20, usage_percent=85, next_reset="2027-01-02T12:00:00+09:00")
    recovery = check(20, "unchanged", current_interval_minutes=20, usage_percent=50)
    assert recovery["proposed_state"]["recovery_pending"]
    check(20, "already-reviewed", current_interval_minutes=20, usage_percent=55,
          state=recovery["proposed_state"])
    recovered = check(10, "recommend", now="2027-01-03T09:00:00+09:00",
                      current_interval_minutes=20, usage_percent=55, state=recovery["proposed_state"])
    assert not recovered["proposed_state"]["recovery_pending"]
    kept = check(20, "hold", now="2027-01-03T09:00:00+09:00",
                 next_reset="2027-01-03T12:00:00+09:00", current_interval_minutes=20,
                 usage_percent=55, state=recovery["proposed_state"])
    assert kept["proposed_state"]["recovery_pending"]
    cleared = check(20, "unchanged", now="2027-01-03T09:00:00+09:00",
                    current_interval_minutes=20, usage_percent=80, state=recovery["proposed_state"])
    assert not cleared["proposed_state"]["recovery_pending"]
    check(10, "invalid", usage_percent=None)
    check(10, "invalid", usage_percent=True)
    check(10, "invalid", usage_percent=float("nan"))
    check(10, "invalid", next_reset="2027-01-05T09:00:00")
    check(7, "invalid", current_interval_minutes=7)
    check(10, "invalid", state=dict(prev, last_check_date="2027-01-04"))
    check(10, "invalid", policy={"fast_minutes":30})
    check(30, "recommend", usage_percent=80, current_interval_minutes=5,
          policy={"fast_minutes":5,"slow_minutes":30})
    for percent in range(101):
        check(20 if percent >= 80 else 10, usage_percent=percent)
    print(json.dumps({"passed": count, "mode": "offline self-test"}))


def main():
    if sys.argv[1:] == ["--self-test"]:
        self_test()
        return 0
    if len(sys.argv) != 1:
        print(json.dumps(invalid("use stdin JSON or --self-test")))
        return 2
    try:
        raw = sys.stdin.read(131073)
        if len(raw) > 131072:
            raise ValueError("input exceeds 128 Ki characters")
        data = json.loads(raw)
        result = evaluate(data)
    except (ValueError, RecursionError) as exc:
        result = invalid("invalid JSON: " + str(exc))
    print(json.dumps(result, allow_nan=False))
    return 2 if result["status"] == "invalid" else 0


if __name__ == "__main__":
    sys.exit(main())
