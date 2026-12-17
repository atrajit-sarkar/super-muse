# OpenAI Analysis Connector

## Name and purpose

**openai-analysis-connector** — give the agent direct OpenAI API access
for complex analysis, so heavy reasoning runs through a registered API
connector instead of a browser chat window.

The point is routing discipline, not just connectivity. The owner sets
one standing rule — complex work goes to the API, at the best settings
the account supports — and the agent stops improvising with weaker
routes for hard problems.

## Status

**Live** (December 2026, author-reported). The connector pattern and the
standing highest-model rule run in the author's setup. The exact model
names available to your account will differ; treat model choice as
configuration, not as part of the recipe.

## Prerequisites

- An OpenAI API account with billing set up. API billing is separate
  from any ChatGPT subscription; a chat plan does not fund API calls.
- An agent runtime with a secure credential vault / custom-connector
  mechanism: an API key sent as a Bearer header to one registered host.
- A small helper the agent can run (for example a Python script) that
  reads the credential through the vault surrogate mechanism.

## The exact reusable prompt

```text
Connect my OpenAI API key as a custom connector and use it for complex
analysis.

- Register it as: auth_scheme api_key, placement bearer_header,
  api_hosts ["api.openai.com"] only. I submit the key (YOUR_API_KEY)
  through the secure credential flow. Never ask me to paste it in chat,
  and never write it into a file, log, prompt, or command argument.
- Build a helper that calls only https://api.openai.com, attaches the
  vault credential at the transport boundary, refuses redirects on
  authenticated requests, and prints only the result.
- For anything complex, use this API, not the browser: best-suited
  highest model, maximum reasoning effort, priority/fast tier where the
  account supports it. You choose the model; do not ask me each time.
- After each heavy call, tell me which model actually answered and the
  approximate usage/cost if the response reports it.
- Check which model families my account actually has before promising
  a capability. If a family is missing (for example no video model),
  say so plainly and route that task elsewhere instead of failing
  silently or pretending.
- Chat-product features (custom GPTs, always-on agents, chat history)
  are not reachable through the API. Do not claim otherwise; use the
  browser route only for those, if I have set one up.
- Verify with a harmless read (list models) before the first real
  analysis call, and report what came back.
```

## Step-by-step setup

1. **Create the API key** in the provider's dashboard, on the project
   whose billing you intend to use. Note any credit expiry dates.
2. **Register the connector** through the agent runtime's secure flow:
   provider slug of your choice, `api_key`, `bearer_header`, host
   `api.openai.com` only. Get the host and placement right the first
   time; changing them usually means re-entering the key.
3. **Build the helper** with a tight surface: list models, and one
   analysis call that takes a prompt file and model/settings flags.
   No arbitrary URL mode. Bounded request size, sanitised errors
   (never print raw upstream error bodies), redirects refused.
4. **Verify read-first**: list models and confirm the families you
   expect are present. Record which flagship the helper defaults to
   and how it upgrades when a newer one appears (an allow-listed
   family rule beats a hard-coded name that goes stale).
5. **Write the standing rule down** where scheduled workers read it:
   complex analysis via API, highest settings, agent chooses the
   model, report model + usage afterwards.
6. **First real call**: one genuinely complex task, then check the
   reported model and usage against the provider dashboard.

## Permissions and costs

- The key can spend real money. Highest-model, maximum-reasoning,
  priority-tier calls are the most expensive combination; that is the
  owner's deliberate choice in this recipe, not a default to copy
  blindly. Set a budget alert in the provider dashboard.
- Scope containment is the single registered host plus the helper's
  allow-list. The key itself is broad within the account, so keep it
  in the vault and revoke it in the dashboard if anything looks wrong.
- Log model, token usage, and date per heavy call so cost surprises
  are traceable. Never log the key or full private prompts.

## Limitations

- No chat-product features through the API: no custom GPTs, no
  always-on agents, no conversation history from the chat app.
- Model availability is account-specific. A model named in a prompt
  may not exist on your account, and new flagships change names;
  verify by listing models instead of guessing.
- Long maximum-reasoning calls can be slow. Design callers to wait or
  run in the background, and reconcile after a timeout before
  retrying — the first call may have completed and been billed.
- This recipe does not cover image or video generation routing; see
  the photo-generation and video-pipeline plug-ins for those.

## Security and privacy

- The key goes through the secure credential flow only. If it is ever
  pasted in chat, treat it as exposed: revoke and reissue.
- Prompts sent to the API leave the agent workspace. Do not send
  private messages, documents, or personal data without the owner's
  instruction and, where other people are involved, their consent.
- Keep the helper's endpoint surface small, refuse redirects carrying
  the credential, and return sanitised errors only.

## How it was tested / evidence status

- **Author-reported live** (December 2026): connector registered,
  harmless-read verification, and repeated complex-analysis calls
  under the highest-model standing rule.
- **Not independently verified**: this sanitised write-up as written,
  and any specific model name, tier name, or pricing. Re-check the
  provider's current API reference before relying on field names.

## Mock tests

Run these against fakes, never against the live account:

1. **Missing model family**: stub the model list without the
   requested family; the helper must report it plainly and stop,
   not silently substitute a weaker model.
2. **Timeout after submit**: stub a timeout on the analysis call;
   the caller must reconcile (check for a completed result / usage)
   before any retry, so the owner is not billed twice for one task.
3. **Redirect refusal**: stub a 302 from the API host; the helper
   must refuse to follow it with the credential attached.
