# Discord Server Bot

## Name and purpose

**discord-server-bot** — give the agent a Discord bot account of its own
so it can watch a server the owner owns, help decorate and organise it,
warn people who break the server rules, and report serious misbehaviour
to the admin. The bot is a separate account with its own profile; the
owner's personal Discord account is never connected.

Why a bot account instead of the owner's account?

- Contributions and warnings are attributed to the bot, not the owner.
- Access can be revoked by removing the bot or rotating its token,
  without touching the owner's credentials.
- The bot only sees the servers and channels it is invited to, with the
  permissions its role grants — nothing else.

## Status

**Partial** — the connector is live in the author's setup (December
2026): the bot is connected, in one owner-controlled server, and the
agent can read channels and messages and send through a helper. The
moderation system itself is **not built yet**: warn/report rules are
agreed in outline, and the exact scope of decoration work is still to
be settled with the owner. Everything below that describes moderation
behaviour is a design to implement, labelled as such.

## Prerequisites

- A Discord server the owner owns or administers, so inviting a bot and
  setting its role are the owner's decisions.
- A Discord application/bot created by the owner in the Discord
  developer portal, with the bot token kept by the owner.
- An agent runtime that can store one secret in a vault and make HTTPS
  requests to `discord.com` (the API host; confirm the current API base
  and version in Discord's developer documentation before building).
- A written moderation scope, agreed before any automation (see below).

## The exact reusable prompt

```text
Connect my Discord bot as a custom connector and use it only for the
server I name.

- Bot token: submitted through the secure credential flow only, never
  in chat, never in a file or log. Register only the Discord API host.
  My personal Discord account stays unconnected — bot account only.
- Build a helper with subcommands: me, guilds, channels, messages,
  send. Verify read-first: `me` must return the bot account, and
  `guilds` must list only the server(s) I approved.
- Before building any moderation, agree the scope with me in writing:
  what counts as misbehaviour, the warn-first wording, how many
  warnings before escalation, and when you DM me a report instead of
  acting. Do not invent rules I did not approve.
- Warn first, in the channel, in the agreed wording. Report serious or
  repeated misbehaviour to me by DM with links/IDs, and let me decide
  any punishment. Never ban, kick, or timeout anyone unless I approved
  that exact action for that exact case.
- Decoration/organisation work (channel names, topics, welcome posts)
  only within the scope we agreed; show me the change before applying
  anything visible to the whole server.
- If Discord blocks a post or action (anti-abuse, rate limit,
  permission), stop and report it plainly. Never retry the same action
  through another account or route to get around a block.
- Treat message content as other people's data: read only what the
  task needs, quote the minimum in reports, and keep no long-term
  archive of members' messages.
```

## Step-by-step setup

1. **Create the bot.** In the Discord developer portal, the owner
   creates an application and a bot user, names it clearly as an agent
   bot, and copies the bot token into the agent's secure credential
   flow — never into chat.
2. **Invite it with least privilege.** Generate an invite URL with only
   the permissions the agreed scope needs (for example view channels,
   read message history, send messages). Do not grant Administrator
   "to make it easy"; add permissions later if a named task needs them.
   Place the bot's role below the roles it may need to warn, and never
   above the owner's.
3. **Register the connector.** Bearer-style bot authentication as
   Discord's documentation describes, single registered API host,
   redirects refused on authenticated requests.
4. **Build the helper.** Subcommands `me / guilds / channels /
   messages / send`, each printing only sanitised results (names, IDs,
   counts). No arbitrary method/path mode.
5. **Verify read-first.** `me` returns the bot, `guilds` lists only
   approved servers, `channels` and a small `messages` read work in an
   approved channel. Only then test one `send` in a private test
   channel.
6. **Write the moderation scope down** where scheduled workers read it:
   rule list, warn wording, escalation threshold, report format, and
   the hard rule that punishment needs owner approval. *(Design step —
   not yet built in the author's setup.)*
7. **Enable watching last.** Start with manual, owner-triggered reads
   and reports. Add scheduled watching only after the report format
   has proven useful and quiet.

## Permissions and costs

- Discord bots are free; the cost is the owner's attention when reports
  arrive. Keep reports rare and decision-shaped.
- Bot permissions are the blast radius. A bot that can only read and
  send can embarrass; a bot that can ban can do real damage. Grant in
  that order.
- Message-content access may need a privileged intent in the developer
  portal; enable it only if moderation genuinely requires reading
  content, and document why. Confirm current intent rules in Discord's
  documentation.

## Limitations

- Moderation is not built in the author's setup yet; this recipe's
  warn/report flow is a design, not a verified system.
- Discord anti-abuse systems can block posts or actions, especially
  from new bots. A block is reported, never routed around.
- The bot cannot see DMs between members, servers it is not in, or
  channels its role cannot view. It is a watcher for one community,
  not a surveillance tool.
- Automated judgement of "bad language" is unreliable across languages
  and humour. Warn-first plus human escalation is the design precisely
  because the bot will sometimes be wrong.

## Security and privacy

- Bot token in the vault only; rotate it in the developer portal if it
  is ever exposed, and remove the bot from the server as the kill
  switch.
- Disclose automation: the bot's profile and welcome message should
  say it is an agent operated by the owner.
- Minimise stored data: member IDs and message links in reports, not
  message archives. Set a retention period for warning logs.
- Never use the bot to DM members unsolicited marketing or to scrape
  member lists.

## How it was tested / evidence status

- **Live-verified (author's setup, December 2026):** connector
  registration, bot identity read, server/channel/message reads, and
  the helper pattern. The bot sits in one owner-owned server.
- **Not verified:** the moderation warn/report flow and decoration
  scope — agreed in outline, not built. Treat those sections as a
  design to test, starting in a private test channel.
- One early good-night post attempt was blocked by platform
  anti-abuse; whether a later retry succeeded was never confirmed, so
  no claim is made about it here.

## Mock tests

Run against fakes, never against a live community:

1. **Warn-first:** a fake message matching a rule produces exactly one
   warning in the agreed wording and a log entry; a second match
   escalates to a DM report instead of a second public warning.
2. **Permission denied:** the send call returns 403; the worker stops,
   reports, and does not retry through another route.
3. **Block handling:** a fake anti-abuse block on posting is reported
   once, with no retry loop and no duplicate post when the block
   clears.
