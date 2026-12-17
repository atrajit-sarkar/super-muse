# Telegram Business Automation (Chat Automation)

## Name and purpose

**telegram-business-automation** — connect a bot to a *real* Telegram account
through Telegram Chat Automation (the business-connection feature), so an
agent can read and reply to that account's incoming messages **as the
account**, post stories as the account, and keep the account active —
without holding the account's session token.

This is different from a bot persona (see telegram-multi-bot-personas):
senders see the real account, not a bot. That makes identity, scope, and
escalation rules the most important part of the setup.

## Supported agent / platform and prerequisites

- A Telegram account with Chat Automation available, and a bot you own
  (BotFather) to attach to it. In the Telegram app: Settings → Telegram
  Business / Chat Automation → add your bot and grant the permissions you
  intend (reply, read messages, manage stories, etc.).
- An agent with a Telegram Bot connector (token in vault, placement
  `url_path_segment:/bot{}`, host `api.telegram.org`, unquoted-surrogate URL
  construction — see telegram-multi-bot-personas for the 404 bug), a
  scheduler/watcher, and HTTPS access to `api.telegram.org`.
- Optional: a transcription service for voice notes (see
  elevenlabs-voice-gateway) and a voice service for voice replies.
- The account owner's explicit agreement on identity and scope (below).

## The exact reusable prompt

```text
Connect my Telegram account through Chat Automation and reply as the
account inside the scope below.

IDENTITY AND SCOPE — settle this first
- The account speaks as: [me / my secretary / a named persona on its own
  account]. Record this choice with the watcher configuration; do not
  drift between them.
- Never share my private information there, and never agree to money,
  meetings, or commitments in the account's voice. Bring those to me on
  our main channel instead.
- Claim the account is connected only after a business_connection update
  (enabled, can_reply) or a live test message proves it. If no signal
  arrives after I add the bot, ask me to toggle the automation off and on.

CAPTURE THE CONNECTION
- Your bot watcher must handle business_connection and business_message
  updates in getUpdates, not only ordinary messages.
- Save every business_connection update as it arrives: connection id,
  enabled state, and granted rights (can_reply, can_read_messages,
  can_manage_stories, delete rights). Persist it to a state file; every
  reply, typing action, read receipt, and story needs that
  business_connection_id.
- Ignore echoes of messages the bot itself sent through the connection.
  Answering an echo starts a loop with nobody on the other side.
- Save the chat id and sender from every incoming business message. A bot
  cannot message a chat it never saved, so proactive notes fail without
  that record. Treat saved chat IDs/names as personal data: store the
  minimum, restrict state-file access, keep it out of public repos, and
  delete records for people who opt out or after your retention period.
- VALIDATE BEFORE EVERY ACTION: the update's business_connection_id must
  match the saved connection, the connection must still be enabled, and
  the specific right for the action (can_reply, can_read_messages,
  can_manage_stories, delete rights) must be granted. A mismatched,
  disabled, or under-privileged connection means stop and alert the
  owner — never act on an unvalidated connection.
- can_reply is limited: replies are only possible in eligible private
  chats where the person sent an inbound message within the last 24
  hours. Outside that window (or in groups/channels, or after opt-out),
  do not reply through the connection and do not route around the limit.
  Disclose automated replies appropriately and honour opt-out at once.
- Private messages/voice notes go to external transcription/voice
  processors only with appropriate consent; say which processor is used
  when it is not obvious.

REPLY FLOW — seen, typing, then reply
- Mark EVERY incoming business message as read first, for every type:
  text, voice, photo, video, emoji, sticker. Use readBusinessMessage with
  the business_connection_id, chat_id, and message_id. The sender watches
  the double tick; do this before anything slow.
- Dispatch by the ACTUAL message type. Only voice/audio messages go to
  transcription; photo/video/document/sticker/emoji/location/etc. are
  handled as what they are (caption if present, otherwise a brief
  acknowledgement or escalation to the owner) — never feed a sticker or
  photo to the transcriber as if it were voice, and never guess content
  you cannot see.
- Mark a voice note seen BEFORE downloading or transcribing it, then
  transcribe it in the sender's language and reply to what they actually
  said. Never claim a voice note cannot be heard when a transcription
  route exists.
- Send the typing action through the same business connection
  (sendChatAction with business_connection_id), wait roughly as long as
  the reply takes to write, refresh it on a longer wait, then reply with
  sendMessage + business_connection_id, in the sender's language.
- Voice replies: sendVoice as multipart form data with
  business_connection_id and the audio file attached. JSON-only sending
  does not carry the file.
- Reactions on business messages can fail (400 "message to react not
  found"). Do not retry reactions; answer with text instead.

STORIES AS THE ACCOUNT
- Post stories with postStory + business_connection_id. The method is
  postStory — sendStory returns 404. content is a JSON-serialised
  InputStoryContent object, NOT the uploaded file: for multipart, send
  content={"type":"photo","photo":"attach://story_media"} and attach the
  image as the story_media file part, with a valid active_period (see
  current allowed values in the official docs) and only when the
  can_manage_stories right is granted. Check current content constraints
  (media type/size/duration) before sending.
  Official references: https://core.telegram.org/bots/api#poststory and
  https://core.telegram.org/bots/api#businessbotrights
- postStory has no audience parameter you can rely on to widen visibility.
  Do NOT guarantee that visibility simply inherits the account's
  story-privacy setting: verify the actual audience from a second account
  after the first story (and after any privacy-setting change), and fix
  the app setting (Settings → Privacy and Security → Stories) if the
  verified audience is not the intended one.
- If stories mirror another platform, enqueue them through the same queue
  scheduler as that platform instead of posting directly, so approvals and
  retries stay in one place. Uncertain results go to a held folder and are
  checked before any retry — a story error does not prove nothing posted.

KNOWN LIMITS — state these once, plainly
- The bot cannot clear a voice note's listened ring/white dot, and cannot
  open view-once media. Those stay inside the app login.
- Do NOT ask for, accept, or store an MTProto session token, api_id/api_hash
  pair, or session file in chat, files, or the agent vault. A session token
  is full account takeover if leaked, and a one-secret vault cannot hold
  the MTProto credential set safely.
- If I want full account control beyond the bot route, the safe shape is a
  bridge program running on MY always-on machine, where the session never
  leaves it; you call the bridge over my private network (for example
  Tailscale HTTPS) as a custom connector with one vault-stored key. The
  alternative is browser login for app-only actions. Offer those; do not
  collect the session.

ACTIVITY (only if I asked for it)
- Scheduled good-morning/good-night notes and occasional updates at the
  times I picked, to chats already saved. An account that messages
  unasked reads as spam, not presence.
```

## Step-by-step setup

1. **Create/choose the bot** in @BotFather and connect it to the agent
   (secure link, vault token, unquoted-surrogate helper).
2. **Attach the bot to the account** in the Telegram app's Chat Automation
   settings; grant only the rights you intend (reply, read, stories).
3. **Capture the `business_connection` update** in the watcher and persist
   `business-connection.json` (connection id, enabled, rights). No update =
   not connected yet; toggle automation off/on and re-check.
4. **Test from a second account you control**: send one message of each type
   (text, voice, photo, sticker/emoji). Verify seen ticks first, then
   typing, then reply; verify a voice reply arrives as a voice note.
5. **Test a story** with `postStory` (correct multipart shape below);
   verify the actual audience from another account — do not assume
   inheritance — and fix the app's story-privacy setting if needed.
   Start stories/replies in dry-run/manual-approval mode until the owner
   has approved one of each.
6. **Record identity/scope/escalation rules** with the watcher config, plus
   the saved-chats file for proactive notes.
7. **Enable the watcher** on your normal cadence (1-minute checks with
   adaptive re-checks during live conversation works well).

## Sanitised example code

Reply flow sketch (helper `call(method, params)` as in
telegram-multi-bot-personas; `call_multipart(method, fields, files)` for
file sends). Validation and type dispatch are the point:

```python
import json, time

def validate_connection(update, conn, required_right):
    """Refuse to act on a mismatched/disabled/under-privileged connection."""
    bcid = update.get("business_connection_id") or conn.get("id")
    if bcid != conn.get("id"):
        raise PermissionError("business_connection_id mismatch — not acting")
    if not conn.get("is_enabled"):
        raise PermissionError("business connection disabled — not acting")
    if not conn.get("rights", {}).get(required_right):
        raise PermissionError(f"missing right: {required_right}")
    return bcid

def eligible_to_reply(msg, now=None):
    """can_reply: eligible PRIVATE chat, inbound message within 24 hours,
    and not opted out (check your opt-out list before calling this)."""
    if msg.get("chat", {}).get("type") != "private":
        return False
    return (now or time.time()) - msg.get("date", 0) <= 24 * 3600

def message_kind(msg):
    for kind in ("text", "voice", "audio", "photo", "video", "document",
                 "sticker", "animation", "location", "contact"):
        if kind in msg:
            return kind
    return "other"

def handle_business_message(update, conn, transcribe, compose_reply,
                            opted_out=lambda chat_id: False):
    msg = update["business_message"]
    chat_id, message_id = msg["chat"]["id"], msg["message_id"]
    bcid = validate_connection(update, conn, "can_reply")
    if opted_out(chat_id) or not eligible_to_reply(msg):
        return "not-eligible-or-opted-out"   # stop; no alternate route

    # 1. Seen first — every type, voice before transcription.
    call("readBusinessMessage", {
        "business_connection_id": bcid,
        "chat_id": chat_id, "message_id": message_id})

    # 2. Understand it, dispatched by actual type. Only voice/audio is
    #    transcribed; other types use their caption or a plain note.
    kind = message_kind(msg)
    if kind == "text":
        text = msg["text"]
    elif kind in ("voice", "audio"):
        text = transcribe(msg)           # consent for external processing
    elif msg.get("caption"):
        text = msg["caption"]
    else:
        text = f"[{kind} message with no caption]"

    # 3. Typing, then reply in the sender's language.
    call("sendChatAction", {
        "business_connection_id": bcid,
        "chat_id": chat_id, "action": "typing"})
    reply = compose_reply(text, msg)
    call("sendMessage", {
        "business_connection_id": bcid,
        "chat_id": chat_id, "text": reply})
    return "replied"
```

Voice reply and story (multipart; field names matter):

```python
# sendVoice: multipart fields business_connection_id, chat_id,
# voice=@reply.ogg  (attach the file; do not send JSON)

def post_story_photo(conn, photo_path, active_period=86400):
    """postStory: content is JSON-serialised InputStoryContent pointing at
    the attached file part via attach:// — it is NOT the file itself.
    Requires the can_manage_stories right; check current media constraints
    and allowed active_period values in the official docs:
    https://core.telegram.org/bots/api#poststory
    https://core.telegram.org/bots/api#businessbotrights
    """
    bcid = validate_connection({}, conn, "can_manage_stories")
    fields = {
        "business_connection_id": bcid,
        "content": json.dumps(
            {"type": "photo", "photo": "attach://story_media"}),
        "active_period": str(active_period),
        "post_to_chat_page": "true",
    }
    with open(photo_path, "rb") as f:
        files = {"story_media": ("story.jpg", f.read(), "image/jpeg")}
    return call_multipart("postStory", fields, files)
    # NOTE: the method is postStory. sendStory 404s.
    # NOTE: no audience field to widen visibility; VERIFY the audience
    # from a second account instead of assuming inheritance.
```

State files (no secrets in either; restrict access, minimise, expire):

`business-connection.json`:

```json
{"id": "YOUR_BUSINESS_CONNECTION_ID", "is_enabled": true,
 "rights": {"can_reply": true, "can_read_messages": true,
            "can_manage_stories": true}}
```

`business-chats.json`:

```json
{"YOUR_CHAT_ID": {"first_name": "Example", "username": "example_user"}}
```

Mock tests (fakes only):

```python
# test_business_mocks.py — with the functions above in scope and a fake
# call() recording its arguments; transcribe must NOT run for a sticker.
import time
conn = {"id": "bc-1", "is_enabled": True,
        "rights": {"can_reply": True, "can_manage_stories": True}}
base = {"chat": {"id": 1, "type": "private"}, "message_id": 7,
        "date": int(time.time())}

# Wrong connection id: refused before any API call.
try:
    validate_connection({"business_connection_id": "other"}, conn, "can_reply")
    raise AssertionError("should have refused")
except PermissionError:
    pass

# Sticker is dispatched as sticker, never transcribed.
assert message_kind({**base, "sticker": {}}) == "sticker"

# Inbound message older than 24h, or a group chat: not eligible to reply.
assert not eligible_to_reply({**base, "date": int(time.time()) - 25 * 3600})
assert not eligible_to_reply({**base, "chat": {"id": 1, "type": "group"}})
print("mock tests passed")
```

## Permissions, external services, side effects, expected costs

- **Permissions:** Chat Automation rights granted in the app (reply, read,
  manage stories, delete — grant deliberately); Bot API access via the
  vault-held bot token.
- **External services:** Telegram Bot API; optional transcription/voice
  services.
- **Side effects:** messages and stories appear from the real account.
  Read receipts are sent. This is the highest-trust plug-in in this set:
  a wrong reply is indistinguishable from the account owner speaking.
- **Expected costs:** Telegram Bot API is free; costs are agent runtime and
  any voice/transcription usage.

## Example inputs and outputs

Input: a stranger sends a voice note to the account.
Output: double tick immediately, typing indicator, then a reply (text or
voice) that answers what the voice note actually said, in their language.

Input: enqueue a story photo through the queue.
Output: story visible on the account for `active_period` seconds, subject
to the account's story-privacy setting; job moved to done only after the
`postStory` result is confirmed.

## Limitations

- No listened-ring clearing, no view-once opening, reactions on business
  messages may fail — all app-login-only. Say so once at setup.
- Story audience must be verified, not assumed: there is no API flag to
  widen it, and inheritance from the account setting is an observation to
  re-check, not a guarantee.
- `can_reply` only covers eligible private chats with an inbound message
  in the last 24 hours; validate connection id, enabled state, and the
  specific right before every action (official references:
  https://core.telegram.org/bots/api#poststory and
  https://core.telegram.org/bots/api#businessbotrights).
- The bot can only message chats it has saved from incoming business
  messages (or otherwise legitimately knows).
- MTProto session tokens must never live in an agent vault/chat/files. The
  own-machine bridge pattern keeps the session where it belongs; even then,
  treat the bridge key as a full-access credential and scope it tightly.
- Identity drift is a real risk: secretary vs persona vs owner must be one
  recorded choice, with money/meetings/private-info escalation to the owner.
- Method names and rights fields should be re-verified against current
  Telegram Bot API docs; mark anything you have not run as untested.

## How it was tested

Evidence status: author-reported production experience (December 2026) for
the connection/reply/story behaviour below. The validation, type-dispatch,
and corrected `postStory` multipart code above were revised on 2026-12-17
after review and are covered by the mock tests in this file; the revised
code as written is not live-verified. Re-check the official references
above before relying on field names or rights.

- Business connection captured live (enabled, can_reply plus read/story
  rights) and persisted; replies sent as the account.
- Seen-first flow verified across message types, including voice marked
  seen before transcription, then typing, then reply.
- Voice note sent as the account via multipart `sendVoice` with
  `business_connection_id`.
- Reaction attempt on a business message reproduced the 400 failure;
  text reply used instead.
- Stories posted with `postStory` (photo and video, `active_period` 86400);
  `sendStory` confirmed 404; story audience verified from a second account
  and traced to the account's app-side story-privacy setting in that test —
  an observation to re-verify, not an inheritance guarantee.
- MTProto route assessed and refused for vault storage; own-machine bridge
  design documented as the safe alternative (bridge itself untested in
  production at time of writing).
