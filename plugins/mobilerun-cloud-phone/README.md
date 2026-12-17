# Mobilerun Cloud Phone

## Name and purpose

**mobilerun-cloud-phone** — give your agent a real cloud Android phone via
Mobilerun, connected by **OAuth login-and-approve** instead of pasting an API
key, and use it only for the app-only jobs APIs cannot do (Instagram
highlights, pin-to-profile, in-app settings) in short, batched, cost-aware
sessions on a persistent device.

The discipline matters as much as the connection: cloud-phone minutes are a
metered budget. Resume the device when needed, batch everything, stop it
immediately, report approximate usage.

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
  (started, then raised/timed out). Apply actual per-operation timeouts
  to resume/tasks/stop/read-back, not just clock checks between tasks.
  Confirm stopping only from a provider-confirmed stopped state on
  read-back (handle read-back exceptions; "ready" is not stopped); if
  stopping cannot be confirmed, alert loudly at once (minutes may be
  burning) with manual-stop instructions — never silently leave a device
  running or claim it stopped.
- After a session, confirm the device is stopped and report what was done
  on it, item by item, with approximate minutes used.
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
6. **First batched session**: resume → do the queued app-only tasks (for
   example enable story archiving, create highlights) → stop → report
   approximate minutes.
7. **Schedule the batch** at a cadence that matches the budget (weekly is a
   good default for highlights), with the resume/stop discipline baked into
   the job instructions.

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
uncertain resume, per-operation timeouts, stopped state confirmed only
from provider-confirmed stopped states, stop/read-back failures reported,
never swallowed:

```python
#!/usr/bin/env python3
"""Mobilerun session wrapper sketch. OAuth token lives in the vault;
client.* are the MCP tools you discovered from the live tool list."""
import concurrent.futures, time

# Only provider-confirmed stopped states count as stopped. "ready" does
# NOT: a ready device may be running and metering minutes.
STOPPED_STATES = {"stopped", "off"}

def call_with_timeout(fn, timeout_s, *args):
    """Actual per-operation timeout: the call itself is bounded, not just
    a clock check between tasks. A timed-out operation may still complete
    provider-side, which is why cleanup runs on uncertain results too."""
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    try:
        return executor.submit(fn, *args).result(timeout=timeout_s)
    finally:
        executor.shutdown(wait=False)

def run_session(client, device_id, tasks, timeout_s=900,
                operation_timeout_s=120,
                clock=time.time, sleep=time.sleep):
    """Resume -> batched app-only tasks -> stop, whatever happens.
    resume_device() is INSIDE the protected block: a resume that starts
    the device and then raises (or times out) still triggers cleanup.
    Returns a report dict; stopping is only claimed when the provider
    confirms a stopped state on read-back."""
    started = clock()
    report = {"done": [], "failed": [], "stopped": False,
              "stop_error": None, "resume_error": None,
              "readback_error": None}
    resume_attempted = False
    try:
        resume_attempted = True        # from here, cleanup always runs
        try:
            call_with_timeout(client.resume_device,
                              operation_timeout_s, device_id)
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
                try:
                    call_with_timeout(task, min(operation_timeout_s,
                                                remaining),
                                      client, device_id)
                    report["done"].append(name)
                except Exception as e:  # one task failing stops nothing
                    report["failed"].append((name, str(e)[:200]))
    finally:
        if resume_attempted:
            # Cleanup after success, task failure, session timeout,
            # resume failure, and uncertain resume alike.
            try:
                call_with_timeout(client.stop_device,
                                  operation_timeout_s, device_id)
            except Exception as e:
                report["stop_error"] = str(e)[:200]
            # Confirm stopped by reading state back; do not assume, and
            # handle read-back exceptions instead of crashing cleanup.
            for _ in range(12):
                try:
                    state = call_with_timeout(
                        client.get_device, operation_timeout_s,
                        device_id).get("state")
                except Exception as e:
                    report["readback_error"] = str(e)[:200]
                    state = None
                if state in STOPPED_STATES:
                    report["stopped"] = True
                    report["readback_error"] = None
                    break
                sleep(5)
            if not report["stopped"]:
                # Loud, immediate: metered minutes may still be burning.
                detail = report["stop_error"] or report["readback_error"] \
                    or "device not confirmed stopped"
                report["stop_error"] = detail
    report["minutes_approx"] = round((clock() - started) / 60, 1)
    if report["stop_error"]:
        print("URGENT: stop problem:", report["stop_error"],
              "— check the dashboard and stop the device manually")
    return report
# Harmless read first after connecting: list devices, report name + state,
# create/reset/release nothing. Balance may only be visible in the
# dashboard (no billing tool assumed); report minutes as approximate.
```

Mock tests (fake client; no device, no minutes spent):

```python
# test_mobilerun_mocks.py — run_session in scope. Fake client only.
import time as _time

class FakeClient:
    def __init__(self, stop_fails=False, resume_fails_after_start=False,
                 get_fails=False):
        self.calls = []
        self.stop_fails = stop_fails
        self.resume_fails_after_start = resume_fails_after_start
        self.get_fails = get_fails
        self.running = False
    def resume_device(self, d):
        self.calls.append("resume")
        self.running = True            # device started...
        if self.resume_fails_after_start:
            raise RuntimeError("resume response lost")   # ...then raised
    def stop_device(self, d):
        self.calls.append("stop")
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
r = run_session(c, "dev-1", [("highlights", boom)],
                sleep=lambda s: None)
assert c.calls[0] == "resume" and "stop" in c.calls
assert r["stopped"] and r["failed"] and not c.running

# Resume starts the device and THEN raises: cleanup is still attempted,
# tasks do not run, and the confirmed stop is reported.
c = FakeClient(resume_fails_after_start=True)
ran = []
r = run_session(c, "dev-1",
                [("highlights", lambda client, d: ran.append(1))],
                sleep=lambda s: None)
assert ran == [] and r["resume_error"]
assert "stop" in c.calls and r["stopped"] and not c.running

# get-device read-back failure: stop is attempted, stopping is NOT
# claimed, and the report carries a clear alert.
c = FakeClient(get_fails=True)
r = run_session(c, "dev-1", [("noop", lambda client, d: None)],
                sleep=lambda s: None)
assert "stop" in c.calls
assert not r["stopped"] and r["stop_error"] and r["readback_error"]

# Stop failure is confirmed-by-readback and reported, never swallowed.
c = FakeClient(stop_fails=True)
r = run_session(c, "dev-1", [("noop", lambda client, d: None)],
                sleep=lambda s: None)
assert not r["stopped"] and r["stop_error"]

# Per-operation timeout: a hung task is bounded by operation_timeout_s,
# not merely noticed at the next clock check, and cleanup still runs.
c = FakeClient()
r = run_session(c, "dev-1",
                [("hung", lambda client, d: _time.sleep(5))],
                operation_timeout_s=0.05, sleep=lambda s: None)
assert r["failed"] and "stop" in c.calls and r["stopped"]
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
device stopped, report like "done, about N minutes used, device stopped".

Input: harmless post-connect read.
Output: device list with names and states, e.g. one persistent Android
device, currently stopped; no device created, reset, or released.

## Limitations

- OAuth endpoints and scopes are provider-controlled; discover metadata,
  verify issuer/HTTPS host, request minimal scopes, and re-run discovery
  if connection fails instead of guessing. Persistent access
  (`offline_access`) needs explicit consent and a revoke path.
- A session that fails to stop burns metered minutes: resume inside
  `try/finally`, cleanup on uncertain resume, per-operation timeouts,
  read-back confirmation accepting only provider-confirmed stopped
  states (read-back exceptions handled), and loud unconfirmed-stop
  alerts are mandatory, and the phone never bypasses blocks, limits,
  eligibility, approvals, or 2FA.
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
`try/finally` session wrapper, stop confirmation/reporting, discovery and
minimal-scope rules above were revised on 2026-12-17 after review and are
covered by the mock tests in this file; the wrapper as written is not
live-verified against a real device. The API-key alternative remains
untested as written.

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
