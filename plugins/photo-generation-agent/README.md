# Photo Generation Agent (Consistent Character)

## Name and purpose

**photo-generation-agent** — generate an endless series of photos of the *same*
fictional character (a creator persona, a mascot, a virtual influencer) using
the OpenAI Images API image-edit endpoint with one fixed reference portrait.
Standing prompt rules are baked into every request so the face stays consistent
while pose, setting, expression, mood, and head angle change every time, and
the results look like candid phone-camera photos rather than polished AI
renders.

The two failure modes this plug-in exists to prevent:

1. **Face drift** — a new person in every picture.
2. **Same-photo syndrome** — same smile, same head tilt, same studio look in
   every picture, which reads as fake immediately.

## Supported agent / platform and prerequisites

- Any agent that can make HTTPS requests, store one secret in a vault, and
  view/inspect generated images before delivering them.
- An OpenAI API key with image-model access. Note: an API key may have image
  models but **no video model** — check `GET /v1/models` before promising
  video from the same key.
- One good reference portrait of your character: front-facing, clear face,
  neutral-to-pleasant expression, good light. This single image is the
  identity anchor for every generation.
- A folder for outputs and, if you publish, a ledger of what has been posted
  (see the instagram-autonomous-publishing plug-in).

## The exact reusable prompt

```text
Build me a photo generation agent for my character and use it for every
character photo from now on. Do not use a chat website to make these images.

- Connector: OpenAI API, key in the secure vault, Bearer auth, host
  api.openai.com only. Never ask me to paste the key in chat.
- Helper: ~/workspace/custom-connectors/custom.openai/bin/photo_agent.py
  It POSTs to /v1/images/edits with my reference portrait
  (~/workspace/character/reference.png) as the identity anchor, plus the
  scene prompt I give you, and saves the result to ~/workspace/character-pics/.
- Use the best image model my key offers and the highest quality setting.
  If that model is unavailable, fall back to the next best and tell me.
- Bake these standing rules into EVERY prompt, in addition to my scene:
  * Same person as the reference: same face, same identity, do not redesign.
  * A DIFFERENT expression, mood and natural head angle every time — rotate
    through laughing, pout, wink, shy smile, serious, surprised, eyes closed
    smiling, looking sideways or away, three-quarter turn. Never the same
    default smile, never the same head tilt twice in a row.
  * Candid phone-camera realism: natural skin texture with pores, slight
    imperfections, realistic light for the setting, no beauty-filter gloss,
    no polished studio/AI look.
  * Correct anatomy: normal hands with five fingers, natural proportions.
  * Vary setting, outfit, pose and framing; do not repeat a composition.
- After generating, LOOK at the image yourself. Reject and regenerate if the
  face drifted, the expression matches the previous photo, hands are wrong,
  or it looks like a render. Only then show or post it.
- If moderation blocks a prompt, first ask whether the request itself is
  genuinely safe and merely worded in loaded terms. Neutral wording is
  only for describing a genuinely safe request accurately (e.g. naming a
  garment in plain fashion terms) — never to evade moderation for a
  disallowed request. If it is disallowed, drop it; do not route it
  through another service to evade the block.
- Bound retries and cost: at most 2 attempts per image (including any
  fallback-model attempt), only transient errors (429/5xx) are retried
  with backoff, moderation blocks are not retried as-is, and a per-batch /
  per-day spend cap stops generation. Start in dry-run/manual-approval
  mode for paid batches.
- Reference identity permission: only use a reference portrait of a real
  person with that person's permission for this use; fictional characters
  must be clearly fictional and adult.
- Keep a minimal log so expressions/settings do not repeat: date,
  expression index, and a hash of the prompt — not full prompt text by
  default. Expire logs/outputs on a stated retention schedule.
```

## Step-by-step setup

1. **Make the reference portrait.** Generate or photograph one clear portrait
   of the character. Pick the face you want to keep forever; changing the
   reference later changes the character.
2. **Register the API key** with the agent's secure credential flow:
   `auth_scheme: api_key`, `placement: bearer_header`,
   `api_hosts: ["api.openai.com"]`.
3. **Check the key's models** with `GET /v1/models`. Confirm an image model is
   present; do not assume video generation is included.
4. **Write the helper** (implementation below) with the standing rules as a
   constant appended to every scene prompt, an expression/mood rotation
   list, bounded retries/cost, and a fallback model used only within the
   attempt budget.
5. **Test one image** and inspect it: same face as reference, hands normal,
   expression as requested, candid rather than glossy.
6. **Test a batch of five** with different scenes and confirm no two share an
   expression/head angle. Tune the rotation list until that holds.
7. **Wire delivery**: save outputs with timestamped names; if publishing,
   hand off to a posting queue rather than posting ad hoc.

## Sanitised example code

```python
#!/usr/bin/env python3
"""Character photo agent: fixed reference face + standing prompt rules.

Runnable multipart implementation shape for POST /v1/images/edits.
The Authorization header is a placeholder: in a real agent runtime the
vault surrogate injects the real key for api.openai.com only — never
hard-code or commit a real key.
"""
import base64, hashlib, json, mimetypes, os, sys, time
import urllib.error, urllib.request, uuid
from datetime import datetime, timezone

HOST = "api.openai.com"
REFERENCE = "reference.png"          # identity anchor (permission required
                                     # if it depicts a real person)
MODEL = "YOUR_TOP_IMAGE_MODEL"       # best image model your key offers
FALLBACK_MODEL = "YOUR_FALLBACK_IMAGE_MODEL"
MAX_ATTEMPTS = 2                     # hard bound: retries + fallback + cost
AUTH_HEADER = "Bearer YOUR_API_KEY"  # placeholder; vault injects the real one

EXPRESSIONS = [
    "laughing mid-sentence", "playful pout", "one-eye wink",
    "shy smile looking down", "serious and calm", "surprised delight",
    "eyes closed, smiling", "looking sideways away from camera",
    "three-quarter turn, chin slightly down",
]

STANDING_RULES = (
    "Same person as the reference image: identical face and identity, "
    "do not redesign the character. Expression/mood for this shot: {expr}. "
    "Natural head angle, different from a straight-on default pose. "
    "Candid phone-camera photo: natural skin texture, realistic light, "
    "slight imperfections, no beauty filter, no polished AI/studio look. "
    "Correct anatomy, normal hands with five fingers."
)

def build_multipart(fields, file_field, file_path):
    boundary = "----photo" + uuid.uuid4().hex
    body = b""
    for name, value in fields.items():
        body += (f"--{boundary}\r\nContent-Disposition: form-data; "
                 f'name="{name}"\r\n\r\n{value}\r\n').encode()
    ctype = mimetypes.guess_type(file_path)[0] or "image/png"
    with open(file_path, "rb") as f:
        data = f.read()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; "
             f'name="{file_field}"; filename="{os.path.basename(file_path)}"'
             f"\r\nContent-Type: {ctype}\r\n\r\n").encode() + data
    body += f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"

def generate(scene, expr_index, opener=urllib.request.urlopen,
             sleep=time.sleep, out_dir="character-pics"):
    prompt = scene + " " + STANDING_RULES.format(
        expr=EXPRESSIONS[expr_index % len(EXPRESSIONS)])
    # Minimal log: hash + expression + date, not full prompt text.
    print(json.dumps({"date": datetime.now(timezone.utc).isoformat(),
                      "expr_index": expr_index,
                      "prompt_sha256": hashlib.sha256(
                          prompt.encode()).hexdigest()[:16]}))
    models = [MODEL, FALLBACK_MODEL]
    for attempt in range(MAX_ATTEMPTS):
        body, ctype = build_multipart(
            {"model": models[min(attempt, 1)], "prompt": prompt,
             "size": "1024x1024", "quality": "high"},
            "image", REFERENCE)
        req = urllib.request.Request(
            f"https://{HOST}/v1/images/edits", data=body, method="POST",
            headers={"Content-Type": ctype, "Authorization": AUTH_HEADER})
        try:
            with opener(req, timeout=180) as r:
                payload = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            # Moderation/other 4xx: do not retry, do not evade. Transient
            # 429/5xx or model-unavailable: one bounded retry/fallback.
            if e.code not in (404, 429, 500, 502, 503) or \
                    attempt == MAX_ATTEMPTS - 1:
                raise
            sleep(min(2 ** attempt * 5, 30))
    image_b64 = payload["data"][0]["b64_json"]
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(
        out_dir, datetime.now().strftime("%Y%m%d-%H%M%S") + ".png")
    with open(path, "wb") as f:
        f.write(base64.b64decode(image_b64))
    return path

if __name__ == "__main__":
    print(generate(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0))
```

This replaces the earlier non-runnable skeleton: the multipart encoding,
bounded retry/fallback, and response handling are concrete. What remains
runtime-specific is credential injection (vault surrogate vs placeholder
header) and your model's exact field values — verify `size`/`quality`
against the current OpenAI Images API docs for your model, and treat the
code as mock-tested (below), not live-verified as written.

Mock tests (fake opener; no network, no credits spent):

```python
# test_photo_mocks.py — generate/build_multipart in scope, REFERENCE set
# to a temp file, AUTH_HEADER left as the placeholder.
import base64, io, json, os, tempfile, urllib.error

class FakeResponse(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): self.close()

png = base64.b64encode(b"fake-png").decode()
with tempfile.TemporaryDirectory() as d:
    ref = os.path.join(d, "reference.png"); open(ref, "wb").write(b"ref")
    globals()["REFERENCE"] = ref
    seen = {}
    def opener(req, timeout):
        seen["body"] = req.data
        return FakeResponse(json.dumps(
            {"data": [{"b64_json": png}]}).encode())
    out = generate("coffee on a balcony", 3, opener=opener,
                   sleep=lambda s: None, out_dir=d)
    assert open(out, "rb").read() == b"fake-png"
    assert b'name="image"' in seen["body"] and b"shy smile" in seen["body"]

    # Moderation-style 400 is never retried (no evasion loop).
    attempts = {"n": 0}
    def blocked(req, timeout):
        attempts["n"] += 1
        raise urllib.error.HTTPError(req.full_url, 400, "blocked", {}, None)
    try:
        generate("x", 0, opener=blocked, sleep=lambda s: None, out_dir=d)
        raise AssertionError("should have raised")
    except urllib.error.HTTPError:
        assert attempts["n"] == 1
print("mock tests passed")
```

## Permissions, external services, side effects, expected costs

- **Permissions:** outbound HTTPS to `api.openai.com`; read access to the
  reference image; write access to the output folder.
- **External services:** OpenAI Images API.
- **Side effects:** each generation spends API credit. Generated files
  accumulate — prune or archive old outputs.
- **Expected costs:** per-image API pricing at the quality/size you choose;
  top model + high quality is the expensive end. Budget per batch, not per
  image, if you generate carousels.

## Example inputs and outputs

Input:

```text
python3 photo_agent.py "morning coffee on a balcony, city waking up behind her" 3
```

Output: a timestamped PNG path, e.g. `character-pics/20260101-070000.png`,
showing the reference character with expression #3 from the rotation
(shy smile looking down), candid light, same face as the reference.

## Limitations

- Identity consistency is strong but not perfect; the visual check step is
  not optional, especially for profile pictures and close-ups.
- **Moderation wording matters — within the rules.** Loaded wording can be
  blocked at the input stage even for a genuinely safe, fully clothed
  scene; describing that safe scene in neutral fashion vocabulary is
  accurate description, not evasion. It must never be used to disguise a
  disallowed request, and a blocked request must not be routed to another
  service to evade the block. Keep generated people clearly adult and
  fictional or consented, with permission for any real reference identity.
- Retries/cost are bounded (see `MAX_ATTEMPTS`); prompt logs are minimised
  (hash, not full text) and expired on a retention schedule.
- A single reference anchors one look. Costume/age/hair changes fight the
  anchor; expect more rejects for radical restyles.
- The expression rotation only works if the agent actually advances it and
  checks the result. A fixed "head straight, gentle smile" rule — the obvious
  first draft — produces identical-looking photos; that rule was removed in
  the original setup for exactly this reason.
- No video from an images-only key. See the video-generation-pipeline
  plug-in for motion.

## How it was tested

Evidence status: author-reported production experience (December 2026) for
the consistent-character pattern below. The multipart implementation,
bounded retries, and log minimisation above were revised on 2026-12-17
after review (the previous example raised `NotImplementedError`) and are
covered by the mock tests in this file; as written the code is not
live-verified against the OpenAI API. Re-check the official OpenAI Images
API reference for your model's fields before first paid use, and start
with manual approval for batches.

- First test generation verified visually: same character as the reference,
  no repeated head tilt, hands normal.
- Batch use over many days for a social profile: the same-expression failure
  was observed, diagnosed to an over-rigid standing rule, and fixed by
  mandating varied expression/mood/head angle on every generation; a
  varied-pose carousel was then judged the most realistic set yet.
- Moderation behaviour tested with loaded vs neutral garment wording:
  loaded wording blocked at input, neutral fashion wording passed.
- Key capabilities checked via the models list before assuming video access
  (none present on that key).
