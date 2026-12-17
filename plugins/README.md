# Plug-ins

Reusable agent plug-ins: each folder is a self-contained recipe — the exact
prompt to give your agent, step-by-step setup, sanitised example code,
permissions and costs, limitations, and how it was tested. They were
generalised from real working setups, with all personal data and secrets
removed. Placeholders only: `YOUR_API_KEY`, `YOUR_BOT_TOKEN`,
`@your_handle`, `your-gateway.example.workers.dev`.

## Index

| Plug-in | What it does | Key idea |
| --- | --- | --- |
| [elevenlabs-voice-gateway](elevenlabs-voice-gateway/README.md) | Voice notes + transcription via ElevenLabs | Personal gateway holds the ElevenLabs key(s); agent holds one gateway token; voice-first talking reels |
| [photo-generation-agent](photo-generation-agent/README.md) | Endless photos of the same fictional character | OpenAI Images edits + fixed reference face + varied expression/mood/head angle every time |
| [video-generation-pipeline](video-generation-pipeline/README.md) | Generated video, three routes | Pull-based Drive-folder service, Google Flow via browser, renderer job-queue gateway; exact-voice lip sync |
| [instagram-autonomous-publishing](instagram-autonomous-publishing/README.md) | Run a creator Instagram account autonomously | Scheduled post/story/DP queues, DM watch, duplicate ledger, error ≠ not published, highlights via cloud phone |
| [telegram-multi-bot-personas](telegram-multi-bot-personas/README.md) | Several distinct character personas on Telegram | One bot + one connector per persona; unquoted-surrogate fix for the 404 bug; never repeat a sister's line |
| [telegram-business-automation](telegram-business-automation/README.md) | Reply as a real Telegram account | Chat Automation business connection, seen-first then typing then reply, `postStory`, no MTProto session in a vault |
| [mobilerun-cloud-phone](mobilerun-cloud-phone/README.md) | A cloud Android phone for app-only tasks | Mobilerun MCP by OAuth login-and-approve, persistent device, batched weekly sessions, stop immediately |

## How to use these with your agent

1. **Pick one plug-in** and read its prerequisites and limitations first.
   Several compose: photo-generation-agent feeds
   instagram-autonomous-publishing; elevenlabs-voice-gateway feeds the
   talking-reel method in video-generation-pipeline;
   mobilerun-cloud-phone covers the app-only gaps in the Instagram plug-in.
2. **Create the accounts/keys it needs yourself**, on the provider's own
   site. Where a plug-in offers login-and-approve (OAuth), prefer it over
   copying an API key.
3. **Give your agent the plug-in's reusable prompt**, filling in your own
   values (handle, gateway host, persona names, scope). The prompt is
   written to be pasted as-is after those substitutions.
4. **Submit every secret through your agent's secure credential flow** —
   never in chat. Each plug-in states the exact registration details
   (auth scheme, placement, hosts) so the secret is scoped to one service.
5. **Verify with a harmless read before the first real action** (list
   voices, `getMe`, list devices, account info), then one small end-to-end
   test, then enable schedules/autonomy.
6. **Write the scope down** where scheduled workers read it: what the agent
   may do without asking, what needs approval, and the hard rules
   (duplicate checks, seen-first, stop-the-device). Autonomy without a
   written scope is how duplicates and surprises happen.
7. **Adapt, then mark what you changed as untested** until you have run it.
   Endpoint names and platform rules change; re-check provider docs and
   discovery documents instead of guessing.

## Security

- **No secret in chat, files, logs, prompts, or memory.** Tokens, API keys,
  and session data belong in a secure vault / secret manager, injected at
  request time and scoped to a single host. If a secret is ever pasted in
  chat, treat it as exposed: revoke it at the provider and issue a fresh
  one through the secure flow.
- **One connector per credential, least privilege.** Separate bots,
  workspaces, and services get separate connectors so one leak or revoke
  does not take down the rest. Grant only the permissions the plug-in
  lists.
- **Gateways hold the real keys.** Where a plug-in uses a personal gateway,
  provider keys live server-side in the gateway's secret store; the agent
  holds only a revocable gateway token.
- **Session tokens are account takeover.** Never store MTProto/Telegram
  session tokens, app passwords, or browser cookies in an agent vault. Use
  bot/business-connection routes, OAuth, or a bridge on your own machine.
- **Public examples stay sanitised.** When you publish your adaptation,
  replace names, handles, chat/user/account IDs, voice IDs, Drive file IDs,
  and personal hostnames with placeholders, then grep the result for secret
  patterns (`dr_sk_`, `sk-`, bot-token shape, `Bearer ` followed by a real
  value, email addresses) before pushing.
- **Respect provider limits and safety systems.** Do not rotate accounts to
  evade credit limits, farm free minutes, or route a moderation-blocked
  request through another service to evade the block. Reword mildly, use
  the approved route, or drop the request.
- **People in generated media** should be clearly fictional or consented,
  and clearly adult. Personas are characters, not impersonations of real
  people.
- **Autonomy needs an audit trail.** Ledgers, seen-state files, held-job
  folders, and one-line reports exist so a human can reconstruct what the
  agent did. Keep them, and check them when something looks wrong.
