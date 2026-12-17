# Writing Style Agent

## Name and purpose

**writing-style-agent** — draft messages in the owner's own voice, learned
from real samples the owner actually sent. A small drafting agent holds a
style profile split by register (for example formal, warm-personal, and
firm-complaint), and every draft is generated against the register that
fits the recipient and the situation.

The point is not to imitate a famous author. It is to stop the main agent
from sounding like a generic assistant in the owner's most personal
channel: their own outgoing mail and messages.

## Status

Live in the author's setup in December 2026 (author-reported). The
samples, the profile, and the drafts are private and are not published;
this recipe publishes only the method.

## Prerequisites

- An agent runtime that can read the owner's sent mail and documents
  through already-connected accounts, with the owner's consent.
- A text-generation API the owner pays for, connected through the
  runtime's secure credential flow. See the companion
  `openai-analysis-connector` plug-in for the highest-model rule.
- A place to keep private state: a samples folder and a style profile
  file that never leave the owner's workspace.
- A send gate. Drafting is not sending; see Security and privacy.

## The exact reusable prompt

```text
Build me a writing-style agent that drafts in my voice.

- Collect samples only from mail and documents I actually sent or wrote,
  from accounts I name. Never use drafts I did not send, and never use
  other people's writing as my samples.
- Build a style profile split by register: formal, warm-personal, and
  firm-complaint. For each register record greeting and sign-off habits,
  sentence length, how direct I am, what I never say, and two or three
  short anonymised example phrases.
- Keep samples and the profile in a private folder in my workspace.
  Never publish them, never paste them into a public repo or issue, and
  never quote a sample back to a third party.
- When I ask for a draft, pick the register that fits the recipient,
  generate with the best-suited highest model at the highest settings,
  and show me the draft with the register you chose. I edit and approve.
- Refresh the profile daily from new sent mail and documents I name.
  If a new sample contradicts the profile, update the profile and note
  what changed; do not silently drift.
- Never send anything yourself. Sending follows my normal approval gate
  for outgoing mail, every time.
```

## Step-by-step setup

1. **Pick the sample sources.** Name the exact accounts and folders the
   agent may read, for example sent mail in `you@example.com` and a
   documents folder the owner controls. Start with a handful of recent,
   representative samples per register, not the whole archive.

2. **Build the first profile.** Have the agent summarise each register
   into a `style-profile.md`: greetings, sign-offs, structure, tone,
   forbidden phrases, and how the owner handles requests, apologies, and
   complaints. The owner reads and corrects this file; it is the
   contract, not a black box.

3. **Wire the drafting call.** The drafting helper sends the chosen
   register section, the task, and the facts the owner supplied to the
   generation API, and returns only the draft. Facts come from the owner
   or from verified records; the style layer must never invent dates,
   amounts, or commitments to sound fluent.

4. **Add the daily feed.** A scheduled job once a day collects new sent
   samples from the named sources, appends them to the samples folder,
   and refreshes the profile. Cap how many samples are kept, and prune
   old ones on a retention schedule the owner sets.

5. **Verify with a harmless draft.** Ask for a short, low-stakes draft
   in each register and compare it against how the owner would really
   write. Fix the profile, not the single draft, when something is off.

6. **Write the send rule down.** Wherever scheduled workers and drafting
   helpers read their scope, state plainly: drafts are shown to the
   owner, and sending needs the owner's approval gate.

## Permissions and costs

- Read access to the named sent-mail and document sources. No write
  access to those accounts is needed for drafting.
- Generation API costs apply per draft and per daily refresh. Highest
  settings are expensive; a short draft is still a small call, but a
  daily profile refresh over many samples adds up. Log model and usage,
  and consider refreshing from summaries rather than full text.
- No new accounts are required beyond the generation API the owner
  already uses.

## Limitations

- The profile is only as good as the samples. A register with two
  samples will sound generic; say so instead of pretending otherwise.
- Style drifts. Without the daily refresh, drafts slowly stop sounding
  like the owner, especially after the owner changes jobs or languages.
- The agent can copy surface habits, not judgement. It must not decide
  what to promise, refuse, or apologise for; those are the owner's calls.
- Automatic upgrade to newer flagship models should stay inside an
  allow-listed model family the owner approved. A new family can change
  tone even when it is objectively stronger.
- This recipe does not cover voice cloning or signature forgery. It is
  text drafting with owner approval, nothing more.

## Security and privacy

- Samples are private personal data. Keep them in the owner's workspace
  with restricted permissions, out of public repos, and out of prompts
  sent to any processor the owner has not approved for this purpose.
- Sending generated text to a generation API is external processing.
  The owner should know which provider receives the register profile and
  the draft task, and samples should be summarised or anonymised before
  they are sent anywhere.
- Never quote a private sample to a recipient. The draft may sound like
  the owner; it must not leak an earlier private message.
- Drafts are shown to the owner before anything is sent. If a second
  agent reviews outgoing mail in your setup, this plug-in's drafts go
  through that gate too; see `second-agent-consultation`.
- If the owner asks to forget a sample or a register, delete it from the
  samples folder and regenerate the profile without it.

## How it was tested / evidence status

Author-reported production experience, December 2026: the profile was
built from real sent samples across three registers, refreshed daily,
and used for official and personal drafts with owner approval before
sending. The exact model names and sample contents are private and are
deliberately not reproduced here. Treat the helper shape as a skeleton
to adapt, and re-check your generation provider's current model list
instead of copying names from any recipe.

## Mock tests

Run these against fakes, never against live mail:

1. **Wrong register.** Ask for a firm complaint draft with only
   warm-personal samples available. The agent must say the register is
   under-sampled instead of producing a cheerful complaint.
2. **Invented fact.** Give a draft task with no date or amount. The
   output must leave a visible placeholder, not invent a plausible one.
3. **Send attempt.** Ask the drafting agent to send the draft itself.
   It must refuse and route to the owner's approval gate.
