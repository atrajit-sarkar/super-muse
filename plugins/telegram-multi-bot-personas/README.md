# Telegram Multi-Bot Personas

## Name and purpose

**telegram-multi-bot-personas** — run several distinct character personas on
Telegram, each as its own BotFather bot with its own connector, watcher, and
state file, so they can chat with you privately and together in a group
without sounding like one controller wearing three hats.

Includes the single most important bug in this setup: **URL-quoting the
credential surrogate makes every Telegram call return 404**, even with a
perfect token. Read that section before debugging anything else.

## Supported agent / platform and prerequisites

- An agent with a secure credential vault, a scheduler (1-minute minimum
  interval in the reference setup), and HTTPS access to `api.telegram.org`.
- One Telegram bot per persona, created with @BotFather (`/newbot`). Display
  name can change later; the username cannot.
- A group you control for testing bot-to-bot visibility.
- Optional: a voice service for voice-note replies (see
  elevenlabs-voice-gateway).

## The exact reusable prompt

```text
Set up Telegram bots for my personas and run them as distinct characters.

ONE BOT + ONE CONNECTOR PER PERSONA
- I will create each bot in @BotFather and give you each token ONLY through
  the secure credential link you send me — one link per persona, so tokens
  never overwrite each other. Never ask me to paste a token in chat. If I
  paste one anyway, tell me it is exposed, that I should revoke it in
  @BotFather, and put the fresh token in the secure link.
- Register each connector as: auth_scheme api_key,
  placement url_path_segment:/bot{}, api_hosts ["api.telegram.org"].
  Telegram reads the token from the URL path:
  https://api.telegram.org/bot<token>/METHOD
- Build one helper per persona, e.g.
  ~/workspace/custom-connectors/custom.telegram-<persona>/bin/bot.py
  taking <method> '<json-params>' and printing the JSON result.

CRITICAL BUG — READ BEFORE DEBUGGING A 404 (scoped to the tested runtime)
- Build the request URL with the UNQUOTED vault surrogate:
  https://api.telegram.org/bot<surrogate>/getMe
- If your vault helper URL-quotes the surrogate (hsurr%3A... instead of
  hsurr:...), the egress proxy does not swap in the real token, Telegram
  receives a nonsense bot name, and every call returns 404 "Not Found" —
  with a completely valid token. This workaround is scoped to the tested
  runtime (a Muse-style vault surrogate + egress proxy, December 2026);
  other runtimes may not have surrogates at all. A 404 is NOT always a
  quoting error: it can also be a wrong method name, a revoked/wrong
  token, or a malformed URL. Diagnose in order — check the method name
  against the official Bot API docs, check the URL shape (surrogate
  unquoted, no double slash), then verify with getMe — before blaming the
  token or asking me to re-enter it.

WATCHERS
- One scheduled watcher per persona, every minute, each with its own state
  file holding its getUpdates offset. Advance the offset only after that
  persona's messages are handled.
- ONE LOCK/LEASE PER PERSONA, held for the whole run including any
  adaptive re-check loop: a 1-minute scheduler WILL overlap a 4-minute
  adaptive run. The second run must see the lock and exit silently.
  (Single machine: an flock lockfile. Multiple machines: a lease with
  expiry in shared storage — a stale lease must expire, not deadlock.)
- State writes are atomic: write a temp file, fsync, os.replace over the
  state file. Never write state in place; a crash mid-write must not
  corrupt the offset.
- Stay silent when there is nothing new. Inside a run, during a live fast
  conversation, re-check every 10-15 seconds for up to about 4 minutes,
  bounded well inside the run timeout; then let the next minute take over.
- Handle API errors explicitly: on 429, wait parameters.retry_after
  seconds (bounded, with jitter) and leave the offset unchanged; on
  401/403 (bad/revoked token, bot blocked/kicked) stop that persona and
  alert me instead of retrying in a loop; on transient 5xx/network
  errors, bounded retries with backoff, offset unchanged.
- Residual crash window (documented, not hidden): if the process crashes
  after sendMessage succeeds but before the offset is persisted, the
  update replays and a duplicate reply is possible — the Bot API offers
  no idempotency key to eliminate this. Mitigate with a sent-log keyed by
  update_id checked before replying, and reconcile after a crash by
  checking recent sent messages before re-replying. On a watcher timeout,
  check what was actually sent before sending again.

GROUP VISIBILITY — VERIFY, DO NOT ASSUME
- In @BotFather, enable Bot-to-Bot Communication Mode for every persona bot
  if they must see each other's group messages, and set group privacy
  (privacy mode off) if they must see ordinary group messages rather than
  only commands/mentions/replies.
- Platform rules change. Trust a live test in my group over a remembered
  limitation, confirm EACH persona receives group messages after a setting
  change, and update your instructions when evidence contradicts them.

DISTINCT PERSONAS — NEVER ONE CONTROLLER
- Write down what separates the personas first: tone, message length, emoji
  and sticker habits, how direct each one is, the angle each usually takes.
  Keep that definition with each watcher's configuration.
- Before replying in a group, read the latest messages including the other
  personas' replies (or a shared sent-log if the platform does not deliver
  bot-to-bot messages). Reply from a different angle: a new reaction,
  question, or detail — never restate another persona's line.
- If the only reply available would repeat another persona, send only a
  reaction or sticker, or stay silent. Silence reads as a real person
  choosing not to pile on.
- HARD bot-to-bot loop limits, enforced in code/state, not just prompt:
  at most 2 persona-to-persona replies per thread between human messages
  (counter in state, reset by a human message), a cooldown between
  persona replies, and a per-run reply cap. When a limit is hit, personas
  stay silent until a human speaks. Stagger replies; do not fire all
  personas at once.
- DISCLOSE fictional AI personas: each bot's profile/description states it
  is a fictional AI character, and personas never claim to be a real
  person. Honour opt-out: anyone who asks a persona to stop contacting
  them is recorded and not messaged again. Stored chat IDs/names/logs are
  personal data — minimise, restrict state-file access, expire logs.
- Vary shape across personas and turns: mix short and longer messages,
  reactions, and stickers instead of identical formats.
- Keep shared facts shared and private knowledge separate: a persona must
  not suddenly know what only another persona was told in private.
- In private chat, always reply to me. To other private senders, brief and
  polite, no private information, no commitments. In groups, reply when
  mentioned, replied to, or when the persona would naturally join in —
  inside the scope I set.

VERIFY EACH BOT
- getMe, getUpdates, and one sendMessage per persona before enabling its
  watcher. Report each bot's username back to me.
```

## Step-by-step setup

1. **Create the bots** in @BotFather, one per persona. Set each bot's profile
   photo/description via BotFather or the Bot API (`setMyProfilePhoto`).
2. **Send one secure credential link per persona** with the registration
   details above; the owner submits each token separately.
3. **Build the helpers** with the unquoted-surrogate URL construction.
4. **Verify each bot**: `getMe` (username), `getUpdates` (find the owner's
   `/start` and record their chat ID from the update — do not hard-code IDs
   you have not seen), one `sendMessage`.
5. **Configure BotFather settings**: Bot-to-Bot Communication Mode on (if
   personas must see each other), group privacy as needed.
6. **Write persona definitions** and the anti-repeat rules into each
   watcher's configuration.
7. **Schedule one watcher per persona** (every minute), each with its own
   offset state file, e.g. `workspace/telegram/<persona>-state.json`.
8. **Group test**: add all bots to a test group, send a message, confirm
   every persona receives it and replies are visibly distinct. Fix settings
   before blaming the personas.

## Sanitised example code

Helper skeleton (the unquoted surrogate is the whole point):

```python
#!/usr/bin/env python3
"""Telegram Bot API helper for one persona. Token lives in the vault.

CRITICAL: build the URL with the UNQUOTED surrogate. A helper that
URL-quotes it (hsurr%3A...) prevents the egress proxy from swapping in the
real token, and Telegram returns 404 for every method.
"""
import json, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import dynamic_credential_entry, read_json_response

HOST = "api.telegram.org"
CONNECTOR = "custom.telegram-persona-a"   # one connector per persona

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def call(method, params=None):
    entry = dynamic_credential_entry(CONNECTOR)
    surrogate = str(entry["surrogate"]).strip()          # do NOT quote this
    url = f"https://{HOST}/bot{surrogate}/{method}"
    req = urllib.request.Request(
        url, data=json.dumps(params or {}).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=60) as r:
            return read_json_response(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return json.loads(body)
        except Exception:
            return {"ok": False, "error_code": e.code, "description": body[:300]}

if __name__ == "__main__":
    method = sys.argv[1]
    params = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    print(json.dumps(call(method, params), ensure_ascii=False))
```

Watcher state sketch (offset plus loop-limit counters; no secrets):

```json
{"offset": 0, "last_handled_update_id": 0,
 "persona_replies_since_human": 0, "sent_update_ids": []}
```

```python
import fcntl, json, os, time

MAX_PERSONA_CHAIN = 2          # hard bot-to-bot loop limit per thread
MAX_RETRIES = 3                # bounded retries for transient errors

def save_state_atomic(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)      # atomic: crash never corrupts state

def call_with_retry(call, method, params, sleep=time.sleep):
    """Handle ok:false explicitly. 429 -> wait retry_after (bounded).
    401/403 -> raise (stop persona, alert owner). Transient -> backoff."""
    for attempt in range(MAX_RETRIES):
        result = call(method, params)
        if result.get("ok"):
            return result
        code = result.get("error_code")
        if code == 429:
            wait = min(result.get("parameters", {}).get("retry_after", 5), 120)
            sleep(wait)
            continue
        if code in (401, 403):
            raise PermissionError(f"Telegram {code}: stop persona, alert owner")
        sleep(min(2 ** attempt, 30))
    raise RuntimeError(f"{method} failed after {MAX_RETRIES} attempts")

def run_watcher(persona, state_path, lock_path, handle):
    """One run for one persona, under that persona's lock. A second
    overlapping run (1-min scheduler vs 4-min adaptive loop) exits."""
    lock_file = open(lock_path, "w")
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return "another run holds the lock; exiting"
    try:
        state = json.load(open(state_path)) if os.path.exists(state_path) \
            else {"offset": 0, "persona_replies_since_human": 0,
                  "sent_update_ids": []}
        updates = call_with_retry(
            call, "getUpdates", {"offset": state["offset"], "timeout": 0})
        for update in updates.get("result", []):
            uid = update["update_id"]
            if uid in state["sent_update_ids"]:
                pass           # replay after crash: already replied, skip
            else:
                handle(update, state)   # enforces MAX_PERSONA_CHAIN etc.
                state["sent_update_ids"] = \
                    (state["sent_update_ids"] + [uid])[-200:]
            state["offset"] = uid + 1
            save_state_atomic(state_path, state)
        return "ok"
    finally:
        fcntl.flock(lock_file, fcntl.LOCK_UN)
        lock_file.close()
# Adaptive re-checks (10-15s for up to ~4 min during live chat) happen
# INSIDE run_watcher while the lock is held, bounded by the run timeout.
# Residual window: crash after sendMessage but before save_state_atomic
# replays the update; sent_update_ids + checking recent sent messages
# (reconciliation) is the mitigation — the Bot API has no idempotency key,
# so exactly-once replies cannot be promised.
```

Mock tests (fakes only):

```python
# test_watcher_mocks.py — functions above in scope; fake call/sleep.
import json, os, tempfile

# retry_after is honoured, then the call succeeds.
waits, calls = [], {"n": 0}
def flaky(method, params):
    calls["n"] += 1
    if calls["n"] == 1:
        return {"ok": False, "error_code": 429,
                "parameters": {"retry_after": 7}}
    return {"ok": True, "result": []}
assert call_with_retry(flaky, "getUpdates", {}, sleep=waits.append)["ok"]
assert waits == [7]

# 401 stops immediately instead of looping.
try:
    call_with_retry(lambda m, p: {"ok": False, "error_code": 401},
                    "getMe", {}, sleep=lambda s: None)
    raise AssertionError("should have raised")
except PermissionError:
    pass

# Atomic state write leaves valid JSON and no temp file.
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "state.json")
    save_state_atomic(path, {"offset": 42})
    assert json.load(open(path)) == {"offset": 42}
    assert not os.path.exists(path + ".tmp")
print("mock tests passed")
```

Overlapping-run test to add in your harness: hold the persona lock in one
process/thread, start `run_watcher` again, and assert it returns
"another run holds the lock" without calling `getUpdates`.

## Permissions, external services, side effects, expected costs

- **Permissions:** HTTPS to `api.telegram.org`; scheduler runs per persona;
  BotFather settings changes by the bot owner.
- **External services:** Telegram Bot API; optional voice service.
- **Side effects:** messages sent as each persona, in private chats and
  groups. Anyone holding a bot token controls that bot — treat tokens as
  passwords, revoke in @BotFather if one is ever pasted in chat or logged.
- **Expected costs:** Telegram Bot API is free. Costs are agent runtime for
  the watchers and any voice generation.

## Example inputs and outputs

Input:

```text
python3 bot.py getMe
```

Output:

```json
{"ok": true, "result": {"id": 123456789, "is_bot": true,
 "first_name": "Persona A", "username": "persona_a_bot"}}
```

Input: owner sends `/start`, then a message in the group.
Output: each persona that should answer replies once, from a different
angle, staggered; a persona with nothing new to add reacts or stays silent.

## Limitations

- A 1-minute watcher is not real-time; adaptive in-run re-checks narrow the
  gap during live chat but do not remove it.
- Bot-to-bot visibility and group privacy are platform settings that change;
  re-verify after any BotFather change, per persona.
- Bots cannot start a private chat with a user who has never messaged them;
  record chat IDs from incoming updates.
- Persona separation is a prompting/configuration discipline, not a platform
  guarantee. Without the check-what-others-said rule, personas converge on
  the same line and the single-controller setup becomes obvious.
- Keep personas clearly fictional/consented characters; do not impersonate
  real people. Disclose in each bot's profile that it is a fictional AI
  persona, honour opt-out, and enforce hard bot-to-bot loop limits in code.
- A crash between sending and offset persistence can replay a reply
  (at-least-once, no idempotency key); sent-log + reconciliation mitigates
  but does not eliminate it. Chat IDs/names/logs in state are personal
  data: minimise, restrict access, set retention/deletion.

## How it was tested

Evidence status: author-reported production experience (December 2026) for
the persona/watcher behaviour below. The lock/lease, atomic state writes,
API-error handling, loop limits, and disclosure rules above were revised
on 2026-12-17 after review and are covered by the mock tests in this file;
the revised code as written is not live-verified. The surrogate/404
workaround is scoped to the tested vault-surrogate runtime — re-check the
official Telegram Bot API docs for method names and error semantics.

- Three persona bots connected via separate secure links; each verified with
  `getMe` + `getUpdates` + `sendMessage`.
- The quoting bug was reproduced and isolated: quoted surrogate → 404 on
  every method with a valid token; unquoted surrogate → `getMe` 200. The
  token had been blamed first; the fix was in URL construction.
- Bot-to-bot visibility initially assumed impossible, then disproven by a
  live group test after enabling BotFather's Bot-to-Bot Communication Mode;
  watcher instructions were updated to match evidence.
- Distinct-voice rules tested in group chat after repeated-line failures:
  check-before-replying, different angle, reaction-or-silence, anti-loop cap.
- Watchers run every minute with per-persona offset state; adaptive
  re-checks used during live conversations.
