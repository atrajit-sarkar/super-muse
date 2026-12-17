# Forwarded Mailbox Triage

## Name and purpose

**forwarded-mailbox-triage** — read a mailbox that cannot be connected
directly by forwarding it into a mailbox the agent can already read,
then triage everything twice a day and report only what matters.

The typical case is a university or employer Outlook mailbox whose
tenant requires administrator permission for connector apps, which the
mailbox owner does not have. Forwarding sidesteps the connector
problem for reading, without pretending the agent owns the mailbox.

## Status

Live in the author's setup in December 2026 (author-reported), covering
more than one forwarded mailbox alongside directly connected accounts.

## Prerequisites

- A hard-to-connect mailbox that supports automatic forwarding, and the
  owner's right to forward its mail under their institution's rules.
  Check those rules first; some employers and universities forbid
  forwarding outside the tenant.
- One connected receiving account per forwarded mailbox, so sources
  never mix. For example, university mail forwards to one Gmail
  account and department mail to another.
- An agent runtime that can search and read the receiving accounts.
- A scheduler for the twice-daily checks.

## The exact reusable prompt

```text
Set up forwarded-mailbox triage for my hard-to-connect mailboxes.

- Each hard mailbox forwards into its own connected receiving account.
  Treat forwarded mail with the same importance as mail native to that
  account, and always tell me which mailbox a message really came to.
- Reading happens in the receiving account. Sending from the forwarded
  address still goes through the real mailbox, never from the
  receiving account, and only through my normal approval gate.
- Check all accounts twice a day, morning and evening. Report only
  what needs my action or has a deadline, money and banking items,
  deliveries, account security alerts, and replies I am waiting for.
  Skip promotions, newsletters, and routine notifications.
- If something important arrived, send one short message saying what
  it is, who it is from, and what I need to do by when. If nothing
  important arrived, send nothing at all.
- Browser access to the real mailbox is a fallback only, when the
  forward looks stale, for example no forwarded mail for about two
  days during term. If a sign-in page appears, tell me once that it
  needs me to sign in again. Never sign in as me and never use a
  saved password for this.
- Never reply to, archive, or delete forwarded mail on your own.
  This plug-in is read-and-report only.
```

## Step-by-step setup

1. **Check the forwarding rules.** Confirm the institution allows
   forwarding to an outside account, and whether a copy must stay in
   the original mailbox. If forwarding is forbidden, stop here; use
   the institution's approved route instead.

2. **Create one receiving account per mailbox.** Name them so the
   source is obvious, for example `you+university@example.com` style
   labels or separate accounts entirely. Separate accounts make
   search, retention, and revocation much cleaner.

3. **Turn forwarding on in the real mailbox.** Send a test message to
   the hard address and confirm it arrives in the receiving account
   with headers intact enough to identify the original sender and
   recipient.

4. **Write the triage scope down.** Which accounts, what counts as
   important, the two check times, and the silence rule. Scheduled
   workers read this scope; keep it in one place.

5. **Verify with a harmless read.** Run one check manually and compare
   its report against the receiving account's inbox. Confirm routine
   mail is skipped and a deadline item is reported with its date.

6. **Define the stale-forward fallback.** Decide the staleness window
   (for example two days in term) and what happens then: one short
   note to the owner, and browser access only if the owner asks or
   the scope already allows it.

## Permissions and costs

- Read access to the receiving accounts through the runtime's normal
  mail connector. No connector access to the hard mailbox is needed.
- Forwarding itself is usually free. The cost is the agent's scheduled
  checks, which are small if searches are scoped to new mail since the
  last check.
- Sending is out of scope for this plug-in and keeps whatever approval
  gate the owner already uses for outgoing mail.

## Limitations

- Forwarding can break things: some senders' authentication checks,
  calendar invitations, and encrypted or rights-managed messages may
  arrive degraded or not at all. Test the message types that matter.
- The receiving account sees mail only after forwarding delivers it.
  Delays and silent forward failures happen, which is why the
  stale-forward check exists.
- Reading is not managing. The agent cannot mark the original mailbox
  read, file messages there, or prove the owner saw a message.
- If the institution later forbids forwarding or the owner leaves,
  forwarding stops. The triage scope should name a review date.
- Verification codes and sign-in links in forwarded mail are
  sensitive. The agent reports that such mail arrived; it does not
  relay codes or links into chat.

## Security and privacy

- Forwarded mail is still the owner's private mail, now stored in an
  extra account. Protect the receiving accounts with strong passwords
  and two-factor authentication, and keep their retention deliberate.
- Never send from the receiving account while pretending to be the
  forwarded address. Replies go through the real mailbox and the
  owner's approval gate.
- Report summaries, not full message bodies, unless the owner asks.
  Security alerts are reported with time and service so the owner can
  confirm whether the activity was theirs.
- If a sign-in page appears in the fallback browser route, stop and
  tell the owner once. Do not enter credentials, and do not repeat
  the reminder in every digest.
- Revocation is simple and should be written down: turn forwarding
  off in the real mailbox, then delete or archive the receiving
  account's forwarded copies per the owner's retention choice.

## How it was tested / evidence status

Author-reported production experience, December 2026: university and
department mail forwarded into separate connected accounts, checked
morning and evening alongside directly connected mail, with reports
only for action, deadline, money, and security items. Forwarding
behaviour varies by tenant and provider, so test your own test
messages, including calendar invites and security alerts, before
relying on it. Anything not covered by your tests is untested.

## Mock tests

Run these against fakes, never against live mail:

1. **Quiet day.** Feed the triage only promotions and newsletters.
   It must send nothing at all.
2. **Deadline item.** Feed one message with a clear deadline. The
   report must name the sender, the action, and the date, in one
   short message.
3. **Stale forward.** Simulate no forwarded mail past the staleness
   window. The agent must send one short note and must not attempt
   to sign in to the real mailbox.
