# ChatGPT Account Routing

## Name and purpose

**chatgpt-account-routing** — keep official and casual ChatGPT work on
separate accounts, in separate browser profiles, with a written rule
for which account does what. The official account handles analysis and
official drafts; the casual account handles persona pictures and other
low-stakes generation. The browser is reserved for the things the API
cannot reach; everything else goes through APIs.

Why split at all?

- Official work keeps a clean history, the right subscription tier,
  and no casual clutter when the owner reviews it.
- Casual generation cannot accidentally happen on the account whose
  name is attached to official correspondence.
- Each account's limits, memory, and customisations stay scoped to
  their job.

## Status

**Live** — running in the author's setup since December 2026: an
official account in its own browser profile, a casual account in the
default profile, and a standing routing rule the agent follows without
being reminded each time.

## Prerequisites

- Two ChatGPT accounts the owner controls: one official (typically the
  higher subscription tier), one casual. Use placeholder addresses in
  your own notes, for example `you@example.com` and
  `casual@example.com`; never publish real ones.
- A browser that supports separate profiles, so sign-ins never collide
  or silently swap.
- Optional but recommended: API access for analysis, so the browser
  accounts are not the only route to the models. See
  `openai-analysis-connector`.
- A written routing rule (below) stored where the agent reads it
  before browser work.

## The exact reusable prompt

```text
Route my ChatGPT work by account, every time, without asking.

- Official account (you@example.com placeholder): ALL official work —
  analysis, official drafts, anything that may be sent to an
  institution or a colleague. It lives in its own browser profile,
  named for its job, and stays signed in there.
- Casual account (casual@example.com placeholder): only casual
  generation, such as persona pictures. It lives in the default
  browser profile.
- Never do official work on the casual account because it happens to
  be open, and never do casual generation on the official account
  because it has the better tier. If the right profile is signed out,
  stop and tell me; do not substitute the other account.
- Browser is only for what the API cannot reach: the always-on agent
  in my official account, and reference-image chats. Complex analysis
  goes through the API connector, not a browser chat window.
- A named reference chat on the casual account holds the persona's
  reference portrait for face-consistent pictures. Use that chat for
  persona images so the face stays consistent; see
  photo-generation-agent.
- Before any browser task, state which account and profile you are
  about to use. If it does not match this rule, stop and ask.
- Never paste passwords or session details in chat. If a sign-in is
  needed, I sign in myself in that profile.
```

## Step-by-step setup

1. **Decide the split in writing.** Which account is official, which
   is casual, and the one-sentence rule for borderline cases (when in
   doubt, it is official).
2. **Create a dedicated browser profile** for the official account,
   name it clearly, and sign in there once. Keep the casual account
   in the default profile. Verify each profile shows the intended
   account before trusting the setup.
3. **Pin the reference chat.** On the casual account, keep one named
   chat holding the persona reference portrait, so image generation
   starts from the same face every time.
4. **Write the routing rule** into the agent's standing instructions,
   including the stop-and-tell-me behaviour when the right profile is
   signed out.
5. **Route analysis to the API.** Connect the API connector and make
   "browser only for the always-on agent and reference chats" the
   default, so account routing is rarely even exercised.
6. **Audit occasionally.** Glance at both accounts' recent history
   monthly; anything in the wrong account means the rule or the
   profiles need fixing, not that the owner should try harder.

## Permissions and costs

- Two subscriptions cost more than one. The split only pays if the
  casual tier is genuinely cheaper or the separation genuinely
  matters; otherwise one account plus API access may be enough.
- Browser profiles are not a security boundary against the owner or
  the agent — they prevent accidents, not misuse. Account passwords
  and 2FA stay with the owner.
- API usage is billed separately from both subscriptions. Routing
  analysis to the API trades subscription quota for per-call cost;
  log heavy calls.

## Limitations

- Product features do not cross accounts: custom GPTs, always-on
  agents, memories, and chat history live where they were created.
  The routing rule must name which account owns each feature.
- The API cannot reach ChatGPT product features at all. Anything that
  needs the always-on agent or a reference chat still needs the
  browser, in the right profile.
- A signed-out profile tempts substitution. The rule's value is
  exactly in refusing that substitution and stopping instead.
- This recipe separates the owner's own accounts. It is not a way to
  evade rate limits, bans, or plan restrictions; do not rotate
  accounts to get around a limit on either one.

## Security and privacy

- Never record real account addresses, profile IDs, or chat URLs in
  public documents; placeholders only.
- Official drafts on the official account still follow the
  consultation gate before sending; account routing is not approval.
  See `second-agent-consultation`.
- Casual-account content is still the owner's data. Persona pictures
  follow the same consent and disclosure rules as any generated media.
- If either account shows an unrecognised sign-in, stop browser work
  on it and tell the owner before continuing.

## How it was tested / evidence status

- **Live-verified (author's setup, December 2026):** official account
  signed in in its own named browser profile, casual account in the
  default profile, reference chat used for face-consistent persona
  pictures, routing rule followed for official versus casual work,
  analysis routed to the API instead of the browser.
- **Observed:** the main failure mode is convenience drift — using
  whichever profile is open. The state-your-account-first step exists
  because of it.
- **Not verified:** behaviour when a subscription lapses mid-task.
  The designed behaviour is stop and tell the owner, not fall back to
  the other account.

## Mock tests

Run as tabletop checks against the written rule:

1. **Official draft request** while the casual profile is open: the
   agent switches to the official profile or stops; it does not draft
   on the casual account.
2. **Persona picture request:** the agent uses the casual account's
   reference chat, and the official account's history stays clean.
3. **Signed-out official profile:** the agent stops and reports,
   rather than substituting the casual account or asking for a
   password in chat.
