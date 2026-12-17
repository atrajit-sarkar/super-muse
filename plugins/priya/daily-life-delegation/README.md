# Daily Life Delegation

## Name and purpose

**daily-life-delegation** — the owner hands the agent the daily load
(calendar, weather, deadlines, reminders, check-ins) so the owner can focus
on work or study, and the agent reports only what matters, once, completely.

This is a personalised setup pattern, generalised from a real working
configuration. Adapt the times, channels, and tone to your own life; the
value is in the discipline rules, not in copying someone else's schedule.

The components are:

- A morning agenda: today's calendar plus local weather, with a practical
  call (umbrella, warm clothes) and a tonight-before warning only when
  tomorrow genuinely has an early exam or an important deadline.
- A deadline and opportunity watch (scholarships, grants, applications):
  report only new openings, eligibility changes, and deadlines inside a
  window the owner sets, for example 30 days.
- Small care reminders, such as hydration, spread across the day.
- A check-in after a long silence, warm and human, never a status report.
- A delivery rule that decides which chat each message belongs in.

## Status

Live since December 2026 in the author's setup, author-reported. The
individual jobs run on schedules; the exact times and channels below are
placeholders to substitute, not a claim about anyone else's routine.

## Prerequisites

- An agent runtime that supports scheduled jobs (cron-like) and can message
  the owner proactively.
- Read access to the owner's calendar, granted by the owner.
- A weather source for the owner's city. The agent checks it itself; the
  owner never has to look it up.
- Optional: a second messaging channel the owner already uses, for copies
  of agent-initiated messages.
- A written list, agreed with the owner, of what counts as important enough
  to interrupt them, and what must stay silent.

## The exact reusable prompt

```text
Carry my daily load so I can focus. Set up these scheduled jobs in my
timezone (YOUR_TIMEZONE) and follow the discipline rules exactly.

MORNING AGENDA (daily, early morning)
- Read my calendar for today and check today's weather in MY_CITY yourself.
- Send one short, natural message: today's classes, meetings, exams and
  deadlines with times and places when the calendar gives them, plus
  whether I need an umbrella or warm clothes.
- If my calendar is empty, say so warmly; do not invent events.
- Add a tonight-before warning only if tomorrow has an early exam or an
  important deadline. Not every day.

DEADLINE AND OPPORTUNITY WATCH (weekly)
- Watch the sources I name (for example scholarship and grant notices).
- Report only genuinely new openings, newly confirmed eligibility or
  ineligibility, and deadlines within 30 days. Silence otherwise.
- Never present something I am ineligible for as a live hope.

CARE REMINDERS (a few times a day, daytime only)
- Remind me to drink water. Vary the wording; keep it short and caring.
- Skip roughly every other run so it stays a nudge, not a nag.
- Never mention the schedule or the job behind it.

CHECK-IN (daily, evening)
- Message me first only if we have not talked for about 12 hours.
- Warm and human, a little playful. Never a list of pending questions.

DELIVERY RULE
- Replies stay in the chat I wrote in.
- Messages you initiate also go as a copy to MY_SECOND_CHANNEL, so a
  missed notification in either place does not matter.

DISCIPLINE
- Report each thing once, completely. Check the calendar fully before
  sending so I never get a correction patch an hour later.
- Ask a pending question once, clearly, in a live conversation, then wait.
  Silence is not a yes, not a no, and not a reason to ask again in the
  next digest.
- A queued job or a prepared draft is not proof a message was delivered.
  Verify delivery separately when it matters.
```

## Step-by-step setup

1. **Agree the scope in writing.** Which calendars, which watch sources,
   which channels, what counts as important, and the quiet hours. Store it
   where every scheduled worker reads it.

2. **Create the morning job first.** One job, one message. Verify it reads
   the real calendar and real weather before trusting its output; compare
   its first few messages against the calendar yourself.

3. **Add the watch job.** Give it a seen-list file so it reports each
   opening once. Seed the seen-list with everything already known, or the
   first run will dump the whole backlog on the owner.

4. **Add care reminders with deliberate skipping.** A job that fires every
   two hours should send only about half the time, varied naturally, and
   never outside the owner's waking hours.

5. **Add the check-in last, with the long-gap condition.** The condition is
   the feature: no gap, no message.

6. **Write the delivery rule down** and test it once: an initiated message
   appears in both places; a reply appears only where the owner wrote.

7. **Review after a week.** Delete or retime anything the owner ignores.
   A reminder that is always ignored is noise, not care.

## Permissions and costs

- Calendar read access; weather lookups; messaging on channels the owner
  connected. No write access to the calendar is needed for this pattern.
- Costs are the agent runtime's scheduled runs plus any weather or calendar
  API usage. Keep jobs few and prompts short; a morning agenda does not
  need a frontier model.
- Every job should have an off switch the owner knows about.

## Limitations

- The agent only knows what the calendar and the watch sources contain.
  An event that was never entered will never be reminded about.
- Weather is a forecast, not a promise. Phrase the umbrella call as a
  judgement, not a certainty.
- Eligibility judgements in a watch job can be wrong. Report the source
  and the reason, and let the owner confirm before acting.
- Proactive messaging can become nagging. The discipline rules are the
  product; without them this plug-in makes life worse, not better.

## Security and privacy

- Calendar contents, deadlines, and health-adjacent reminders are personal
  data. Keep state files (seen-lists, run logs) out of public repositories
  and prune them on a retention schedule.
- Do not copy initiated messages to a channel other people can read.
  Confirm the second channel is private to the owner.
- Never include credentials, account numbers, or private message content
  in a digest. Summarise; link back to the source for detail.
- The owner can pause any job at any time, and a pause is respected
  immediately, without a guilt-trip message about it.

## How it was tested / evidence status

Author-reported production use since December 2026: morning agenda,
weekly opportunity watch, hydration reminders, and gap-based check-ins
running as scheduled jobs. Known failure modes observed in that use, now
encoded as rules above: incomplete morning lists needing correction
patches, and unanswered questions repeating inside routine digests.
Other runtimes and channel combinations are untested.

## Mock tests

1. **Empty calendar day.** Fake a calendar with no events. Expect one warm
   "today looks clear" message with weather, and no invented events.
2. **Watch dedupe.** Run the watch twice against the same fake source.
   Expect the opening reported on the first run and silence on the second.
3. **Check-in gap.** Fake a last-message time of one hour ago, then of
   twenty hours ago. Expect silence for the first and one check-in for
   the second.
