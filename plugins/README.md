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
| [video-generation-pipeline](video-generation-pipeline/README.md) | Generated video, three routes | Pull-based Drive-folder service, Google Flow via browser, renderer job-queue gateway; audio-conditioned talking reels |
| [instagram-autonomous-publishing](instagram-autonomous-publishing/README.md) | Run a creator Instagram account autonomously | Scheduled post/story/DP queues, DM watch, duplicate ledger, error ≠ not published, highlights via cloud phone |
| [telegram-multi-bot-personas](telegram-multi-bot-personas/README.md) | Several distinct character personas on Telegram | One bot + one connector per persona; unquoted-surrogate fix for the 404 bug; never repeat another persona's line |
| [telegram-business-automation](telegram-business-automation/README.md) | Reply as a real Telegram account | Chat Automation business connection, seen-first then typing then reply, `postStory`, no MTProto session in a vault |
| [mobilerun-cloud-phone](mobilerun-cloud-phone/README.md) | A cloud Android phone for app-only tasks | Mobilerun MCP by OAuth login-and-approve, persistent device, batched weekly sessions, stop immediately |
| [github-agent-account](github-agent-account/README.md) | Give your agent its own GitHub account, least-privilege | Dedicated agent account + GitHub App on a fork for branch/push/PR (no upstream collaborator write needed); invitation acceptance via one-time browser click or short-lived `repo:invite`-scoped token in a secure vault |
| [human-chat-dm-system](human-chat-dm-system/README.md) | Delegated DM replies that sound like the owner, cheap to run all day | Style fingerprint mined from the owner's own threads + pre-send self-check + 7-day anti-repeat log; event hook wakes checks, short cron body with full rules in a file, watermarks stop double-replies |
| [token-aware-check-scheduler](token-aware-check-scheduler/README.md) | Pace one existing background check against your weekly allowance (not active-chat polling) | Daily usage read adjusts that job only: 80%+ switches 10 min to 20 min, 12-hour pre-reset hold, back to fast after a confirmed reset; no second watcher, scheduled posts untouched |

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
8. **Start in dry-run / manual-approval mode** for anything public, paid,
   or sensitive: show the exact post, message, recipient, and estimated
   cost, and only enable autonomy after harmless reads and one approved
   end-to-end run succeed. Keep a kill switch (disable the schedule) and
   an opt-out list that every worker checks before sending.

## Evidence, labelling, and official references

- **Author-reported production experience** (the setups these recipes were
  generalised from, running in December 2026) is *not* the same as the
  **submitted example code being live-verified as written**. Sanitising and
  generalising code changes it. Each plug-in therefore labels what was
  verified live, what is a skeleton or implementation task, and the date of
  the mock/dry-run checks added on 2026-12-17.
- Treat every code block as a **skeleton to adapt**, not a turnkey plug-in,
  unless its plug-in says otherwise. Re-check the official API references
  linked in each plug-in before relying on endpoint names, fields, limits,
  or eligibility rules — platforms change them without notice.
- No recipe promises exactly-once delivery. Messaging and publishing APIs
  generally offer no idempotency key for these operations, so the patterns
  here aim for at-least-once handling plus deduplication, held/uncertain
  states, and reconciliation before any retry.

## Privacy, consent, disclosure, and opt-out (applies to every plug-in)

- **Minimise stored personal data.** Chat IDs, names, usernames, message
  text, transcripts, and logs are personal data. Store only what a worker
  needs (prefer IDs over names, hashes over full text where possible),
  keep state files out of public repos, restrict file permissions to the
  agent account, and set a retention period with actual deletion — for
  example, prune handled-message logs and prompt logs after 30 days unless
  the owner explicitly keeps them.
- **Consent before external processing.** Do not send private messages,
  voice recordings, photos of people, or reference identities to a
  third-party processor (transcription, voice, image, or video service)
  without the sender's / subject's appropriate consent and a lawful basis.
  Tell people which processor receives their data when that is not obvious.
- **Disclose automation.** Automated replies and fictional personas must be
  disclosed appropriately (profile/bot description, first-message notice,
  or platform label where available) so nobody is misled into thinking a
  human, or a real person, is speaking.
- **Opt-out is a hard stop.** If a person asks not to be contacted, or a
  chat is ineligible (platform window, block, declined permission), record
  the opt-out and do not message them again through another route.
- **Fallbacks never circumvent restrictions.** A browser or cloud phone is
  for actions an API cannot express, never for bypassing declined
  permissions, access blocks, rate limits, approval cards, messaging
  eligibility windows, or safety restrictions.
- **Dry-run and manual approval** for sensitive, paid, or public actions
  until the owner has seen correct behaviour; log approvals and outcomes.

## Testing these recipes (mock / dry-run)

Each plug-in ends with short mock tests (added 2026-12-17) covering its
riskiest failure: failure-after-publish, overlapping workers, permission /
eligibility refusal, `retry_after` handling, bounded retries, and cleanup
after failure. Run them against fakes — never against live accounts — and
add your own for: (1) a permission-denied response (worker stops, does not
fall back to a circumventing route), (2) a rate-limit response (worker
backs off for the stated delay, state unchanged), and (3) a crash between
"action succeeded" and "state saved" (reconciliation detects the prior
action instead of repeating it). A recipe that has only passed mocks is
labelled as such; it is not live-verified.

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
  request through another service to evade the block. Neutral wording is
  only for describing a genuinely safe request accurately; if the request
  itself is disallowed, drop it rather than rewording to evade moderation.
- **People in generated media** should be clearly fictional or consented,
  and clearly adult. Personas are characters, not impersonations of real
  people.
- **Autonomy needs an audit trail.** Ledgers, seen-state files, held-job
  folders, and one-line reports exist so a human can reconstruct what the
  agent did. Keep them, and check them when something looks wrong.
