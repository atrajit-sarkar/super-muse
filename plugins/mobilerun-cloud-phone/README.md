# Mobilerun Cloud Phone

## Name and purpose

**mobilerun-cloud-phone** — give your agent a real cloud Android phone via
Mobilerun, connected by **OAuth login-and-approve** instead of pasting an API
key, and use it only for the app-only jobs APIs cannot do (Instagram
highlights, pin-to-profile, in-app settings) in short, batched, cost-aware
sessions on a persistent device.

The discipline matters as much as the connection: cloud-phone minutes are a
metered budget. Resume the device when needed, batch everything, stop it
immediately, report approximate usage. A timed-out operation is treated as
uncertain — never as cancelled — until it settles and the device state is
reconciled and read back.

## Supported agent / platform and prerequisites

- An agent that can register a custom connector with OAuth 2.0 authorization
  code flow + dynamic client registration, and call an MCP server over HTTPS.
- A Mobilerun account (free plan is enough to start; check current plan
  minutes/credits before relying on a number).
- One persistent cloud Android device on the account, with the apps you need
  installed and logged in **by you** (the agent should not type your
  passwords into apps).
- A list of app-only tasks worth batching (highlights, pins, settings).

## The exact reusable prompt

```text
Connect Mobilerun by OAuth login-and-approve and use my cloud phone only
for app-only tasks, in batched sessions.

CONNECT BY LOGIN, NOT BY PASTED KEY
- Mobilerun's MCP server is https://cloud.mobilerun.ai/api/mcp and supports
  OAuth sign-in on that URL. Register it as a custom connector with:
  * auth_scheme: oauth2_code
  * resource: https://cloud.mobilerun.ai/api/mcp
  * issuer_domain: cloud.mobilerun.ai
  * authorization_url: https://cloud.mobilerun.ai/api/auth/oauth2/authorize
  * token_url: https://cloud.mobilerun.ai/api/auth/oauth2/token
  * registration_url: https://cloud.mobilerun.ai/api/auth/oauth2/register
  * revoke_url: https://cloud.mobilerun.ai/api/auth/oauth2/revoke
  * token_endpoint_auth_method: none (public client, PKCE, dynamic
    client registration — I do not create an app or copy a client secret)
  * scopes: only what discovery says the MCP resource requires — start
    minimal (openid profile email); add offline_access (persistent /
    refresh access) only with my explicit consent for persistent access,
    and tell me how to revoke it
  * api_hosts: ["cloud.mobilerun.ai", "api.mobilerun.ai"]
- Send me the secure connect link. I will log in and approve in the
  browser. Never ask me to paste an API key or password in chat.
- DISCOVER, do not hard-code: fetch the OAuth protected-resource metadata
  for the MCP resource and the authorization-server metadata it names,
  verify the issuer and that authorize/token/registration/revoke endpoints
  are HTTPS on the expected host, and request only the scopes the metadata
  and the task require. The endpoints in this prompt are the discovered
  values from December 2026; re-run discovery if a connect attempt fails
  or values differ — never guess endpoints, and never accept a discovery
  document that redirects credentials to an unexpected host.
- API-key alternative, only if OAuth is unavailable: a Mobilerun cloud key
  (dr_sk_...) from the dashboard API Keys tab, Bearer auth, host
  api.mobilerun.ai, submitted through the secure link — still never in chat.

DEVICE DISCIPLINE
- My device is persistent. Never silently provision, reset, or release a
  device. If more than one exists, ask which one is the working device and
  use only that one.
- Resume the device only when app-only work is queued. Batch everything
  pending into one session, do it, then stop the device immediately and
  report approximate minutes used.
- Minutes are pooled across devices on the account and metered while a
  device runs. A device left running "just in case" burns the budget.
- Do not create multiple accounts or self-referrals to farm free minutes.
  If minutes run low, do the honest maths with me: smallest top-up that
  covers the batched workload vs a subscription plan, at current prices.

WHAT THE PHONE IS FOR
- App-only actions the APIs cannot do: creating/adding Instagram
  highlights, pin-to-profile, in-app privacy/archive settings, and similar.
- The cloud phone must never bypass restrictions: not account blocks,
  rate limits, declined permissions/approvals, messaging eligibility,
  safety systems, or 2FA. If the app says no, the answer is no on the
  phone too. Disclose automation and honour opt-out in anything the phone
  sends; start public/sensitive actions in dry-run/manual-approval mode.
- Keep "save story to archive" on in the app so stories accumulate between
  sessions; the weekly batch only tops up highlights from the archive.
- Everything an API/connector can do stays on the API route. The phone is
  the last resort, not the default.

VERIFY BEFORE CLAIMING
- After connecting, do a harmless read first (list devices, note state)
  before any device action.
- Wrap every session in try/finally with resume_device() INSIDE the
  protected block: the device stop is attempted after success, task
  failure, session timeout, resume failure, AND an uncertain resume
  (started, then raised/timed out). Hold an exclusive per-device lease
  for the whole session including cleanup, set a session deadline for
  app work plus a bounded cleanup period after it, and never start a
  second session on a device whose previous state is uncertain —
  quarantine it until reconciled.
- A waiter timeout is NOT cancellation. Future.result(timeout=...) plus
  executor.shutdown(wait=False), or any thread wrapper, bounds only how
  long you wait; it cannot cancel a remote MCP/HTTP call that has
  already started. A timed-out resume or app task may still execute
  after your stop attempt and read-back, leaving the device running or
  performing an unexpected action. Never describe a per-operation
  timeout as cancelling the operation.
- Prefer actual provider cancellation/timeouts where supported
  (provider-dependent): pass the MCP request timeout/cancellation or
  HTTP client timeout/cancel parameters the client exposes, and treat
  even a provider cancellation request as unconfirmed until the
  provider confirms it or the operation settles.
- On an uncertain timeout: start no further app actions, treat device
  state as uncertain, and track the pending operation handle. A prompt
  initial stop attempt limits minutes but proves nothing while an
  operation is pending. Wait a bounded cleanup period for the pending
  operation to settle (poll its handle / provider status) or for
  provider-side cancellation to be confirmed, then reconcile: re-stop
  (a late-starting resume may have started the device after the first
  stop) and read state back, accepting only a provider-confirmed
  stopped state ("ready" is not stopped; handle read-back exceptions).
  If settlement cannot be verified within the cleanup bound, or
  stopping cannot be confirmed, alert URGENT at once with manual-stop
  instructions and report the state as uncertain/stop_unconfirmed —
  never claim confirmed stop or success, and never silently leave a
  device running.
- After a session, report the result status distinctly
  (confirmed_stopped vs uncertain vs stop_unconfirmed), what was done
  item by item, and approximate minutes used.
```

## Step-by-step setup

1. **Create the Mobilerun account** and one persistent cloud Android device.
   Install the apps you need and log into them yourself.
2. **Run OAuth metadata discovery**: fetch protected-resource metadata for
   the MCP resource, follow it to the authorization-server metadata, and
   verify issuer + HTTPS endpoints on the expected host before registering
   anything. Request only necessary scopes; `offline_access` (persistent
   access) needs explicit owner consent and a known revoke path.
3. **Register the custom connector** with the OAuth details in the prompt
   and send the owner the secure connect link.
4. **Owner logs in and approves** in the browser. No key is copied anywhere.
5. **Verify with a harmless read**: list devices, confirm the working
   device and its state (ready/stopped), note any extra devices.
6. **First batched session**: acquire the exclusive per-device lease, set
   a session deadline and a bounded cleanup period, resume inside
   `try/finally` → do the queued app-only tasks (for example enable
   story archiving, create highlights) → stop → read back. If any
   operation times out, its state is uncertain (a waiter timeout does
   not cancel the remote call): start no further app actions, wait
   bounded time for it to settle or for provider-confirmed
   cancellation, then re-stop and read back; if that cannot be
   verified, alert for manual stop, report `uncertain`, and quarantine
   the device. Report approximate minutes and the result status.
7. **Schedule the batch** at a cadence that matches the budget (weekly is a
   good default for highlights), with the lease, session deadline,
   resume/stop discipline, and uncertain-state handling baked into the
   job instructions; a scheduled run must not overlap another session
   or start while a previous session's state is uncertain.

## Sanitised example code

Connector registration (values from OAuth discovery — re-discover and
verify issuer/endpoints/scopes for your account; add `offline_access` only
with explicit consent for persistent access):

```json
{
  "provider": "mobilerun-mcp",
  "auth_scheme": "oauth2_code",
  "issuer_domain": "cloud.mobilerun.ai",
  "authorization_url": "https://cloud.mobilerun.ai/api/auth/oauth2/authorize",
  "token_url": "https://cloud.mobilerun.ai/api/auth/oauth2/token",
  "registration_url": "https://cloud.mobilerun.ai/api/auth/oauth2/register",
  "revoke_url": "https://cloud.mobilerun.ai/api/auth/oauth2/revoke",
  "token_endpoint_auth_method": "none",
  "scopes": "openid profile email",
  "resource": "https://cloud.mobilerun.ai/api/mcp",
  "api_hosts": ["cloud.mobilerun.ai", "api.mobilerun.ai"]
}
```

MCP client sketch (tool names come from the server's live tool list —
discover them, do not hard-code from memory). The session wrapper is the
point: resume inside the protected block, cleanup in `finally` even on
uncertain resume, and pending-operation reconciliation. Its thread
wrapper bounds only the waiter — it explicitly cannot cancel a remote
call that has started — so timed-out operations stay tracked until they
settle, cleanup then re-stops and reads back, and the result status
distinguishes `confirmed_stopped` from `uncertain`/`stop_unconfirmed`
with an URGENT manual-stop alert. Where the provider client supports
real timeout/cancel parameters they are passed through
(provider-dependent); the caller holds an exclusive per-device lease
across the session deadline and bounded cleanup:

```python
#!/usr/bin/env python3
"""Mobilerun session wrapper sketch. OAuth token lives in the vault;
client.* are the MCP tools you discovered from the live tool list."""
import concurrent.futures, inspect, threading, time

# Only provider-confirmed stopped states count as stopped. "ready" does
# NOT: a ready device may be running and metering minutes.
STOPPED_STATES = {"stopped", "off"}

class OperationTimeout(TimeoutError):
    """The waiter gave up; the underlying operation may still run."""

class PendingOperation:
    """Handle for one submitted operation, tracked until it settles.

    A thread/future wrapper CANNOT cancel a remote MCP/HTTP call that
    has already started: Future.result(timeout=...) only bounds how
    long we wait, and executor.shutdown(wait=False) does not stop the
    worker thread or the provider-side operation. A timed-out resume
    or app task may therefore take effect AFTER a stop attempt and
    read-back. That is why every timed-out operation stays tracked
    here until it settles (completes, fails, or is confirmed
    cancelled), and cleanup reconciles after settlement.
    """
    def __init__(self, name, future, executor, cancel_event):
        self.name = name
        self.future = future
        self.executor = executor
        self.cancel_event = cancel_event
        self.timed_out = False
        self.reconciled = False   # a stop ran after this op settled
        self.late_outcome = None
    @property
    def settled(self):
        return self.future.done()
    def request_cancellation(self):
        """Best-effort only; NOT confirmation. Sets the cooperative
        cancel_event (honoured only if the provider client accepts and
        acts on it) and tries Future.cancel(), which succeeds only if
        the callable has not started yet. A running remote call is
        unaffected until the provider confirms cancellation or the
        operation settles on its own."""
        self.cancel_event.set()
        return self.future.cancel()

def submit_operation(name, fn, args, provider_timeout_s):
    """Submit fn(*args) on a worker thread and return its handle.

    Provider-dependent real cancellation/timeout: if the provider
    client callable explicitly accepts timeout_s and/or cancel_event
    parameters (MCP request timeout/cancellation or HTTP client
    timeout/cancel at the transport layer), pass them so the provider
    itself bounds/cancels the call. Support varies by provider and
    client; where unsupported, the thread wrapper below bounds only
    our waiting, never the remote operation.
    """
    cancel_event = threading.Event()
    kwargs = {}
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        params = {}
    if "timeout_s" in params:
        kwargs["timeout_s"] = provider_timeout_s
    if "cancel_event" in params:
        kwargs["cancel_event"] = cancel_event
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(fn, *args, **kwargs)
    return PendingOperation(name, future, executor, cancel_event)

def wait_operation(op, timeout_s):
    """Wait up to timeout_s for op. On timeout the operation is marked
    uncertain, cancellation is requested (best-effort, see above), and
    OperationTimeout is raised; op remains tracked by the caller."""
    try:
        return op.future.result(timeout=max(0.0, timeout_s))
    except concurrent.futures.TimeoutError:
        op.timed_out = True
        op.request_cancellation()
        raise OperationTimeout(
            f"{op.name} timed out after {timeout_s}s; underlying "
            "operation may still execute provider-side")
    finally:
        if op.settled:
            op.executor.shutdown(wait=False)

def run_session(client, device_id, tasks, timeout_s=900,
                operation_timeout_s=120, cleanup_timeout_s=300,
                poll_interval_s=5, clock=time.monotonic,
                sleep=time.sleep):
    """Resume -> batched app-only tasks -> stop, whatever happens.

    The caller must hold an exclusive per-device lease (lock) from
    before resume until this returns, cleanup included, and must not
    start another session on the device while a previous report is
    "uncertain" (quarantine it until reconciled). timeout_s is the
    session/lease deadline for app work; cleanup then gets its own
    bounded cleanup_timeout_s to wait for pending operations to
    settle and to reconcile.

    resume_device() is INSIDE the protected block: a resume that
    starts the device and then raises (or times out) still triggers
    cleanup. On any uncertain (timed-out) operation, no further app
    actions are started, device state is "uncertain" until that
    operation settles or provider-side cancellation is confirmed,
    and only then does cleanup re-stop and read back. The report's
    "status" distinguishes "confirmed_stopped" from "uncertain"
    (pending operation never settled within the cleanup bound) and
    "stop_unconfirmed"; "stopped" is True only for the first.
    """
    started = clock()
    report = {"done": [], "failed": [], "stopped": False,
              "status": "uncertain", "alert": False,
              "alert_message": None, "stop_error": None,
              "stop_errors": [], "stop_attempts": 0,
              "resume_error": None, "readback_error": None,
              "uncertain_operations": [], "pending_operations": [],
              "late_outcomes": []}
    pending = []          # timed-out operations not yet reconciled
    resume_attempted = False

    def track(op):
        if op not in pending:
            pending.append(op)
            if op.name not in report["uncertain_operations"]:
                report["uncertain_operations"].append(op.name)

    def attempt_stop(deadline):
        """One stop attempt, itself timeout-bounded and tracked if it
        times out. A stop that runs while an earlier operation is
        still pending proves nothing about the final state: that
        operation may take effect after this stop."""
        settled_before = [op for op in pending if op.settled]
        report["stop_attempts"] += 1
        op = submit_operation("stop", client.stop_device,
                              (device_id,), operation_timeout_s)
        try:
            wait_operation(op, min(operation_timeout_s,
                                   max(0.0, deadline - clock())))
        except OperationTimeout as e:
            track(op)
            report["stop_errors"].append(str(e)[:200])
        except Exception as e:
            report["stop_errors"].append(str(e)[:200])
        else:
            # This stop ran after those operations settled, so it
            # reconciles any late effect they had.
            for done_op in settled_before:
                done_op.reconciled = True

    def wait_for_settlement(deadline):
        """Bounded wait for every pending operation to settle.
        Returns True only when all have settled (completed, failed,
        or confirmed cancelled); False if the bound expires first."""
        while True:
            unsettled = [op for op in pending if not op.settled]
            if not unsettled:
                for op in pending:
                    if op.late_outcome is None:
                        try:
                            op.future.result(timeout=0)
                            op.late_outcome = "completed late"
                        except Exception as e:
                            op.late_outcome = f"failed late: {e}"[:200]
                        report["late_outcomes"].append(
                            (op.name, op.late_outcome))
                    op.executor.shutdown(wait=False)
                return True
            remaining = deadline - clock()
            if remaining <= 0:
                return False
            for op in unsettled:
                try:
                    op.future.result(
                        timeout=min(poll_interval_s, remaining))
                except concurrent.futures.TimeoutError:
                    pass
                except Exception:
                    pass    # outcome recorded once all settle
                if clock() >= deadline:
                    break

    def readback(deadline):
        """Poll provider state; return state or None. A timed-out
        read-back is tracked as pending like any other operation."""
        for _ in range(20):
            remaining = deadline - clock()
            if remaining <= 0:
                return None
            op = submit_operation("get_device", client.get_device,
                                  (device_id,), operation_timeout_s)
            try:
                result = wait_operation(
                    op, min(operation_timeout_s, remaining))
            except OperationTimeout as e:
                track(op)
                report["readback_error"] = str(e)[:200]
                return None
            except Exception as e:
                report["readback_error"] = str(e)[:200]
                result = None
            if isinstance(result, dict) and result.get("state"):
                report["readback_error"] = None
                return result["state"]
            if clock() < deadline:
                sleep(min(poll_interval_s,
                          max(0.0, deadline - clock())))
        return None

    try:
        resume_attempted = True        # from here, cleanup always runs
        resume_op = submit_operation("resume", client.resume_device,
                                     (device_id,), operation_timeout_s)
        try:
            wait_operation(resume_op, operation_timeout_s)
        except OperationTimeout as e:
            # Uncertain resume: it may start the device later, even
            # after cleanup's first stop. Track it, run no tasks, and
            # let finally wait for settlement and reconcile.
            track(resume_op)
            report["resume_error"] = str(e)[:200]
            report["failed"].append(("resume", report["resume_error"]))
        except Exception as e:
            # Uncertain resume: the device may be running. Record it,
            # skip the tasks, and let finally attempt cleanup.
            report["resume_error"] = str(e)[:200]
            report["failed"].append(("resume", report["resume_error"]))
        else:
            for name, task in tasks:
                remaining = timeout_s - (clock() - started)
                if remaining <= 0:
                    report["failed"].append((name, "session timeout"))
                    break
                task_op = submit_operation(name, task,
                                           (client, device_id),
                                           operation_timeout_s)
                try:
                    wait_operation(task_op,
                                   min(operation_timeout_s, remaining))
                    report["done"].append(name)
                except OperationTimeout as e:
                    # Uncertain task: it may still act on the device.
                    # Cease all further app actions; cleanup waits
                    # for settlement, then re-stops and read-backs.
                    track(task_op)
                    report["failed"].append((name, str(e)[:200]))
                    break
                except Exception as e:  # one task failing stops nothing
                    report["failed"].append((name, str(e)[:200]))
    finally:
        if resume_attempted:
            # Cleanup after success, task failure, session timeout,
            # resume failure, and uncertain resume/task alike.
            deadline = clock() + cleanup_timeout_s
            # Prompt first stop attempt to limit metered minutes. If
            # an operation is still pending this stop may be
            # overtaken by its late effect, so it is never treated
            # as confirmation on its own.
            attempt_stop(deadline)
            confirmed = False
            for _round in range(6):
                if not wait_for_settlement(deadline):
                    break       # still pending: state stays uncertain
                if any(not op.reconciled for op in pending):
                    # Every pending operation has now settled, so a
                    # re-stop here catches late effects (e.g. a
                    # delayed resume that started the device after
                    # the first stop). Then loop to confirm this
                    # stop itself settled before trusting read-back.
                    attempt_stop(deadline)
                    continue
                state = readback(deadline)
                if any(not op.settled for op in pending):
                    continue    # read-back timed out; settle first
                if state in STOPPED_STATES and all(
                        op.reconciled for op in pending):
                    # No pending operation can still overtake this
                    # read-back: all settled and a stop ran after
                    # each of them settled.
                    confirmed = True
                    break
                if state is not None and clock() < deadline:
                    # Provider says not stopped: stop again and
                    # re-verify, within the cleanup bound.
                    attempt_stop(deadline)
                    continue
                break
            report["pending_operations"] = [
                op.name for op in pending if not op.settled]
            if confirmed and not report["pending_operations"]:
                report["stopped"] = True
                report["status"] = "confirmed_stopped"
                report["stop_error"] = None
            elif report["pending_operations"]:
                # Settlement unverifiable within the bound: alert for
                # manual stop, never claim confirmed stop, and do
                # not report success. The device stays quarantined
                # (no new session) until a human/provider check
                # reconciles it.
                report["status"] = "uncertain"
                report["alert"] = True
                report["stop_error"] = (
                    "uncertain: pending operation(s) "
                    + ", ".join(report["pending_operations"])
                    + " did not settle within cleanup bound; "
                    "device state unknown")
            else:
                report["status"] = "stop_unconfirmed"
                report["alert"] = True
                report["stop_error"] = (
                    (report["stop_errors"][-1]
                     if report["stop_errors"] else None)
                    or report["readback_error"]
                    or "device not confirmed stopped")
            if report["alert"]:
                report["alert_message"] = (
                    "URGENT: " + report["stop_error"]
                    + " — check the dashboard and stop the device "
                    "manually; do not start another session until "
                    "its state is reconciled")
    report["minutes_approx"] = round((clock() - started) / 60, 1)
    if report["alert_message"]:
        print(report["alert_message"])
    return report
# Harmless read first after connecting: list devices, report name + state,
# create/reset/release nothing. Balance may only be visible in the
# dashboard (no billing tool assumed); report minutes as approximate.
```

Mock tests (fake client; no device, no minutes spent). They cover task
failure, resume-after-start failure, get-device failure, and stop
failure, plus the two timeout races: a delayed resume that starts the
device after cleanup's first stop (cleanup must wait, re-stop, and only
then confirm) and a timed-out task that does not settle within the
cleanup bound (URGENT alert, `uncertain`, no confirmed-stop claim):

```python
# test_mobilerun_mocks.py — run_session in scope. Fake client only.
import time as _time

FAST = dict(operation_timeout_s=0.5, cleanup_timeout_s=2.0,
            poll_interval_s=0.01)

class FakeClient:
    def __init__(self, stop_fails=False, resume_fails_after_start=False,
                 get_fails=False, resume_delay_s=0.0):
        self.calls = []
        self.events = []
        self.stop_fails = stop_fails
        self.resume_fails_after_start = resume_fails_after_start
        self.get_fails = get_fails
        self.resume_delay_s = resume_delay_s
        self.running = False
    def resume_device(self, d):
        self.calls.append("resume")
        if self.resume_delay_s:
            _time.sleep(self.resume_delay_s)   # late provider effect
        self.running = True            # device started...
        self.events.append("resume_took_effect_running")
        if self.resume_fails_after_start:
            raise RuntimeError("resume response lost")   # ...then raised
    def stop_device(self, d):
        self.calls.append("stop")
        self.events.append("stop_attempt")
        if self.stop_fails:
            raise RuntimeError("stop refused")
        self.running = False
    def get_device(self, d):
        self.calls.append("get")
        if self.get_fails:
            raise RuntimeError("get-device failed")
        return {"state": "running" if self.running else "stopped"}

# Task failure still stops the device (try/finally).
c = FakeClient()
def boom(client, d): raise RuntimeError("app crashed")
r = run_session(c, "dev-1", [("highlights", boom)], **FAST)
assert c.calls[0] == "resume" and "stop" in c.calls
assert r["stopped"] and r["status"] == "confirmed_stopped"
assert r["failed"] and not c.running and not r["alert"]

# Resume starts the device and THEN raises: cleanup is still attempted,
# tasks do not run, and the confirmed stop is reported.
c = FakeClient(resume_fails_after_start=True)
ran = []
r = run_session(c, "dev-1",
                [("highlights", lambda client, d: ran.append(1))],
                **FAST)
assert ran == [] and r["resume_error"]
assert "stop" in c.calls and r["stopped"] and not c.running
assert r["status"] == "confirmed_stopped"

# get-device read-back failure: stop is attempted, stopping is NOT
# claimed, and the report carries a clear alert.
c = FakeClient(get_fails=True)
r = run_session(c, "dev-1", [("noop", lambda client, d: None)], **FAST)
assert "stop" in c.calls
assert not r["stopped"] and r["status"] == "stop_unconfirmed"
assert r["alert"] and r["stop_error"] and r["readback_error"]

# Stop failure is confirmed-by-readback and reported, never swallowed.
c = FakeClient(stop_fails=True)
r = run_session(c, "dev-1", [("noop", lambda client, d: None)], **FAST)
assert not r["stopped"] and r["status"] == "stop_unconfirmed"
assert r["alert"] and r["stop_error"] and c.running

# Delayed resume: the resume waiter times out, cleanup's first stop
# runs BEFORE the resume takes effect, then the resume flips the
# device to running. No premature success: cleanup must wait for the
# pending resume to settle, re-stop after it, read back stopped, and
# only then report confirmed_stopped.
c = FakeClient(resume_delay_s=0.3)
ran = []
r = run_session(c, "dev-1",
                [("highlights", lambda client, d: ran.append(1))],
                operation_timeout_s=0.05, cleanup_timeout_s=2.0,
                poll_interval_s=0.01)
assert ran == [] and r["resume_error"]
assert "resume" in r["uncertain_operations"]
first_stop = c.events.index("stop_attempt")
took_effect = c.events.index("resume_took_effect_running")
second_stop = c.events.index("stop_attempt", first_stop + 1)
assert first_stop < took_effect < second_stop, c.events
assert r["stop_attempts"] >= 2 and not c.running
assert r["stopped"] and r["status"] == "confirmed_stopped"
assert r["pending_operations"] == [] and not r["alert"]

# Timed-out task beyond the cleanup bound: the waiter timeout does
# not cancel the task, settlement is unverifiable in time, so the
# result is uncertain + URGENT manual-stop alert and confirmed stop
# is NEVER claimed, even though a stop attempt already ran.
c = FakeClient()
later = []
r = run_session(c, "dev-1",
                [("hung", lambda client, d: _time.sleep(0.6)),
                 ("later", lambda client, d: later.append(1))],
                operation_timeout_s=0.05, cleanup_timeout_s=0.25,
                poll_interval_s=0.01)
assert later == []                    # no further app actions
assert "stop" in c.calls
assert not r["stopped"] and r["status"] == "uncertain"
assert r["alert"] and "manually" in r["alert_message"]
assert r["pending_operations"] == ["hung"]
# Provider-dependent timeout/cancel parameters are passed through
# when the client callable explicitly accepts them.
class ProviderParamClient(FakeClient):
    def resume_device(self, d, timeout_s=None, cancel_event=None):
        self.provider_params = (timeout_s, cancel_event)
        return super().resume_device(d)
c = ProviderParamClient()
r = run_session(c, "dev-1", [("noop", lambda client, d: None)], **FAST)
assert c.provider_params[0] == FAST["operation_timeout_s"]
assert c.provider_params[1] is not None
assert r["status"] == "confirmed_stopped"
print("mock tests passed")
```

API-key alternative (headless/CI only; untested as written — verify with a
harmless read first, and prefer OAuth):

```bash
# Key created in the Mobilerun dashboard API Keys tab, submitted through
# the agent's secure link, sent as a Bearer header (placeholder shown):
curl https://api.mobilerun.ai/v1/devices \
  -H "Authorization: Bearer YOUR_MOBILERUN_API_KEY"
```

## Permissions, external services, side effects, expected costs

- **Permissions:** OAuth consent to the Mobilerun account; device control
  through MCP tools; app logins on the device remain the owner's.
- **External services:** Mobilerun cloud (MCP + devices), plus whatever apps
  are used on the phone.
- **Side effects:** real actions in real apps on a real (cloud) phone:
  highlights created, settings changed, posts pinned. Device state persists
  between sessions — that is the point, and the risk.
- **Expected costs:** metered device minutes (pooled across devices) plus
  any AI credits for agent tasks on the platform. Free tiers are small;
  a weekly batched session is designed to fit inside one. Compare the
  smallest top-up against a subscription at current prices before buying;
  do not farm free minutes with extra accounts.

## Example inputs and outputs

Input: "top up the highlights from archived stories".
Output: device resumed, archived stories added to the named highlights,
device stopped and read back, report like "done, about N minutes used,
status confirmed_stopped".

Input: harmless post-connect read.
Output: device list with names and states, e.g. one persistent Android
device, currently stopped; no device created, reset, or released.

Input: a resume/task that times out and does not settle within the
cleanup bound.
Output: no further app actions, URGENT manual-stop alert, report status
`uncertain` with the pending operation named — never "device stopped" —
and no new session until the device state is reconciled.

## Limitations

- OAuth endpoints and scopes are provider-controlled; discover metadata,
  verify issuer/HTTPS host, request minimal scopes, and re-run discovery
  if connection fails instead of guessing. Persistent access
  (`offline_access`) needs explicit consent and a revoke path.
- A session that fails to stop burns metered minutes, and a waiter
  timeout does not cancel the underlying remote operation:
  `Future.result(timeout=...)`/`executor.shutdown(wait=False)` bound
  only the waiting, so a timed-out resume/task may execute after a stop
  attempt and read-back. Resume inside `try/finally`, cleanup on
  uncertain resume, provider timeout/cancel parameters where supported
  (provider-dependent, confirmed only when the provider confirms or the
  operation settles), an exclusive per-device lease with a session
  deadline and bounded cleanup, pending-operation tracking with
  settlement wait then reconciliation re-stop, read-back confirmation
  accepting only provider-confirmed stopped states (read-back
  exceptions handled), and loud URGENT manual-stop alerts with an
  `uncertain`/`stop_unconfirmed` status — never a confirmed-stop claim —
  when settlement or stopping cannot be verified are all mandatory.
  Quarantine an uncertain device from new sessions until reconciled,
  and the phone never bypasses blocks, limits, eligibility, approvals,
  or 2FA.
- There may be no billing/balance tool in the MCP surface; minute usage can
  be approximate and the dashboard is the source of truth.
- App-only really means app-only: if an API route exists, use it. Phone
  sessions are slower, metered, and easier to get wrong (wrong account
  logged in, app update prompts, 2FA challenges the agent must not solve
  with your credentials).
- Never type the owner's passwords into apps on the device, and never store
  app credentials in agent files. The owner logs in; the agent operates.
- A persistent device is a persistent login. Treat its app sessions like
  your own phone's: revoke/rotate if anything looks off.

## How it was tested

Evidence status: author-reported production experience (December 2026) for
the OAuth connection and batched highlight session below. The
`try/finally` session wrapper, pending-operation tracking and
reconciliation (including the delayed-resume-after-first-stop and
settlement-beyond-the-cleanup-bound races), stop
confirmation/reporting, discovery and minimal-scope rules above were
revised on 2026-12-17 after review and are covered by the mock tests in
this file; the wrapper as written is not live-verified against a real
device. The API-key alternative remains untested as written.

- OAuth discovery documents fetched and read before registration
  (protected-resource + authorization-server metadata); connector registered
  with dynamic client registration and connected by owner login-and-approve,
  no API key pasted.
- First verified read listed the account's persistent cloud Android device
  and its state without creating or modifying anything.
- Batched session tested: device resumed, Instagram story archiving enabled
  and profile highlights created in the app (actions the Instagram API
  cannot do), device stopped immediately after, approximate minutes
  reported.
- Weekly highlight batch scheduled on that resume → batch → stop pattern.
- API-key alternative documented from provider docs (Bearer `dr_sk_` key,
  `api.mobilerun.ai`) but not used as the primary route; mark it untested
  in your setup until you run a harmless read with it.
