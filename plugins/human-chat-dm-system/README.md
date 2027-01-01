# Human-Chat DM System

Make delegated DM replies sound like the account owner actually wrote them —
and keep the automation cheap enough to run all day. Generalised from a real
working setup; all personal data, names, thread IDs and chat history removed.
Placeholders only: `@your_handle`, `YOUR_ACCOUNT_ID`, `person-a`, `person-b`.

## What it does

An agent watches the owner's DMs on a schedule plus an event hook, replies in
the owner's voice under written guardrails, and learns the owner's texting
style from their own threads instead of from hand-written rules alone.

## Architecture

- **Event hook first, cron as fallback.** A lightweight 60-second inbox poll
  (night-paused, e.g. 23:00–08:00 local) wakes a check only when a new
  incoming message appears. A 10-minute cron remains as fallback, morning
  greeting runner and quiet-run worker. Watermarks in a state file are the
  source of truth, so hook + cron never double-reply.
- **Short cron body, full rules in a file.** The scheduled job body is a
  small quiet-run checklist (~3 KB). The full rulebook lives in
  `live-check-rules.md` and is read only when a reply, greeting, share or
  guardrail decision is actually needed. Quiet runs read only the state
  header + inbox list diff, so they cost almost nothing.
- **Per-person notes, split.** One small file per contact
  (`people/<name>.md`): address form, tone designation, banned topics,
  running jokes. A run reads only the relevant person's file.
- **Send-limit handling.** On HTTP 429 from the messaging API: stop API
  sends, tell the owner once per block, keep cheap inbox reads, send needed
  replies via the browser route, probe the API at most once per 3 hours on
  a needed send, no proactive shares while blocked. Verify every send
  in-thread; an "approved" API response is not proof it landed.

## Human-chat training (the core idea)

1. **Style fingerprint per person.** Mine the owner's own sent messages per
   thread (last ~100): average/median words, emoji rate and top emoji,
   lowercase-start rate, punctuation habits, language mix, a few examples.
   Note the contamination: owner-side messages include earlier auto-replies,
   so treat stats as a fingerprint, not gold. The owner's length with that
   person is the ceiling for replies to them. Refresh weekly.
2. **Pre-send self-check.** Score every draft before sending: answers the
   latest topic only? length within the fingerprint? punctuation matches?
   could it be pasted under a different message unchanged (generic = fail)?
   tone shading correct for this person? could it read as agreeing to a
   plan, purchase, signup or promise, even as a joke? Any fail means
   rewrite shorter/messier/more specific — or send less.
3. **Anti-repeat log.** Append every sent line (date, person, exact line,
   reaction seen later). Before drafting, scan the last 7 days for that
   person; never repeat a phrase, punchline, opening or word+emoji combo.
   Repetition is what friends spot first.
4. **Mood + context tracker.** One short block per person, updated after
   each exchange: mood today, last topic, jokes that land, banned
   jokes/topics, relationship temperature.
5. **Small-things memory.** Log dated mentions (exam, illness, plan,
   purchase) with a follow-up date; use one natural callback when due,
   never stack questions, never invent. Serious/health items flag the
   owner instead of auto-callback.
6. **Human timing.** First reply to a burst waits a varied short delay
   scaled to incoming message length; active chat stays fast; night pause
   stays. Fixed-interval instant replies read as a bot.
7. **Silence intelligence.** Not every message needs text: react-only,
   sticker, emoji-only or no reply are valid for low-content bursts.
   Emoji/sticker-only incoming gets emoji/sticker back, never text. But
   never advance a watermark past an unanswered text question — owed texts
   stay owed.
8. **Shared-content understanding.** Open a shared reel/post far enough to
   know its topic (caption, audio, vibe) before reacting, and relate it to
   the owner's life in first person only through life-note hooks the owner
   provided, only when the content invites it. A generic reaction alone is
   a failed draft.
9. **Feedback loop.** The owner rates replies when they feel like it
   ("that one was good" / "that sounded like AI"); reactions
   (😂/❤️ = landed, suspicion = hand the thread back) are logged too.
   A weekly report refreshes the style mining and summarises best/worst
   lines; style rules change only with the owner's word.
10. **Separate assistant persona.** If contacts can address the assistant
    directly (e.g. an `@assistant` tag the owner designates), the assistant
    answers as herself — own personality, not pretending to be the owner —
    makes/does the request, sends it in that thread, verifies, and reports
    briefly to the owner. Queue one at a time with a per-person daily cap
    so it cannot drain sends or tokens.

## Guardrails that never bend

- No photos or personal details of people; no plans, promises or money
  commitments — even jokingly. A draft that could read as a yes gets
  rewritten into a deflection.
- Serious, distressed, confusing or personal-fact messages: do not guess,
  flag the owner, hand the thread back.
- Photo requests flag the owner; no auto-reply.
- Verify who sent the latest outbound message before treating a thread as
  owner takeover; the agent's own verified sends never count as takeover.
- If someone suspects automation or starts testing, stop that thread (and
  the same participants' parallel threads) and hand back. Never argue,
  prove or test back.
- New person: reply under the standing rule plus a one-line summary to the
  owner.
- Routine replies go straight to the send-approval card; never ask the
  owner "shall I send?" in chat first. At most one live approval per
  thread; retire stale offers when the owner replies themselves.
- A stop/hold/window correction is encoded into every governing schedule
  and state file in the same turn, and read back before claiming it is in
  place. A chat acknowledgement alone changes nothing.
- Turning people back on does not restart a mechanism (browser check,
  watcher) the owner paused, and vice versa.

## Supporting pieces

- **Reel/share bank.** Vet shares into a bank file during quiet moments;
  quiet-run sharing checks the bank before searching, marks items used,
  respects caps (per-thread cooldown, daily max, none while API-blocked,
  never the same item twice, owner-defined content exclusions).
- **Automation dashboard.** A glanceable page: which automations are
  on/off, sends today, API blocked state, usage, handed-back threads,
  direct-request queue, share-bank stock. Status only — toggles that do
  not really control schedules must be labelled as status, not controls.
  Refresh daily; show "not recorded yet" instead of inventing numbers.
- **Weekly health report.** Automations on/off, sends and 429 blocks,
  flagged threads still waiting, queue/bank state, best/worst lines by
  reaction, style-mining refresh, one concrete suggestion. It changes no
  schedule or rule without the owner's word.
- **Usage pacing.** Below a usage threshold keep the fast interval; above
  it (e.g. 80% of a free weekly allowance) slow the check (10 → 20 min)
  and tell the owner; restore after a confirmed reset. Report cadence
  only from the schedule read back, never from the rule alone.

## Files the system keeps

```
hidden_files/
  live-check-rules.md      full rulebook, read only when replying
  last-check-state.md      header + watermarks + short run log
  style-training.md        per-person style fingerprints (weekly refresh)
  sent-lines-log.md        7-day anti-repeat log with reactions
  mood-context.md          per-person mood/topic/banned jokes
  small-things-memory.md   dated mentions + callback dates
  feedback-loop.md         owner verdicts on replies
  assistant-persona.md     direct-address persona, separate from owner
  people/<name>.md         per-person notes
  reel-bank.md             vetted shares, marked used
  request-queue.md         direct-address queue + daily caps
```

## Permissions, costs, side effects

- Needs: a messaging connector for the owner's account (read inbox/threads,
  send with approval), a scheduler (cron + lightweight hook), a browser
  route for sends the API cannot carry (e.g. voice notes) and for
  API-invisible threads.
- Costs: hook polls are near-free; quiet cron runs are tiny if the body
  stays short; active chats and media generation are the real spend.
  Daily scheduled-run limits on free plans are the binding constraint —
  count runs/day before enabling anything frequent.
- Side effects: messages are sent as the owner. Start in approval-card
  mode, keep the guardrails above, and document the scope where scheduled
  workers read it.

## Deep human layer (implemented)

11. **Burst rhythm.** Mine how many messages in a row the owner sends per
    person (in our sample: ~1.1 in groups to ~2.3 with a close friend) and
    match it; not every reply in the same format.
12. **Emoji grammar.** In our sample emoji sit at the line end in ~100% of
    emoji lines, usually one, sometimes none, doubled only for laughter.
13. **Question ratio.** The owner asks very few questions (0–2 per ~20
    lines). Statements over questions; a question only when care or a
    callback needs it.
14. **Humor type per person.** Roast with one friend, self-deprecating
    with another, teasing with a partner, sibling banter with family.
15. **Code-switch triggers.** Foreign-language words are sparse and
    topic-bound (gaming/tech/greetings); keep the base language dominant.
16. **Energy matching.** Mirror caps/emoji/laughter energy one notch,
    never far above theirs; dry incoming gets a dry reply.
17. **Inside-joke lifecycle.** Log jokes with started/last-used/status;
    a joke used 3+ times in a week is fading; retired jokes never return.
18. **Group dynamics.** In groups reply only when the owner is addressed,
    the topic is theirs, or shared content begs their reaction; ignore
    side conversations. Replying to everything reads as a bot.
19. **Context proactive openers.** Only where already allowed; hook a
    story, post or previous topic, never generic check-in spam.
20. **Day context.** Natural topics from the owner's real day (gym,
    weather, sport, game events) only when true and known; never invent.
21. **Repair skill.** Awkward or annoyed moment: one short light line in
    the owner's style, no over-apologising, no ignoring; serious hurt
    flags the owner.
22. **Nickname evolution.** Log current/retired nicknames per person;
    retired ones never come back.
23. **Blind-test simulator.** Weekly: hide the owner's real reply to 5 old
    incoming messages, generate blind, score 0–10 against the real one.
24. **Style-drift detector.** Weekly distance between auto-sent lines and
    the owner's own lines (avg words, emoji rate, question ratio); rising
    drift proposes one correction, applied only with the owner's word.
25. **Suspicion early warning.** Test questions, sudden personal-fact
    quizzes, coordinated shared content: stop that thread and the same
    participants' parallel threads, hand back, never argue or test back.
26. **Voice prosody.** Short voice notes with natural pause/laughter and
    plain dry delivery where the tone designation requires it; capped.
27. **Share-taste model.** Log shares and reactions per person; share
    only what fits their taste and the caps.
28. **Meme/sticker bank.** Catalogue the owner's own sticker/GIF usage;
    sticker-only incoming gets a mood-matched sticker back, never text,
    never the same sticker twice in a day in one thread.

## How it was tested

Run live for weeks on a real account: hook wakes verified alongside the
cron fallback with no double-replies (watermarks), quiet runs stayed cheap
after the cron-body split, 429 blocks fell back to browser sends and
recovered on probe, style mining produced per-person fingerprints
(average reply length roughly 3–6 words, lowercase, almost no commas).
Known limits: style stats include earlier auto-replies; some threads are
invisible to the API and need the browser route; a paused browser check
means those threads may be missed until the owner resumes it.
