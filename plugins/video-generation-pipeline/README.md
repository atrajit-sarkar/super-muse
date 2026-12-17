# Video Generation Pipeline

## Name and purpose

**video-generation-pipeline** — three complementary ways for an agent to get
generated video, because no single route does everything:

1. **Pull-based generation service via a shared Drive folder** — the agent
   submits a job to an external automation (for example a coding-agent
   automation with image/video models) and collects the result from shared
   storage. Good for expressive/character video.
2. **Google Flow via the browser** — realistic short clips from a signed-in
   Flow account. Good for modest, realistic scenes; watermark and content
   limits apply.
3. **Video-renderer job-queue gateway** — other systems submit video jobs to
   *your* gateway; your agent claims, renders, and uploads results in chunks.
   Good when the agent is the renderer, not the requester.

Plus the **talking-reel method** that ties voice and video together:
generate the voice first, then use an audio-conditioned route (or
post-production muxing) for that exact audio. A text prompt alone cannot
guarantee exact audio preservation or lip sync.

## Supported agent / platform and prerequisites

- An agent that can make HTTPS requests, poll on a schedule (1-minute minimum
  interval in the reference setup), download files, and inspect video frames.
- Route 1: an external generation automation with a webhook, plus a shared
  Google Drive folder both sides can access, and a Drive connector for the
  agent.
- Route 2: a Google account with Flow access, signed in in the agent's
  browser. Plan tier decides models, credits, watermark, and upscale options.
- Route 3: your own gateway (for example a Cloudflare Worker) implementing
  the claim/heartbeat/upload contract below, and a renderer the agent can run.
- `ffmpeg` for frame checks, audio baking, and format conversion.

## The exact reusable prompt

```text
Set up my video generation pipeline with three routes and use the right one
per job. Never promise a route that is currently blocked; check first and
say plainly which route you used.

ROUTE 1 — pull-based generation service:
- Submit jobs by POSTing JSON {type, prompt, request_id, references} to
  the service webhook (Bearer token from the secure vault; register only
  its host). type is "image" or "video". Generate a unique request_id per
  job, persist it durably BEFORE submitting, and REUSE it on any retry of
  the same job. Deduplication by request_id is a capability that must be
  explicitly VERIFIED (tested: resubmitting the same request_id returns
  the same job without double-charging) and defaults to false. Unless it
  is verified, never auto-retry an ambiguous submission — a 500/502/503
  or timeout can arrive after the provider accepted a paid job — instead
  hold the persisted request_id and reconcile against the provider/index
  before any retry. Honour Retry-After within a cap, or defer. The
  request_id is exposed/returned even on failed or ambiguous submissions
  so the held job can always be found. References (image/audio) are
  passed explicitly as file IDs
  or URLs the service can fetch, per that provider's upload contract —
  a reference mentioned only in prose is not submitted.
- Rights: only submit reference images, music, and voices you own or have
  permission/licence to use this way (including voice-cloning consent).
  Shared-folder access is minimised to the automation's account, and
  inputs/outputs are deleted on a retention schedule.
- There is no callback. Poll index.json in our shared Drive folder until
  jobs[request_id].status is "done" or "error", then download the result
  by its file_id through the Drive connector.
- Use the highest model / 4K settings the service offers and always pass a
  reference image or pose for character work so the face stays unchanged.
- Video prompts must demand: normal-speed natural motion, handheld
  phone-camera feel, candid realism. Slow-motion-feeling output reads as
  AI-generated — reject it, do not post it.
- If a job is acknowledged but never appears in the index, stop submitting,
  tell me the service side likely lost its Drive access, and fall back to
  the photo agent / Flow route until it is reconnected.

ROUTE 2 — Google Flow in the browser:
- Use my signed-in Flow account, highest model available to my plan, one
  fixed project. Before generating set 9:16 and the output count; state the
  duration in the prompt because there is no duration control.
- Expect a watermark on some plans/regions and content refusals for some
  concepts (refused generations may refund credits). Show me Flow clips
  before posting them.

ROUTE 3 — renderer job queue (I am the renderer):
- Poll my gateway every minute: POST /v1/renderer/claim. Stay silent when
  the queue is empty. One job per run.
- A claimed job gives a prompt plus ordered reference files. Download the
  inputs, render, send heartbeats while working, upload the finished video
  in 8 MiB chunks, or report failure with the gateway's fail call.
- Never reuse a token copy from a plaintext file; the gateway token lives
  in the secure vault, Bearer auth, gateway host only.

TALKING REELS (all routes):
- Generate the voice file FIRST with my approved voice (see the
  elevenlabs-voice-gateway plug-in). A text prompt alone CANNOT guarantee
  exact audio preservation or lip sync, however firmly worded. Use one of:
  (a) an audio-conditioned model/route that accepts the voice file as an
  explicit audio input, or (b) post-production: generate the video muted
  or with guide audio, then mux the exact voice track (deliberate mix or
  replace with ffmpeg, music under the voice) and, if needed, a dedicated
  lip-sync pass. Native generated voice sounds robotic — do not use it
  when an approved voice exists.
- VERIFY the output before delivering: ffprobe duration/streams, extract
  and compare the audio track (duration, loudness, transcript of the
  speech) against the approved voice file, and frame-check lip movement
  at start/middle/end. If the audio was regenerated or drifted, say so —
  do not claim the exact voice was preserved.

ALWAYS:
- Bounded retries and timeouts on every route: cap attempts and spend per
  job, set explicit submit/poll/download timeouts, and stop on a
  policy refusal instead of rewording to evade it. Paid generations start
  in dry-run/manual-approval mode until one approved run succeeds.
- Keep the character's face unchanged from the reference; check frames
  before delivering or posting. Reject extra/duplicated hands, face drift,
  and slow-motion AI feel.
- Vertical video for reels/stories: 1080x1920, full-screen, song baked into
  the file. Verify dimensions and audio track with ffprobe before claiming
  a reel is ready.
```

## Step-by-step setup

### Route 1 — pull-based service

1. Create the shared Drive folder and share it with the automation's account;
   agree the contract: webhook in, `index.json` + result files out.
2. Register the webhook Bearer token in the agent's vault (single host).
3. Write a client helper: `submit(type, prompt, references=[]) ->
   request_id` (references actually included in the submission body, auth
   header actually sent — see code), `poll(request_id) -> status`,
   `download(file_id) -> path`. Persist the request_id durably before
   submitting and on every outcome; treat provider deduplication as
   unverified (default false) until you have tested it, and hold +
   reconcile ambiguous 5xx/timeout submissions instead of auto-retrying.
   Provider-specific upload/authentication
   differs: some services take Drive file IDs, some signed URLs, some
   multipart uploads; implement your provider's contract and label
   anything unrun as a skeleton.
   Note: some Drive CLIs print file content to stdout and leave `--output`
   empty; capture stdout if yours behaves that way.
4. Test with one image job end to end before any video.
5. Add a timeout and a "acknowledged but never indexed" detector; that
   symptom means the service side lost Drive access, not that you should
   resubmit in a loop.

### Route 2 — Google Flow

1. Sign in to Flow in the agent's browser with the account you intend to use;
   confirm plan, available models, credit balance, and watermark behaviour
   before promising output quality or volume.
2. Fix one project/chat for this work so settings persist.
3. Per generation: set aspect ratio (9:16 for reels) and output count first
   (defaults may be 16:9 and multiple outputs), state duration in the prompt,
   attach reference/ingredients images for character consistency.
4. Download, frame-check, and show the user before posting if that is your
   agreed workflow.

### Route 3 — renderer job queue

1. Deploy the gateway with endpoints shaped like:
   `POST /v1/renderer/claim`,
   `GET /v1/renderer/jobs/{id}/inputs/{slot}/chunks/{n}`,
   `POST /v1/renderer/jobs/{id}/heartbeat`,
   chunked upload for the result, and a fail endpoint.
2. Register the gateway token in the vault (Bearer, gateway host only).
3. Write the renderer helper: claim → download inputs → render → heartbeat
   during long renders → upload in 8 MiB chunks → confirm completion.
4. Schedule a 1-minute poller. It must be silent on an empty queue and claim
   at most one job per run. True push/sub-minute polling may not be possible
   on your agent platform; say so instead of faking it.

## Sanitised example code

Route 1 client sketch — references and authentication are implemented in
the submission, not left as comments. Adapt the reference shape
(`file_id` vs URL vs multipart upload) and auth scheme to your provider's
documented contract; until you run it against that provider, treat this as
a tested-shape skeleton, not a verified integration:

```python
#!/usr/bin/env python3
"""Pull-based generation client: webhook submit, Drive index poll."""
import json, time, urllib.error, urllib.request, uuid

WEBHOOK_HOST = "your-automation.example.com"
INDEX_FILE_ID = "YOUR_INDEX_JSON_FILE_ID"   # in the shared Drive folder
AUTH_HEADER = "Bearer YOUR_WEBHOOK_TOKEN"   # placeholder; vault injects
                                            # the real token, host-scoped
MAX_SUBMIT_ATTEMPTS = 2        # only ever used when dedup is VERIFIED
MAX_RETRY_AFTER_S = 60         # longer Retry-After = defer, do not sleep

# In-memory sketch of the submission ledger. In production pass a durable
# persist_request_id callback (file/DB, fsync'd) so the ID survives a
# crash; the request ID is persisted BEFORE the first submit attempt and
# updated on every outcome, including failed/ambiguous ones.
SUBMISSION_LEDGER = {}

def _persist(request_id, state, persist_request_id):
    record = {"request_id": request_id, "state": state}
    if persist_request_id is not None:
        persist_request_id(request_id, record)
    else:
        SUBMISSION_LEDGER[request_id] = record
    return record

class SubmissionFailed(Exception):
    """Definite failure (auth/policy/validation). Carries request_id."""
    def __init__(self, request_id, message):
        super().__init__(f"{message} (request_id={request_id})")
        self.request_id = request_id

class AmbiguousSubmission(Exception):
    """The provider may have accepted a paid job but the response was
    lost/5xx/timeout. Carries request_id: HOLD and reconcile against the
    provider/index before any retry — never blindly resubmit."""
    def __init__(self, request_id, message):
        super().__init__(f"{message} (request_id={request_id})")
        self.request_id = request_id

def _retry_after_s(error):
    try:
        return int(error.headers.get("Retry-After"))
    except (AttributeError, TypeError, ValueError):
        return None

def submit(job_type, prompt, reference_file_ids=(), audio_file_id=None,
           request_id=None, opener=urllib.request.urlopen,
           sleep=time.sleep, provider_dedup_verified=False,
           persist_request_id=None, reconcile=None):
    """Submit one job and return its request_id.

    provider_dedup_verified defaults to False: deduplication by
    request_id is an explicitly VERIFIED provider capability (you have
    tested that resubmitting the same request_id returns the same job
    without double-charging), never an assumption. Without it, an
    ambiguous 500/502/503/timeout is never auto-retried, because the
    provider may already have accepted (and charged for) the job: the
    persisted request_id is held and reconciled first. reconcile, if
    given, is called with the request_id and returns a truthy job/status
    if the provider/index already has it.
    """
    request_id = request_id or uuid.uuid4().hex
    references = [{"kind": "image", "file_id": fid}
                  for fid in reference_file_ids]
    if audio_file_id:
        references.append({"kind": "audio", "file_id": audio_file_id})
    body = json.dumps({
        "type": job_type, "prompt": prompt,
        "request_id": request_id, "references": references,
    }).encode()
    _persist(request_id, "pending", persist_request_id)
    attempts = MAX_SUBMIT_ATTEMPTS if provider_dedup_verified else 1
    for attempt in range(attempts):
        req = urllib.request.Request(
            f"https://{WEBHOOK_HOST}/jobs", data=body, method="POST",
            headers={"Content-Type": "application/json",
                     "Authorization": AUTH_HEADER})
        try:
            with opener(req, timeout=60) as r:
                r.read()
            _persist(request_id, "accepted", persist_request_id)
            return request_id
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # Explicit rate-limit rejection: honour Retry-After, or
                # defer. Never sleep unboundedly or hammer the provider.
                delay = _retry_after_s(e)
                if delay is None or delay > MAX_RETRY_AFTER_S \
                        or attempt == attempts - 1:
                    _persist(request_id, "deferred-rate-limited",
                             persist_request_id)
                    raise AmbiguousSubmission(
                        request_id,
                        "rate limited; deferred, reconcile before retry")
                sleep(delay)
                continue
            if e.code in (500, 502, 503):
                # Ambiguous: the job may already be accepted and paid for.
                if provider_dedup_verified and attempt < attempts - 1:
                    delay = _retry_after_s(e)
                    if delay is not None and delay > MAX_RETRY_AFTER_S:
                        _persist(request_id, "deferred-retry-after",
                                 persist_request_id)
                        raise AmbiguousSubmission(
                            request_id, "Retry-After too long; deferred")
                    sleep(delay if delay is not None
                          else min(2 ** attempt * 5, 30))
                    continue
                _persist(request_id, "held-ambiguous", persist_request_id)
                if reconcile is not None and reconcile(request_id):
                    _persist(request_id, "accepted-reconciled",
                             persist_request_id)
                    return request_id
                raise AmbiguousSubmission(
                    request_id,
                    f"HTTP {e.code} after possible acceptance; held for "
                    "reconciliation, not resubmitted")
            _persist(request_id, f"failed-http-{e.code}",
                     persist_request_id)
            raise SubmissionFailed(request_id, f"HTTP {e.code}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            # Timeout/connection loss is ambiguous for the same reason.
            if provider_dedup_verified and attempt < attempts - 1:
                sleep(min(2 ** attempt * 5, 30))
                continue
            _persist(request_id, "held-ambiguous", persist_request_id)
            if reconcile is not None and reconcile(request_id):
                _persist(request_id, "accepted-reconciled",
                         persist_request_id)
                return request_id
            raise AmbiguousSubmission(
                request_id,
                f"{type(e).__name__} after possible acceptance; held for "
                "reconciliation, not resubmitted")
    raise RuntimeError("unreachable")

def wait_for_result(request_id, drive_download, timeout_s=1800,
                    sleep=time.sleep, clock=time.time):
    deadline = clock() + timeout_s
    while clock() < deadline:
        index = json.loads(drive_download(INDEX_FILE_ID))
        job = index.get("jobs", {}).get(request_id)
        if job and job["status"] == "done":
            return drive_download(job["file_id"])
        if job and job["status"] == "error":
            raise RuntimeError(job.get("error", "generation failed"))
        sleep(30)
    raise TimeoutError("job acknowledged but never indexed — check "
                       "service-side Drive access")
```

Talking-reel audio route (post-production variant — the exact voice track
is muxed deliberately, then verified; a prompt alone guarantees nothing):

```bash
# Deliberate mix: exact voice track + lowered music, video length kept.
ffmpeg -i generated-muted.mp4 -i approved-voice.mp3 -i music.mp3 \
  -filter_complex "[2:a]volume=0.2[m];[1:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac talking-reel.mp4
# Verify: streams, duration vs the voice file, loudness, and a transcript
# of the extracted audio compared with the approved script.
ffprobe -v error -show_entries stream=codec_type,width,height \
  -of csv=p=0 talking-reel.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 approved-voice.mp3
ffprobe -v error -show_entries format=duration -of csv=p=0 talking-reel.mp4
```

Route 3 claim sketch:

```python
def claim_one(gateway_call):
    job = gateway_call("POST", "/v1/renderer/claim", {})
    if not job:
        return None            # empty queue: stay silent
    # download ordered reference inputs, render with heartbeats and a hard
    # render timeout, then upload the result in 8 MiB chunks; on failure
    # call the gateway fail endpoint. One job per run; bounded retries.
    return job["id"]
```

Mock tests (fake opener; no network, no credits spent):

```python
# test_video_mocks.py — submit() in scope. Fake provider only.
import email.message, io, json, urllib.error

class FakeResponse(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): self.close()

seen = {}
def opener(req, timeout):
    seen["body"] = json.loads(req.data)
    seen["auth"] = req.headers.get("Authorization")
    return FakeResponse(b"{}")

rid = submit("video", "market walk, handheld, normal speed",
             reference_file_ids=["YOUR_REF_FILE_ID"],
             audio_file_id="YOUR_VOICE_FILE_ID",
             opener=opener, sleep=lambda s: None)
assert seen["body"]["request_id"] == rid
assert {"kind": "image", "file_id": "YOUR_REF_FILE_ID"} in \
    seen["body"]["references"]
assert {"kind": "audio", "file_id": "YOUR_VOICE_FILE_ID"} in \
    seen["body"]["references"]
assert seen["auth"] == "Bearer YOUR_WEBHOOK_TOKEN"  # header really sent
assert SUBMISSION_LEDGER[rid]["state"] == "accepted"

def http_error(code, retry_after=None):
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    return urllib.error.HTTPError("https://example.test/jobs", code,
                                  "error", headers, None)

# Fake provider: ACCEPTS (and would charge for) the job, then returns 502.
# A non-idempotent route (dedup NOT verified, the default) must submit
# exactly once, persist + expose the request_id, and hold for reconcile.
accepted = []
def accept_then_502(req, timeout):
    accepted.append(json.loads(req.data)["request_id"])
    raise http_error(502)
persisted = {}
try:
    submit("video", "market walk", opener=accept_then_502,
           sleep=lambda s: None,
           persist_request_id=lambda r, rec: persisted.__setitem__(r, rec),
           reconcile=lambda r: None)   # index does not show it (yet)
    raise AssertionError("ambiguous 502 must not return success")
except AmbiguousSubmission as e:
    held_id = e.request_id
assert len(accepted) == 1, accepted        # never submitted twice
assert accepted[0] == held_id              # ID exposed on the failure
assert persisted[held_id]["state"] == "held-ambiguous"

# Same ambiguity, but reconciliation finds the accepted job: return the
# same request_id, still with exactly one submission.
accepted.clear(); persisted.clear()
rid2 = submit("video", "market walk", opener=accept_then_502,
              sleep=lambda s: None,
              persist_request_id=lambda r, rec: persisted.__setitem__(r, rec),
              reconcile=lambda r: {"status": "running"})
assert len(accepted) == 1 and accepted[0] == rid2
assert persisted[rid2]["state"] == "accepted-reconciled"

# Only with VERIFIED dedup may a 502 be retried, reusing the request_id.
calls = []
def flaky(req, timeout):
    calls.append(json.loads(req.data)["request_id"])
    if len(calls) == 1:
        raise http_error(503)
    return FakeResponse(b"{}")
rid3 = submit("video", "market walk", opener=flaky,
              sleep=lambda s: None, provider_dedup_verified=True)
assert calls == [rid3, rid3]

# Retry-After longer than the cap: defer with the ID, do not sleep/retry.
slept = []
def rate_limited(req, timeout):
    raise http_error(429, retry_after=3600)
try:
    submit("video", "market walk", opener=rate_limited,
           sleep=slept.append, provider_dedup_verified=True)
    raise AssertionError("long Retry-After must defer")
except AmbiguousSubmission as e:
    assert e.request_id
assert slept == []
print("mock tests passed")
```

## Permissions, external services, side effects, expected costs

- **Permissions:** HTTPS to the webhook/gateway hosts; Drive read access to
  the shared folder; browser access to the signed-in Flow account (route 2).
- **External services:** the generation automation, Google Drive, Google
  Flow, your gateway host, and a voice service for talking reels.
- **Side effects:** jobs spend generation credits/minutes on whichever route
  runs them. Route 3 renders consume local compute and upload bandwidth.
  Nothing here posts publicly by itself.
- **Expected costs:** per-generation credits on routes 1–2 (video costs
  materially more than images; a 15-second clip with upscale can cost
  several times a short test clip — check your plan's current rates and
  balance before batch work). Route 3 costs are your hosting + render time.

## Example inputs and outputs

Input (route 1):

```json
{"type": "video", "prompt": "character walks through a morning market, handheld phone video, normal speed, candid", "request_id": "abc123", "references": [{"kind": "image", "file_id": "YOUR_REF_FILE_ID"}]}
```

Output: after polling, `index.json` shows
`{"jobs": {"abc123": {"status": "done", "file_id": "YOUR_FILE_ID"}}}` and the
agent downloads an MP4, frame-checks it, and reports the local path.

Input (talking reel): approved voice MP3 submitted as an explicit audio
reference to an audio-conditioned route, or muxed in post-production.
Output: vertical MP4 whose extracted audio verifies against the approved
voice file (duration/transcript/loudness) — not merely a prompt claiming
the voice was preserved.

## Limitations

- Route 1 is pull-based: latency is poll interval + generation time, and a
  broken service-side Drive connection fails silently as "never indexed".
- Route 2 content policy, watermark, model choice, and upscale are plan- and
  region-dependent; some concepts are refused outright. Browser automation
  is slower and more fragile than an API.
- Some video models refuse scenes involving real-person photos (for example
  kiss scenes); pivot to a non-refused concept with faces unchanged rather
  than trying to evade the refusal.
- Face consistency in video is weaker than in stills; frame-check the start,
  middle, and end.
- A 1-minute poller is not real-time. If a job needs instant pickup, this
  architecture is the wrong one.
- Exact webhook paths, index schema, reference shapes, and gateway
  endpoint names above are the shapes from one working setup; adapt them
  to your provider's documented upload/auth contract and mark anything you
  have not run as an untested skeleton.
- A text prompt cannot guarantee exact audio/lip sync; only an
  audio-conditioned input or post-production mux, verified on the output,
  supports that claim. Reference images, music, and voices need rights/
  consent; retries, spend, and timeouts are bounded per job.

## How it was tested

Evidence status: author-reported production experience (December 2026) for
the three routes below. The reference-bearing submission body, real auth
header, idempotency/retry bounds, and audio-verification steps above were
revised on 2026-12-17 after review and are covered by the mock tests in
this file; as written the client is a tested-shape skeleton, not
live-verified against any specific provider.

- Route 1: test image verified end to end (submit → index poll → download);
  talking-reel method verified with a product reel judged clearly better
  than native-voice output; a later "acknowledged but never indexed" outage
  was reproduced and correctly attributed to service-side Drive access.
- Route 2: account/plan/models/credits/watermark checked in the browser
  before use; short vertical reels generated, judged more realistic than
  route 1 for modest concepts; a policy refusal with credit refund observed.
- Route 3: gateway claim verified against the live queue; 1-minute poller
  run silently on an empty queue. Chunked upload of a large finished video
  is part of the design; re-verify chunk size/limits on your gateway before
  relying on it for big files.
