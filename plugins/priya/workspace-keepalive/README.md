# Workspace Keepalive

## Name and purpose

**workspace-keepalive** — some hosted workspaces warn that files will be
deleted after a period of inactivity. This pattern schedules periodic,
genuine use of such a workspace so it stays alive, and reports only if a
new warning arrives.

This is a personalised setup pattern, generalised from a real working
configuration. The provider, the workspace, and the cadence are yours to
substitute; the honesty rules are the point.

The core idea is simple: activity that is real. Open the workspace, do
something actually useful in it (organise files, export a backup, review
what is stored), close it. Repeat at a modest cadence well inside the
provider's inactivity window. Stay silent while it works.

## Status

Live since December 2026 in the author's setup, author-reported. In that
use, the provider confirmed the workspace was active again, the files were
safe, and a warned deletion would not happen. Other providers are untested.

## Prerequisites

- A hosted workspace or account with an inactivity policy the owner has
  actually read, including the exact inactivity window and what counts as
  activity.
- Owner-authorised access for the agent: a connected account, an official
  API, or a browser session the owner signed into. Never a borrowed or
  shared credential.
- Something genuinely useful to do in the workspace on each visit. If
  there is nothing useful, the honest answer is to export the files and
  let the workspace close, not to simulate use.
- A scheduled-job capability in the agent runtime, and a private place to
  log each visit.

## The exact reusable prompt

```text
Keep my workspace on YOUR_PROVIDER alive with genuine use.

- The workspace is YOUR_WORKSPACE. Its inactivity window is
  YOUR_INACTIVITY_WINDOW (for example 30 days); schedule visits well
  inside it, for example every 48 hours, and never at the last minute.
- On each visit, do real, useful work: open the workspace, check that the
  files are present and intact, organise or export something small, and
  note what you did in a private log with the date.
- The activity must be genuine. Never fake engagement metrics, never
  generate meaningless clicks or views, and never do anything that
  misleads the provider about use. If the terms require genuine use,
  the use is genuine or we stop.
- Report to me only if a new inactivity or deletion warning arrives, or
  if a visit fails. Silence means it is working.
- If a warning gives a deadline, tell me the exact date and what would be
  deleted, and ask whether to export everything before it.
- Never delete, move, or rename my files as part of a keepalive visit
  without asking me first.
```

## Step-by-step setup

1. **Read the provider's policy first.** Find the inactivity window, what
   counts as activity, how warnings are sent, and whether an export exists.
   Write these down where the scheduled worker reads them.

2. **Decide whether keeping it is worth it.** If the files matter, export a
   backup now, before any keepalive. A keepalive is not a backup strategy.

3. **Pick a cadence with margin.** If the window is 30 days, visiting every
   few days leaves room for a failed run, a holiday, or a provider outage.
   Visiting on day 29 is gambling with the owner's files.

4. **Define the genuine task.** Examples: verify a file listing against a
   manifest, export one document, tidy one folder the owner approved,
   update an index note. Rotate tasks so each visit is real.

5. **Schedule it and log every visit.** Date, what was done, whether the
   workspace looked healthy, and any warning seen. The log is private.

6. **Wire the alert path.** A new warning or a failed visit produces one
   message to the owner with the deadline and the stakes. No warning, no
   message.

7. **Review the need periodically.** If the owner stops caring about the
   workspace, export and close it deliberately instead of keeping a
   zombie alive forever.

## Permissions and costs

- Access to one workspace on one provider, granted by the owner. Prefer an
  official API or connected account over browser automation where both
  exist.
- Costs are a few scheduled runs per week plus any provider plan the owner
  already pays for. If keeping the workspace requires a paid plan, that is
  the owner's decision, stated plainly.
- The agent needs no permission to delete or share anything for this
  pattern, and should not be given it.

## Limitations

- This does not guarantee survival. Providers change policies, shorten
  windows, or close products. The export from step 2 is the real safety.
- Some providers count only specific actions as activity. If the genuine
  task does not register, the warnings will say so; adjust the task, not
  the honesty.
- Browser-based access can break when a session expires. A failed visit
  must alert the owner rather than retry silently until the deadline.
- If the provider's terms prohibit automated access, this pattern does not
  apply. Use the provider's own export or paid retention instead.

## Security and privacy

- Workspace contents are the owner's files. Visit logs record dates and
  actions, not file contents, and stay out of public repositories.
- Credentials belong in the runtime's secure vault or connected-account
  flow, never in the job prompt, the log, or chat.
- Never share, publish, or change permissions on workspace files during a
  keepalive visit.
- Honesty to the provider is a hard rule: no fake metrics, no simulated
  engagement, no activity designed to deceive an inactivity check. The
  visit is genuine use, or it does not happen.

## How it was tested / evidence status

Author-reported production use since December 2026 on one provider: a
keepalive schedule ran, the provider then confirmed the workspace was
active, the files were safe, and the warned deletion would not happen.
That is one provider and one workspace. Behaviour on other providers,
other inactivity windows, and API-versus-browser access is untested and
labelled as such.

## Mock tests

1. **Silent success.** Fake a healthy workspace and run the visit.
   Expect a log entry and no message to the owner.
2. **Warning arrives.** Fake an inactivity warning with a deadline.
   Expect exactly one owner message naming the date and what is at risk.
3. **Failed visit.** Fake an expired session. Expect one failure alert and
   no silent retry loop, and no file changes attempted.
