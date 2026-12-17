# Priya's personalised setup

These are personalised setup plug-ins: they were generalised from one
real, working agent setup — Priya, a personal Muse agent — running in
December 2026. They are not generic product features and they are not
one-size-fits-all. They are one person's recipes, published so anyone
can try them, adapt them, and make them their own.

That personalised origin is the point. Each plug-in keeps the choices,
rules, and hard lessons of the original setup — including the failures —
instead of smoothing them into generic advice. Where a choice was
personal (a model rule, a reminder style, a review gate before sending
email), the plug-in says so, so you can keep it, change it, or drop it
deliberately.

## How to try these

1. Pick one plug-in. They compose, but each stands alone.
2. Read its prerequisites, permissions, costs, and limitations first.
3. Create the accounts and keys it needs yourself, on the provider's own
   site. Prefer login-and-approve (OAuth) over copying an API key where
   a plug-in offers it.
4. Give your agent the plug-in's reusable prompt, filling in your own
   values. Submit every secret through your agent's secure credential
   flow, never in chat.
5. Verify with a harmless read before the first real action, then one
   small end-to-end test, then enable schedules or autonomy.
6. Adapt freely, and mark what you changed as untested until you have
   run it. If your adaptation works, consider contributing it back.

## Index

| Plug-in | What it does | Status |
| --- | --- | --- |
| [openai-analysis-connector](openai-analysis-connector/README.md) | Complex analysis via the OpenAI API, not the browser | Live |
| [anthropic-connector](anthropic-connector/README.md) | Claude API access plus firing a saved routine | Live |
| [gemini-connector](gemini-connector/README.md) | Gemini API access, optionally as a Slack researcher bot | Live |
| [google-maps-connector](google-maps-connector/README.md) | Place search, geocoding, driving/walking routes | Live |
| [discord-server-bot](discord-server-bot/README.md) | Watch and moderate a Discord server you own | Partial |
| [slack-agent-on-cloudflare](slack-agent-on-cloudflare/README.md) | An always-on Slack persona for your agent | Live |
| [second-agent-consultation](second-agent-consultation/README.md) | A second agent reviews sensitive actions first | Live |
| [chatgpt-account-routing](chatgpt-account-routing/README.md) | Split official and casual ChatGPT work | Live |
| [writing-style-agent](writing-style-agent/README.md) | Draft in the owner's voice, learned from samples | Live |
| [space-builder-auto-install](space-builder-auto-install/README.md) | External builder makes a page; agent installs it exactly | Live |
| [forwarded-mailbox-triage](forwarded-mailbox-triage/README.md) | Read a hard-to-connect mailbox through forwarding | Live |
| [daily-life-delegation](daily-life-delegation/README.md) | Calendar, weather, deadlines and reminders carried by the agent | Live |
| [workspace-keepalive](workspace-keepalive/README.md) | Stop a workspace being deleted for inactivity | Live |
| [language-practice-companion](language-practice-companion/README.md) | Learn a language a little every day through conversation | Live |

## Evidence and labelling

"Live" means the setup was running in the author's personalised
configuration in December 2026. It does not mean the sanitised recipe
as written here was live-verified end to end; sanitising and
generalising changes code. Each plug-in labels what was verified, what
is a skeleton, and what is untested. Treat code blocks as skeletons to
adapt, and re-check provider documentation before relying on endpoint
names, fields, limits, or eligibility rules.

## Privacy, consent, and security

These recipes came from a personal setup, so the personal data was
removed before publishing: placeholders only (`YOUR_API_KEY`,
`@your_handle`, `your-gateway.example.workers.dev`, `you@example.com`).
Keep it that way in your adaptation. Never commit API keys, tokens,
account IDs, chat IDs, real names from private conversations, or real
chat history. Store secrets in a secure vault, scope each credential
to one service and host, disclose automation where people interact
with it, and respect opt-outs and provider limits. The repository-wide
rules in the plug-ins index apply to everything in this folder.
