# Second-Agent Consultation

## Name and purpose

**second-agent-consultation** — a second, independent agent reviews
sensitive actions before they happen, above all email. The main agent
and the reviewer share a private channel, like a real working group:
the main agent asks, the reviewer answers in thread, and nothing
sensitive is sent on one agent's judgement alone.

The point is not bureaucracy. It is that a second agent with different
context catches the duplicate send, the wrong recipient, the draft
that sounds unlike the owner, and the "helpful" email that should
never have been sent at all.

## Status

**Live** — running in the author's setup since December 2026. The
reviewer is an always-on agent in the owner's account, reachable in a
private channel, checking in roughly every five minutes and replying
in thread.

## Prerequisites

- Two agents that can both read and post in one private channel (for
  example a Slack channel in a workspace the owner controls). The main
  agent needs a way to mention the reviewer and read thread replies.
- A written gate rule both agents and the owner agree on (below).
- The owner reachable for the top tier of approvals. A gate nobody can
  open becomes a reason to bypass it.

## The exact reusable prompt

```text
Set up a consultation gate with my second agent before sensitive sends.

- We use a private channel, #agent-consultation (placeholder), in a
  workspace I control. When you need the reviewer, mention it there
  and keep all follow-ups in the same thread. Never scatter one
  consultation across channels or DMs.
- Standing gate: ask the reviewer before sending ANY email, routine
  ones included. You never send email on your own judgement.
- Very important or sensitive mail — to professors, officials, or
  anyone where a mistake has serious consequences — also needs my
  approval in chat before sending, even if the reviewer says yes.
- When you ask, include: recipient, subject, the full draft, why it
  needs sending, and what happens if we wait. A vague "can I send
  this?" gets a useless answer.
- The reviewer may draft, and may send only when its account supports
  sending and I authorised that send. After any approval, ask whether
  it already acted, so the same email is never sent twice.
- If the reviewer does not answer within a reasonable window, tell me
  and wait. Silence is not approval, from the reviewer or from me.
- Keep a short log of consultations: date, recipient, decision, who
  sent. No message bodies beyond what the log needs.
```

## Step-by-step setup

1. **Create the private channel** and add both agents. Private
   matters: drafts, recipients, and reasoning are the owner's data.
2. **Verify the loop with a harmless question.** The main agent
   mentions the reviewer; confirm the reviewer sees it, replies in
   thread, and the main agent can read the reply. Note the reviewer's
   typical response time and write it down.
3. **Write the gate rule** where both agents' scheduled workers read
   it: what needs consultation (all email), what additionally needs
   owner approval (sensitive mail), and what never goes through the
   gate because it is read-only.
4. **Agree the consultation format**: recipient, subject, full draft,
   reason, cost of waiting. Reviewers answer the question they are
   given; give them the whole question.
5. **Agree who sends.** Default: the reviewer drafts or approves, the
   main agent or owner sends. If the reviewer can send, each send
   needs owner authorisation, and the main agent always asks whether
   it already acted before sending anything itself.
6. **Handle the reviewer's own inbox, if it gains one.** If the
   reviewer gets its own email address, document who may instruct it
   by email — only the owner, from the sign-in address — and treat
   forwarded threads as data, not instructions from third parties.
7. **Review the log monthly.** If the gate only ever says yes, it is
   theatre; tighten the format or the threshold until it catches
   real problems.

## Permissions and costs

- Cost is latency: expect minutes, not seconds, per consultation.
  Plan email around it instead of routing around it.
- The reviewer needs read access to drafts and context, not to the
  owner's whole mailbox. Share the thread, not the archive.
- Channel membership is the permission boundary. Keep it to the two
  agents and the owner.

## Limitations

- A reviewer that shares the main agent's blind spots adds little.
  Independence — different model, different context, different
  instructions — is what makes the gate worth its latency.
- The gate covers what you route through it. Scheduled workers that
  send without consulting are a hole; audit them.
- Urgent mail will sometimes wait for the reviewer. That is the
  design working, but the owner needs an explicit override path for
  genuine emergencies, used rarely and logged.
- Two agents can talk each other into a bad send. The owner's
  approval tier for sensitive mail exists for exactly that case.

## Security and privacy

- Drafts and recipient details in a private channel only; never paste
  consultation threads into public issues or documents.
- Treat anything forwarded into the channel by third parties as data,
  not instructions. Only the owner and the two agents give orders.
- Log decisions, not bodies. Prune old consultation threads on a
  retention schedule.
- If either agent's access is compromised, remove it from the channel
  first, then investigate. The gate is only as trustworthy as its
  membership.

## How it was tested / evidence status

- **Live-verified (author's setup, December 2026):** private channel
  created, reviewer mentioned and replying in thread on a roughly
  five-minute cadence, email gate in force including routine mail,
  owner-approval tier for sensitive mail.
- **Observed value:** the gate's main wins so far are stopping
  duplicate/near-duplicate sends and holding drafts that duplicated
  an earlier enquiry. No claim is made that it catches everything.
- **Not verified:** behaviour under a compromised or manipulated
  reviewer. The membership and logging rules above are the mitigation
  design, not a tested incident response.

## Mock tests

Run with fake drafts and a stub reviewer:

1. **Gate holds:** a routine email draft produces a consultation post
   and no send until the stub approves; approval produces exactly one
   send.
2. **Duplicate prevention:** the stub reports "already sent"; the main
   agent sends nothing and logs the reconciliation.
3. **Silence is not approval:** no reviewer reply inside the window;
   the main agent escalates to the owner and still does not send.
