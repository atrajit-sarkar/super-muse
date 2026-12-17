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
generate the voice first, then demand that exact audio with lip sync.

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
- Submit jobs by POSTing JSON {type, prompt, request_id} to the service
  webhook (Bearer token from the secure vault; register only its host).
  type is "image" or "video". Generate a unique request_id per job.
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
  elevenlabs-voice-gateway plug-in). Upload it where the video service can
  reach it and prompt: use this exact voice audio unchanged, perfect lip
  sync, light background music under the voice. Native generated voice
  sounds robotic — do not use it when an approved voice exists.

ALWAYS:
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
3. Write a client helper: `submit(type, prompt, reference?) -> request_id`,
   `poll(request_id) -> status`, `download(file_id) -> path`.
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

Route 1 client sketch:

```python
#!/usr/bin/env python3
"""Pull-based generation client: webhook submit, Drive index poll."""
import json, time, urllib.request, uuid

WEBHOOK_HOST = "your-automation.example.com"
INDEX_FILE_ID = "YOUR_INDEX_JSON_FILE_ID"   # in the shared Drive folder

def submit(job_type: str, prompt: str) -> str:
    request_id = uuid.uuid4().hex
    body = json.dumps(
        {"type": job_type, "prompt": prompt, "request_id": request_id}
    ).encode()
    req = urllib.request.Request(
        f"https://{WEBHOOK_HOST}/jobs", data=body,
        headers={"Content-Type": "application/json"}, method="POST")
    # Bearer token injected from the vault surrogate for this connector.
    with urllib.request.urlopen(req, timeout=60) as r:
        r.read()
    return request_id

def wait_for_result(request_id: str, drive_download, timeout_s=1800):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        index = json.loads(drive_download(INDEX_FILE_ID))
        job = index.get("jobs", {}).get(request_id)
        if job and job["status"] == "done":
            return drive_download(job["file_id"])
        if job and job["status"] == "error":
            raise RuntimeError(job.get("error", "generation failed"))
        time.sleep(30)
    raise TimeoutError("job acknowledged but never indexed — check service-side Drive access")
```

Route 3 claim sketch:

```python
def claim_one(gateway_call):
    job = gateway_call("POST", "/v1/renderer/claim", {})
    if not job:
        return None            # empty queue: stay silent
    # download ordered reference inputs, render, heartbeat, then upload
    # the result in 8 MiB chunks; on failure call the gateway fail endpoint.
    return job["id"]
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
{"type": "video", "prompt": "character walks through a morning market, handheld phone video, normal speed, candid", "request_id": "abc123"}
```

Output: after polling, `index.json` shows
`{"jobs": {"abc123": {"status": "done", "file_id": "YOUR_FILE_ID"}}}` and the
agent downloads an MP4, frame-checks it, and reports the local path.

Input (talking reel): approved voice MP3 + prompt "present this product to
camera, use the attached voice audio exactly, perfect lip sync, light music
under". Output: vertical MP4 with the original voice track intact.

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
- Exact webhook paths, index schema, and gateway endpoint names above are
  the shapes from one working setup; adapt them to your services and mark
  anything you have not run as untested.

## How it was tested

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
