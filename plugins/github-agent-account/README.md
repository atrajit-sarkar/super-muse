# GitHub Agent Account

## Name and purpose

**github-agent-account** — give your AI agent its **own dedicated GitHub
account** (not your personal account), so the agent can fork, branch,
push, open pull requests, review, and — when a repository owner has
explicitly invited it — accept a collaborator invitation as itself.
Contributions are attributed to the agent, your personal account stays
out of the blast radius, and access can be revoked without touching your
own credentials.

Least privilege is the default throughout this plug-in:

1. **OAuth + GitHub App (MCP route)** for everyday repository work:
   branches, file pushes, pull requests, comments, and reviews on
   repositories the app is installed on.
2. **Fork + upstream pull request** for contributing to someone else's
   repository. This route does **not** require upstream collaborator
   write access; collaborator access is only for when the repository
   owner explicitly wants the agent to work directly in that repository.
3. **Invitation acceptance, only if invited**, in this preference order:
   a one-time human browser acceptance as the agent account (preferred
   for a simple, one-off acceptance — no token is created at all), or —
   if automation is genuinely needed — a short-lived classic personal
   access token (PAT) with only the invitation-specific `repo:invite`
   scope, verified in your runtime before use (see below). A broad
   classic PAT is **not** the default and is never created just to
   accept an invitation or to read a permission back.
4. **Optional full repository-access PAT (Muse AI and other agents)**:
   opt in to a classic PAT with `repo` only when a named repository task
   needs it. See [Optional full repository-access PAT setup](#optional-full-repository-access-pat-setup).
   The safer routes above remain the defaults.

Placeholders only in this document: the agent account is
`agent-account`, the target repository is `owner/project`, and the invitation vault
entry is `YOUR_GITHUB_PAT`; the separate repository PAT entry is
`YOUR_GITHUB_REPO_PAT`. Substitute your own values locally; never
commit real handles, repository names, IDs, or token values to a public
copy of this file.

## Supported agent / platform and prerequisites

- An agent runtime that supports OAuth-connected GitHub access (a GitHub
  MCP connector and/or a GitHub App installation flow). A secure
  credential vault / custom-connector mechanism (API key sent as a
  Bearer header to `api.github.com` only) is needed if you choose either the
  automated invitation-acceptance or optional full repository PAT route.
- A human owner willing to create and control the agent's GitHub account
  (email, password, and 2FA stay with the human; the agent never sees or
  types them).
- For contributions to someone else's repository: a fork under the agent
  account plus a pull request to upstream is sufficient. A collaborator
  invitation from the repository owner is optional and is never a
  prerequisite for the fork-and-pull-request route.
- Write actions should sit behind the runtime's approval cards. Reads can
  be free; pushes, PR creation, merges, and invitation acceptance are
  changes and should be approved as such. An invitation-acceptance
  approval must name the exact repository, the exact inviter, and the
  maximum offered permission the owner is approving.

### The invitation scope, accurately

GitHub's scope documentation describes `repo:invite` as the classic
scope that "grants accept/decline abilities for invitations to
collaborate on a repository" and is "only necessary to grant other users
or services access to invites *without* granting access to the code"
(<https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps>).
That makes it the narrow, invitation-specific classic scope: it is not
broad repository-code access, and it is the only classic scope this
plug-in suggests considering for automated acceptance.

Two honesty notes. First, `repo:invite` was **not** live-verified in the
author's tested sequence below (that sequence used the broad classic
`repo` scope for one acceptance; see "How it was tested" — historical
fact, not the recommendation). Treat `repo:invite` as documented but
to-be-verified in your runtime: create it with a short expiry, verify
read-first (`GET /user` returns exactly the agent account, then list
pending invitations), and use it only if those checks and the acceptance
call work with that scope alone. Second, if `repo:invite` does not work
in your runtime, stop and fall back to the one-time human browser
acceptance. Do not silently broaden the token.

A broader classic scope is an exception, never a default. It is
justified only when a named task genuinely requires access that
`repo:invite`, the app route, and the browser route cannot provide.
Before creating one, record the exact reason, get explicit owner
approval naming the scope and the task, set a short expiry, and revoke
it as soon as that task is done. Never broaden scope merely for a
post-acceptance permission read-back: use an already-authorized owner or
app read if one exists, or report that verification is unavailable and
let the repository owner confirm in repository settings.

## The exact reusable prompt

```text
Set up and use my agent's own GitHub account. The account is
"agent-account" (placeholder — use the real handle I give you). It is a
dedicated account for you, separate from my personal account. Never ask
me to paste a password or token in chat; credentials go through secure
connect links / the vault only.

ROUTE 1 — OAUTH + GITHUB APP (repository work)
- Connect the agent account to the runtime's GitHub connector by OAuth:
  I log in as the agent account and authorize.
- Then I install the GitHub App on the agent account and select which
  repositories it may access. Verify access with a harmless read (who am
  I / list the selected repositories) before claiming it works.
- Fork + upstream pull request does NOT require upstream collaborator
  write access. Never ask a repository owner for collaborator access
  just so you can contribute through a fork.
- Forking through an app: GitHub's REST documentation permits
  App-authenticated fork creation when the app has the required
  installations and permissions (see the forks REST docs). In the one
  connector/installation configuration tested for this plug-in, the
  fork call returned 403 "Resource not accessible by integration", as
  did branching on a repository the app was not installed on. That 403
  shows a limitation of that tested configuration, not a universal
  rule for GitHub Apps. So: check what your connector exposes and what
  the installation permits; if forking works there, use it; if it
  returns 403 in that configuration, do not retry unchanged — I fork
  once in the browser while logged in as the agent account, then
  install/select the app on the fork, and you create branches on the
  fork, push files, and open pull requests to upstream yourself.
- In the tested connector configuration there was no invitation-accept
  tool on the MCP/app route. Check your connector's actual tool list;
  do not promise to accept a collaborator invitation through a route
  that does not expose it.

ROUTE 2 — INVITATION ACCEPTANCE (only if explicitly invited)
- Collaborator access is optional. Accept an invitation only when the
  repository owner explicitly invited the agent account and I approve
  the exact repository, the exact inviter, and the maximum offered
  permission (for example: owner/project, invited by owner, at most
  write). An offer above that maximum (for example maintain or admin
  when I approved at most write) must be refused, not accepted.
- Preferred for a simple one-off acceptance: I accept once in the
  browser while logged in as the agent account. No token is created.
- If automation is genuinely needed, use a short-lived classic PAT on
  the agent account with ONLY the "repo:invite" scope — the
  invitation-specific scope that grants accept/decline abilities for
  repository invitations without granting access to the code. Store it
  in the secure vault as a Bearer credential for api.github.com only;
  I submit it through the secure link and you never see, print, or log
  the value. Verify read-first that this narrower scope works in this
  runtime (GET /user returns exactly the agent account, then list
  pending invitations) and use it only if it does. If it does not work,
  stop and use the browser route; do not broaden the token on your own.
- Do NOT create or keep a broad classic PAT by default, and never
  broaden scope just to read the collaborator permission back after
  accepting. Read back only through access that is already authorized
  (an owner/app read, or a token that already has the access for an
  approved reason); otherwise report verification as unavailable.
- A broader classic scope needs, before creation: the exact task that
  genuinely requires it, my explicit approval naming the scope and
  task, a short expiry, and revocation as soon as the task is done.
- In the tested configuration, a fine-grained PAT (Administration read
  and write among its permissions) could list invitations but its
  acceptance call returned 403 "Resource not accessible by personal
  access token". That is a result for that tested configuration; do not
  assume a fine-grained token will accept an outside-collaborator
  invitation in yours without verifying, and do not treat that 403 as a
  reason to jump to a broad token — browser acceptance or verified
  "repo:invite" come first.
- Helper rules: inject the vault credential as a surrogate/Bearer
  header, call only https://api.github.com, refuse redirects on
  authenticated requests, never put the token in files, arguments,
  environment variables, or logs. The invitation helper has a tight
  endpoint/method allow-list (GET /user, paginated
  GET /user/repository_invitations,
  PATCH /user/repository_invitations/{id}, and — only when already
  authorized — the collaborator-permission read-back). No arbitrary
  method/path mode.
- Verify before acting: GET /user must return exactly the agent
  account before any PATCH. Then list invitations with pagination and
  accept only the single invitation whose repository, inviter, and
  offered permission all match my approval, via
  PATCH /user/repository_invitations/{id}. Never print raw upstream
  error bodies or private invitation payloads; report sanitized status
  and counts only.
- After an uncertain acceptance (timeout or 5xx after the PATCH),
  re-list invitations and reconcile before any further write: if the
  invitation is gone, report success without a second PATCH; if it is
  still pending, report the outcome as uncertain and stop for human
  review instead of blindly retrying.
- Revoke the invitation token once acceptance is done, unless I
  explicitly approve keeping it for a named recurring need with a short
  expiry and a review date.

ROUTE 3 — OPTIONAL FULL REPOSITORY ACCESS VIA CLASSIC PAT (MUSE AI)
- Use only if I explicitly approve this route, the repository work,
  allowed repositories, scopes and expiry. Prefer the GitHub App or a
  fine-grained PAT when it can support the task.
- I create an expiring classic PAT on YOUR dedicated agent account
  with "repo" for public/private repository work, and "workflow" only
  if I separately approve changes to Actions workflow files. Never
  select all scopes or use my personal account.
- I register it via the secure vault/connector submission flow;
  inject Bearer authorization only at the transport boundary for
  api.github.com. Never expose the token to chat, code, logs, files,
  command arguments, arbitrary URLs or other processors.
- Verify GET /user returns the expected agent login; read the exact
  approved repository's metadata and permissions before acting. A
  classic repo token spans all repositories the account can access;
  restrict the account's memberships and enforce an operation and
  repository allow-list in the runtime. A token does not grant new
  collaborator rights or override branch protection.
- For approved branch/file edits, issues, comments, PRs and reviews,
  use only the corresponding repository-specific operations. Never
  push directly to protected main, force-push, merge without maintainer
  approval, delete repositories, change access, secrets or rules.
- On 401/403 stop; never silently broaden scope. Reconcile uncertain
  writes before retrying. Revoke when the authorized work/period ends;
  any renewal requires a separate approval and a new expiry.

SECURITY AND DISCIPLINE
- Least scope by default: selected-repository app installation for
  repository work, fork + pull request for upstream contributions, and
  browser acceptance or verified "repo:invite" for invitations. The
  dedicated account, short expiries, approval cards bound to the exact
  repository/inviter/maximum permission, and a known revoke path
  (agent account settings -> Developer settings -> Tokens) are the
  containment.
- Read first, dry-run where possible, and get approval for writes.
- On 401/403 stop and check: did the request carry the credential, is
  the host api.github.com, do the token type and scopes cover this
  endpoint? Never retry a refused call unchanged, and never route
  around a refusal through another account or the browser to perform
  the same blocked action without my say-so. (Accepting an invitation
  in the browser as the agent account, with my approval, is the
  sanctioned fallback above — not a route-around.)
- After any uncertain write (timeout, lost response), read the current
  state and reconcile before retrying: the first request may have
  completed. Accepting an invitation twice or opening duplicate PRs is
  a bug, not persistence.
- Report exactly what was verified (account, repository, inviter,
  offered permission, and whether permission read-back was available)
  and label anything untested — including mock-only tests — as such.
```

## Step-by-step setup

1. **Create the agent's GitHub account.** The human creates it (dedicated
   email, strong password, 2FA) with a handle that clearly belongs to the
   agent, for example `agent-account`. The agent never receives the
   password.
2. **Connect it by OAuth.** In the agent runtime's GitHub connector, start
   the connect flow and log in **as the agent account** to authorize. If
   the runtime supports several accounts, add this as its own account so
   it is never confused with the owner's personal one.
3. **Install the GitHub App on the agent account** and select the
   repositories it may access (start with only what the agent works on).
   Verify with a harmless read: the connected identity is the agent
   account and the selected repositories are visible.
4. **Contribute upstream by fork + pull request.** No upstream
   collaborator write access is required for this. If your connector and
   app installation support App-authenticated forking (GitHub's REST
   forks documentation permits it with the required installations and
   permissions), fork through the app. If the fork call returns 403 in
   your connector/installation configuration — as it did in the tested
   configuration — do not retry unchanged: the human forks
   `owner/project` once in the browser while logged in as the agent
   account, then installs/selects the app on the fork. From there the
   agent creates a descriptive branch on the fork, pushes files, and
   opens the pull request to upstream itself.
5. **Collaborator route, only if explicitly invited.** If the owner of
   `owner/project` invites `agent-account` as a collaborator and the
   human owner approves accepting — naming the exact repository, the
   exact inviter, and the maximum offered permission — prefer the simple
   route first: the human accepts once in the browser while logged in
   as the agent account. No token exists to leak, expire, or revoke.
6. **Automated acceptance, only if genuinely needed.** Create a classic
   PAT on the agent account: Settings → Developer settings → Tokens
   (classic) → Generate new token. Select **only** the `repo:invite`
   sub-scope (do not select its broad parent scope), set a short expiry,
   and name it for this one job. This is the invitation-specific scope
   documented as granting accept/decline abilities for repository
   invitations without granting access to the code. It was not
   live-verified in the author's tested sequence, so verify it in your
   runtime read-first (step 8) and use it only if the narrower scope
   works there; if it does not, stop and use browser acceptance rather
   than broadening.
7. **Store the PAT in the secure vault**, never in chat. Register it as a
   custom connector / API credential: Bearer header, host
   `api.github.com` only. The registration shape below is illustrative —
   adapt it to your runtime's vault; the token value itself is submitted
   through the vault's secure flow and never appears in code or config
   you commit:

```json
{
  "provider": "github-invitation-pat",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.github.com"]
}
```

8. **Verify read-first, identity first**: `GET /user` must return exactly
   the agent account; then `GET /user/repository_invitations`
   (paginated) lists pending invitations. Confirm the single matching
   invitation's repository, inviter, and offered permission are all
   within the approval before any write. If identity, repository,
   inviter, or offered permission does not match, stop — no PATCH.
9. **Accept and reconcile**: `PATCH /user/repository_invitations/{id}`
   for the approved invitation only (expect HTTP 204). On timeout or
   5xx, re-list invitations before any further write: gone means
   accepted (no second PATCH); still pending means report uncertain and
   stop for human review. Permission read-back
   (`GET /repos/owner/project/collaborators/{verified-agent-login}/permission`,
   using the login verified by `GET /user`) is optional and only through
   access that is already authorized; if it is not already authorized,
   report verification as unavailable instead of broadening any token,
   and let the repository owner confirm in repository settings.
10. **Revoke and write down the revoke path.** Delete the invitation
    token once acceptance is done, unless the owner explicitly approved
    keeping it for a named recurring need with a short expiry and review
    date. Record where each switch is: delete the classic token and/or
    uninstall the GitHub App on the agent account, and remove the
    collaborator from the repository. Test that you know where each
    switch is before you need it in a hurry.

Broader-scope exception gate (applies at any step): a classic scope
broader than `repo:invite` is created only when a named task genuinely
requires it, with the exact reason recorded, explicit owner approval
naming the scope and task, a short expiry, and revocation immediately
after the task. It is never the default for invitation acceptance and
never justified by permission read-back alone.

## Optional full repository-access PAT setup

For Muse AI or another dedicated agent account, this recipe restores the
classic PAT route for broad repository operations when a selected-repo
GitHub App or fine-grained token cannot meet an explicitly approved need.
It is **optional**; it is not the default for repository work or
invitation acceptance.

### Scope selection

| Classic scope | When to use |
| --- | --- |
| `repo` | Broad repository access, including public/private code, branches, issues, PRs, reviews and related repository operations, within the account's existing rights. |
| `workflow` | Add only with separate approval to add or update Actions workflow files. |
| `public_repo` | Narrower alternative if only public repository work is needed; do not select it alongside the broader `repo` scope. |
| `repo:invite` | Separate invitation-only route above; no code access needed. |

Do not select every scope. Organization/account administration, repository
deletion, packages and unrelated privileges are outside this recipe.
A classic `repo` PAT is not restricted to a single selected repository:
it may reach every repository the account can access, subject to
organization policy. Runtime allow-lists are not a restriction on a
leaked token. Use a dedicated account with minimal memberships; prefer a
fine-grained PAT limited to selected repositories when supported and
a GitHub App for long-lived integrations. A PAT cannot grant additional
collaborator rights or bypass branch protection, rulesets or required
reviews.

### Set up the Muse AI connector

1. Sign in as the dedicated Muse AI/agent GitHub account, not the owner's
   personal account. Enable 2FA and grant only required repository access.
2. Navigate to **Settings → Developer settings → Personal access tokens →
   Tokens (classic) → Generate new token (classic)**:
   <https://github.com/settings/tokens/new>.
3. Record why the broad scope is needed and get explicit approval of
   the scope, repositories, tasks and expiry. Name the token for that
   job, select a short expiry (e.g. seven days for one-off work; up to
   30 days for an explicitly approved recurring period), select `repo`,
   and optionally `workflow` for separately approved workflow edits.
   Honour organization SSO and token restrictions.
4. Generate the token and submit it through the runtime's secure
   credential registration flow. If Muse AI does not offer a secure
   vault and transport-level injection, stop. This is illustrative
   connector metadata, not a guaranteed Muse AI configuration format:

```json
{
  "provider": "github-full-repository-pat",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.github.com"]
}
```

   Use a separate vault entry, `YOUR_GITHUB_REPO_PAT`. The runtime injects
   the token only into the Authorization Bearer header for the exact HTTPS
   API host; refuse redirects. Never paste the value into chat, source,
   prompts, persistent config, URLs, logs or shell arguments. If native
   Git-over-HTTPS is needed, configure a secure Git credential helper
   separately; never put the PAT into a Git remote URL.
5. Verify read-first: `GET /user` must identify the intended agent;
   `GET /repos/owner/project` must identify the exact approved repository
   and expected account permissions. Successful reads do not establish
   write access. Verify the first explicitly approved write on a test
   branch before relying on it.
6. Register repository-specific operations with an exact host, method,
   route, repository, and parameter allow-list, not an unrestricted
   authenticated request tool. Examples:

| Operation | GitHub REST route |
| --- | --- |
| Read repository/branch | `GET /repos/owner/project`, `GET /repos/owner/project/branches/{branch}` |
| Read a file | `GET /repos/owner/project/contents/{path}` |
| Create a branch from verified SHA | `POST /repos/owner/project/git/refs` |
| Create/update a file on approved branch | `PUT /repos/owner/project/contents/{path}` (include current blob SHA for updates) |
| Create issues/comments | `POST /repos/owner/project/issues`, `POST /repos/owner/project/issues/{number}/comments` |
| Open PRs/review PRs | `POST /repos/owner/project/pulls`, `POST /repos/owner/project/pulls/{number}/reviews` |

   Validate placeholders and use GitHub's documented request shapes.
   Require owner approval for the exact repository, action and branch
   or PR, including base/head for a new PR. Keep merge decisions with
   the maintainer, respect required reviews, and forbid direct protected
   branch pushes, force-pushes, destructive operations, collaboration
   changes, secrets or security settings in this connector.
   Invitation acceptance stays on the separate approved route above.
7. Log only action, repository, status and commit/PR reference, never
   Authorization headers or raw private responses. Stop on 401/403;
   reconcile uncertain writes before retrying. Revoke in GitHub token
   settings and disable the connector when the task or approved period
   ends. Renew only with explicit approval and a fresh expiry.

**Evidence status:** this optional recipe is documented, not independently
live-verified on Muse AI; the historical classic-`repo` invitation test
below establishes only that acceptance flow, not all repository operations.

References: [PAT management](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens),
[classic scopes](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps),
and [GitHub REST API](https://docs.github.com/en/rest).

## Sanitised example code

Invitation-acceptance helper sketch with a tight endpoint/method
allow-list. The vault wiring is **illustrative**: your runtime injects a
surrogate credential that it swaps for the real PAT (`YOUR_GITHUB_PAT`
in the vault) only on an approved request to `api.github.com`; adapt
`_attach_vault_credential_illustrative` to your runtime's credential
mechanism. The token value never appears in code, arguments, or logs.
There is deliberately no arbitrary method/path CLI mode: the only
command is `accept-invitation` with an explicit approved agent login,
repository, inviter, and maximum offered permission.

Hardening baked in: `GET /user` identity must exactly match the approved
agent login before any PATCH; the single matching invitation must match
the approved repository and inviter and offer a permission at or below
the approved maximum (and inside the approved set, if one is given);
invitation listing is paginated; redirects are refused; raw upstream
error bodies and private invitation payloads are never printed (errors
carry sanitized status and counts only); an uncertain acceptance
(timeout/5xx after PATCH) is reconciled by re-listing before any further
write, with no duplicate PATCH; permission read-back happens only when
the caller asserts it is already authorized, uses the login verified by
`GET /user`, and its failure is reported as verification unavailable —
never as a reason to broaden scope.

```python
#!/usr/bin/env python3
"""Accept one approved GitHub repository invitation, least-privilege.

Usage:
  github_invitation.py accept-invitation \
      --expected-agent agent-account \
      --repo owner/project \
      --inviter owner \
      --max-permission write \
      [--approved-permissions read,write] \
      [--allow-permission-readback]

The PAT (vault entry YOUR_GITHUB_PAT, classic scope repo:invite only)
is injected by the runtime vault as a Bearer surrogate for
api.github.com only. Vault wiring below is ILLUSTRATIVE: replace the
placeholder hook with your runtime's credential mechanism. The token
value never appears in this file, in arguments, or in logs.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

PERMISSION_RANK = {"read": 1, "triage": 2, "write": 3,
                   "maintain": 4, "admin": 5}
_LOGIN_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_INVITE_PATH_RE = re.compile(r"^/user/repository_invitations/([0-9]+)$")
_PERMISSION_PATH_RE = re.compile(
    r"^/repos/([^/]+)/([^/]+)/collaborators/([^/]+)/permission$")


class HelperError(RuntimeError):
    """Sanitized helper failure (status/counts only, no raw payloads)."""


class UncertainAcceptanceError(HelperError):
    """PATCH outcome unknown and reconciliation could not confirm it."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never follow a redirect carrying credentials anywhere.
        raise HelperError(f"redirect refused: HTTP {code}")


def _validate_endpoint(method, path, allow_permission_readback=False):
    """Tight allow-list. Anything else is refused before any request."""
    method = method.upper()
    parsed = urllib.parse.urlsplit(path)
    if parsed.scheme or parsed.netloc or parsed.fragment:
        raise HelperError("endpoint not allow-listed")
    route, query = parsed.path, urllib.parse.parse_qs(
        parsed.query, keep_blank_values=True)
    if method == "GET" and route == "/user" and not query:
        return method, path
    if method == "GET" and route == "/user/repository_invitations":
        if set(query) <= {"per_page", "page"} and all(
                len(v) == 1 and v[0].isdigit() for v in query.values()):
            per_page = int(query.get("per_page", ["100"])[0])
            page = int(query.get("page", ["1"])[0])
            if 1 <= per_page <= 100 and page >= 1:
                return method, path
        raise HelperError("endpoint not allow-listed")
    if method == "PATCH" and _INVITE_PATH_RE.match(route) and not query:
        return method, path
    if allow_permission_readback and method == "GET" and not query:
        match = _PERMISSION_PATH_RE.match(route)
        if match and _LOGIN_RE.match(match.group(1)) \
                and _LOGIN_RE.match(match.group(3)) \
                and re.match(r"^[A-Za-z0-9_.-]+$", match.group(2)):
            return method, path
    raise HelperError("endpoint not allow-listed")


def _attach_vault_credential_illustrative(req):
    """ILLUSTRATIVE vault hook — replace with your runtime's mechanism.

    Your runtime should attach the stored PAT (vault entry
    YOUR_GITHUB_PAT) as a surrogate it exchanges server-side, for
    api.github.com only. Until wired, this refuses rather than sending
    an unauthenticated or hand-pasted credential.
    """
    raise HelperError(
        "illustrative vault wiring not configured; wire your runtime's "
        "surrogate injection for api.github.com first")


def github_request(method, path, body=None, transport=None,
                   allow_permission_readback=False):
    """One allow-listed GitHub API call.

    Returns (status, parsed_json_or_None). Raw upstream error bodies
    are discarded unread. `transport` is injectable for fake-transport
    tests; it receives only allow-listed (method, path, None) calls.
    """
    if body is not None:
        raise HelperError("request bodies are not allow-listed")
    method, path = _validate_endpoint(method, path,
                                      allow_permission_readback)
    if transport is not None:
        status, payload = transport(method, path, None)
        if not isinstance(status, int) or isinstance(status, bool):
            raise HelperError("transport returned a non-integer status")
        if 300 <= status < 400:
            raise HelperError(f"redirect refused: HTTP {status}")
        return status, payload
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28",
                 "User-Agent": "github-invitation-helper"},
        method=method)
    _attach_vault_credential_illustrative(req)
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(req, timeout=30) as response:
            raw = response.read()
            status = response.status
    except urllib.error.HTTPError as error:
        error.close()  # body deliberately discarded, never printed
        return error.code, None
    except HelperError:
        raise
    except (urllib.error.URLError, TimeoutError, OSError):
        raise ConnectionError(
            "transport failed; outcome may be uncertain") from None
    if not raw:
        return status, None
    try:
        return status, json.loads(raw)
    except ValueError:
        raise HelperError(
            f"unparseable response body: HTTP {status}") from None


def _list_invitations(transport, per_page):
    """All pending invitations, following per_page/page pagination."""
    invitations, page = [], 1
    while True:
        if page > 100:
            raise HelperError(
                "invitation pagination limit exceeded; "
                f"count={len(invitations)}")
        status, payload = github_request(
            "GET",
            f"/user/repository_invitations?per_page={per_page}&page={page}",
            transport=transport)
        if status != 200 or not isinstance(payload, list) \
                or not all(isinstance(item, dict) for item in payload):
            raise HelperError(
                f"listing invitations failed: HTTP {status}; count=0")
        invitations.extend(payload)
        if len(payload) < per_page:
            return invitations
        page += 1


def accept_invitation(expected_agent_login, expected_full_name,
                      expected_inviter_login, max_permission,
                      approved_permissions=None, transport=None,
                      allow_permission_readback=False, per_page=100):
    """Accept ONLY the one invitation matching the full approval.

    Approval = exact agent login, exact repository full_name, exact
    inviter login, and a maximum offered permission (plus an optional
    approved-permission set). Any mismatch refuses with zero PATCH
    sent. Returns a sanitized result dict; never returns or prints raw
    invitation payloads.
    """
    if not _LOGIN_RE.match(expected_agent_login or "") \
            or not _LOGIN_RE.match(expected_inviter_login or "") \
            or not _REPO_RE.match(expected_full_name or ""):
        raise HelperError("approved agent, inviter, or repository "
                          "is malformed; no invitation accepted")
    if max_permission not in PERMISSION_RANK:
        raise HelperError("approved maximum permission is not a known "
                          "permission; no invitation accepted")
    approved = None
    if approved_permissions is not None:
        approved = set(approved_permissions)
        if not approved or not approved <= set(PERMISSION_RANK) \
                or any(PERMISSION_RANK[p] > PERMISSION_RANK[max_permission]
                       for p in approved):
            raise HelperError("approved permission set is empty, unknown, "
                              "or above the maximum; "
                              "no invitation accepted")
    if not isinstance(per_page, int) or isinstance(per_page, bool) \
            or not 1 <= per_page <= 100:
        raise HelperError("per_page out of range; no invitation accepted")

    # 1. Identity first: the token must belong to the approved agent.
    status, user = github_request("GET", "/user", transport=transport)
    if status != 200 or not isinstance(user, dict):
        raise HelperError(f"identity check failed: HTTP {status}")
    verified_login = user.get("login")
    if verified_login != expected_agent_login:
        raise HelperError("token identity does not match the approved "
                          "agent account; no invitation accepted")

    # 2. Exactly one invitation for the approved repository.
    invitations = _list_invitations(transport, per_page)
    candidates = [
        item for item in invitations
        if isinstance(item.get("repository"), dict)
        and item["repository"].get("full_name") == expected_full_name]
    if len(candidates) != 1:
        raise HelperError(
            "expected exactly one invitation for the approved "
            f"repository; found count={len(candidates)}; "
            "no invitation accepted")
    invitation = candidates[0]

    # 3. Inviter, invitee, expiry, and offered permission must match.
    inviter = invitation.get("inviter")
    if not isinstance(inviter, dict) \
            or inviter.get("login") != expected_inviter_login:
        raise HelperError("inviter does not match the approved inviter; "
                          "no invitation accepted")
    invitee = invitation.get("invitee")
    if isinstance(invitee, dict) \
            and invitee.get("login") != verified_login:
        raise HelperError("invitee does not match the verified agent "
                          "account; no invitation accepted")
    if invitation.get("expired") is True:
        raise HelperError("invitation is expired; "
                          "no invitation accepted")
    offered = invitation.get("permissions")
    if offered not in PERMISSION_RANK \
            or PERMISSION_RANK[offered] > PERMISSION_RANK[max_permission] \
            or (approved is not None and offered not in approved):
        raise HelperError("offered permission is outside the approved "
                          "maximum/set; no invitation accepted")
    invitation_id = invitation.get("id")
    if not isinstance(invitation_id, int) \
            or isinstance(invitation_id, bool) or invitation_id <= 0:
        raise HelperError("invitation id is malformed; "
                          "no invitation accepted")

    # 4. The single PATCH. Uncertain outcomes reconcile, never retry.
    reconciled = False
    try:
        status, _ = github_request(
            "PATCH", f"/user/repository_invitations/{invitation_id}",
            transport=transport)
    except Exception:
        status = None  # timeout/redirect/transport error: uncertain
    if status is not None and status < 500 and status != 204:
        raise HelperError(f"acceptance refused: HTTP {status}; "
                          "no retry sent")
    if status != 204:
        try:
            remaining = _list_invitations(transport, per_page)
        except Exception:
            raise UncertainAcceptanceError(
                "acceptance outcome uncertain and re-listing failed; "
                "no second PATCH sent") from None
        still_pending = [item for item in remaining
                         if item.get("id") == invitation_id]
        if still_pending:
            raise UncertainAcceptanceError(
                "acceptance outcome uncertain; invitation still "
                f"pending count={len(still_pending)}; no second PATCH "
                "sent; human review required")
        reconciled = True  # invitation gone: the PATCH landed

    result = {"status": "accepted",
              "repository": expected_full_name,
              "offered_permission": offered,
              "permission_readback": None,
              "verification": "unavailable-not-authorized",
              "reconciled_after_uncertain_response": reconciled}

    # 5. Optional read-back, only if already authorized. Uses the
    #    login verified by GET /user. Failure never broadens scope.
    if allow_permission_readback:
        owner, repo = expected_full_name.split("/", 1)
        try:
            status, permission = github_request(
                "GET",
                f"/repos/{owner}/{repo}/collaborators/"
                f"{verified_login}/permission",
                transport=transport, allow_permission_readback=True)
        except Exception:
            status, permission = None, None
        if status == 200 and isinstance(permission, dict) \
                and permission.get("permission") in PERMISSION_RANK:
            result["permission_readback"] = permission["permission"]
            result["verification"] = "read-back"
        else:
            result["verification"] = "unavailable"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Accept one approved repository invitation.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    accept = subparsers.add_parser("accept-invitation")
    accept.add_argument("--expected-agent", required=True)
    accept.add_argument("--repo", required=True)
    accept.add_argument("--inviter", required=True)
    accept.add_argument("--max-permission", required=True,
                        choices=sorted(PERMISSION_RANK))
    accept.add_argument("--approved-permissions", default=None,
                        help="comma-separated approved set, "
                             "e.g. read,write")
    accept.add_argument("--allow-permission-readback",
                        action="store_true",
                        help="only if read-back is already authorized")
    args = parser.parse_args(argv)
    approved = (args.approved_permissions.split(",")
                if args.approved_permissions else None)
    try:
        result = accept_invitation(
            args.expected_agent, args.repo, args.inviter,
            args.max_permission, approved_permissions=approved,
            allow_permission_readback=args.allow_permission_readback)
    except HelperError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

Mock regressions with a fake transport (no network, no token, no real
invitation touched). These are **mock-verified only** — they prove the
helper's refusal/reconciliation logic, not live GitHub behaviour. Run
them with the helper above in scope (imported as a module):

```python
# test_github_invitation_mocks.py — helper above in scope.
AGENT = "verified-agent"      # differs from the doc placeholder on
REPO = "owner/project"        # purpose: read-back must use the login
INVITER = "owner"             # verified by GET /user, not a hard-code.


def invitation(inv_id=111, repo=REPO, inviter=INVITER,
               permission="write"):
    return {"id": inv_id, "permissions": permission, "expired": False,
            "repository": {"full_name": repo},
            "inviter": {"login": inviter},
            "invitee": {"login": AGENT}}


def make_transport(*, identity=AGENT, pages=None, identity_status=200,
                   list_status=200, patch_status=204, patch_error=None,
                   after_patch_pages=None):
    calls, state = [], {"patched": False}
    if pages is None:
        pages = [[invitation()]]

    def transport(method, path, body=None):
        calls.append((method, path))
        if (method, path) == ("GET", "/user"):
            if identity_status != 200:
                return identity_status, {"message": "raw-body-marker"}
            return 200, {"login": identity}
        if method == "GET" and path.startswith(
                "/user/repository_invitations?"):
            if list_status != 200:
                return list_status, {"message": "raw-body-marker"}
            page = int(path.rsplit("page=", 1)[1])
            source = (after_patch_pages
                      if state["patched"]
                      and after_patch_pages is not None else pages)
            return 200, source[page - 1] if page <= len(source) else []
        if method == "PATCH":
            state["patched"] = True
            if patch_error is not None:
                raise patch_error
            return patch_status, None
        if method == "GET" and path.endswith("/permission"):
            return 200, {"permission": "write"}
        raise AssertionError(f"unexpected call {method} {path}")

    transport.calls = calls
    return transport


def patches(transport):
    return [call for call in transport.calls if call[0] == "PATCH"]


def expect_refusal(transport, **kwargs):
    try:
        accept_invitation(AGENT, REPO, INVITER, "write",
                          transport=transport, **kwargs)
    except HelperError as error:
        assert "raw-body-marker" not in str(error)  # no raw bodies
        return error
    raise AssertionError("should have refused")


# Wrong token identity: refused before listing, zero PATCH.
t = make_transport(identity="someone-else")
expect_refusal(t)
assert patches(t) == [] and len(t.calls) == 1

# Unexpected offered permission (admin, then maintain, above the
# approved maximum of write): refused, zero PATCH.
for offered in ("admin", "maintain"):
    t = make_transport(pages=[[invitation(permission=offered)]])
    expect_refusal(t)
    assert patches(t) == []

# Offered permission outside an explicit approved set: zero PATCH.
t = make_transport(pages=[[invitation(permission="triage")]])
expect_refusal(t, approved_permissions={"read", "write"})
assert patches(t) == []

# Unexpected inviter: refused, zero PATCH.
t = make_transport(pages=[[invitation(inviter="someone-else")]])
expect_refusal(t)
assert patches(t) == []

# No matching invitation: refused, zero PATCH.
t = make_transport(pages=[[invitation(repo="someone-else/other")]])
expect_refusal(t)
assert patches(t) == []

# Redirect while listing: refused, never followed, zero PATCH.
t = make_transport(list_status=302)
expect_refusal(t)
assert patches(t) == []

# 403 on identity and on listing: refused, zero PATCH, and the raw
# upstream body marker never reaches the error message.
for kwargs in ({"identity_status": 403}, {"list_status": 403}):
    t = make_transport(**kwargs)
    expect_refusal(t)
    assert patches(t) == []

# Exact approved invitation: exactly one PATCH, and the authorized
# read-back URL carries the verified login, not a hard-coded handle.
t = make_transport()
result = accept_invitation(AGENT, REPO, INVITER, "write",
                           transport=t,
                           allow_permission_readback=True)
assert patches(t) == [("PATCH", "/user/repository_invitations/111")]
assert ("GET", f"/repos/owner/project/collaborators/{AGENT}/permission") \
    in t.calls
assert result["status"] == "accepted"
assert result["permission_readback"] == "write"
assert result["verification"] == "read-back"

# Default: no read-back attempted, verification reported unavailable
# rather than broadening scope to obtain it.
t = make_transport()
result = accept_invitation(AGENT, REPO, INVITER, "write", transport=t)
assert patches(t) == [("PATCH", "/user/repository_invitations/111")]
assert not any(path.endswith("/permission") for _, path in t.calls)
assert result["verification"] == "unavailable-not-authorized"

# Pagination: the approved invitation is on page 2 and is found.
t = make_transport(pages=[[invitation(222, repo="someone-else/other")],
                          [invitation()], []])
result = accept_invitation(AGENT, REPO, INVITER, "write",
                           transport=t, per_page=1)
assert any("page=2" in path for _, path in t.calls)
assert patches(t) == [("PATCH", "/user/repository_invitations/111")]

# Uncertain acceptance, invitation gone on re-list: success by
# reconciliation, exactly one PATCH, no duplicate write.
t = make_transport(patch_error=TimeoutError("simulated timeout"),
                   after_patch_pages=[[]])
result = accept_invitation(AGENT, REPO, INVITER, "write", transport=t)
assert result["status"] == "accepted"
assert result["reconciled_after_uncertain_response"] is True
assert len(patches(t)) == 1

# Uncertain acceptance, invitation still pending after a 5xx:
# reported uncertain, still exactly one PATCH, no blind retry.
t = make_transport(patch_status=502,
                   after_patch_pages=[[invitation()]])
error = expect_refusal(t)
assert isinstance(error, UncertainAcceptanceError)
assert len(patches(t)) == 1

# Allow-list: arbitrary methods/paths and unauthorized read-back are
# refused before the transport is ever called.
t = make_transport()
for method, path in [("DELETE", "/user"),
                     ("GET", "/repos/owner/project"),
                     ("POST", "/user/repository_invitations/111"),
                     ("GET", "/repos/owner/project/collaborators/"
                             "verified-agent/permission")]:
    try:
        github_request(method, path, transport=t)
        raise AssertionError(f"should have refused {method} {path}")
    except HelperError:
        pass
assert t.calls == []

# No token material ever reaches a call log line.
assert all("YOUR_GITHUB_PAT" not in f"{m} {p}" for m, p in t.calls)
print("mock regressions passed")
```

## Permissions, external services, side effects, expected costs

- **Permissions:** OAuth authorization for the agent account; a GitHub
  App installation scoped to selected repositories; optionally
  collaborator access (at the permission the owner offered and the human
  approved) granted by a repository owner; and, only for automated
  invitation acceptance, a short-lived classic PAT with only the
  `repo:invite` scope on the agent account. Fork + pull request needs
  no upstream collaborator permission. A broader classic scope appears
  only through the exception gate above (exact reason, explicit owner
  approval, short expiry, revoke after the task). The optional full
  repository-access route uses classic `repo` with `workflow` only for
  separately approved workflow edits, using a dedicated agent account.
- **External services:** GitHub only (web, REST API at `api.github.com`,
  and the GitHub MCP/App integration). No other processor sees the token
  if the vault design is followed.
- **Side effects:** real and public by default — forks, branches,
  commits, pull requests, comments, and collaborator acceptance all
  happen under the agent account's name and are visible to repository
  owners. Treat every write as publishing.
- **Expected costs:** no direct API cost on a free GitHub account for
  this usage. Browser acceptance costs no token maintenance at all. The
  real costs are maintenance and risk review: token expiry/rotation for
  any token you do create, reviewing what the agent pushed, and the
  owner's time creating the account and doing any one-time browser fork
  or acceptance. Narrow, short-lived, promptly revoked tokens keep that
  cost — and the blast radius — small.

## Example inputs and outputs

Input: "contribute these plug-in docs to `owner/project`".
Output: branch created on the agent account's fork, files pushed, pull
request opened against upstream `main`, PR link reported; a later review
round is fixed by pushing new commits to the same branch. No upstream
collaborator access was requested or needed.

Input: "I invited your account as a collaborator, accept it" (simple
one-off).
Output: the human owner accepts once in the browser as the agent
account; no token is created. The agent reports acceptance as
owner-confirmed, with permission read-back only if an already-authorized
read exists.

Input: "accept the invitation to `owner/project` from `owner`, at most
write, using the vault token".
Output: `GET /user` confirms exactly the agent account, the paginated
invitation list shows the single matching invitation from the approved
inviter offering `write`, one `PATCH` returns 204, and the result
reports `accepted` with verification `read-back` (if already authorized)
or `unavailable-not-authorized` (if not) — never a scope broadening to
obtain read-back. The invitation token is then revoked.

Input: an invitation to `owner/project` offering `admin` when at most
`write` was approved.
Output: refusal with zero PATCH sent; the owner is told the offered
permission is outside the approved maximum and decides whether to
re-issue the invitation at `write` or approve a new maximum explicitly.

Input: "fork `owner/project` with the app integration", in a
connector/installation configuration where the fork call returns 403.
Output: honest report scoped to that configuration (403 in this tested
setup; GitHub's REST documentation permits App-authenticated forks with
the required installations and permissions), plus the one-time
browser-fork workaround — not a retry loop, not a universal claim about
GitHub Apps, and not a claim that it worked.

## Limitations

- In the tested connector/installation configuration, forking through
  the integration returned 403, as did branching or pushing on
  repositories the app was not installed on. GitHub's REST forks
  documentation permits App-authenticated fork creation with the
  required installations and permissions, so check your own connector
  and installation before assuming either outcome; the browser-fork
  workaround covers configurations where the call is refused. Either
  way, fork + pull request never requires upstream collaborator write.
- In the tested connector configuration, the MCP/app route exposed no
  tool to list or accept collaborator invitations. Check your
  connector's tool list; where no such tool exists, acceptance is a
  user-level action done by human browser acceptance (preferred for
  one-offs) or the verified `repo:invite` token route.
- In the tested configuration, a fine-grained PAT with Administration
  read and write could list invitations but its acceptance call
  returned 403. Do not assume a fine-grained token accepts an
  outside-collaborator invitation in your configuration without
  verifying; and do not answer that 403 by jumping to a broad token —
  browser acceptance or verified `repo:invite` come first.
- `repo:invite` is documented as invitation-specific (accept/decline
  repository invitations without access to the code), but it was not
  live-verified in the author's tested sequence. Verify it read-first
  in your runtime and use it only if the narrower scope works there.
- Any broader classic scope is broad by design: it reaches far beyond
  invitation acceptance. That is why it is exception-gated (exact
  reason, explicit owner approval, short expiry, revoke after the task)
  and never the default, never kept indefinitely, and never created for
  permission read-back alone. Any renewal for recurring repository work
  requires explicit approval and a fresh expiry.
- The agent account is still a real account under GitHub's terms: the
  human owner is responsible for what it does, for keeping its email,
  password, and 2FA secure, and for not using it to evade bans, rate
  limits, or review requirements on any repository.
- Token expiry will eventually break any token route with 401s. That is
  a feature; rotate deliberately through the secure link, never by
  pasting a fresh token into chat — and prefer deleting the invitation
  token after acceptance over rotating it.

## Official documentation

- Repository invitations REST endpoints (list/accept invitations for the
  authenticated user): <https://docs.github.com/en/rest/collaborators/invitations>
- Forks REST endpoints (App-authenticated fork creation with the
  required installations and permissions):
  <https://docs.github.com/en/rest/repos/forks>
- OAuth/classic scopes, including the invitation-specific `repo:invite`
  scope: <https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps>

## How it was tested

Evidence status, labelled precisely:

- **Live-verified on 2026-12-17, in the author's tested configuration**
  (one runtime, one GitHub MCP/App connector and installation, one
  dedicated agent account): the account, OAuth/app, fork-workaround,
  pull-request, and invitation-acceptance sequence below.
- **Documented, not live-verified here:** the narrower `repo:invite`
  scope as the automated-acceptance credential, and App-authenticated
  forking in configurations whose installations/permissions support it.
  Verify both in your runtime before relying on them.
- **Documented, not live-verified:** the optional full repository-access
  PAT setup for Muse AI; the historic test covers invitation acceptance
  only, not all repository operations.
- **Mock-verified only:** the hardened helper and its regressions in
  this file (fake transport; no network, no token, no real invitation).
  The helper is a sanitised generalisation with illustrative vault
  wiring; wire it to your own vault and re-verify with `GET /user`
  before relying on it. Mock passes are not live verification.

Live sequence, scoped to that tested configuration:

- Dedicated agent account created and connected to the runtime by OAuth;
  identity read back as the agent account, separate from the owner's
  personal account.
- GitHub App installed on the agent account with repositories selected.
  In that connector/installation configuration, forking via the
  integration returned 403 "Resource not accessible by integration", as
  did branching on a repository the app was not installed on. This is a
  limitation of that tested configuration; GitHub's REST documentation
  permits App-authenticated forks with the required installations and
  permissions.
- Workaround verified end to end in that configuration: human forked the
  target repository in the browser as the agent account, app selected on
  the fork, then the agent created a branch, pushed files, and opened a
  pull request to upstream — with no upstream collaborator write access
  involved; a review round was addressed by pushing to the same branch.
- Separately, the repository owner invited the agent account as
  collaborator (write). The tested MCP/app route offered no
  invitation-accept tool.
- Fine-grained PAT (Administration read and write among its permissions),
  stored in the vault as Bearer for `api.github.com`: `GET /user` and
  `GET /user/repository_invitations` worked, but
  `PATCH /user/repository_invitations/{id}` returned 403 "Resource not
  accessible by personal access token" in that configuration.
- A classic PAT with the broad `repo` scope (broader than `repo:invite`)
  then replaced it in the vault for that one acceptance: `GET /user` confirmed the agent
  account, the invitation list showed the expected repository with
  write permission, `PATCH /user/repository_invitations/{id}` returned
  204, and the collaborator permission read back as `write`. That
  historical sequence proves the endpoint flow in that configuration; it
  is **not** this plug-in's recommendation. The least-privilege default
  is browser acceptance for one-offs, or a short-lived `repo:invite`
  token verified in your runtime, with any broader scope exception-gated
  as described above.
- Mock regressions in this file (wrong identity, unexpected offered
  permission, unexpected inviter, no matching invitation, redirect, and
  403 all refusing with zero PATCH; exact approved invitation sending
  exactly one PATCH with verified-login read-back; pagination finding
  the match on page 2; uncertain acceptance reconciled without a
  duplicate PATCH whether the invitation is gone or still pending;
  allow-list refusals; no raw bodies or token material in errors/logs)
  pass with a fake transport and spend no API calls.
