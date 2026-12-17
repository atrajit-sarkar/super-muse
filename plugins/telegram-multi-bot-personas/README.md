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

CRITICAL BUG — READ BEFORE DEBUGGING A 404
- Build the request URL with the UNQUOTED vault surrogate:
  https://api.telegram.org/bot<surrogate>/getMe
- If your vault helper URL-quotes the surrogate (hsurr%3A... instead of
  hsurr:...), the egress proxy does not swap in the real token, Telegram
  receives a nonsense bot name, and every call returns 404 "Not Found" —
  with a completely valid token. A 404 here usually means quoting, not a
  bad token. Verify with getMe before blaming the token or asking me to
  re-enter it.

WATCHERS
- One scheduled watcher per persona, every minute, each with its own state
  file holding its getUpdates offset. Advance the offset only after that
  persona's messages are handled.
- Stay silent when there is nothing new. Inside a run, during a live fast
  conversation, re-check every 10-15 seconds for up to about 4 minutes,
  bounded well inside the run timeout; then let the next minute take over.
- On a rate-limit response, respect the retry delay and leave the offset
  unchanged. On a watcher timeout, check what was actually sent before
  sending again — never duplicate a reply.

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
  question, or detail — never restate a sister persona's line.
- If the only reply available would repeat another persona, send only a
  reaction or sticker, or stay silent. Silence reads as a real person
  choosing not to pile on.
- Cap persona-to-persona replies: a persona answers another persona only
  sometimes, chains end after a short exchange, and the next human message
  starts fresh. Stagger replies; do not fire all personas at once.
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

Watcher state sketch:

```json
{"offset": 0, "last_handled_update_id": 0}
```

```python
# One watcher run for one persona:
updates = call("getUpdates", {"offset": state["offset"], "timeout": 0})
for update in updates.get("result", []):
    handle(update)                       # reply rules live here
    state["offset"] = update["update_id"] + 1
    save_state(state)                    # advance only after handling
# If a live conversation is detected, loop with 10-15s re-checks for up to
# ~4 minutes, bounded inside the run timeout.
```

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
  real people.

## How it was tested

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
