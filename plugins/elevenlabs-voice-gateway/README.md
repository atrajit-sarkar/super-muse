# ElevenLabs Voice Gateway

## Name and purpose

**elevenlabs-voice-gateway** — put a small personal gateway (for example a
Cloudflare Worker) in front of ElevenLabs so your agent holds **one** gateway
token while the gateway holds the ElevenLabs API key(s) server-side. The agent
can then generate voice notes (text-to-speech), transcribe incoming voice notes
(Scribe), and produce the voice track for talking-head reels, without the
ElevenLabs key ever reaching the agent workspace, chat, or logs.

Why a gateway instead of handing the agent the ElevenLabs key directly?

- You can register several ElevenLabs workspaces/keys server-side (for example
  one paid workspace for premium voices and others for overflow) and route by
  a `workspace` parameter. The agent never sees any of them.
- You can revoke or rotate the single gateway token without touching ElevenLabs.
- You can add your own rate limits, allow-lists, and logging in one place.
- Voice IDs and other account details stay in gateway configuration, not in
  prompts or memory files.

## Supported agent / platform and prerequisites

- Any agent that can make HTTPS requests and store one secret in a vault or
  secret manager (this pattern was built and verified with a Muse agent using
  a custom connector: Bearer token, single registered host).
- An ElevenLabs account and API key. Some voices/features need a paid plan;
  a free-plan workspace may return `402` for library voices.
- A place to run the gateway: Cloudflare Workers, a small VPS, a serverless
  function, or any HTTPS endpoint you control.
- Optional: `ffmpeg` if you will mix the voice track under music for reels.

## The exact reusable prompt

Give this to your agent after you have deployed the gateway and stored its
token in the agent's secure vault:

```text
Connect my ElevenLabs voice gateway as a custom connector and use it for all
voice work.

- Gateway base URL: https://your-gateway.example.workers.dev
- Auth: Authorization: Bearer <gateway token from the secure vault>.
  Register only that host. Never ask me to paste the token or any ElevenLabs
  key in chat, and never write either into a file, log, or prompt.
- Build a helper at
  ~/workspace/custom-connectors/custom.voice-gateway/bin/gateway_api.py with
  subcommands: voices, tts, transcribe. It must read the token through the
  vault surrogate mechanism, disable redirects on authenticated requests, and
  print only the result (audio file path, transcript text, or voice names).
- Default voice: the one I name in my config. If a voice returns 402 on one
  workspace, tell me plainly and use the fallback voice/workspace I approved;
  do not silently switch voices.
- Transcribe every voice note I send with the gateway's Scribe route before
  replying, in the language I spoke. Do not rely on the chat app's automatic
  transcript when the gateway is available.
- For a talking reel, generate the voice file FIRST, then hand that exact
  file to the video generator demanding the audio unchanged with lip sync.
  Never use a video model's native generated voice when I have approved a
  gateway voice.
- Verify the connector with a harmless read (list voices) before the first
  real generation, and report which workspace/voice actually answered.
```

## Step-by-step setup

1. **Create the ElevenLabs key(s).** In ElevenLabs, create an API key per
   workspace you want to expose. Note which plan each workspace is on; library
   or cloned voices may be plan-gated.
2. **Deploy the gateway.** A minimal Worker-style gateway needs three routes
   (adapt names to your implementation; these are the shapes this pattern was
   verified with):
   - `GET /v1/voices?workspace=<name>` — list voices for a workspace.
   - `POST /v1/tts` — JSON `{workspace, voice_id, text, model_id?}`; returns
     audio bytes (or a JSON envelope with a download URL).
   - `POST /v1/transcribe` — multipart audio upload; returns `{text, language}`.
   The gateway checks the caller's Bearer token, looks up the workspace's
   ElevenLabs key from its own secret store, and forwards to
   `api.elevenlabs.io` with the `xi-api-key` header.
3. **Store secrets server-side only.** ElevenLabs keys go in the gateway's
   secret store (for example Worker secrets). The gateway token is a separate
   random secret you generate.
4. **Register the gateway token with the agent** through its secure credential
   flow: `auth_scheme: api_key`, `placement: bearer_header`,
   `api_hosts: ["your-gateway.example.workers.dev"]`.
5. **Build the agent-side helper** (skeleton below) and compile-check it.
6. **Verify with a harmless read** — list voices — then one short TTS clip and
   one short transcription before wiring it into any schedule.
7. **Record the defaults** (default voice, fallback voice, which workspace is
   paid) in the connector doc, using voice *names* you are happy to share;
   keep voice IDs in gateway config if you prefer.

## Sanitised example code

Gateway sketch (Cloudflare Worker style; adapt to your platform):

```js
// Secrets: GATEWAY_TOKEN, ELEVENLABS_KEY_MAIN, ELEVENLABS_KEY_ALT
const WORKSPACES = {
  main: (env) => env.ELEVENLABS_KEY_MAIN,
  alt:  (env) => env.ELEVENLABS_KEY_ALT,
};

export default {
  async fetch(request, env) {
    if (request.headers.get("Authorization") !== `Bearer ${env.GATEWAY_TOKEN}`) {
      return new Response("unauthorized", { status: 401 });
    }
    const url = new URL(request.url);

    if (url.pathname === "/v1/voices") {
      const key = WORKSPACES[url.searchParams.get("workspace") || "main"](env);
      return fetch("https://api.elevenlabs.io/v1/voices", {
        headers: { "xi-api-key": key },
      });
    }

    if (url.pathname === "/v1/tts" && request.method === "POST") {
      const { workspace = "main", voice_id, text, model_id } = await request.json();
      const key = WORKSPACES[workspace](env);
      return fetch(`https://api.elevenlabs.io/v1/text-to-speech/${voice_id}`, {
        method: "POST",
        headers: { "xi-api-key": key, "Content-Type": "application/json" },
        body: JSON.stringify({ text, model_id: model_id || "eleven_multilingual_v2" }),
      });
    }

    // Add /v1/transcribe similarly: forward the multipart upload to the
    // ElevenLabs speech-to-text (Scribe) endpoint with the workspace key.
    return new Response("not found", { status: 404 });
  },
};
```

Agent-side helper sketch (Python; token comes from the vault surrogate, never
from a file or environment variable you type by hand):

```python
#!/usr/bin/env python3
"""Voice gateway helper. Token lives in the agent's secure vault."""
import json, sys, urllib.request

HOST = "your-gateway.example.workers.dev"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def call(path, payload=None):
    request = urllib.request.Request(
        f"https://{HOST}{path}",
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json"},
        method="POST" if payload is not None else "GET",
    )
    # add_surrogate_to_request(request, "custom.voice-gateway",
    #                          allowed_hosts=[HOST])  # vault Bearer injection
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=120) as r:
        return r.read()

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "voices":
        print(call("/v1/voices?workspace=main").decode()[:2000])
    elif cmd == "tts":
        audio = call("/v1/tts", {"voice_id": "YOUR_VOICE_ID", "text": sys.argv[2]})
        open("voice-note.mp3", "wb").write(audio)
        print("voice-note.mp3")
```

## Permissions, external services, side effects, expected costs

- **Permissions:** the agent needs outbound HTTPS to your gateway host only.
  The gateway needs outbound HTTPS to `api.elevenlabs.io`.
- **External services:** ElevenLabs (TTS + Scribe), your gateway host.
- **Side effects:** each TTS/transcription call spends ElevenLabs credits on
  the selected workspace. Nothing is posted anywhere by this plug-in itself;
  sending the resulting audio is a separate step your agent takes.
- **Expected costs:** ElevenLabs plan/credit pricing for your usage (short
  voice notes are typically tens of credits each; check your plan's current
  rates). Gateway hosting is usually within a free tier at personal volume.
  A paid workspace may be required for some library/cloned voices — a `402`
  from the API is the signal, not a bug in your gateway.

## Example inputs and outputs

Input:

```text
python3 gateway_api.py tts "Good morning! Your meeting moved to ten."
```

Output:

```text
voice-note.mp3
```

Input: a 20-second voice note in any supported language, uploaded to
`/v1/transcribe`. Output:

```json
{"text": "transcribed words here", "language": "en"}
```

## Limitations

- The gateway is only as available as your hosting; if it is down, voice work
  stops. Keep a plain-language fallback message for that case.
- Plan gating is per workspace and per voice; the same voice name can work on
  one workspace and return `402` on another.
- Do not use multiple accounts/keys to evade a provider's credit limits.
  Registering workspaces you legitimately own for routing/fallback is the
  intended use; rotating accounts to accumulate free credit is not.
- Approval cards in some agent apps are system-controlled; a standing
  "use it without asking me" instruction does not switch those off.
- The transcribe route shape above is a sketch: confirm the current
  ElevenLabs speech-to-text endpoint and fields in their docs before relying
  on it. (Marked untested as written here; the gateway pattern itself —
  Bearer in, `xi-api-key` out, workspace routing, voice listing, TTS — is the
  verified part.)

## How it was tested

- Gateway connected to the agent via a Bearer-token custom connector and
  verified with a voice-list read before first generation.
- Voice notes generated through the gateway and delivered in chat; Scribe
  transcription used on incoming voice notes in a non-English language and
  compared against the chat app's automatic transcript (gateway was better).
- Talking-reel method tested end to end: gateway voice file generated first,
  then handed to a video generator with an "exact audio, lip sync" prompt;
  the result was judged clearly better than the video model's native voice.
- A library voice returning `402` on a free-plan workspace was reproduced and
  handled by routing that voice to a paid workspace / approved fallback.
