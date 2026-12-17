# Mobilerun Cloud Phone

## Name and purpose

**mobilerun-cloud-phone** — give your agent a real cloud Android phone via
Mobilerun, connected by **OAuth login-and-approve** instead of pasting an API
key, and use it only for the app-only jobs APIs cannot do (Instagram
highlights, pin-to-profile, in-app settings) in short, batched, cost-aware
sessions on a persistent device.

The discipline matters as much as the connection: cloud-phone minutes are a
metered budget. Resume the device when needed, batch everything, stop it
immediately, report approximate usage.

## Supported agent / platform and prerequisites

- An agent that can register a custom connector with OAuth 2.0 authorization
  code flow + dynamic client registration, and call an MCP server over HTTPS.
- A Mobilerun account (free plan is enough to start; check current plan
  minutes/credits before relying on a number).
- One persistent cloud Android device on the account, with the apps you need
  installed and logged in **by you** (the agent should not type your
  passwords into apps).
- A list of app-only tasks worth batching (highlights, pins, settings).

## The exact reusable prompt

```text
Connect Mobilerun by OAuth login-and-approve and use my cloud phone only
for app-only tasks, in batched sessions.

CONNECT BY LOGIN, NOT BY PASTED KEY
- Mobilerun's MCP server is https://cloud.mobilerun.ai/api/mcp and supports
  OAuth sign-in on that URL. Register it as a custom connector with:
  * auth_scheme: oauth2_code
  * resource: https://cloud.mobilerun.ai/api/mcp
  * issuer_domain: cloud.mobilerun.ai
  * authorization_url: https://cloud.mobilerun.ai/api/auth/oauth2/authorize
  * token_url: https://cloud.mobilerun.ai/api/auth/oauth2/token
  * registration_url: https://cloud.mobilerun.ai/api/auth/oauth2/register
  * revoke_url: https://cloud.mobilerun.ai/api/auth/oauth2/revoke
  * token_endpoint_auth_method: none (public client, PKCE, dynamic
    client registration — I do not create an app or copy a client secret)
  * scopes: openid profile email offline_access
  * api_hosts: ["cloud.mobilerun.ai", "api.mobilerun.ai"]
- Send me the secure connect link. I will log in and approve in the
  browser. Never ask me to paste an API key or password in chat.
- These endpoints come from Mobilerun's OAuth discovery documents
  (/.well-known/oauth-protected-resource/api/mcp and
  /.well-known/oauth-authorization-server). Re-check discovery if a
  connect attempt fails; do not guess endpoints.
- API-key alternative, only if OAuth is unavailable: a Mobilerun cloud key
  (dr_sk_...) from the dashboard API Keys tab, Bearer auth, host
  api.mobilerun.ai, submitted through the secure link — still never in chat.

DEVICE DISCIPLINE
- My device is persistent. Never silently provision, reset, or release a
  device. If more than one exists, ask which one is the working device and
  use only that one.
- Resume the device only when app-only work is queued. Batch everything
  pending into one session, do it, then stop the device immediately and
  report approximate minutes used.
- Minutes are pooled across devices on the account and metered while a
  device runs. A device left running "just in case" burns the budget.
- Do not create multiple accounts or self-referrals to farm free minutes.
  If minutes run low, do the honest maths with me: smallest top-up that
  covers the batched workload vs a subscription plan, at current prices.

WHAT THE PHONE IS FOR
- App-only actions the APIs cannot do: creating/adding Instagram
  highlights, pin-to-profile, in-app privacy/archive settings, and similar.
- Keep "save story to archive" on in the app so stories accumulate between
  sessions; the weekly batch only tops up highlights from the archive.
- Everything an API/connector can do stays on the API route. The phone is
  the last resort, not the default.

VERIFY BEFORE CLAIMING
- After connecting, do a harmless read first (list devices, note state)
  before any device action.
- After a session, confirm the device is stopped and report what was done
  on it, item by item.
```

## Step-by-step setup

1. **Create the Mobilerun account** and one persistent cloud Android device.
   Install the apps you need and log into them yourself.
2. **Check OAuth discovery** (or trust the endpoints above and re-check on
   failure): protected-resource metadata names the resource and
   authorization server; authorization-server metadata names the authorize,
   token, registration, and revoke endpoints and supported scopes.
3. **Register the custom connector** with the OAuth details in the prompt
   and send the owner the secure connect link.
4. **Owner logs in and approves** in the browser. No key is copied anywhere.
5. **Verify with a harmless read**: list devices, confirm the working
   device and its state (ready/stopped), note any extra devices.
6. **First batched session**: resume → do the queued app-only tasks (for
   example enable story archiving, create highlights) → stop → report
   approximate minutes.
7. **Schedule the batch** at a cadence that matches the budget (weekly is a
   good default for highlights), with the resume/stop discipline baked into
   the job instructions.

## Sanitised example code

Connector registration (the values your agent's credential flow needs):

```json
{
  "provider": "mobilerun-mcp",
  "auth_scheme": "oauth2_code",
  "issuer_domain": "cloud.mobilerun.ai",
  "authorization_url": "https://cloud.mobilerun.ai/api/auth/oauth2/authorize",
  "token_url": "https://cloud.mobilerun.ai/api/auth/oauth2/token",
  "registration_url": "https://cloud.mobilerun.ai/api/auth/oauth2/register",
  "revoke_url": "https://cloud.mobilerun.ai/api/auth/oauth2/revoke",
  "token_endpoint_auth_method": "none",
  "scopes": "openid profile email offline_access",
  "resource": "https://cloud.mobilerun.ai/api/mcp",
  "api_hosts": ["cloud.mobilerun.ai", "api.mobilerun.ai"]
}
```

MCP client sketch (tool names come from the server's live tool list —
discover them, do not hard-code from memory):

```python
#!/usr/bin/env python3
"""Mobilerun MCP helper sketch. OAuth token lives in the vault."""
# 1. list-tools on https://cloud.mobilerun.ai/api/mcp with the vault
#    Bearer surrogate; cache the tool schemas you actually use.
# 2. Harmless read first: list devices, report name + state.
# 3. Session pattern, always in this order:
#      resume(device) -> batch of app-only tasks -> stop(device)
#    Wrap in try/finally so a failed task still stops the device.
# 4. Report approximate minutes used; balance itself may only be visible
#    in the Mobilerun dashboard (no billing tool assumed).
```

API-key alternative (headless/CI only):

```bash
# Key created in the Mobilerun dashboard API Keys tab, starts with dr_sk_,
# submitted through the agent's secure link, Bearer auth:
curl https://api.mobilerun.ai/v1/devices \
  -H "Authorization: Bearer YOUR_API_KEY"
```

## Permissions, external services, side effects, expected costs

- **Permissions:** OAuth consent to the Mobilerun account; device control
  through MCP tools; app logins on the device remain the owner's.
- **External services:** Mobilerun cloud (MCP + devices), plus whatever apps
  are used on the phone.
- **Side effects:** real actions in real apps on a real (cloud) phone:
  highlights created, settings changed, posts pinned. Device state persists
  between sessions — that is the point, and the risk.
- **Expected costs:** metered device minutes (pooled across devices) plus
  any AI credits for agent tasks on the platform. Free tiers are small;
  a weekly batched session is designed to fit inside one. Compare the
  smallest top-up against a subscription at current prices before buying;
  do not farm free minutes with extra accounts.

## Example inputs and outputs

Input: "top up the highlights from archived stories".
Output: device resumed, archived stories added to the named highlights,
device stopped, report like "done, about N minutes used, device stopped".

Input: harmless post-connect read.
Output: device list with names and states, e.g. one persistent Android
device, currently stopped; no device created, reset, or released.

## Limitations

- OAuth endpoints and scopes are provider-controlled; re-run discovery if
  connection fails instead of guessing.
- There may be no billing/balance tool in the MCP surface; minute usage can
  be approximate and the dashboard is the source of truth.
- App-only really means app-only: if an API route exists, use it. Phone
  sessions are slower, metered, and easier to get wrong (wrong account
  logged in, app update prompts, 2FA challenges the agent must not solve
  with your credentials).
- Never type the owner's passwords into apps on the device, and never store
  app credentials in agent files. The owner logs in; the agent operates.
- A persistent device is a persistent login. Treat its app sessions like
  your own phone's: revoke/rotate if anything looks off.

## How it was tested

- OAuth discovery documents fetched and read before registration
  (protected-resource + authorization-server metadata); connector registered
  with dynamic client registration and connected by owner login-and-approve,
  no API key pasted.
- First verified read listed the account's persistent cloud Android device
  and its state without creating or modifying anything.
- Batched session tested: device resumed, Instagram story archiving enabled
  and profile highlights created in the app (actions the Instagram API
  cannot do), device stopped immediately after, approximate minutes
  reported.
- Weekly highlight batch scheduled on that resume → batch → stop pattern.
- API-key alternative documented from provider docs (Bearer `dr_sk_` key,
  `api.mobilerun.ai`) but not used as the primary route; mark it untested
  in your setup until you run a harmless read with it.
