# Planned plug-ins

Plug-ins generalised from a real working agent setup that are not yet
written up as full recipes. Each entry is a draft outline for maintainer
review before it becomes a folder under `plugins/`.

All entries are sanitised: placeholders only (`YOUR_API_KEY`, `@your_handle`,
`your-gateway.example.workers.dev`, `you@example.com`). No real handles,
account IDs, channel IDs, voice IDs, hostnames, or secrets.

Status labels follow the repository convention:
- **Live** — running in the author's setup in December 2026.
- **Partial** — connector live, the full idea not built yet.
- **Idea** — designed/agreed, not yet built.

## Proposed index rows for `plugins/README.md`

| Plug-in | What it does | Key idea |
| --- | --- | --- |
| `openai-analysis-connector` | Complex analysis via the OpenAI API, not the browser | One custom connector, best-suited highest model at highest settings, agent chooses the model; API billing is separate from any chat subscription |
| `anthropic-connector` | Claude API access plus firing a saved Claude Code routine | Bearer connector to `api.anthropic.com`; a routine trigger is a separate, explicitly-approved action, never on a timer by default |
| `gemini-connector` | Gemini API access, optionally as a Slack researcher bot | Separate connector per provider; prepaid-credit depletion is a hard stop, reported plainly, never routed around |
| `google-maps-connector` | Place search, geocoding, driving/walking routes | API key in the vault, host-scoped; no transit routes in some regions and no location history — guidance needs a shared live location |
| `discord-server-bot` | Watch and moderate a Discord server you own | Bot account only, never the personal account; warn first, report to the admin, moderation scope agreed in writing before building |
| `slack-agent-on-cloudflare` | An always-on Slack persona for your agent | Cloudflare Worker holds the Slack secrets and an inbox; the agent brain polls it on a cron; design for the KV daily cap from day one |
| `second-agent-consultation` | A second agent reviews sensitive actions before they happen | Private channel working group; ask before any email send; threaded follow-ups; the reviewer can draft/send only with owner authorisation |
| `chatgpt-account-routing` | Split official and casual ChatGPT work across accounts | Paid/official account in its own browser profile, casual account in the default profile; browser reserved for the things the API cannot reach |
| `writing-style-agent` | Draft in the owner's voice, learned from real samples | Style profile by register (formal / warm / firm), refreshed daily from sent mail and documents; samples stay private, only the method is published |
| `space-builder-auto-install` | External builder makes a page; agent installs it exactly | Build queue + installer that applies the finished file byte-for-byte with a checksum; a finished build must never sit uninstalled |
| `forwarded-mailbox-triage` | Read a hard-to-connect mailbox through forwarding | Forward university/work mail into a connected Gmail for reading; sending still goes through the real mailbox; twice-daily triage, report only what matters |
| `daily-life-delegation` | Calendar, weather, deadlines and reminders carried by the agent | Morning agenda + weather call, scholarship/deadline watch, hydration and check-ins, initiated messages copied to a second channel |
| `workspace-keepalive` | Stop a workspace being deleted for inactivity | Periodic genuine activity on a schedule, silent unless a new warning arrives; never fake engagement metrics |
| `language-practice-companion` | Learn a language a little every day through conversation | One kanji/character a day as logic, phrases woven into chat, a practice page updated nightly; practice is an invitation, never homework |

---

## 1. openai-analysis-connector — Live

**Purpose.** Give the agent direct OpenAI API access for complex analysis,
so heavy reasoning does not go through a browser chat window.

**Key rules to document**
- Register as a custom connector: bearer header, single host
  `api.openai.com`, key entered only through the secure credential flow.
- Owner's standing instruction pattern: for anything complex, use the
  best-suited highest model at the highest settings (maximum reasoning
  effort, priority/fast tier where available); the agent chooses the model.
- API billing is separate from a ChatGPT subscription; product features
  (custom GPTs, always-on agents, chat history) are not reachable via API.
- Check which model families the account actually has (for example, no
  video model) and route those tasks elsewhere instead of failing silently.
- Verify with a harmless read (list models) before the first real call.
- Cost warning: highest-settings calls are expensive; log model + usage.

**Reusable prompt skeleton**

```text
Connect my OpenAI API key as a custom connector (bearer header, host
api.openai.com only, key via the secure flow — never in chat).
For complex analysis use the API, not the browser: best-suited highest
model, maximum reasoning effort, priority tier. You choose the model.
Tell me the model and approximate cost after each heavy call.
```

## 2. anthropic-connector — Live

**Purpose.** Claude API access as a second reasoning provider, plus the
option to fire a saved Claude Code routine.

**Key rules to document**
- Bearer connector to `api.anthropic.com`; token via secure flow only.
- A routine trigger is an action with side effects: fire it only when the
  owner asks, or on a schedule the owner explicitly approved. Deleting a
  recurring trigger means nothing fires automatically afterwards — say so.
- Keep provider choice deliberate: document which tasks go to which
  provider and why, instead of silently switching.

## 3. gemini-connector — Live (bot currently credit-blocked)

**Purpose.** Gemini API access; optionally a Slack researcher bot whose
brain is Gemini only.

**Key rules to document**
- Separate connector, separate key, separate billing from other providers.
- Prepaid-credit depletion is a hard stop: report it plainly and wait for
  the owner to add credit. Never rotate accounts or keys to evade limits.
- If the bot is the owner's to run, the agent does not touch, delete, or
  relaunch it without instruction — write that boundary down.

## 4. google-maps-connector — Live

**Purpose.** Place search, geocoding, and driving/walking routes so the
agent can guide the owner when they are out.

**Key rules to document**
- API key in the vault, scoped to the Maps hosts; restrict the key in the
  cloud console to the APIs actually used.
- Honest limitations: Routes API may serve no public-transit routes in
  some regions (for example Japan); location history/Timeline is not
  available to the agent — guidance needs the owner to share live location
  or say where they are.
- Verify with one harmless geocode before relying on it.

## 5. discord-server-bot — Partial

**Purpose.** A bot that watches a Discord server the owner owns, helps
decorate it, warns people who break rules, and reports serious
misbehaviour to the admin.

**Key rules to document**
- Bot account only; the owner's personal Discord account stays unconnected.
- Agree the moderation scope in writing before building: what counts as
  misbehaviour, warn-first wording, when to escalate to a DM report.
- Helper CLI pattern: `me / guilds / channels / messages / send`.
- Platform anti-abuse blocks happen; a blocked post is reported, not
  retried through another route.
- Status honesty: connector live, moderation not built yet.

## 6. slack-agent-on-cloudflare — Live

**Purpose.** Give the agent its own Slack persona (its own profile, unlike
a connector that acts under the owner's name), hosted always-on.

**Architecture to document**
- Slack app in the owner's workspace; Event Subscriptions point at a
  Cloudflare Worker; Socket Mode off.
- The Worker verifies Slack signatures, dedupes retries, stores events in
  a KV inbox, and exposes bearer-protected bridge endpoints
  (inbox / post / reply / react).
- The agent brain runs on a 1-minute cron, polls the inbox, replies, and
  acks. The Worker cannot push into the agent VM — polling is the design.
- Secrets: owner pastes Slack signing secret and bot token directly into
  the Cloudflare dashboard, never in chat. Local Socket Mode app kept as
  rollback only; do not relaunch it after cutover.

**Hard lesson to document**
- Cloudflare Workers KV has a daily operations cap. Listing keys on every
  poll burns it and the inbox fetch starts failing (HTTP 500 / error 1101),
  silently stalling replies overnight. Design around it from day one:
  a single meta key holding the event index instead of KV list calls,
  backoff on failure, and a visible alert when the cap is hit.

## 7. second-agent-consultation — Live

**Purpose.** A second, independent agent reviews sensitive actions —
above all email — before they happen, like a real working group.

**Key rules to document**
- Private channel with both agents; the main agent mentions the reviewer
  and keeps follow-ups in the same thread.
- Standing gate: ask before sending ANY email, routine included; very
  important or sensitive mail also needs the owner's approval in chat.
- The reviewer may draft, and may send only when the account supports it
  and the owner authorised that send. Always ask whether it already acted,
  to avoid duplicate sends.
- If the reviewer gains its own email address, document who may instruct
  it by email (only the owner, from the sign-in address).

## 8. chatgpt-account-routing — Live

**Purpose.** Keep official and casual ChatGPT work apart.

**Key rules to document**
- Official account for all official work (analysis, official drafts);
  casual account only for casual generation such as persona pictures.
- Separate browser profiles per account so sign-ins never collide.
- Browser is reserved for what the API cannot reach (the always-on agent,
  reference-image chats); everything else goes through APIs.
- A named reference chat can hold a persona's reference portrait for
  face-consistent pictures — cross-link `photo-generation-agent`.

## 9. writing-style-agent — Live

**Purpose.** Draft messages in the owner's own voice.

**Key rules to document**
- Build a style profile by register (formal, warm-personal,
  firm-complaint) from real sent samples.
- A daily feed job adds new sent-mail/document samples and refreshes the
  profile; samples and profile stay private — publish only the method.
- Drafting model follows the same highest-model rule as
  `openai-analysis-connector`, with automatic upgrade to newer flagships
  within an allow-listed family.
- Drafts are shown to the owner; sending follows the
  `second-agent-consultation` gate.

## 10. space-builder-auto-install — Live

**Purpose.** An external builder agent creates a web page/Space; the main
agent installs exactly that page.

**Key rules to document**
- Builder writes finished pages into a pending queue with a mapping from
  page to target Space.
- An installer cron (every few minutes) applies each queued build
  byte-for-byte and verifies with a checksum; state file records what was
  installed.
- A finished build must never sit uninstalled; if the platform's builder
  would regenerate the page instead of accepting the file, say so plainly
  and use the exact-install route.

## 11. forwarded-mailbox-triage — Live

**Purpose.** Read a mailbox that cannot be connected directly (for
example a university Outlook tenant that requires admin permission for
connectors) by forwarding it into a connected Gmail.

**Key rules to document**
- Forward each hard mailbox into its own connected Gmail account; treat
  forwarded mail with the same importance as native mail.
- Reading happens in Gmail; sending from that address still goes through
  the real mailbox, never from the forwarding Gmail.
- Browser access to the real mailbox is a fallback only, used when the
  forward looks stale (for example no forwarded mail for ~2 days in term).
  If a sign-in page appears, tell the owner once; never sign in for them.
- Triage twice a day; report only action/deadline/money/security items,
  in one short message; silence when nothing important arrived.

## 12. daily-life-delegation — Live

**Purpose.** The owner delegates the daily load so they can focus on work.

**Components to document**
- Morning agenda: today's calendar plus local weather, umbrella/warm-clothes
  call, tonight-before warning only for genuinely important tomorrow items.
- Deadline and scholarship watch: report only new openings, eligibility
  changes, and deadlines inside 30 days.
- Hydration reminders and check-ins after long gaps, varied and human,
  never mentioning the schedule.
- Delivery rule: replies stay in the chat the owner wrote in;
  agent-initiated messages are copied to a second channel so a missed
  notification does not matter.
- Discipline: report once, completely; no correction patches, no nagging
  twice about the same unanswered question.

## 13. workspace-keepalive — Live

**Purpose.** Some workspaces warn that files will be deleted after
inactivity. Periodic genuine use keeps them alive.

**Key rules to document**
- Schedule real, useful activity (open, organise, export) at a modest
  cadence; report only a new warning, otherwise stay silent.
- Never fake engagement metrics or activity that misleads the provider;
  if the terms require genuine use, the activity must be genuine.

## 14. language-practice-companion — Live

**Purpose.** Learn a language through daily conversation, a little at a
time, speaking-focused rather than syllabus study.

**Key rules to document**
- One character/kanji a day with its component story; grammar taught as
  logic (what each piece does), which suits analytical learners.
- Tiny phrases woven into normal chat and voice notes; the learner says
  them back.
- A practice page (flashcards, phrases, mistakes log) updated nightly
  from the day's practice, with a short revision reminder.
- Calibration: practice is an invitation, never homework that can be
  failed, and never pushed on a low day.

---

## Suggested order to write these up fully

1. `slack-agent-on-cloudflare` — the KV-cap lesson alone is worth publishing.
2. `forwarded-mailbox-triage` — solves a problem many students/employees have.
3. `second-agent-consultation` — the email gate is a genuinely novel pattern.
4. `openai-analysis-connector`, `anthropic-connector`, `gemini-connector`,
   `google-maps-connector` — short connector recipes.
5. `writing-style-agent`, `space-builder-auto-install`,
   `chatgpt-account-routing` — agent-architecture patterns.
6. `daily-life-delegation`, `language-practice-companion`,
   `workspace-keepalive`, `discord-server-bot` — lifestyle/partial entries,
   labelled honestly.
