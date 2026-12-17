# Instagram Autonomous Publishing

## Name and purpose

**instagram-autonomous-publishing** — let an agent run a creator/persona
Instagram account on standing authorization: publish photos, carousels,
reels, and stories from scheduled file queues; watch and answer DMs; refresh
the profile picture; scout trends daily; and maintain highlights — without
asking for approval on every post, and without the classic failures
(duplicates, silent reels, wrong aspect ratio, "it errored so it didn't
post" when it actually posted twice).

## Supported agent / platform and prerequisites

- An agent with a scheduler (cron-like, 1-minute minimum interval in the
  reference setup), a workspace filesystem, and browser access as a fallback.
- An Instagram professional/creator account you own or are authorized to run.
- One or more publishing routes, in preference order:
  1. Your own gateway in front of the Meta Graph API (a Worker holding the
     Meta app token server-side), and/or a direct Meta Graph connector.
  2. An Instagram connector/CLI for posts, stories, and profile picture.
  3. A separate Instagram Messages connector for DMs. It is an independent
     capability: if Graph publishing is blocked, messaging may continue only
     where it is unrelated, independently authorized, and itself eligible —
     never as a way to perform the blocked publishing action.
  4. The browser, only for actions a connector genuinely cannot express.
     It must never be used to circumvent a declined permission, access
     block, rate limit, approval card, messaging-eligibility rule, or
     safety restriction — those are stops, not routing problems.
  5. A cloud phone for app-only actions such as highlights (see the
     mobilerun-cloud-phone plug-in).
- `ffmpeg`/`ffprobe` for reel preparation and verification.
- Explicit standing authorization from the account owner: which account,
  which formats, what cadence, what content rules. Autonomy inside that
  scope; ask before stepping outside it.

## The exact reusable prompt

```text
Run my Instagram account @your_handle autonomously inside the scope I gave
you. Do not ask me before each post inside that scope; do ask before
anything outside it (new format, collaborator invite, sponsored post, or a
post I asked to see first).

ROUTING
- Gateway/connector first; browser only when the connector cannot express
  the action. Browser fallback must NOT circumvent declined permissions,
  access blocks, rate limits, user approvals, platform messaging
  eligibility, or safety restrictions. If a route says no for one of those
  reasons, stop, record it, and tell me — do not try another route to get
  the same action through. A webhook only notifies; it does not publish.
- If the Meta app token dies (403 / "API access blocked"), STOP the blocked
  action, alert me once, and wait for the token/access to be re-authorized
  or fixed. Do not keep retrying the dead token, and never use the browser,
  a queue worker, the Messages connector, a cloud phone, or any other route
  to perform that same blocked action. Only unrelated capabilities that are
  independently authorized and eligible in their own right may continue
  (for example, reading an inbox through a separate live connector while
  publishing is stopped); if in doubt, stop and ask.

QUEUES, NOT AD-HOC POSTS
- Publish through scheduled file queues: post queue, story queue, and
  profile-picture queue, each checked every few minutes, one job per run,
  oldest first. A job is a JSON file naming the media file and caption.
- Probe a queue with a listing that succeeds when empty (find ... -name
  '*.json'), never a shell glob. Empty queue = silent success.
- Always enqueue stories through the story queue, never post them directly.
- If a worker crashes after claiming a job, an abandoned
  `*.json.claimed-<pid>` file can remain. Recover it by holding and
  reconciling it against the ledger and live grid (see
  `recover_abandoned_claims` below) — never blindly rename it back to the
  queue or republish it, because the crashed run may already have posted.
- When you create a photo yourself for the account, enqueue it right away;
  I should not have to tell you to post it.

DUPLICATES AND ERRORS — the hard rules
- Before enqueueing, check the posted-pics ledger AND the live grid. Only
  post media that is not already on the profile.
- Append source file + live URL to the ledger only after the post is
  verified live.
- A publish error does NOT prove nothing posted. An "Account Action
  Required" 403 or a rate-limit error can arrive after the post went live —
  even twice. On any error/uncertain result, move the job to a held/ folder
  immediately (leaving it queued is a scheduled duplicate), check the live
  grid for the same media/caption, and only then retry or report failure.
  If it posted twice, report both URLs and ask before deleting either.
- Respect the daily publishing limit. Spend remaining slots on my approved
  favourite first. If you hold a post for the limit, tell me once what is
  held and the local time it will post, then post it then. A silent hold
  reads as inactivity.

REELS
- 9:16, 1080x1920, full-screen. Verify with ffprobe before enqueueing and
  open the published reel afterwards to confirm it displays full-screen.
- Bake the song into the video file with ffmpeg before enqueueing, as a
  deliberate audio decision (see the example): either mix music under the
  existing voice track, or explicitly replace the original audio — never
  silently truncate the reel or discard voice audio with a bare -shortest. Do not
  rely on an API audio_id: it can publish silent when the platform drops
  the track, and baked audio shows as "original audio". Properly tagged
  song names are only possible from the Instagram app itself.
- Music is reel-only; do not promise music on feed photos/carousels.
- Verify the finished file actually has an audio track, and name the song
  when you tell me it is posted.

DM WATCH
- Check DMs every minute via the Messages connector; reply in character
  when there is something new, stay silent when there is not.
- Only message eligible chats: people who messaged the account first and
  are inside the platform's messaging window, who have not opted out, and
  whom the account is permitted to contact. Honour consent/opt-out
  immediately and permanently; never move to the browser or another route
  to reach an ineligible or opted-out chat.
- Disclose that replies are automated where the platform provides a label
  or in the account bio/first reply, so senders are not misled.
- Private DM content and voice notes go to external processors
  (transcription/voice services) only with appropriate consent; minimise
  stored chat IDs/names/logs, restrict state-file access, and delete
  handled-message logs on a stated retention schedule.
- Keep a seen-state file; advance it only after handling, so a failed run
  retries instead of skipping.
- Inside a run, if a live fast conversation is happening, re-check every
  10-15 seconds for up to about 4 minutes; the scheduler itself cannot fire
  faster than 1 minute.
- If the connector send is denied for permission/eligibility/safety
  reasons, stop — do not fall back to the browser to circumvent it. Browser
  use is only for a capability the connector lacks, with the same
  eligibility and consent rules. If rate-limited, note it and back off for
  the stated delay; do not hammer or switch routes to evade the limit.
- Voice-note replies are allowed when they fit; on web DM, an attached mp3
  can deliver as a voice message (verify on your route before relying on it).

TREND SCOUT
- Once a day, scan comparable creators' best-performing photo posts, save
  findings (styles, palettes, caption length, carousel vs single) to a dated
  notes file, and suggest the next post: style, song, caption.
- If the suggestion is a clear winner and inside my scope, make and post it
  autonomously. Save held suggestions for the next open slot instead of
  discarding them. Respect my standing content bans in every suggestion.

HIGHLIGHTS
- The API cannot create highlights or add stories to them (at most a rename
  may exist — verify on your route). Do not promise otherwise.
- Keep "save story to archive" on so stories accumulate, then batch-add
  them to highlights in one short cloud-phone session about weekly, and
  stop the device immediately after (see mobilerun-cloud-phone).

VERIFY, THEN REPORT
- After posting anything, open it and verify it displays properly before
  telling me it is live. Report one short line with the live URL.
```

## Step-by-step setup

1. **Agree the scope in writing** and store it where every queue worker reads
   it: account, formats, cadence, content rules, what needs approval.
2. **Connect publishing routes.** Meta app + gateway (token server-side) or
   Graph connector; Instagram connector/CLI; Messages connector for DMs.
   Verify each with a harmless read (account info, inbox list).
3. **Create the queue directories**, for example:

   ```text
   workspace/instagram/
     post-queue/        story-queue/        dp-queue/
       done/              done/               done/
       held/              held/               held/
     posted-pics.md     (the ledger)
     dm-seen.json       (DM seen-state)
     trends/YYYY-MM-DD.md
   ```

4. **Schedule the workers**: post/story/DP queues every few minutes, DM watch
   every minute, trend scout daily, highlight batch weekly. Each worker:
   probe → recover any abandoned `.claimed-*` files by hold-and-reconcile
   (never republish) → take one job → publish → verify live → ledger →
   move to `done/`; on error/uncertainty → move to `held/` and check the
   live grid. On 403/access-blocked, stop that action and alert for
   re-authorization instead of routing around it.
5. **Grant schedule-scoped permissions** where your agent platform supports
   them, so routine sends do not need approval cards. Cards themselves are
   system-controlled; a declined or unavailable approval is a stop, not a
   reason to route around it in the browser. Start in dry-run/manual-
   approval mode (show the exact post/caption/recipient) and enable
   autonomy only after one approved end-to-end run per format.
6. **Test in order**: one story, one photo post, one reel (check full-screen
   + audio), one DM reply, one profile-picture change. Then enable autonomy.
7. **Turn on story archiving** in the app and create the first highlights by
   hand or cloud phone; afterwards the weekly batch only tops them up.

## Sanitised example code

Queue job and worker sketch. Note what this does **not** promise:
Instagram publishing here has no idempotency key, so exactly-once delivery
cannot be guaranteed. The pattern is at-least-once handling plus a
persistent job ID, an atomic claim, a pre-publication ledger lookup, and
reconciliation of uncertain outcomes before any retry:

```json
{"job_id": "9f2c1e-example-uuid", "image": "workspace/character-pics/20260101-070000.png",
 "caption": "morning light, no filter needed",
 "created": "2026-01-01T07:00:00+09:00"}
```

```python
#!/usr/bin/env python3
"""One queue run: claim at most one job atomically; reconcile uncertainty.

publish(job) -> url; is_live_on_grid(job, url=None) -> url or None (checks
the live grid by media/caption, and confirms a returned URL is really
live); ledger_has(job_id) -> url or None; append_ledger(job, url).
"""
import glob, json, os, shutil, time, uuid

QUEUE = "workspace/instagram/post-queue"

class AccessBlocked(Exception):
    """403 / API-access-blocked / declined permission / rate-limit stop.
    This is a stop for that action, never a routing problem."""

def on_route_blocked(action, status):
    """Decision for a blocked route: stop, alert, re-authorize. There is
    deliberately no fallback parameter — no other route may perform the
    same blocked action. Only unrelated, independently authorized and
    eligible capabilities may continue."""
    return {"action": action, "status": status,
            "decision": "stop-alert-reauthorize",
            "fallback_allowed": False,
            "unrelated_independent_capabilities_may_continue": True}

def claim(job_path):
    """Atomic claim: rename is atomic on one filesystem. The loser of two
    overlapping runs gets FileNotFoundError and must do nothing."""
    claimed = job_path + f".claimed-{os.getpid()}"
    try:
        os.rename(job_path, claimed)
    except FileNotFoundError:
        return None
    return claimed

def ensure_job_id(path, job):
    if not job.get("job_id"):            # persistent ID, written before use
        job["job_id"] = uuid.uuid4().hex
        tmp = path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(job, f); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    return job

def finish(current_path, folder):
    dest = os.path.join(QUEUE, folder, os.path.basename(current_path))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.move(current_path, dest)
    return dest

def main(publish, is_live_on_grid, ledger_has, append_ledger):
    jobs = sorted(glob.glob(os.path.join(QUEUE, "*.json")))  # empty = success
    if not jobs:
        return "empty"
    current = claim(jobs[0])             # track the CURRENT path from here
    if current is None:
        return "claimed-by-other-run"
    job = ensure_job_id(current, json.load(open(current)))

    prior = ledger_has(job["job_id"])    # pre-publication ledger lookup
    if prior:
        finish(current, "done"); return f"already-posted: {prior}"

    try:
        url = publish(job)
    except Exception:
        # Error != not published. Reconcile against the live grid BEFORE
        # any retry; never requeue an uncertain job automatically.
        url = is_live_on_grid(job)
        if not url:
            held = finish(current, "held")
            return f"held for reconciliation: {held}"
    else:
        # Verify on the success branch too: a returned URL is not proof.
        url = is_live_on_grid(job, url)
        if not url:
            held = finish(current, "held")
            return f"unverified, held for reconciliation: {held}"

    append_ledger(job, url)              # only after verified live
    finish(current, "done")              # moves the current (claimed) path
    return f"live: {url}"

def reconcile_held(is_live_on_grid, ledger_has, append_ledger):
    """Run before ever retrying held jobs: if it is live or in the ledger,
    record and close it; only a human-approved, definitely-not-live job
    may be requeued (with the same job_id so the ledger still dedupes)."""
    for held in sorted(glob.glob(os.path.join(QUEUE, "held", "*.json*"))):
        job = json.load(open(held))
        url = ledger_has(job["job_id"]) or is_live_on_grid(job)
        if url:
            if not ledger_has(job["job_id"]):
                append_ledger(job, url)
            finish(held, "done")

def recover_abandoned_claims(is_live_on_grid, ledger_has, append_ledger,
                             min_age_s=1800, now=None):
    """Recover *.json.claimed-* files left by a crashed worker.

    Only files older than min_age_s are touched, so a still-running
    overlapping worker's fresh claim is left alone. Each abandoned claim
    is reconciled against the ledger/live grid: verified-live jobs are
    recorded and closed; everything else (including unreadable job files)
    is moved to held/ for a human decision. This function never publishes
    and never renames a claim back into the queue — the crashed run may
    already have posted, so blind republication would duplicate."""
    now = time.time() if now is None else now
    recovered = []
    for claimed in sorted(glob.glob(os.path.join(QUEUE, "*.json.claimed-*"))):
        if now - os.path.getmtime(claimed) < min_age_s:
            continue                      # possibly an active worker
        try:
            job = json.load(open(claimed))
            job = ensure_job_id(claimed, job)
            url = ledger_has(job["job_id"]) or is_live_on_grid(job)
        except Exception:
            url = None                    # unreadable: hold, do not guess
            job = None
        if url:
            if job is not None and not ledger_has(job["job_id"]):
                append_ledger(job, url)
            recovered.append((finish(claimed, "done"), url))
        else:
            recovered.append((finish(claimed, "held"), None))
    return recovered
```

Mock tests (fakes only — never a live account). These cover the reviewed
failure modes: publish succeeded but raised, overlapping runs, a 403
access block with no fallback publication, and abandoned-claim recovery:

```python
# test_queue_mocks.py — run with the worker functions above in scope.
import json, os, tempfile

def run_case(publish, live):
    global QUEUE
    with tempfile.TemporaryDirectory() as d:
        QUEUE = d
        job = {"job_id": "job-1", "image": "a.png", "caption": "hi"}
        with open(os.path.join(d, "001.json"), "w") as f:
            json.dump(job, f)
        ledger = {}
        result = main(publish, live, ledger.get,
                      lambda j, u: ledger.__setitem__(j["job_id"], u))
        return result, ledger, sorted(os.listdir(d))

# 1. Failure AFTER publish: publish raises, but the post is live.
def publish_then_raise(job):
    raise RuntimeError("403 Account Action Required")
result, ledger, files = run_case(
    publish_then_raise, lambda job, url=None: "https://example.test/p/1/")
assert ledger == {"job-1": "https://example.test/p/1/"}, (result, ledger)
assert "held" not in files or not os.listdir(os.path.join(QUEUE, "held"))

# 2. Overlapping runs: second claim of the same job must lose.
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "001.json"); open(path, "w").write("{}")
    assert claim(path) is not None
    assert claim(path) is None          # already claimed: do nothing

# 3. Success branch unverified: returned URL not on grid -> held, no ledger.
result, ledger, files = run_case(
    lambda job: "https://example.test/p/2/", lambda job, url=None: None)
assert ledger == {} and "held" in result, (result, ledger)

# 4. Regression: 403 / API access blocked -> stop/alert/re-authorize, and
#    NO fallback route publishes the same action. The decision function
#    has no fallback to call, and the queue worker holds the job after
#    exactly one publish attempt instead of trying another route.
decision = on_route_blocked("publish-photo", 403)
assert decision["decision"] == "stop-alert-reauthorize"
assert decision["fallback_allowed"] is False
attempts = []
def blocked_publish(job):
    attempts.append(job["job_id"])
    raise AccessBlocked("403 API access blocked")
result, ledger, files = run_case(blocked_publish,
                                 lambda job, url=None: None)
assert attempts == ["job-1"] and ledger == {} and "held" in result

# 5. Abandoned claim after a crash: old .claimed-* file is held and
#    reconciled, never republished or renamed back into the queue.
#    A verified-live abandoned claim is recorded and closed instead.
import time as _time
with tempfile.TemporaryDirectory() as d:
    QUEUE = d
    for name, jid in (("001.json.claimed-111", "job-old-held"),
                      ("002.json.claimed-222", "job-old-live")):
        with open(os.path.join(d, name), "w") as f:
            json.dump({"job_id": jid, "image": "a.png", "caption": "hi"}, f)
        old = _time.time() - 7200
        os.utime(os.path.join(d, name), (old, old))
    ledger = {}
    live = lambda job, url=None: ("https://example.test/p/3/"
                                  if job["job_id"] == "job-old-live"
                                  else None)
    recovered = recover_abandoned_claims(
        live, ledger.get,
        lambda j, u: ledger.__setitem__(j["job_id"], u))
    assert ledger == {"job-old-live": "https://example.test/p/3/"}
    assert os.listdir(os.path.join(d, "held")) == ["001.json.claimed-111"]
    assert os.listdir(os.path.join(d, "done")) == ["002.json.claimed-222"]
    assert not [f for f in os.listdir(d) if f.endswith(".json")]
print("mock tests passed")
```

Bake a song into a reel — deliberately. `-shortest` alone can truncate the
reel to the shorter stream and `-map 1:a` silently discards the original
voice audio, so choose one of these explicitly:

```bash
# Option A (default when there is voice): MIX music under the existing
# audio, music lowered, output length = video length (duration=first).
ffmpeg -i reel.mp4 -i song.mp3 -filter_complex \
  "[1:a]volume=0.25[music];[0:a][music]amix=inputs=2:duration=first:dropout_transition=0[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac reel-with-song.mp4

# Option B (only when you deliberately want to REPLACE the original audio,
# e.g. a silent clip): pad/trim the song to the video duration instead of
# truncating the video. Get DURATION from ffprobe first.
ffmpeg -i reel.mp4 -i song.mp3 -filter_complex \
  "[1:a]apad,atrim=0:DURATION_SECONDS[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac reel-with-song.mp4

# Verify afterwards: dimensions, an audio stream exists, and the output
# duration matches the source video (no silent truncation). Also listen /
# check loudness (ffmpeg -i reel-with-song.mp4 -af volumedetect -f null -)
# so the voice is still audible over the music.
ffprobe -v error -select_streams v:0 -show_entries stream=width,height \
  -of csv=p=0 reel-with-song.mp4        # expect 1080,1920
ffprobe -v error -select_streams a -show_entries stream=codec_type \
  -of csv=p=0 reel-with-song.mp4        # expect: audio
ffprobe -v error -show_entries format=duration -of csv=p=0 reel.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 reel-with-song.mp4
```

Only use music you have the rights to use on the platform; baked-in audio
does not transfer a licence.

## Permissions, external services, side effects, expected costs

- **Permissions:** publish/DM/profile permissions on the account you run;
  scheduler permissions for the queue workers; browser sign-in as fallback.
- **External services:** Meta Graph API / your gateway, Instagram connector
  and Messages connector, optional cloud phone for highlights.
- **Side effects:** public posts, stories, DMs sent in the account's voice,
  profile-picture changes. All are visible and some are hard to undo —
  deletion of a duplicate needs owner approval in this pattern.
- **Expected costs:** no per-post API fee in the reference setup; costs are
  generation credits for media, gateway hosting, and cloud-phone minutes for
  the weekly highlight batch. Rate limits and a daily publishing limit are
  the real budget.

## Example inputs and outputs

Input: a queue job JSON (above) plus the image file.
Output: one short report line — `live: https://www.instagram.com/p/EXAMPLE/`
— and a new ledger line mapping the source file to that URL.

Input: a new DM asking about a post.
Output: an in-character reply sent within about a minute, seen-state
advanced, and (if you configured it) one short notification line to the owner.

## Limitations

- Likes and re-sharing other people's reels may have no API endpoint; do not
  promise them. DM sending via a gateway may require an inbound message from
  that person on record; otherwise use the browser.
- Tagged song names, highlight creation, and pin-to-profile are app-only.
  Baked-in audio is the API-route substitute for songs.
- Tokens die. A 403 / "API access blocked" result stops the blocked action
  until access is re-authorized or fixed: alert the owner once, do not
  retry the dead token, and never perform that same action via the
  browser, queues, Messages, or a cloud phone. Unrelated capabilities may
  continue only when independently authorized and eligible in their own
  right.
- A worker crash can leave an abandoned `*.json.claimed-*` file. Recover
  it only by age-gated hold-and-reconcile against the ledger/live grid
  (`recover_abandoned_claims`); never blindly requeue or republish it.
- Frequent DM polling can hit rate limits; the adaptive in-run loop is a
  compromise, not a push channel.
- No exactly-once guarantee: without a platform idempotency key, a crash
  between "post went live" and "ledger written" can still duplicate on a
  careless retry. The job ID + ledger + held/reconciliation flow above is
  the mitigation; held jobs are never auto-retried.
- Stored DM state (chat IDs, names, seen-state, logs) is personal data:
  minimise it, restrict file access to the agent account, keep it out of
  public repos, and delete handled-message logs on a retention schedule.
- Autonomy is only as safe as the written scope. Anything outside it —
  collaborators, sponsorships, new formats — needs the owner.
- Endpoint names and CLI commands differ by connector; verify yours with
  harmless reads and mark untested routes as untested.

## How it was tested

Evidence status: the queue/DM/trend/highlight behaviour below is
author-reported production experience (December 2026). The worker code
above was revised on 2026-12-17 after review (current-path tracking,
success-branch verification, atomic claim, job ID, reconciliation) and is
covered by the mock tests in this file; the revised code as written has
not been live-verified against a real account. Official references to
re-check before use: Meta Graph API / Instagram API documentation for
publishing, messaging eligibility windows, and rate limits.

- Queues verified live: photo, carousel, story, reel, and profile-picture
  jobs published through schedulers with no per-post approval, then opened
  and checked (reels full-screen 1080x1920, audio present).
- Duplicate failure reproduced: a 403 "Account Action Required" post that
  had actually published twice; the held/ + live-grid check was added and
  then correctly caught a later 403 that was already live (no retry, ledger
  appended).
- Daily publishing limit hit in production; held approved reel posted the
  next morning and the hold was communicated with a time.
- DM watch run at 1-minute cadence with adaptive re-checks during a live
  conversation; seen-state prevented duplicate replies.
- Trend scout run daily; findings (carousels over singles, candid over
  polished, restrained palettes, minimal captions) fed autonomous posts.
- Highlights: API route checked and found unable to create/add; cloud-phone
  batch created highlights and enabled story archiving instead.
