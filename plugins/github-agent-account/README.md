# GitHub Agent Account

## Name and purpose

**github-agent-account** — give your AI agent its **own dedicated GitHub
account** (not your personal account) and full working access to it, so the
agent can fork, branch, push, open pull requests, review, and accept
collaborator invitations as itself. Contributions are attributed to the
agent, your personal account stays out of the blast radius, and access can
be revoked without touching your own credentials.

Two routes work together, because neither covers everything alone:

1. **OAuth + GitHub App (MCP route)** for everyday repository work:
   branches, file pushes, pull requests, comments, reviews on repositories
   the app is installed on.
2. **A personal access token (PAT) in a secure vault** for user-level
   actions the app route cannot do — above all accepting a collaborator
   invitation. As verified below, this needs a **classic** PAT; a
   fine-grained PAT cannot do it.

## Supported agent / platform and prerequisites

- An agent runtime that supports OAuth-connected GitHub access (a GitHub
  MCP connector and/or a GitHub App installation flow) **and** a secure
  credential vault / custom-connector mechanism for an API key sent as a
  Bearer header to `api.github.com` only.
- A human owner willing to create and control the agent's GitHub account
  (email, password, and 2FA stay with the human; the agent never sees or
  types them).
- For contributions to someone else's repository: either a fork under the
  agent account, or a collaborator invitation from the repository owner.
- Write actions should sit behind the runtime's approval cards. Reads can
  be free; pushes, PR creation, merges, and invitation acceptance are
  changes and should be approved as such.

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
- Know the verified limits of the app integration: it CANNOT fork a
  repository (403 "Resource not accessible by integration") and cannot
  create branches on repositories it is not installed on. Do not retry
  those calls unchanged and do not claim a fork happened.
- Fork workaround: I fork the target repository once in the browser
  while logged in as the agent account, then install/select the app on
  the fork. After that you create branches on the fork, push files, and
  open pull requests to the upstream repository yourself.
- There is no invitation-accept tool on the MCP/app route. Do not
  promise to accept a collaborator invitation through it.

ROUTE 2 — CLASSIC PAT IN THE VAULT (user-level actions)
- For user-level actions (accepting collaborator invitations, reading my
  permission on a repository), use a classic personal access token with
  the "repo" scope, created on the agent account, stored in the secure
  vault as a Bearer credential for api.github.com only. I submit it
  through the secure link; you never see, print, or log the value.
- Do NOT use a fine-grained PAT for invitation acceptance: verified
  403 "Resource not accessible by personal access token" even with
  Administration read and write, because a fine-grained token cannot
  write to another owner's repository as an outside collaborator.
- Helper rules: inject the vault credential as a surrogate/Bearer
  header, call only https://api.github.com, keep redirects disabled on
  authenticated requests, never put the token in files, arguments,
  environment variables, or logs.
- Verify before acting: GET /user must return the agent account, then
  GET /user/repository_invitations to see pending invitations. Accept
  only an invitation whose repository full_name exactly matches the one
  I named, via PATCH /user/repository_invitations/{id}, then read the
  collaborator permission back to confirm.

SECURITY AND DISCIPLINE
- Least scope, honestly: classic "repo" scope is broad — that is the
  trade-off that makes outside-collaborator actions work. Contain it
  with the dedicated account (only repositories the agent should touch),
  a token expiry, and a known revoke path (agent account settings ->
  Developer settings -> Tokens). Prefer fine-grained tokens or the app
  route wherever they actually work.
- Read first, dry-run where possible, and get approval for writes.
- On 401/403 stop and check: did the request carry the credential, is
  the host api.github.com, do the token type and scopes cover this
  endpoint? Never retry a refused call unchanged, and never route
  around a refusal through another account or the browser to perform
  the same blocked action without my say-so.
- After an uncertain write (timeout, lost response), read the current
  state and reconcile before retrying: the first request may have
  completed. Accepting an invitation twice or opening duplicate PRs is
  a bug, not persistence.
- Report exactly what was verified (account, repository, permission)
  and label anything untested as untested.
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
4. **Fork once, by hand, when contributing upstream.** The app integration
   cannot fork (verified 403). Logged in as the agent account in the
   browser, fork `owner/project`, then install/select the app on the
   fork. From there the agent creates a descriptive branch on the fork,
   pushes files, and opens the pull request to upstream itself.
5. **Optional collaborator route.** If the owner of `owner/project`
   invites `agent-account` as a collaborator, the invitation must be
   accepted as the agent account. The MCP/app route has no accept tool,
   so use the PAT route below (or accept once in the browser).
6. **Create the classic PAT on the agent account**: Settings → Developer
   settings → Tokens (classic) → Generate new token, scope **`repo`**
   only, with an expiry. Do not create a fine-grained token for this job;
   it is verified not to work for accepting another owner's invitation.
7. **Store the PAT in the secure vault**, never in chat. Register it as a
   custom connector / API credential: Bearer header, host
   `api.github.com` only. Connector registration shape:

```json
{
  "provider": "github-pat",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.github.com"]
}
```

8. **Verify the PAT route read-first**: `GET /user` returns the agent
   account; `GET /user/repository_invitations` lists pending invitations
   with their repository `full_name` and granted `permissions`.
9. **Accept and confirm**: `PATCH /user/repository_invitations/{id}` for
   the exact repository named by the owner (expect HTTP 204), then read
   `GET /repos/owner/project/collaborators/agent-account/permission` and
   confirm the expected permission (for example `write`).
10. **Write down the revoke path** where the owner will find it: delete
    the classic token and/or uninstall the GitHub App on the agent
    account, and remove the collaborator from the repository. Test that
    you know where each switch is before you need it in a hurry.

## Sanitised example code

Generic helper sketch. The vault injects a surrogate credential that the
runtime swaps for the real PAT only on an approved request to
`api.github.com`; adapt `add_surrogate_to_request` to your runtime's
credential mechanism. The token value never appears in code, arguments,
or logs. Placeholders only — this exact file is illustrative until you
wire it to your vault and verify with `GET /user`.

```python
#!/usr/bin/env python3
"""GitHub REST helper for the agent account (classic PAT in the vault).

Usage: github_pat.py <METHOD> <path> [json-body]
  github_pat.py GET /user
  github_pat.py GET /user/repository_invitations
  github_pat.py PATCH /user/repository_invitations/12345
The credential is injected as a Bearer surrogate; never printed.
"""
import json, sys, urllib.error, urllib.request

# Your runtime's vault hook: attach the stored PAT (as a surrogate the
# runtime exchanges server-side) to this request, for this host only.
# from your_runtime.credentials import add_surrogate_to_request

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        # Never follow a redirect carrying credentials to another host.
        raise RuntimeError("redirect refused, verify the endpoint")

def github_request(method, path, body=None, transport=None):
    """One GitHub API call. Returns (status, parsed_json_or_None).
    `transport` is injectable so tests can fake the network."""
    if not path.startswith("/"):
        path = "/" + path
    if transport is not None:
        return transport(method, path, body)
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "agent-account-helper"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request("https://api.github.com" + path,
                                 data=data, headers=headers,
                                 method=method.upper())
    # Placeholder: replace with your vault's surrogate injection, e.g.
    # add_surrogate_to_request(req, "custom.github-pat",
    #                          allowed_hosts=["api.github.com"])
    raise RuntimeError("wire up vault surrogate injection first "
                       "(see docstring); token is YOUR_GITHUB_PAT in "
                       "the vault, never in this file")
    # with urllib.request.build_opener(NoRedirect()).open(
    #         req, timeout=30) as r:
    #     raw = r.read()
    #     return r.status, (json.loads(raw) if raw else None)

def accept_invitation(expected_full_name, transport=None):
    """Accept ONLY the pending invitation for exactly this repository.
    Returns the confirmed permission string. Refuses (no PATCH sent) if
    there is no exact match — never accept invitations blindly."""
    status, invitations = github_request(
        "GET", "/user/repository_invitations", transport=transport)
    if status != 200 or not isinstance(invitations, list):
        raise RuntimeError(f"listing invitations failed: HTTP {status}")
    match = [i for i in invitations
             if i.get("repository", {}).get("full_name")
             == expected_full_name]
    if len(match) != 1:
        raise RuntimeError(
            f"expected exactly one invitation for "
            f"{expected_full_name}, found {len(match)}; not accepting")
    inv_id = match[0]["id"]
    status, _ = github_request(
        "PATCH", f"/user/repository_invitations/{inv_id}",
        transport=transport)
    if status != 204:
        raise RuntimeError(f"accept failed: HTTP {status}")
    owner, repo = expected_full_name.split("/", 1)
    status, perm = github_request(
        "GET",
        f"/repos/{owner}/{repo}/collaborators/agent-account/permission",
        transport=transport)
    if status != 200:
        raise RuntimeError(f"permission read-back failed: HTTP {status}")
    return perm.get("permission")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__); raise SystemExit(2)
    body = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
    try:
        status, payload = github_request(sys.argv[1], sys.argv[2], body)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code)
        print(e.read()[:3000].decode(errors="replace"))
        raise SystemExit(1)
    print("HTTP", status)
    if payload is not None:
        print(json.dumps(payload, indent=1)[:8000])
```

Mock/dry-run tests (fake transport; no network, no token, no real
invitation touched):

```python
# test_github_agent_account_mocks.py — helper above in scope.
calls, logs = [], []

def fake_transport(method, path, body=None):
    calls.append((method, path))
    logs.append(f"{method} {path}")          # what a log would contain
    if path == "/user/repository_invitations" and method == "GET":
        return 200, [
            {"id": 111, "permissions": "write",
             "repository": {"full_name": "owner/project"}},
            {"id": 222, "permissions": "admin",
             "repository": {"full_name": "someone-else/other"}},
        ]
    if path == "/user/repository_invitations/111" and method == "PATCH":
        return 204, None
    if path.endswith("/collaborators/agent-account/permission"):
        return 200, {"permission": "write"}
    raise AssertionError(f"unexpected call {method} {path}")

# Exact match only: accepts owner/project, never the other invitation.
assert accept_invitation("owner/project",
                         transport=fake_transport) == "write"
assert ("PATCH", "/user/repository_invitations/111") in calls
assert ("PATCH", "/user/repository_invitations/222") not in calls

# No exact match: refuses and sends no PATCH at all.
calls.clear()
try:
    accept_invitation("owner/missing", transport=fake_transport)
    raise AssertionError("should have refused")
except RuntimeError:
    pass
assert not any(m == "PATCH" for m, _ in calls)

# No token material ever reaches a log line.
assert all("YOUR_GITHUB_PAT" not in line and "ghp_" not in line
           and "github_pat_" not in line for line in logs)
print("mock tests passed")
```

## Permissions, external services, side effects, expected costs

- **Permissions:** OAuth authorization for the agent account; a GitHub App
  installation scoped to selected repositories; optionally collaborator
  (write) access granted by a repository owner; a classic PAT with `repo`
  scope on the agent account for user-level actions.
- **External services:** GitHub only (web, REST API at `api.github.com`,
  and the GitHub MCP/App integration). No other processor sees the token
  if the vault design is followed.
- **Side effects:** real and public by default — forks, branches, commits,
  pull requests, comments, and collaborator acceptance all happen under
  the agent account's name and are visible to repository owners. Treat
  every write as publishing.
- **Expected costs:** no direct API cost on a free GitHub account for this
  usage. The real costs are maintenance: token expiry/rotation, reviewing
  what the agent pushed, and the owner's time creating the account and
  doing the one-time browser fork.

## Example inputs and outputs

Input: "contribute these plug-in docs to `owner/project`".
Output: branch created on the agent account's fork, files pushed, pull
request opened against upstream `main`, PR link reported; a later review
round is fixed by pushing new commits to the same branch.

Input: "I invited your account as a collaborator, accept it".
Output: `GET /user` confirms the agent account, the pending invitation
for exactly `owner/project` is accepted (HTTP 204), and the permission
read-back reports `write`.

Input: "fork `owner/project` with the app integration".
Output: honest refusal with the verified reason (403, the integration
cannot fork) plus the one-time browser-fork workaround — not a retry
loop and not a claim that it worked.

## Limitations

- The GitHub App integration cannot fork, and cannot branch or push on
  repositories it is not installed on (verified 403). The human does the
  first fork in the browser; after the app is selected on the fork, the
  agent works unaided.
- The MCP/app route has no tool to list or accept collaborator
  invitations. That is a user-level action and needs the PAT route (or a
  human click in the browser as the agent account).
- A fine-grained PAT cannot accept an invitation to another owner's
  repository, even with Administration read and write (verified 403).
  Fine-grained tokens cannot write to another owner's repository as an
  outside collaborator. Use a classic PAT with `repo` scope for this, or
  accept in the browser.
- Classic `repo` scope is broad: it reaches every repository the agent
  account can access, including private ones it is invited to. The
  dedicated account, short expiry, selected app repositories, approval
  cards, and a rehearsed revoke path are the containment. Prefer the app
  route or fine-grained tokens wherever they genuinely work.
- The agent account is still a real account under GitHub's terms: the
  human owner is responsible for what it does, for keeping its email,
  password, and 2FA secure, and for not using it to evade bans, rate
  limits, or review requirements on any repository.
- Token expiry will eventually break the PAT route with 401s. That is a
  feature; rotate deliberately through the secure link, never by pasting
  a fresh token into chat.

## How it was tested

Evidence status: **verified live on 2026-12-17** for the account,
OAuth/app, fork-workaround, and PAT sequence below, in production use by
the author. The helper code in this file is a sanitised generalisation of
the working helper (vault hook left as a labelled placeholder) and is
covered by the mock tests above; wire it to your own vault and re-verify
with `GET /user` before relying on it.

- Dedicated agent account created and connected to the runtime by OAuth;
  identity read back as the agent account, separate from the owner's
  personal account.
- GitHub App installed on the agent account with repositories selected.
  Forking via the integration failed with 403 "Resource not accessible
  by integration", as did branching on a repository the app was not
  installed on.
- Workaround verified end to end: human forked the target repository in
  the browser as the agent account, app selected on the fork, then the
  agent created a branch, pushed files, and opened a pull request to
  upstream; a review round was addressed by pushing to the same branch.
- Repository owner invited the agent account as collaborator (write). The
  MCP/app route offered no invitation-accept tool.
- Fine-grained PAT (Administration read and write among its permissions),
  stored in the vault as Bearer for `api.github.com`: `GET /user` and
  `GET /user/repository_invitations` worked, but
  `PATCH /user/repository_invitations/{id}` returned 403 "Resource not
  accessible by personal access token".
- Classic PAT with `repo` scope replaced it in the vault: `GET /user`
  confirmed the agent account, the invitation list showed the expected
  repository with write permission, `PATCH
  /user/repository_invitations/{id}` returned 204, and the collaborator
  permission read back as `write`.
- Mock tests in this file (exact-match acceptance, refusal with no PATCH
  on mismatch, no token material in logs) pass with a fake transport and
  spend no API calls.
