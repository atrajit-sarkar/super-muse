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
  that record.

REPLY FLOW — seen, typing, then reply
- Mark EVERY incoming business message as read first, for every type:
  text, voice, photo, video, emoji, sticker. Use readBusinessMessage with
  the business_connection_id, chat_id, and message_id. The sender watches
  the double tick; do this before anything slow.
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
- Post stories with postStory + business_connection_id (multipart photo or
  video attach, active_period in seconds, e.g. 86400). The method is
  postStory — sendStory returns 404.
- postStory has NO privacy parameter. Visibility inherits the account's
  story-privacy setting in the app (Settings → Privacy and Security →
  Stories). If stories are not visible to everyone, that app setting is
  the fix; there is no API flag for it.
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
5. **Test a story** with `postStory`; check visibility from another account
   and fix the app's story-privacy setting if needed.
6. **Record identity/scope/escalation rules** with the watcher config, plus
   the saved-chats file for proactive notes.
7. **Enable the watcher** on your normal cadence (1-minute checks with
   adaptive re-checks during live conversation works well).

## Sanitised example code

Reply flow sketch (helper `call(method, params)` as in
telegram-multi-bot-personas; multipart variant for file sends):

```python
def handle_business_message(update, conn, transcribe, compose_reply):
    msg = update["business_message"]
    chat_id, message_id = msg["chat"]["id"], msg["message_id"]
    bcid = conn["id"]

    # 1. Seen first — every type, voice before transcription.
    call("readBusinessMessage", {
        "business_connection_id": bcid,
        "chat_id": chat_id, "message_id": message_id})

    # 2. Understand it.
    text = msg.get("text") or transcribe(msg)   # voice/photo/etc.

    # 3. Typing, then reply in the sender's language.
    call("sendChatAction", {
        "business_connection_id": bcid,
        "chat_id": chat_id, "action": "typing"})
    reply = compose_reply(text, msg)
    call("sendMessage", {
        "business_connection_id": bcid,
        "chat_id": chat_id, "text": reply})
```

Voice reply and story (multipart; field names matter):

```python
# sendVoice: multipart fields business_connection_id, chat_id,
# voice=@reply.ogg  (attach the file; do not send JSON)
# postStory: multipart fields business_connection_id,
# content=@photo.jpg (or video), active_period=86400,
# post_to_chat_page=true if you want it on the chat page.
# NOTE: the method is postStory. sendStory 404s.
# NOTE: no privacy field exists; visibility follows the account setting.
```

State files (no secrets in either):

```json
// business-connection.json
{"id": "YOUR_BUSINESS_CONNECTION_ID", "is_enabled": true,
 "rights": {"can_reply": true, "can_read_messages": true,
            "can_manage_stories": true}}

// business-chats.json
{"YOUR_CHAT_ID": {"first_name": "Example", "username": "example_user"}}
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
- Story privacy is account-controlled, not API-controlled.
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

- Business connection captured live (enabled, can_reply plus read/story
  rights) and persisted; replies sent as the account.
- Seen-first flow verified across message types, including voice marked
  seen before transcription, then typing, then reply.
- Voice note sent as the account via multipart `sendVoice` with
  `business_connection_id`.
- Reaction attempt on a business message reproduced the 400 failure;
  text reply used instead.
- Stories posted with `postStory` (photo and video, `active_period` 86400);
  `sendStory` confirmed 404; visibility traced to the account's app-side
  story-privacy setting, not an API parameter.
- MTProto route assessed and refused for vault storage; own-machine bridge
  design documented as the safe alternative (bridge itself untested in
  production at time of writing).
