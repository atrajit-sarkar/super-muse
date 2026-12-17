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
  elevenlabs-voice-gateway), an external reply-composition service, and a
  voice service for voice replies. Each external processor that receives
  private message content needs consent covering that processor (below).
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
  enabled state, granted rights (can_reply, can_read_messages,
  can_manage_stories, delete rights), and the business owner's user id
  from the connection's user object (business_connection.user.id),
  persisted as owner_id in the saved connection state. Persist it to a
  state file; every reply, typing action, read receipt, and story needs
  that business_connection_id, and direction checks need that owner_id.
  Official reference: https://core.telegram.org/bots/api#businessconnection
- Ignore outgoing echoes before any side effect: a Message with
  sender_business_bot present was sent by a bot on behalf of the business
  account, and a Message whose from.id equals the persisted owner_id was
  sent by the account owner. Skip both — no read receipt, transcription,
  composition, or reply. Answering an echo starts a loop with nobody on
  the other side, and answering the owner talks over them.
  Official reference: https://core.telegram.org/bots/api#message
- Save the chat id and sender from every incoming business message. A bot
  cannot message a chat it never saved, so proactive notes fail without
  that record. Treat saved chat IDs/names as personal data: store the
  minimum, restrict state-file access, keep it out of public repos, and
  delete records for people who opt out or after your retention period.
- VALIDATE BEFORE EVERY ACTION: for an incoming message, the ID nested at
  update["business_message"]["business_connection_id"] must be present and
  exactly match the saved connection — there is no top-level
  business_connection_id on the update, and falling back to the saved ID
  would defeat mismatch detection. The connection must still be enabled,
  and the specific rights for the action must be granted: check
  can_read_messages before readBusinessMessage as well as can_reply before
  replying (can_manage_stories for stories, delete rights for deletes).
  Owner-initiated actions with no incoming update (for example posting a
  story) validate the saved connection separately. A missing/mismatched
  ID, disabled, or under-privileged connection means stop and alert the
  owner — never act on an unvalidated connection. Then check direction
  before any side effect: skip the message if sender_business_bot is
  present (bot-sent on behalf of the account) or if from.id equals the
  persisted owner_id (owner-sent). FAIL CLOSED when direction cannot be
  distinguished — saved connection missing owner_id, or message missing
  from/from.id with no sender_business_bot: no read receipt, no
  transcription, no composition, no send; alert the owner to repair the
  saved state instead of guessing. Official references:
  https://core.telegram.org/bots/api#update,
  https://core.telegram.org/bots/api#message and
  https://core.telegram.org/bots/api#businessconnection
- can_reply is limited: replies are only possible in eligible private
  chats where the person sent an inbound message within the last 24
  hours. Outside that window (or in groups/channels, or after opt-out),
  do not reply through the connection and do not route around the limit.
  Disclose automated replies appropriately and honour opt-out at once.
- Private messages/voice notes go to external processors only with
  appropriate consent covering EACH processor that receives the content —
  transcription, reply composition, and voice synthesis alike — enforced
  in code (consent checks that default to "no"), not just a comment; say
  which processors are used when it is not obvious. Consent for
  transcription does not imply consent for composition. Without
  transcription consent, do not transcribe. Without composition consent,
  do not call the external composer at all: send only a fixed local
  acknowledgement placeholder containing no sender content, and escalate
  to the owner for a manual reply.

REPLY FLOW — validate and check direction, then seen, typing, reply
- Only after validation and the direction check above (bot-sent and
  owner-sent messages skipped, missing identity failed closed), mark
  EVERY genuinely incoming business message as read first, for every type:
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
   `business-connection.json` (connection id, `owner_id` taken from
   `business_connection.user.id`, enabled, rights — see
   https://core.telegram.org/bots/api#businessconnection). No update =
   not connected yet; toggle automation off/on and re-check. A saved
   connection without `owner_id` must fail closed, not guess direction.
4. **Test from a second account you control**: send one message of each type
   (text, voice, photo, sticker/emoji). Verify seen ticks first, then
   typing, then reply; verify a voice reply arrives as a voice note. Also
   verify a message sent by the owner and a bot-sent message
   (`sender_business_bot` present, see
   https://core.telegram.org/bots/api#message) are both ignored with no
   read receipt or reply.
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

# Official shapes: an Update carries business_message (a Message), and the
# connection ID is nested on that Message — there is no top-level
# business_connection_id on the update. A Message sent by a bot on behalf
# of the business account carries sender_business_bot (a User); a
# BusinessConnection carries the owner as its user object.
# https://core.telegram.org/bots/api#update
# https://core.telegram.org/bots/api#message
# https://core.telegram.org/bots/api#businessconnection

def _is_id(value):
    return isinstance(value, int) and not isinstance(value, bool)

def connection_state_from_update(update):
    """Build saved state from a business_connection update, persisting the
    owner id from business_connection.user.id as owner_id. Raises (fail
    closed) if the connection id or owner id is unavailable, so a state
    file that cannot distinguish direction is never written."""
    bc = update.get("business_connection") \
        if isinstance(update, dict) else None
    if not isinstance(bc, dict) or not bc.get("id"):
        raise PermissionError("no business_connection id — not saving")
    owner = bc.get("user")
    owner_id = owner.get("id") if isinstance(owner, dict) else None
    if not _is_id(owner_id):
        raise PermissionError("business_connection has no user.id — "
                              "cannot persist owner_id, not saving")
    return {"id": bc["id"], "owner_id": owner_id,
            "is_enabled": bool(bc.get("is_enabled")),
            "rights": bc.get("rights") or {}}

def is_inbound_business_message(msg, conn):
    """Direction check, before any side effect. Returns False to skip a
    bot-sent echo (sender_business_bot present on the Message) or an
    owner-sent message (from.id == persisted owner_id). Raises
    PermissionError (fail closed) when direction cannot be distinguished:
    no persisted owner_id, or no from/from.id and no sender_business_bot.
    """
    if msg.get("sender_business_bot") is not None:
        return False
    owner_id = conn.get("owner_id")
    if not _is_id(owner_id):
        raise PermissionError("saved connection has no owner_id — "
                              "cannot distinguish direction, not acting")
    sender = msg.get("from")
    sender_id = sender.get("id") if isinstance(sender, dict) else None
    if not _is_id(sender_id):
        raise PermissionError("business message has no from.id — "
                              "cannot distinguish direction, not acting")
    return sender_id != owner_id

def _check_enabled_and_rights(conn, required_rights):
    if not conn.get("is_enabled"):
        raise PermissionError("business connection disabled — not acting")
    rights = conn.get("rights", {})
    for right in required_rights:
        if not rights.get(right):
            raise PermissionError(f"missing right: {right}")

def validate_connection(update, conn, required_right):
    """Validate an INCOMING business message. The nested
    update["business_message"]["business_connection_id"] must be present
    and exactly match the saved connection. Never fall back to the saved
    ID: that would silently defeat mismatch detection. required_right may
    be one right or a tuple of rights (e.g. can_read_messages + can_reply).
    Raises before any side effect on missing/mismatch/disabled/no-right."""
    msg = update.get("business_message") if isinstance(update, dict) else None
    if not isinstance(msg, dict):
        raise PermissionError("no business_message in update — not acting")
    bcid = msg.get("business_connection_id")
    if not bcid:
        raise PermissionError("missing nested business_connection_id — "
                              "not acting")
    if bcid != conn.get("id"):
        raise PermissionError("business_connection_id mismatch — not acting")
    rights = (required_right,) if isinstance(required_right, str) \
        else tuple(required_right)
    _check_enabled_and_rights(conn, rights)
    return bcid

def validate_owner_connection(conn, required_right):
    """Validate an OWNER-INITIATED action with no incoming update (for
    example posting a story). This is the only path that uses the saved
    connection ID, and it is kept separate from incoming-message
    validation above."""
    bcid = conn.get("id")
    if not bcid:
        raise PermissionError("no saved business connection — not acting")
    rights = (required_right,) if isinstance(required_right, str) \
        else tuple(required_right)
    _check_enabled_and_rights(conn, rights)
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
                            opted_out=lambda chat_id: False,
                            transcription_consent=lambda chat_id, msg: False,
                            composition_consent=lambda chat_id, msg: False):
    """Both consent checks default to False and are enforced in code.
    transcription_consent gates sending voice/audio to an external
    transcriber; composition_consent separately gates sending message
    content to an external reply composer — consent for one processor
    does not cover the other. Without composition consent the composer
    is never called: a fixed local acknowledgement placeholder (no sender
    content) is sent and the caller escalates to the owner."""
    # Validate first, including can_read_messages (needed for the read
    # receipt) in addition to can_reply. Any failure raises with zero
    # side effects: no read receipt, no transcription, no composition,
    # no reply.
    bcid = validate_connection(update, conn,
                               ("can_read_messages", "can_reply"))
    msg = update["business_message"]
    # Direction next, still before any side effect: skip bot-sent echoes
    # (sender_business_bot present) and owner-sent messages
    # (from.id == persisted owner_id); fail closed (raise) if the owner
    # id or sender identity needed to distinguish direction is missing.
    if not is_inbound_business_message(msg, conn):
        return "skipped-outgoing-or-owner-message"
    chat_id = (msg.get("chat") or {}).get("id")
    message_id = msg.get("message_id")
    if not _is_id(chat_id) or not _is_id(message_id):
        raise PermissionError("business message missing chat/message id "
                              "— not acting")
    if opted_out(chat_id) or not eligible_to_reply(msg):
        return "not-eligible-or-opted-out"   # stop; no alternate route

    # 1. Seen first — every type, voice before transcription. The
    #    can_read_messages right was checked above, before this call.
    call("readBusinessMessage", {
        "business_connection_id": bcid,
        "chat_id": chat_id, "message_id": message_id})

    # 2. Composition consent gate: without it, no message content goes to
    #    an external composer (and no transcription is run for a reply
    #    that cannot be composed). Acknowledge with a fixed local
    #    placeholder and escalate to the owner for a manual reply.
    if not composition_consent(chat_id, msg):
        call("sendChatAction", {
            "business_connection_id": bcid,
            "chat_id": chat_id, "action": "typing"})
        call("sendMessage", {
            "business_connection_id": bcid, "chat_id": chat_id,
            "text": "Thanks for your message. This is an automated "
                    "acknowledgement; the account owner will follow up."})
        return "acknowledged-escalated-no-composition-consent"

    # 3. Understand it, dispatched by actual type. Only voice/audio is
    #    transcribed, and only with transcription consent.
    kind = message_kind(msg)
    if kind == "text":
        text = msg["text"]
    elif kind in ("voice", "audio"):
        if transcription_consent(chat_id, msg):
            text = transcribe(msg)
        else:
            text = ("[voice message; external transcription consent "
                    "not granted — acknowledge or escalate to owner]")
    elif msg.get("caption"):
        text = msg["caption"]
    else:
        text = f"[{kind} message with no caption]"

    # 4. Typing, then reply in the sender's language. compose_reply is an
    #    external processor and was gated by composition_consent above.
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
    # Owner-initiated: no incoming update, so validate the saved
    # connection separately — never via the incoming-message path.
    bcid = validate_owner_connection(conn, "can_manage_stories")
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

`business-connection.json` (`owner_id` below is a placeholder numeric id;
persist the real value from `business_connection.user.id`, see
https://core.telegram.org/bots/api#businessconnection):

```json
{"id": "YOUR_BUSINESS_CONNECTION_ID", "owner_id": 123456789,
 "is_enabled": true,
 "rights": {"can_reply": true, "can_read_messages": true,
            "can_manage_stories": true}}
```

`business-chats.json`:

```json
{"YOUR_CHAT_ID": {"first_name": "Example", "username": "example_user"}}
```

Mock tests (fakes only):

```python
# test_business_mocks.py — functions above in scope; fake call() records
# every API call so refused inputs can assert ZERO side effects.
import time
calls, transcribed, composed = [], [], []
def call(method, params):
    calls.append((method, params))
def fake_transcribe(msg):
    transcribed.append(msg); return "transcribed words"
def fake_compose(text, msg):
    composed.append(text); return "reply: " + text

conn = {"id": "bc-1", "is_enabled": True, "owner_id": 4242,
        "rights": {"can_reply": True, "can_read_messages": True,
                   "can_manage_stories": True}}
def update_with(msg_overrides=None, bcid="bc-1"):
    msg = {"chat": {"id": 1, "type": "private"}, "message_id": 7,
           "date": int(time.time()), "from": {"id": 999},
           "text": "hello"}
    if bcid is not None:
        msg["business_connection_id"] = bcid   # nested, as Telegram sends
    msg.update(msg_overrides or {})
    return {"update_id": 1, "business_message": msg}

def assert_refused(update, connection):
    # Consent checks grant everything, so zero side effects below prove
    # the refusal itself stopped reads/transcription/composition/sends.
    calls.clear(); transcribed.clear(); composed.clear()
    try:
        handle_business_message(
            update, connection, fake_transcribe, fake_compose,
            transcription_consent=lambda chat_id, msg: True,
            composition_consent=lambda chat_id, msg: True)
        raise AssertionError("should have refused")
    except PermissionError:
        pass
    assert calls == [] and transcribed == [] and composed == [], \
        (calls, transcribed, composed)          # zero side effects

# Saved state persists owner_id from business_connection.user.id
# (documented BusinessConnection shape), and refuses to save without it.
saved = connection_state_from_update({"update_id": 2,
    "business_connection": {
        "id": "bc-1", "is_enabled": True, "date": int(time.time()),
        "user": {"id": 4242, "is_bot": False, "first_name": "Owner"},
        "user_chat_id": 4242,
        "rights": {"can_reply": True, "can_read_messages": True,
                   "can_manage_stories": True}}})
assert saved == conn, saved
try:
    connection_state_from_update({"business_connection": {
        "id": "bc-1", "is_enabled": True, "rights": {}}})
    raise AssertionError("should have refused to save without owner id")
except PermissionError:
    pass

# Real-shaped nested mismatch: refused before any API call.
assert_refused(update_with(bcid="other-connection"), conn)
# Missing nested ID: refused — no fallback to the saved connection ID.
assert_refused(update_with(bcid=None), conn)
# Top-level ID only (wrong shape): still refused.
wrong_shape = update_with(bcid=None)
wrong_shape["business_connection_id"] = "bc-1"
assert_refused(wrong_shape, conn)
# Missing can_read_messages: refused before readBusinessMessage.
no_read = {**conn, "rights": {"can_reply": True,
                              "can_manage_stories": True}}
assert_refused(update_with(), no_read)
# Missing can_reply: refused too.
no_reply = {**conn, "rights": {"can_read_messages": True,
                               "can_manage_stories": True}}
assert_refused(update_with(), no_reply)

# Bot-sent echo (documented Message shape: sender_business_bot is a User
# object) and owner-sent message (from.id == persisted owner_id): both
# skipped BEFORE any side effect, even with all consent granted — zero
# reads, zero transcription, zero composition, zero sends.
grant_all = {"transcription_consent": lambda chat_id, msg: True,
             "composition_consent": lambda chat_id, msg: True}
bot_echo = update_with({
    "from": {"id": 4242, "is_bot": False, "first_name": "Owner"},
    "sender_business_bot": {"id": 555000111, "is_bot": True,
                            "first_name": "Example Bot",
                            "username": "example_bot"}})
# Isolate the sender_business_bot check itself: present even when from
# is not the owner, the message is still skipped, never answered.
bot_echo_other_from = update_with({
    "sender_business_bot": {"id": 555000111, "is_bot": True,
                            "first_name": "Example Bot",
                            "username": "example_bot"}})
owner_sent = update_with(
    {"from": {"id": 4242, "is_bot": False, "first_name": "Owner"}})
for skipped in (bot_echo, bot_echo_other_from, owner_sent):
    calls.clear(); transcribed.clear(); composed.clear()
    assert handle_business_message(skipped, conn, fake_transcribe,
                                   fake_compose, **grant_all) == \
        "skipped-outgoing-or-owner-message"
    assert calls == [] and transcribed == [] and composed == [], \
        (calls, transcribed, composed)

# Missing identity fails closed with zero side effects: saved connection
# without owner_id, message without from, and from without an id.
assert_refused(update_with(),
               {k: v for k, v in conn.items() if k != "owner_id"})
no_from = update_with()
del no_from["business_message"]["from"]
assert_refused(no_from, conn)
assert_refused(update_with({"from": {"is_bot": False}}), conn)

# Voice note WITHOUT transcription consent (composition consent granted):
# seen + reply happen, but the external transcriber is never called
# (consent gate is code, not comment).
calls.clear(); transcribed.clear(); composed.clear()
voice = update_with({"voice": {"file_id": "YOUR_FILE_ID"}})
del voice["business_message"]["text"]
assert handle_business_message(
    voice, conn, fake_transcribe, fake_compose,
    composition_consent=lambda chat_id, msg: True) == "replied"
assert transcribed == [] and "consent" in composed[0]
assert [m for m, _ in calls] == ["readBusinessMessage",
                                 "sendChatAction", "sendMessage"]
# With both consents granted for this sender, transcription and
# composition both run.
calls.clear(); transcribed.clear(); composed.clear()
assert handle_business_message(voice, conn, fake_transcribe,
                               fake_compose, **grant_all) == "replied"
assert len(transcribed) == 1 and len(composed) == 1
# WITHOUT composition consent (the default), the external composer is
# never called — even if transcription consent was granted, no content
# is sent to either external processor; only the fixed local
# acknowledgement placeholder is sent, for owner escalation.
calls.clear(); transcribed.clear(); composed.clear()
assert handle_business_message(
    voice, conn, fake_transcribe, fake_compose,
    transcription_consent=lambda chat_id, msg: True) == \
    "acknowledged-escalated-no-composition-consent"
assert transcribed == [] and composed == []
assert [m for m, _ in calls] == ["readBusinessMessage",
                                 "sendChatAction", "sendMessage"]
assert "automated acknowledgement" in calls[-1][1]["text"]

# Sticker is dispatched as sticker, never transcribed.
assert message_kind({"sticker": {}}) == "sticker"
# Owner-initiated story validation is separate from incoming validation.
assert validate_owner_connection(conn, "can_manage_stories") == "bc-1"

# Inbound message older than 24h, or a group chat: not eligible to reply.
base = update_with()["business_message"]
assert not eligible_to_reply({**base, "date": int(time.time()) - 25 * 3600})
assert not eligible_to_reply({**base, "chat": {"id": 1, "type": "group"}})
print("mock tests passed")
```

## Permissions, external services, side effects, expected costs

- **Permissions:** Chat Automation rights granted in the app (reply, read,
  manage stories, delete — grant deliberately); Bot API access via the
  vault-held bot token.
- **External services:** Telegram Bot API; optional transcription,
  reply-composition, and voice services — each receiving private message
  content only under consent covering that processor, gated in code with
  defaults of "no".
- **Side effects:** messages and stories appear from the real account.
  Read receipts are sent. This is the highest-trust plug-in in this set:
  a wrong reply is indistinguishable from the account owner speaking.
- **Expected costs:** Telegram Bot API is free; costs are agent runtime and
  any transcription/composition/voice usage.

## Example inputs and outputs

Input: a stranger sends a voice note to the account, with consent covering
the transcription and composition processors used.
Output: double tick immediately, typing indicator, then a reply (text or
voice) that answers what the voice note actually said, in their language.
Without composition consent the output is instead the fixed automated
acknowledgement plus escalation to the owner, with no external composer
call.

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
  in the last 24 hours. For incoming messages, require the nested
  `update["business_message"]["business_connection_id"]` to be present and
  exactly match (no fallback to the saved ID), check enabled state,
  `can_read_messages` before `readBusinessMessage` and `can_reply` before
  replying, then check direction before any side effect: skip messages
  with `sender_business_bot` present (bot-sent on behalf of the account)
  and messages whose `from.id` equals the persisted `owner_id` (taken
  from `business_connection.user.id`); fail closed — no read,
  transcription, composition, or send — if `owner_id` or `from.id` is
  missing. Gate external transcription AND external reply composition on
  consent in code, each defaulting to "no"; without composition consent,
  send only a fixed local acknowledgement and escalate. Owner-initiated
  story posting validates the saved connection separately. Official
  references: https://core.telegram.org/bots/api#update,
  https://core.telegram.org/bots/api#message,
  https://core.telegram.org/bots/api#businessconnection,
  https://core.telegram.org/bots/api#poststory and
  https://core.telegram.org/bots/api#businessbotrights.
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
the connection/reply/story behaviour below. The validation, direction
check (`sender_business_bot` / owner `from.id`, failing closed on missing
identity), type-dispatch, transcription/composition consent gates, and
corrected `postStory` multipart code above were revised on 2026-12-17
after review and are covered by the mock tests in this file (including
bot-echo, owner-message, and missing-identity regressions asserting zero
reads, transcription, composition, and sends); the revised code as
written is not live-verified. Re-check the official references above
before relying on field names or rights.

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
