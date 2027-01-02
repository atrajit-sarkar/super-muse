# Human-Chat DM System

Delegated DM replies that sound like the account owner actually wrote them —
backed by measured style training, hard guardrails, and an automation layer
cheap enough to run all day on a free plan.

Generalised from a real, live setup. All personal data, names, thread IDs and
chat history have been removed; only placeholders are used
(`@your_handle`, `YOUR_ACCOUNT_ID`, `person-a`, `person-b`).

---

## Overview

- **What it is:** an agent watches the owner's DMs through an event hook plus
  a scheduled fallback check, replies in the owner's voice under a written
  rulebook, and continuously learns the owner's texting style from the
  owner's own threads.
- **What it is not:** a generic chatbot persona. Every reply is shaped by
  per-person measurements of how the owner actually writes to that person.
- **Design principle:** realism is measured, not vibes. Style statistics,
  an anti-repeat log, a weekly blind test and a drift detector prove whether
  the replies are getting closer to the owner or drifting away.

## Benefits at a glance

- **Replies read as the owner, not as an assistant**
  - Per-person style fingerprints cap length, punctuation, emoji use and
    language mix to what the owner really does with that person.
  - A pre-send self-check rejects generic, over-long or wrong-tone drafts
    before anything is sent.
- **Friends cannot spot it by repetition**
  - A 7-day anti-repeat log blocks reused phrases, punchlines and
    word+emoji combinations — the first thing people notice.
  - Inside jokes have a lifecycle; retired jokes never come back.
- **Serious things never get auto-answered**
  - Distress, personal facts, photo requests and anything that could read
    as a plan, promise or money commitment are flagged to the owner and
    the thread is handed back.
  - Suspicion or testing stops the thread immediately; the system never
    argues, proves or tests back.
- **Cheap to run**
  - Quiet runs read only a state header and an inbox diff; the full
    rulebook is loaded only when a reply is actually needed.
  - Usage pacing slows the check interval before a free allowance runs out,
    instead of failing silently.
- **Self-improving with evidence**
  - Weekly style re-mining, owner verdicts, reaction logging, a blind test
    against the owner's real replies, and a drift detector.
  - Rule changes still require the owner's word; the system proposes, the
    owner decides.
- **Direct-address mode**
  - Contacts who address the assistant directly (e.g. an `@assistant` tag
    the owner designates) get the assistant as herself — never pretending to
    be the owner — with a queue and daily caps.

---

## Implemented features

### 1. Automation architecture

- **Event hook first, cron as fallback**
  - A lightweight 60-second inbox poll (night-paused, e.g. 23:00–08:00
    local) wakes a check only when a new incoming message appears.
  - A 10-minute scheduled check remains as fallback, morning-greeting
    runner and quiet-run worker.
  - *Benefit:* fast replies when it matters, near-zero cost when it does
    not; night hours stay silent.
- **Watermarks as source of truth**
  - Per-thread last-handled message IDs live in one state file.
  - Hook and cron both respect them.
  - *Benefit:* no double-replies, even when both mechanisms fire together.
- **Short job body, full rules in a file**
  - The scheduled job body is a small quiet-run checklist (~3 KB).
  - The full rulebook (`live-check-rules.md`) is read only when a reply,
    greeting, share or guardrail decision is needed.
  - *Benefit:* quiet runs cost almost nothing; token spend goes to actual
    conversations.
- **Per-person notes, split**
  - One small file per contact: address form, tone designation, banned
    topics, running jokes, relationship notes.
  - A run reads only the relevant person's file.
  - *Benefit:* context stays precise without loading everyone's history.
- **Send-limit (HTTP 429) handling**
  - On a rate-limit block: stop sends on that transport, notify the owner
    once per block, keep cheap inbox reads, and honor the provider's
    backoff. Do not switch transports to bypass a rate limit; a different
    route is used only for content the API cannot carry at all (for
    example voice notes), never to evade a 429. Probe at most once per
    3 hours, on a needed send, and pause proactive shares while blocked.
  - Every send is verified in-thread; an "approved" API response is not
    treated as proof it landed.
  - *Benefit:* conversations continue through blocks, and no reply is ever
    reported sent before it is seen in the thread.
- **Usage pacing**
  - Below a usage threshold the fast interval stays; above it (e.g. 80% of
    a free weekly allowance) the check slows (10 → 20 minutes) and the
    owner is told; the fast interval returns after a confirmed reset.
  - Cadence is reported only from the schedule read back, never assumed.
  - *Benefit:* the system degrades gracefully instead of dying mid-week.

### 2. Style training (the core)

- **Style fingerprint per person**
  - Mined from the owner's own sent messages per thread (last ~100):
    average/median words, emoji rate and top emoji, lowercase-start rate,
    punctuation habits, language mix, representative examples.
  - The owner's length with that person is the ceiling for replies to them.
  - Contamination is documented: owner-side history includes earlier
    auto-replies, so stats are a fingerprint, not gold.
  - Refreshed weekly.
  - *Benefit:* replies match the real relationship, not a global average.
- **Burst rhythm**
  - How many messages in a row the owner sends per person is measured
    (sample range: ~1.1 in groups to ~2.3 with a close friend) and matched.
  - *Benefit:* message shape itself stops looking machine-made.
- **Emoji grammar**
  - Position and frequency are modelled (in the sample, emoji sit at the
    line end in ~100% of emoji lines, usually one, doubled only for
    laughter, sometimes none).
  - *Benefit:* emoji placement — a subtle tell — matches the owner.
- **Question ratio**
  - The owner asks very few questions (sample: 0–2 per ~20 lines);
    statements dominate, questions only when care or a callback needs one.
  - *Benefit:* avoids the over-questioning pattern people read as "AI".
- **Code-switch triggers**
  - Foreign-language words are sparse and topic-bound (gaming, tech,
    greetings); the base language stays dominant.
  - *Benefit:* language mixing sounds like the owner, not a translator.
- **Humor type per person**
  - Roast with one friend, self-deprecating with another, teasing with a
    partner, sibling banter with family, caring best-friend mode where the
    owner designates it.
  - *Benefit:* the joke style fits the relationship every time.
- **Energy matching**
  - Caps, emoji and laughter energy are mirrored one notch, never far
    above the other person's; dry incoming gets a dry reply.
  - *Benefit:* no jarring enthusiasm mismatch.

### 3. Reply quality control

- **Pre-send self-check**
  - Every draft is scored before sending:
    - Answers the latest topic only?
    - Length within this person's fingerprint?
    - Punctuation and emoji grammar match?
    - Could it be pasted under a different message unchanged?
      (Generic = fail.)
    - Tone shading correct for this person?
    - Could it read as agreeing to a plan, purchase, signup or promise,
      even as a joke?
  - Any fail means rewrite shorter, messier, more specific — or send less.
  - *Benefit:* bad drafts die before sending, not after.
- **Anti-repeat log**
  - Every sent line is logged (date, person, exact line, reaction seen
    later) and scanned for the last 7 days before drafting.
  - Phrases, punchlines, openings and word+emoji combinations never repeat
    within the window.
  - *Benefit:* the single most detectable automation tell is engineered out.
- **Mood + context tracker**
  - One short block per person, updated after each exchange: mood today,
    last topic, jokes that land, banned jokes/topics, relationship
    temperature.
  - *Benefit:* replies fit today's mood, not last week's.
- **Small-things memory**
  - Dated mentions (exam, illness, plan, purchase) are logged with a
    follow-up date and used as one natural callback when due.
  - Questions are never stacked; facts are never invented; serious or
    health items flag the owner instead of auto-callback.
  - *Benefit:* the owner appears to remember the little things — because
    the system does.
- **Human timing**
  - The first reply to a burst waits a varied short delay scaled to the
    incoming message length; active chat stays fast; night pause holds.
  - *Benefit:* no fixed-interval instant replies.
- **Silence intelligence**
  - React-only, sticker, emoji-only or no reply are valid outcomes for
    low-content bursts.
  - Emoji/sticker-only incoming gets emoji/sticker back, never text.
  - A watermark never advances past an unanswered text question; owed
    texts stay owed.
  - *Benefit:* restraint where a human would show restraint, without
    dropping real questions.
- **Shared-content understanding**
  - A shared reel/post is opened far enough to know its topic (caption,
    audio, vibe) before reacting.
  - Reactions relate to the owner's life in first person only through
    life-note hooks the owner provided, and only when the content invites
    it. A generic reaction alone is a failed draft.
  - *Benefit:* shared content gets a real response, not "nice 😂".
- **Repair skill**
  - An awkward line or an annoyed reply gets one short, light recovery in
    the owner's style — no over-apologising, no ignoring.
  - Serious hurt flags the owner.
  - *Benefit:* small mistakes stay small.
- **Inside-joke lifecycle**
  - Jokes are logged with started / last-used / status
    (fresh → fading → retired); a joke used 3+ times in a week is fading.
  - *Benefit:* jokes age the way real jokes do.
- **Nickname evolution**
  - Current and retired nicknames per person are logged; retired ones
    never return.
  - *Benefit:* address forms stay current and correct.
- **Group dynamics**
  - In groups, reply only when the owner is addressed, the topic is
    theirs, or shared content begs their reaction; side conversations
    between others are ignored.
  - *Benefit:* replying to everything is what reads as a bot; this does
    not.
- **Context proactive openers**
  - Only where the owner already allows proactive messages; openers hook a
    story, post or previous topic, never generic check-in spam.
  - *Benefit:* proactive contact feels personal, not scheduled.
- **Day context**
  - Natural topics come from the owner's real day (gym, weather, sport,
    game events) only when true and known; events are never invented.
  - *Benefit:* small talk grounded in reality.
- **Weather-aware replies**
  - When a contact mentions the weather where they are (fog, sun, rain,
    cloud, cold, heat), the owner's local weather is checked live before
    replying, and the reply compares naturally: matching conditions get a
    "same here", different conditions get a light contrast.
  - Weather is never invented; if the live check fails, the reply carries
    no weather claim.
  - *Benefit:* a tiny, verifiable detail that makes the reply feel present
    in the owner's actual place and moment.

### 4. Voice, shares and media

- **Voice prosody**
  - Voice notes are short, with natural pause/laughter and delivery matched
    to the tone designation (plain and dry where required).
  - Capped (e.g. max 1 per day, never for serious/personal-fact/photo
    cases, excluded entirely for designated contacts).
  - *Benefit:* voice adds warmth without becoming a tell.
- **Share bank + taste model**
  - Shares are vetted into a bank during quiet moments; quiet-run sharing
    checks the bank before searching and marks items used.
  - Caps apply: per-thread cooldown, daily maximum, none while
    API-blocked, never the same item twice, owner-defined content
    exclusions.
  - Shares and reactions are logged per person so taste is learned.
  - *Benefit:* shared content fits each person and never spams.
- **Meme/sticker bank**
  - The owner's own sticker/GIF usage is catalogued; sticker-only incoming
    gets a mood-matched sticker back, never text, never the same sticker
    twice in a day in one thread.
  - *Benefit:* even sticker replies look like the owner.

### 5. Direct-address assistant mode

- **Separate assistant persona**
  - If contacts can address the assistant directly (a tag the owner
    designates), the assistant answers as herself — own personality, never
    pretending to be the owner — makes/does the request, sends it in that
    thread, verifies it, and reports briefly to the owner.
  - Requests queue one at a time with a per-person daily cap.
  - *Benefit:* friends get a genuinely useful assistant without blurring
    who is speaking, and sends/tokens cannot be drained.

### 6. Guardrails that never bend

- **No commitments, ever**
  - No photos or personal details of people; no plans, promises or money
    commitments — even jokingly. A draft that could read as a yes is
    rewritten into a deflection.
- **Serious means hand back**
  - Serious, distressed, confusing or personal-fact messages are flagged
    to the owner; the system does not guess.
  - Photo requests flag the owner; no auto-reply.
- **Sender verification**
  - Who sent the latest outbound message is verified before a thread is
    treated as owner takeover; the agent's own verified sends never count.
- **Suspicion early warning**
  - Test questions, sudden personal-fact quizzes or coordinated shared
    content stop that thread and the same participants' parallel threads.
  - The system never argues, proves or tests back.
- **New-person handling**
  - A new contact gets a reply under the standing rule plus a one-line
    summary to the owner.
- **Approval-card discipline**
  - Routine replies go straight to the send-approval card; the owner is
    never asked "shall I send?" in chat first.
  - At most one live approval per thread; stale offers retire when the
    owner replies themselves.
- **Corrections take effect immediately**
  - A stop/hold/window correction is encoded into every governing schedule
    and state file in the same turn and read back before it is claimed
    done. A chat acknowledgement alone changes nothing.
- **Scope is not mechanism**
  - Turning people back on does not restart a paused mechanism (a watcher
    or check job), and vice versa. Each is changed only when named.

### 7. Feedback and measurement

- **Feedback loop**
  - Owner verdicts ("that one was good" / "that sounded like AI") and
    reactions (laughter/love = landed, suspicion = hand back) are logged.
  - *Benefit:* taste corrections accumulate instead of evaporating.
- **Blind-test simulator**
  - Weekly: the owner's real reply to 5 old incoming messages is hidden, a
    reply is generated blind, and it is scored 0–10 against the real one.
  - *Benefit:* an objective score for "does this sound like the owner?"
- **Style-drift detector**
  - Weekly distance between auto-sent lines and the owner's own lines
    (average words, emoji rate, question ratio).
  - Rising drift proposes one correction, applied only with the owner's
    word.
  - *Benefit:* slow drift is caught before friends notice it.
- **Weekly health report**
  - Automations on/off, sends and 429 blocks, flagged threads still
    waiting, queue/bank state, best/worst lines by reaction, blind-test
    score, drift, style-mining refresh, one concrete suggestion.
  - It changes no schedule or rule without the owner's word.
  - *Benefit:* one short weekly readout instead of daily noise.
- **Automation dashboard**
  - A glanceable page: automations on/off, sends today, API blocked state,
    usage, handed-back threads, direct-request queue, share-bank stock.
  - Status only — anything that does not really control a schedule is
    labelled as status, not as a control; unknown numbers show as
    "not recorded yet", never invented.
  - *Benefit:* the whole system is visible at a glance, honestly.

---

### 8. Robustness controls (review-driven)

- **Owner takeover and resume, per thread**
  - A durable ledger records every agent-sent message ID, so a newly
    observed outbound message can be classified: agent-sent, owner-sent,
    or unknown.
  - A verified owner send (verified sender evidence from the connector,
    not merely an unrecognized ID) puts the thread in `OWNER_ACTIVE`:
    queued sends are cancelled and stale approval cards retired.
  - Unknown/unverified attribution or uncertain delivery holds the thread
    (`HELD`), invalidates pending approvals, and blocks dispatch
    entirely — zero transport calls while held or paused. The system
    never guesses. Typing signals are optional and connector-dependent.
  - After a configurable inactivity period (default 10 minutes after the
    last verified owner message), the agent may re-enter only from a
    verified `OWNER_ACTIVE` state, only when a genuinely newer inbound
    message arrives, and only if the owner enabled auto-resume for that
    thread. Already-handled messages are never answered again.
  - Idle auto-resume never clears safety stops: manual pause, unknown
    sender/delivery (`HELD`), permission denial and opt-out clear only
    through the owner's explicit manual Resume (opt-out never clears).
  - Stop reasons are separate flags (opted-out, paused, safety-hold,
    owner-active); ordinary conversation activity — including a verified
    owner message followed by a newer inbound — never erases a stop.
    Recovery is reason-appropriate: opt-out needs fresh valid consent,
    pause/hold need the owner's explicit Resume, an ambiguous send needs
    matched reconciliation. A pause/resume cycle never clears opt-out.
  - Resume and dispatch require evidence, not omitted values: a verified
    inbound arrival time after the idle window ends, and the exact active
    claim worker at dispatch (an omitted worker is blocked, zero calls).
  - Recovery gates are explicit and externally verified: fresh recipient
    consent is the only opt-out recovery, verified restored eligibility
    is the only permission-denial recovery (a later unknown event never
    overwrites a denial, and generic resume cannot clear it), and any
    approval prepared during a stop is invalid after recovery.
  - The durable in-flight intent is recorded before any transport call;
    a crash before receipt save restarts into hold/reconcile from the
    actual pre-dispatch snapshot, never a blind resend, with or without
    receipt evidence. This models persistence synthetically; it is not
    an exactly-once or real filesystem guarantee.
  - A manual Pause/Resume control overrides the idle timer at any time.
  - *Benefit:* the owner can step into any conversation without the agent
    talking over them, and resumption is predictable, not surprising.
- **Per-contact permission and tone, kept separate**
  - Style designation (friendship, family, professional, partner) is
    separate from send authorization (draft-only, approval-card, or
    explicitly configured auto-send scope).
  - Default is draft/approval. Approvals are tied to the exact message,
    recipient/thread and current conversation state; a changed state
    invalidates a pending approval.
  - Delegated replies are transparent to the owner at all times; fooling a
    contact is never treated as a success metric. Where a contact can
    address the assistant directly, the assistant answers as herself.
  - *Benefit:* tone can be warm while authorization stays strict.
- **Reliable delivery under concurrency**
  - A watermark alone does not prevent hook/cron races, so each thread
    send takes a per-thread lock or atomic claim before drafting.
  - Send intent is recorded durably before dispatch, with an idempotency
    key where the provider supports one. Dispatch enforces authorization
    (draft-only never sends) and the per-thread claim at send time, not
    just at draft time; blocked states make zero transport calls.
  - The thread is re-read immediately before sending; receipts are
    reconciled after, matched to the specific send intent — an unrelated
    or missing receipt preserves the pending intent and the hold.
    Ambiguous outcomes hold instead of retrying blindly.
  - HTTP 429 persists a retry-not-before timestamp honoring Retry-After
    and blocks dispatch until it passes; another transport is never used
    to bypass a rate limit or a permission denial.
  - *Benefit:* no double-sends, no lost replies, no limit evasion.
- **Safe memory and real context**
  - Only necessary, owner-approved style and preference data is stored,
    with retention and deletion controls; logs prune on schedule.
  - Owner messages and automated messages are distinguished in every
    training set and statistic.
  - Sensitive facts are never inferred, and precise location is never
    exposed in a reply: place names are not mentioned at all.
  - Weather context is optional and coarse (same-here / different-here),
    checked live, and never guessed.
  - *Benefit:* the memory that makes replies human cannot quietly become
    a privacy liability.
- **Configuration schema (example)**
  - ```yaml
    owner:
      handle: "@your_handle"
      account_id: "YOUR_ACCOUNT_ID"
    schedule:
      hook_poll_seconds: 60
      cron_fallback_minutes: 10
      night_pause: ["23:00", "08:00"]
      usage_slowdown_threshold_percent: 80
    takeover:
      idle_resume_minutes: 10
      auto_resume_default: false
    contacts:
      person-a:
        tone: friendship        # style designation
        authorization: approval # draft | approval | auto
        auto_resume: true
        banned_topics: []
      person-b:
        tone: family
        authorization: draft
        auto_resume: false
    guardrails:
      no_commitments: true
      serious_handback: true
      mention_place_names: false
    memory:
      anti_repeat_days: 7
      prune_logs_weekly: true
    ```
  - *Benefit:* behaviour is configured explicitly per contact instead of
    buried in prose.
- **Testable implementation**
  - Documented features and reproducibly tested features are labelled
    separately; a feature is "tested" only with a runnable check.
  - Synthetic/mocked tests cover, with no real accounts or live sends:
    - concurrent hook + cron on the same thread (single claim wins);
    - owner takeover during a pending send (queue cancelled, card
      retired);
    - inactivity/resume (no reply to old messages, re-entry only on new
      inbound);
    - stale approval after conversation state changed (approval invalid);
    - HTTP 429 (backoff honored, no transport bypass, owner notified
      once);
    - ambiguous delivery (hold, reconcile, no blind retry);
    - cross-contact privacy (one contact's notes never leak into
      another's reply).
  - *Benefit:* the design can be evaluated and regression-tested without
    touching a real inbox.

## Prerequisites and step-by-step setup

- **Supported agents/platforms:** any capable agent with (a) a messaging
  connector that can list threads, read recent messages and send with an
  approval step, (b) a scheduler (cron) plus optionally an event hook,
  and (c) durable files for state. Developed against a Muse-style setup
  with an Instagram DM connector; the recipe itself is platform-neutral.
- **Connector permissions/eligibility:** use only the provider's official
  connector/API route for the account you own. Check eligibility and
  messaging windows in the provider's current docs; if a thread or action
  is ineligible, that is a hard stop, not a routing problem.
- **Credentials:** sign in through the agent's secure credential flow
  (OAuth or vault) on the provider's own page. Never paste a password,
  token or session cookie into chat, files, prompts or logs.
- **State files:** create the files listed under "Files the system keeps"
  in a private workspace (never a public repo), restricted to the agent
  account, with the retention rules below.
- **Scheduler:** a 60-second event hook if available, plus a 10-minute
  cron fallback; night pause 23:00–08:00 local. If no hook exists, the
  cron alone still works, just slower.
- **Dry-run first:** start in draft/approval mode. Verify with a harmless
  read (list threads, read one thread) before any send, then one approved
  end-to-end reply to a thread you control, then widen scope contact by
  contact.
- **Pause/Resume and kill switch:** a manual Pause per thread and a
  global kill switch (disable the schedule) override everything,
  including the idle-resume timer. Opt-out by any contact is recorded
  and is a hard stop on every route.
- **Costs:** agent tokens per check (quiet runs are deliberately cheap:
  state header + inbox list only), plus any provider/connector plan
  costs. No per-message fee is assumed; check your provider.
- **Realistic limitations:** some threads may be invisible to the API
  connector; owner-outbound/typing events may not be exposed (see the
  fail-closed fallback in the prompt); approvals need a human tap, so
  replies are not instant; no exactly-once delivery is promised.

## Reusable prompt (exact, copy/paste)

Replace the placeholders, then paste this to your agent:

```markdown
Set up delegated DM replies for my account @your_handle, following these
rules exactly. Keep a written scope file that every scheduled worker
reads before acting.

1. Scope and authorization
   - Reply only in DM threads I list. Per contact, record separately:
     tone (friendship / family / professional / partner) and
     authorization (draft-only / approval-card / explicitly configured
     auto-send). Default authorization is approval-card.
   - An approval is tied to the exact message text, recipient/thread and
     current conversation state. If the state changed, the approval is
     stale: re-draft, never send.
   - Never make plans, promises, purchases or commitments for me.
     Serious, confusing or important messages: do not reply, tell me.
   - If a contact opts out or asks not to be contacted, record it and
     never message them again on any route. Permission-denied and
     rate-limit responses are hard stops: honor backoff, never switch
     transports to bypass a denial or a limit.

2. State machine, per thread
   - States: AGENT_ACTIVE, OWNER_ACTIVE, HELD, OPTED_OUT.
   - Keep a durable ledger of every message ID you send. A newly
     observed outbound message in the ledger is yours; one with verified
     sender evidence that it is mine puts the thread in OWNER_ACTIVE:
     cancel queued sends and retire stale approval cards. An
     unrecognized ID is NOT proof it was me: unknown/unverified
     attribution or uncertain delivery means HELD, pending approvals
     invalidated, never guess.
   - If the connector does not expose owner-outbound or typing events,
     fail closed: treat any outbound message you cannot attribute to
     your ledger as unknown (HELD, never OWNER_ACTIVE), and rely on my manual
     Pause/Resume. Never assume an event exists.
   - Resume only from a verified OWNER_ACTIVE state, when a genuinely
     newer inbound message arrives after I have been quiet in that
     thread for 10 minutes, and only for threads where I enabled
     auto-resume. Require verified arrival evidence after the idle
     window; unknown arrival time means no resume. Never answer
     already-handled messages. Keep stop reasons as separate flags:
     ordinary activity, including my own later messages, never erases
     opt-out, pause or a safety hold. The idle timer never clears HELD,
     PAUSED, permission denial or opt-out; only my explicit manual
     Resume clears a hold/pause, a pause/resume cycle never clears
     opt-out, and opt-out clears only with explicit fresh recipient
     consent, externally verified — never inferred from an arbitrary
     event. A permission denial is preserved through later events and
     generic resume; it clears only with verified restored connector
     eligibility. Any approval prepared during a stop is invalid after
     recovery: require a new approval and repeat pre-dispatch checks.
     While HELD or PAUSED, dispatch nothing at all.

3. Delivery reliability
   - Before drafting for a thread, take a per-thread claim so a hook and
     a cron run cannot both reply, and enforce authorization (draft-only
     never sends) and the exact active claim worker again at dispatch;
     an omitted or mismatched worker is blocked. Record send intent
     durably before dispatch, with intent identity unique and bound to
     the thread; use an idempotency key if the provider supports one.
   - Re-read the thread immediately before sending. After sending,
     reconcile the receipt into the ledger, matched to that specific
     send intent and thread; cross-thread, incomplete, unrelated or
     missing receipt evidence preserves the unresolved intent and the
     hold. Preserve an ambiguous intent separately from unsent
     approvals: my later activity may invalidate approvals but never
     discards it, and reconciliation clears only its own hold reason,
     never unrelated stops. Ambiguous outcome: HELD and reconcile;
     never blind-retry or re-send. On 429, persist a retry-not-before
     timestamp honoring Retry-After and dispatch nothing until it
     passes. Record the durable in-flight intent before any transport
     call; on restart, an intent recorded before dispatch may or may not
     have been delivered, so hold it for reconciliation and never
     blind-resend, whether receipt evidence is present or missing.
     Persist stop flags and unresolved intents so they survive restart.
     This is a synthetic persistence model, not an exactly-once or real
     filesystem guarantee. Do not claim exactly-once delivery.

4. Voice and quality
   - Mine my own sent lines per contact (average length, casing,
     punctuation, emoji position, burst rhythm, question ratio) into a
     style file; distinguish my lines from your automated ones. Match
     the shape, never copy verbatim.
   - Answer only the latest topic, briefly, in my usual language and
     address form for that person. Emoji/sticker-only message: reply
     with a mood-matched emoji/sticker only, no text.
   - Pre-send self-check: latest topic only? length in range? not a
     repeat of the last 7 days (check the sent-lines log)? no invented
     facts? no commitment? no place names? If any check fails, rewrite
     or hold.
   - Weather mentions: check my area's weather live, reply coarsely
     (same here / different here), never guess, never name a place.

5. Memory, privacy, disclosure
   - Store only necessary, owner-approved style/preference data in
     private state files. Prune sent-line and mood logs weekly; delete
     on my request. Never infer sensitive facts; never leak one
     contact's notes into another's reply.
   - Disclose automation appropriately (profile/bot description,
     first-message notice, or platform label where available). If a
     contact addresses you directly with a designated tag, answer as
     yourself, not pretending to be me.
   - Do not send private messages, voice recordings or photos of people
     to any third-party processor without the subject's consent.

6. Operation
   - Event hook (60s) wakes checks; 10-minute cron is the fallback;
     night pause 23:00-08:00 local. Quiet runs read only the state
     header and inbox list.
   - Start in dry-run/approval mode: harmless read first, then one
     approved end-to-end reply, then widen scope. Keep a global kill
     switch (disable the schedule) and report blocks, opt-outs and
     hand-backs to me once each, plainly.
```

## Sanitised example

Configuration (placeholders only) is the YAML schema under Robustness
controls above. A small reference sketch of the state machine — owner
takeover, thread claims, exact approval, reconciliation,
retention/deletion, opt-out and denial handling — is in
[`tests/mock_tests.py`](tests/mock_tests.py). It is an in-memory model
for testing the rules, not a live sender: no real accounts, credentials,
histories or sends. Recipient-facing disclosure, opt-out as a hard
stop, consent for external processors, and no alternate route around a
denial or rate limit are encoded in the prompt above as written
requirements; they are not exercised by the mock tests, which verify
only the state-machine behaviour listed under How it was tested.

## Files the system keeps

```
hidden_files/
  live-check-rules.md      full rulebook, read only when replying
  last-check-state.md      header + watermarks + short run log
  style-training.md        per-person style fingerprints (weekly refresh)
  sent-lines-log.md        7-day anti-repeat log with reactions
  mood-context.md          per-person mood / topic / banned jokes
  small-things-memory.md   dated mentions + callback dates
  feedback-loop.md         owner verdicts on replies
  joke-lifecycle.md        joke started / last-used / status
  nickname-evolution.md    current and retired nicknames
  reel-taste.md            shares + reactions per person
  meme-sticker-bank.md     sticker/GIF catalogue
  blind-test-log.md        blind-test scores + drift readings
  assistant-persona.md     direct-address persona, separate from owner
  people/<name>.md         per-person notes
  reel-bank.md             vetted shares, marked used
  request-queue.md         direct-address queue + daily caps
```

## Permissions, costs and side effects

- **Needs**
  - A messaging connector for the owner's account (read inbox/threads,
    send with approval).
  - A scheduler (cron plus a lightweight event hook).
  - Content the API cannot carry (e.g. voice notes) and API-invisible
    threads are simply out of scope for the connector route: they are
    held for the owner, never routed around a denial, limit or
    eligibility rule through another transport.
- **Costs**
  - Hook polls are near-free; quiet scheduled runs are tiny while the job
    body stays short.
  - Active chats and media generation are the real spend.
  - Daily scheduled-run limits on free plans are the binding constraint —
    count runs/day before enabling anything frequent.
- **Side effects**
  - Messages are sent as the owner. Start in approval-card mode, keep the
    guardrails above, and document the scope where scheduled workers read
    it.

## How it was tested

- **Documented vs tested:** the sections above describe the design as
  implemented in the reference setup (author-reported production
  experience). That is separate from the submitted example being
  live-verified as written: the reference sketch in
  `tests/mock_tests.py` is verified only by the synthetic tests below,
  and the prompt/config are skeletons to adapt and dry-run first.
- **Mock tests (reproducible):** `python3 tests/mock_tests.py` —
  26/26 passed on 2027-01-02. Coverage: concurrent hook/cron claim,
  verified owner attribution and takeover during a pending send,
  inactivity/resume rules (verified owner-active only, genuinely newer
  inbound, opt-in), stale approval, HTTP 429 backoff persisted and
  enforced with no alternate route, ambiguous delivery hold with
  intent-matched reconciliation (unmatched receipts preserve the hold),
  cross-contact privacy, permission-denied hard stop, opt-out hard
  stop, crash after success before state save restored from a persisted
  snapshot (receipt adopted, send not repeated), retention pruning, and
  regression tests asserting **zero transport calls** while held,
  paused, draft-only, unclaimed (including omitted worker), stale,
  denied, opted-out or in backoff, plus full-sequence regressions:
  every stop reason (opt-out, pause, unknown attribution, denial,
  ambiguous delivery) surviving later verified owner activity and a
  newer inbound, opt-out surviving a pause/resume cycle, ambiguous
  intent preserved across owner activity and snapshot restart,
  reconciliation never releasing unrelated stops, cross-thread and
  incomplete receipts rejected, and resume requiring evidenced arrival
  after the idle window, with normal resume only when the correct
  recovery conditions are met, crash-before-receipt-save from the
  actual pre-dispatch snapshot (possible success and missing evidence),
  denial preserved through later unknown events and generic resume
  until verified eligibility, and approvals prepared during a stop
  invalid after recovery. No real accounts or live sends are involved, and passing
  mocks does not claim exactly-once delivery or live functionality.
  Recipient disclosure, opt-out handling in a real inbox and privacy
  behaviour are written requirements in the prompt; only the state
  machine behaviour above is actually tested by the harness.
- Run live for weeks on a real account.
- Hook wakes verified alongside the scheduled fallback with no
  double-replies (watermarks held).
- Quiet runs stayed cheap after the job-body split (full rulebook loaded
  only when replying).
- Rate-limit blocks were honored with backoff and recovered on a later
  probe; every send verified in-thread. (Author-reported; the tested
  behaviour is the backoff gate in the mock harness.)
- Style mining produced per-person fingerprints (average reply length
  roughly 3–6 words, lowercase, almost no commas; emoji at line end;
  questions 0–2 per ~20 lines).
- **Known limits**
  - Style statistics include earlier auto-replies (documented
    contamination).
  - Some threads are invisible to the API connector; those threads are
    out of scope and may be missed. Inaccessibility is never a reason to
    use an alternate route around platform restrictions.
  - Approval cards still require the owner's tap per send on platforms
    that enforce it; the system minimises everything around that tap
    instead of pretending it away.
