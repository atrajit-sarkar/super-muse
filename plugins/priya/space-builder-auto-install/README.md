# Space Builder Auto-Install

## Name and purpose

**space-builder-auto-install** — an external builder agent creates a web
page (a Space, dashboard, or practice page), and the main agent installs
exactly that page, byte-for-byte, instead of letting the platform's own
builder regenerate something similar.

Two failure modes motivated this plug-in. First, a finished build
sitting in a folder that nobody installed. Second, asking a platform
builder to "make this page" and getting a rewritten page whose content
looks close but whose code, wording, and fixes are not the ones that
were reviewed.

## Status

Live in the author's setup in December 2026 (author-reported). The
queue, mapping, and installer run on a schedule; the pages themselves
are the owner's and are not published here.

## Prerequisites

- A builder route that produces a finished file, for example a separate
  agent or model call that writes one self-contained HTML file per page.
- A platform route that can apply a finished file exactly, for example
  an edit operation that replaces a page's source. If your platform can
  only regenerate pages from a prompt, this plug-in cannot promise
  byte-for-byte installation; say so plainly and see Limitations.
- A scheduler that can run a small installer every few minutes.
- A mapping from each built page to its target, kept as data, not memory.

## The exact reusable prompt

```text
Set up a builder plus auto-install queue for my pages.

- The builder writes each finished page as one self-contained file into
  a pending queue folder, with a mapping file that names the target
  page each build belongs to. It never installs anything itself.
- An installer job runs every few minutes. For each queued build it
  applies the file to its mapped target exactly as written, then reads
  the installed result back and verifies it with a checksum.
- Record what was installed, when, and the checksum in a state file.
  A build whose checksum already matches the installed page is done;
  do not reinstall it.
- A finished build must never sit uninstalled. If installation fails,
  report the failure with the page name and the error, and leave the
  build in the queue for the next run. Never silently drop it.
- Never let a platform builder regenerate a page the builder already
  finished. If the only available route regenerates instead of
  applying the file, stop and tell me; do not pass off a regenerated
  page as the reviewed build.
- For a brand-new page, build the page first, then create the target
  from that build. Do not create an empty target and fill it later.
```

## Step-by-step setup

1. **Define the queue layout.** One folder for pending builds, one
   mapping file (`page -> target`), and one state file
   (`page -> installed checksum, time`). Keep all three in the owner's
   workspace, under version control if the pages are not sensitive.

2. **Point the builder at the queue.** The builder's only outputs are a
   finished file and a mapping entry. It does not call platform APIs,
   so a builder mistake cannot publish anything by itself.

3. **Write the installer.** Each run: list queued builds, skip ones
   whose checksum matches the state file, apply the rest to their
   mapped targets, read back, verify checksum, then update state.
   Applying the same build twice must be harmless.

4. **Schedule it.** Every few minutes is enough. The installer should
   be quiet when the queue is empty and report only installs and
   failures, once each.

5. **Verify end to end.** Queue a trivial page change, watch it install,
   and confirm the installed bytes match the queued file's checksum.
   Then queue the same file again and confirm the installer does
   nothing.

6. **Write the failure rule down.** Wherever the builder and installer
   read their scope, state: finished builds are installed exactly, a
   failed install is reported and retried, and regeneration is never a
   silent substitute for installation.

## Permissions and costs

- The builder needs whatever generation API access the owner approved
  for page building. That is usually the main cost.
- The installer needs write access to the target pages on the platform,
  scoped to those pages where the platform allows it.
- The queue and state files are local. No extra service is required.

## Limitations

- Byte-for-byte installation depends on the platform exposing an
  exact-apply route. Some builders only accept a prompt and regenerate
  the page; in that case this plug-in degrades to a queue plus a
  warning, and the owner decides whether regeneration is acceptable.
- A checksum proves the installed bytes match the queued file. It does
  not prove the page is correct, accessible, or free of broken links.
  Review still matters before a build enters the queue.
- If two builds for the same target queue up, install the newest and
  report the skipped older one. Never merge page files automatically.
- Pages that depend on server-side state need that state migrated
  separately. This plug-in moves page source, not data.

## Security and privacy

- Treat queued builds as publishable content. Anything in a build file
  will be visible wherever the target page is visible, so the builder
  must never embed secrets, tokens, private notes, or personal data in
  a page.
- The installer's platform credential belongs in the runtime's secure
  vault, scoped to the platform host, never in the queue folder or the
  state file.
- Keep the mapping and state files free of credentials. They record
  page names, targets, checksums, and times only.
- If a build fails verification after installation, report it and keep
  the previous state entry. Do not mark a page installed on trust.

## How it was tested / evidence status

Author-reported production experience, December 2026: mapped pages were
built externally, queued, and installed byte-for-byte by a scheduled
installer with checksum verification, including a nightly-updated
practice page. Platform-specific edit operations differ, so the
installer shape here is a skeleton: check what your platform actually
exposes before promising exact installation, and label any route you
have not run as untested.

## Mock tests

Run these against fakes, never against live pages:

1. **Already installed.** Queue a build whose checksum matches the
   state file. The installer must do nothing and report nothing.
2. **Failed install.** Make the apply step return an error. The build
   stays queued, the state file is unchanged, and one failure report
   is produced.
3. **Regeneration trap.** Simulate a platform route that returns
   different bytes than the queued file. Verification must fail loudly
   instead of recording success.
