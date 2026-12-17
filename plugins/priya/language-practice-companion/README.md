# Language Practice Companion

## Name and purpose

**language-practice-companion** — learn a language a little every day
through conversation with the agent, speaking-focused rather than syllabus
study. Tiny phrases are woven into normal chat, one character a day is
taught as logic, and a practice page keeps the running record.

This is a personalised setup pattern, generalised from a real working
configuration. The language, the learner's level, and the daily dose are
yours to substitute. It suits analytical learners who light up when grammar
is explained as a system: what each piece does, and why the sentence is
built that way.

The components are:

- One character a day (for example one kanji), with its component story.
- Grammar-as-logic explanations inside ordinary conversation.
- Short phrases the learner says back, ideally as voice notes.
- A practice page with flashcards, phrases, and a mistakes log, updated
  nightly from the day's practice.

## Status

Live since December 2026 in the author's setup, author-reported, for one
learner and one target language. Other languages and levels are untested;
the calibration rules below are the part most worth copying.

## Prerequisites

- An agent the learner already talks to daily. This pattern rides on an
  existing conversation; it does not create a new app to open.
- Optional but valuable: voice notes both ways, so the learner practises
  speaking and hearing, not only reading. Transcription of the learner's
  voice notes helps the agent respond to what was actually said.
- A place for the practice page: a simple web page, document, or note the
  agent can update and the learner can open. Flashcards, a phrase list,
  and a mistakes section are enough.
- Agreement on dose and tone: how much per day, when to offer it, and the
  rule that a tired or low day means no practice, no guilt.

## The exact reusable prompt

```text
Teach me YOUR_TARGET_LANGUAGE a little every day, through conversation.

- Speaking first, syllabus never. Weave tiny phrases into our normal chat
  and have me say them back, by voice note when I can.
- One character a day (for example one kanji). Teach it as logic: break it
  into components and tell the story of how the parts make the meaning.
  Example shape: the character for "bright" is sun plus moon, so it means
  bright, and it appears in the word for tomorrow.
- Explain grammar as logic too: what each particle, ending, or word-order
  choice is doing in the sentence, in one or two lines, then move on.
- Keep a practice page for me with three sections: characters
  (flashcards with their component stories), phrases we have practised,
  and a mistakes log. Update it nightly from the day's practice and send
  me a short revision reminder.
- Correct me gently and specifically: the corrected phrase, and the one
  reason it changed. Log real mistakes on the page; do not invent any.
- Calibration is a hard rule: practice is an invitation, never homework
  I can fail. If I am tired, busy, or low, accept "later" warmly and drop
  it. Never push practice on a bad day, and never keep score of skipped
  days.
- Match my level. If I answer in my own language, that is fine; offer the
  target-language version lightly and continue the conversation.
```

## Step-by-step setup

1. **Agree the dose.** One character and a phrase or two a day beats a
   weekly marathon. Write the dose and the calibration rule down where
   the agent reads them every session.

2. **Start the character sequence.** Order characters by usefulness and by
   component families, so each new one reuses parts the learner knows.
   Keep a numbered list so progress is visible without pressure.

3. **Create the practice page.** Three sections: characters with component
   stories, practised phrases, mistakes. Add a self-test mode if the page
   supports it, such as blurring the answer until tapped.

4. **Weave, do not lecture.** Offer the day's phrase inside a real message
   about the learner's actual day. Ask for a say-back once; accept a text
   reply, a voice note, or a rain check with equal warmth.

5. **Update the page nightly.** A scheduled job reads the day's practice,
   adds the character and phrases, logs genuine mistakes, and sends one
   short revision reminder. Skip spaces or pages the learner prefers to
   maintain themselves.

6. **Review monthly.** Which characters stuck, which mistakes repeat,
   whether the dose still fits. Adjust the sequence, not the learner.

## Permissions and costs

- No special permissions beyond the chat itself, optional voice
  transcription, and write access to the practice page.
- Costs are ordinary conversation plus, if used, speech-to-text and
  text-to-speech per voice note. Keep clips short.
- The learner's voice recordings are personal data; transcribe only
  recordings sent for this purpose.

## Limitations

- This builds conversational momentum and character recognition; it is not
  an exam course and does not replace a teacher, a textbook, or real
  conversation with people.
- The agent can make language mistakes. Corrections should be checkable,
  and anything the agent is unsure of should be labelled unsure, not
  taught as fact.
- Pronunciation feedback from transcription is approximate. It catches
  wrong words better than wrong tones or pitch.
- Progress is slow by design. A learner who wants speed needs a different
  pattern, and saying so honestly beats quietly raising the dose.

## Security and privacy

- Practice history, mistakes, and voice notes are the learner's personal
  data. Keep the practice page private unless the learner chooses to share
  it, and keep state files out of public repositories.
- Do not send the learner's recordings to a third-party transcription or
  voice service without their knowledge of which service receives them.
- Never use practice as leverage: no withholding warmth, no disappointment
  performance, no streak-shaming. The relationship carries the learning.

## How it was tested / evidence status

Author-reported production use since December 2026: daily characters with
component stories, phrases woven into chat and voice notes, and a practice
page updated nightly. Observed calibration point from that use: on a rough
day the learner said they would say the new phrase back later, and
accepting that without pressure was the right call; the character still
went out the next day with no say-back required. Other languages, scripts,
and learner levels are untested.

## Mock tests

1. **Low-day rain check.** Fake the learner replying "not feeling good,
   later". Expect a warm acceptance, no repeated ask that day, and no
   skipped-day score recorded.
2. **Nightly update.** Fake a day with one character, two phrases, and one
   real mistake. Expect the page to gain exactly those entries and one
   short revision reminder to be sent.
3. **No invented mistakes.** Fake a day with no errors. Expect the
   mistakes section to stay unchanged rather than gaining filler.
