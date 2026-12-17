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
- If moderation blocks a prompt, reword it more mildly (describe the garment
  or scene in neutral fashion terms) and retry once. Do not try to route the
  same blocked request through another service to evade the block.
- Keep a log of prompts used so expressions/settings do not repeat.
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
4. **Write the helper** (skeleton below) with the standing rules as a constant
   appended to every scene prompt, an expression/mood rotation list, and a
   fallback model.
5. **Test one image** and inspect it: same face as reference, hands normal,
   expression as requested, candid rather than glossy.
6. **Test a batch of five** with different scenes and confirm no two share an
   expression/head angle. Tune the rotation list until that holds.
7. **Wire delivery**: save outputs with timestamped names; if publishing,
   hand off to a posting queue rather than posting ad hoc.

## Sanitised example code

```python
#!/usr/bin/env python3
"""Character photo agent: fixed reference face + standing prompt rules."""
import base64, json, sys, urllib.request, uuid
from datetime import datetime

HOST = "api.openai.com"
REFERENCE = "reference.png"          # your character's identity anchor
MODEL = "YOUR_TOP_IMAGE_MODEL"       # best image model your key offers
FALLBACK_MODEL = "YOUR_FALLBACK_IMAGE_MODEL"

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

def generate(scene: str, expr_index: int) -> str:
    prompt = scene + " " + STANDING_RULES.format(
        expr=EXPRESSIONS[expr_index % len(EXPRESSIONS)])
    # Multipart POST to https://api.openai.com/v1/images/edits with fields:
    #   model, prompt, image=@reference.png, size, quality
    # Auth header is injected by the vault surrogate mechanism:
    #   Authorization: Bearer <surrogate for custom.openai>
    # On a model-unavailable error, retry once with FALLBACK_MODEL.
    # Save the returned base64 image to a timestamped file and return its path.
    raise NotImplementedError("wire the multipart request for your agent runtime")

if __name__ == "__main__":
    print(generate(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0))
```

The multipart wiring is intentionally left as a skeleton: exact form encoding
helpers differ per agent runtime. The verified pattern is the endpoint
(`POST /v1/images/edits`), the reference-image input, Bearer auth to
`api.openai.com` only, and the standing-rules prompt construction.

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
- **Moderation wording matters.** Suggestive wording can be blocked at the
  input stage even for fully clothed scenes. Neutral fashion vocabulary
  ("white crochet beach cover-up dress", "satin slip dress") passes where
  loaded words fail. Reword mildly; never route a blocked request to another
  service to evade a safety block, and keep generated people clearly adult
  and fictional or consented.
- A single reference anchors one look. Costume/age/hair changes fight the
  anchor; expect more rejects for radical restyles.
- The expression rotation only works if the agent actually advances it and
  checks the result. A fixed "head straight, gentle smile" rule — the obvious
  first draft — produces identical-looking photos; that rule was removed in
  the original setup for exactly this reason.
- No video from an images-only key. See the video-generation-pipeline
  plug-in for motion.

## How it was tested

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
