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
- Transcribe voice notes with the gateway's Scribe route before replying,
  in the language spoken — only for recordings I sent for that purpose or
  where the sender consented to external transcription. Private recordings
  from other people are not sent to a third-party processor without
  appropriate consent. Do not rely on the chat app's automatic transcript
  when the gateway is available.
- For a talking reel, generate the voice file FIRST, then use an
  audio-conditioned video route that accepts that exact file as input, or
  mux the exact voice track in post-production. A text prompt alone cannot
  guarantee exact audio preservation or lip sync — verify the output audio
  (duration/waveform/transcript) before delivering. Never use a video
  model's native generated voice when I have approved a gateway voice.
- Verify the connector with a harmless read (list voices) before the first
  real generation, and report which workspace/voice actually answered.
- If you (re)deploy the gateway as a Cloudflare Worker, never export an
  injectable test helper such as handleRequest(request, env, fetchImpl)
  directly as the fetch handler: Cloudflare calls the handler as
  fetch(request, env, ctx), where ctx is an ExecutionContext, not fetch.
  Wrap it instead — export default { fetch(request, env, ctx) {
  return handleRequest(request, env); } }; — per
  https://developers.cloudflare.com/workers/runtime-apis/handlers/fetch/
```

## Step-by-step setup

1. **Create the ElevenLabs key(s).** In ElevenLabs, create an API key per
   workspace you want to expose. Note which plan each workspace is on; library
   or cloned voices may be plan-gated.
2. **Deploy the gateway.** A minimal Worker-style gateway needs three routes
   (adapt names to your implementation):
   - `GET /v1/voices?workspace=<name>` — list voices for a workspace. The
     gateway's own route may stay `/v1/voices`, but upstream it must call
     ElevenLabs **`GET /v2/voices`** (the old upstream `GET /v1/voices` is
     deprecated) and follow pagination (`page_size` / `next_page_token`)
     until `has_more` is false. Official reference:
     https://elevenlabs.io/docs/api-reference/voices/search
   - `POST /v1/tts` — JSON `{workspace, voice_id, text, model_id?}`; returns
     audio bytes (or a JSON envelope with a download URL).
   - `POST /v1/transcribe` — multipart audio upload; returns transcript JSON.
     Implemented in the example below as a forwarding route; confirm the
     current ElevenLabs speech-to-text endpoint/fields in their docs before
     relying on it (labelled implementation task until you run it live).
   The gateway checks the caller's Bearer token, looks up the workspace's
   ElevenLabs key from its own secret store, and forwards to
   `api.elevenlabs.io` with the `xi-api-key` header. It must also: reject
   missing gateway credentials and unknown workspaces (own-property check,
   e.g. `Object.hasOwn`, so `constructor` is not a workspace), validate
   voice/model inputs against allow-lists (including the transcription
   model), enforce request size with a **bounded body read** — never trust
   `Content-Length`, which is optional and client-controlled; stream the
   body and abort over the limit, for JSON and multipart alike — verify
   the actual multipart file field is a file with an allowed audio type
   and size before forwarding, enforce rate/cost limits, return sanitised
   errors (never forward upstream error bodies or secrets verbatim), and
   refuse redirects on credential-carrying requests. On Cloudflare
   Workers the production export must be a wrapper —
   `export default { fetch(request, env, ctx) { return handleRequest(request, env); } };`
   — because Cloudflare passes an `ExecutionContext` as the third
   argument (`ctx`), not a `fetch` function, so an injectable
   `handleRequest(request, env, fetchImpl)` must never be exported
   directly as the handler:
   https://developers.cloudflare.com/workers/runtime-apis/handlers/fetch/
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

Gateway sketch (Cloudflare Worker style; adapt to your platform). This is
a hardened skeleton: validation, limits, sanitised errors, redirect
refusal, upstream `/v2/voices` pagination, and a transcribe forwarder are
shown; the in-memory rate limiter is per-isolate only — use your platform's
durable store (KV/Durable Object/Redis) for a real global limit.
`handleRequest(request, env, fetchImpl)` below is an injectable helper kept
only so mock tests can stub the upstream; it is **not** the Worker handler.
Cloudflare invokes the exported handler as `fetch(request, env, ctx)` with
an `ExecutionContext` third argument, so the production export at the end
wraps the helper and drops `ctx` instead of letting it land in `fetchImpl`:
https://developers.cloudflare.com/workers/runtime-apis/handlers/fetch/

```js
// Secrets: GATEWAY_TOKEN, ELEVENLABS_KEY_MAIN, ELEVENLABS_KEY_ALT
const WORKSPACES = {
  main: (env) => env.ELEVENLABS_KEY_MAIN,
  alt:  (env) => env.ELEVENLABS_KEY_ALT,
};
const MODELS = new Set(["eleven_multilingual_v2"]); // TTS allow-list
const TRANSCRIBE_MODELS = new Set(["scribe_v1"]);   // transcription allow-list
const AUDIO_TYPES = new Set([
  "audio/mpeg", "audio/mp4", "audio/x-m4a", "audio/wav", "audio/x-wav",
  "audio/ogg", "audio/webm", "audio/flac",
]);
const MAX_TEXT = 2000;          // characters per TTS request (cost bound)
const MAX_AUDIO_BYTES = 25 * 1024 * 1024;
const MAX_JSON_BYTES = 64 * 1024;
const MAX_MULTIPART_BYTES = MAX_AUDIO_BYTES + 64 * 1024; // fields + overhead
const RATE = { limit: 30, windowMs: 60_000 };   // requests per window
const hits = new Map();         // per-isolate sketch; use durable store

function fail(status, error) {
  return Response.json({ error }, { status });  // sanitised, no upstream body
}
function rateLimited(now) {
  const recent = (hits.get("all") || []).filter((t) => now - t < RATE.windowMs);
  recent.push(now); hits.set("all", recent);
  return recent.length > RATE.limit;
}
async function readBounded(request, limit) {
  // Content-Length is OPTIONAL and client-controlled: a missing header
  // must not become 0 and bypass the bound. Read the body as a stream and
  // abort as soon as it exceeds the limit, whatever the header said.
  const declared = Number(request.headers.get("Content-Length"));
  if (Number.isFinite(declared) && declared > limit) return null;
  if (!request.body) return new Uint8Array(0);
  const reader = request.body.getReader();
  const chunks = []; let total = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > limit) { await reader.cancel(); return null; } // too large
    chunks.push(value);
  }
  const out = new Uint8Array(total); let offset = 0;
  for (const chunk of chunks) { out.set(chunk, offset); offset += chunk.byteLength; }
  return out;
}
async function upstream(path, key, init = {}, fetchImpl = fetch) {
  // redirect:"manual" — never follow a redirect carrying credentials.
  const r = await fetchImpl(`https://api.elevenlabs.io${path}`, {
    ...init, redirect: "manual",
    headers: { "xi-api-key": key, ...(init.headers || {}) },
  });
  if (r.status >= 300 && r.status < 400) return null;  // refused redirect
  return r;
}

// Injectable helper for mock tests ONLY — never use this directly as
// the Worker fetch handler. Cloudflare calls fetch(request, env, ctx)
// with an ExecutionContext as the third argument, not a fetch function,
// so ctx would be mistaken for fetchImpl and every upstream call would
// fail. The production wrapper is at the end of this block.
// https://developers.cloudflare.com/workers/runtime-apis/handlers/fetch/
export async function handleRequest(request, env, fetchImpl = fetch) {
    if (!env.GATEWAY_TOKEN ||
        request.headers.get("Authorization") !== `Bearer ${env.GATEWAY_TOKEN}`) {
      return fail(401, "unauthorized");       // missing/wrong credentials
    }
    if (rateLimited(Date.now())) return fail(429, "rate limit exceeded");
    const url = new URL(request.url);
    const workspace = url.searchParams.get("workspace") || "main";
    // Own-property check: "constructor"/"toString" are not workspaces.
    if (!Object.hasOwn(WORKSPACES, workspace)) {
      return fail(400, "unknown workspace");
    }
    const key = WORKSPACES[workspace](env);
    if (!key) return fail(500, "workspace not configured");

    if (url.pathname === "/v1/voices" && request.method === "GET") {
      // Gateway route stays /v1/voices; upstream is GET /v2/voices with
      // pagination. https://elevenlabs.io/docs/api-reference/voices/search
      const voices = []; let token = null;
      for (let page = 0; page < 20; page++) {          // bounded pages
        const q = new URLSearchParams({ page_size: "100" });
        if (token) q.set("next_page_token", token);
        const r = await upstream(`/v2/voices?${q}`, key, {}, fetchImpl);
        if (!r || !r.ok) return fail(502, "voice list failed");
        const data = await r.json();
        voices.push(...(data.voices || []));
        if (!data.has_more || !data.next_page_token) break;
        token = data.next_page_token;
      }
      return Response.json({ voices });
    }

    if (url.pathname === "/v1/tts" && request.method === "POST") {
      const raw = await readBounded(request, MAX_JSON_BYTES);
      if (raw === null) return fail(413, "json body too large");
      let body;
      try { body = JSON.parse(new TextDecoder().decode(raw)); }
      catch { return fail(400, "bad json"); }
      // Valid JSON is not enough: null/array/primitive bodies must be
      // rejected (sanitised 400) before destructuring — destructuring
      // null would throw, and the others have no fields to read.
      if (body === null || typeof body !== "object" || Array.isArray(body)) {
        return fail(400, "json body must be an object");
      }
      const { voice_id, text, model_id = "eleven_multilingual_v2" } = body;
      if (!/^[A-Za-z0-9_-]{8,64}$/.test(voice_id || "")) {
        return fail(400, "invalid voice_id");
      }
      if (!MODELS.has(model_id)) return fail(400, "model not allowed");
      if (typeof text !== "string" || !text || text.length > MAX_TEXT) {
        return fail(400, "text missing or too long");
      }
      const r = await upstream(`/v1/text-to-speech/${voice_id}`, key, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, model_id }),
      }, fetchImpl);
      if (!r) return fail(502, "upstream redirect refused");
      if (!r.ok) return fail(r.status === 402 ? 402 : 502, "tts failed");
      return new Response(r.body, {
        headers: { "Content-Type": r.headers.get("Content-Type") || "audio/mpeg" },
      });
    }

    if (url.pathname === "/v1/transcribe" && request.method === "POST") {
      // Implementation task until run live: forward the multipart upload to
      // the current ElevenLabs speech-to-text endpoint; confirm its path
      // and required fields (e.g. model_id) in the official docs first.
      // Bounded read FIRST: no Content-Length header can bypass the cap.
      const raw = await readBounded(request, MAX_MULTIPART_BYTES);
      if (raw === null) return fail(413, "audio too large");
      let form;
      try {
        form = await new Request(request.url, {
          method: "POST", headers: request.headers, body: raw,
        }).formData();
      } catch { return fail(400, "bad multipart body"); }
      const file = form.get("file");
      // Verify the ACTUAL multipart field: it must be a file (Blob/File),
      // non-empty, within the audio bound, and an allowed audio type.
      // A plain string field named "file" is rejected, never forwarded.
      if (!(file instanceof Blob)) return fail(400, "missing audio file");
      if (file.size === 0 || file.size > MAX_AUDIO_BYTES) {
        return fail(413, "audio too large");
      }
      if (!AUDIO_TYPES.has(file.type)) {
        return fail(415, "unsupported audio type");
      }
      const model_id = form.get("model_id") || "scribe_v1";
      if (typeof model_id !== "string" || !TRANSCRIBE_MODELS.has(model_id)) {
        return fail(400, "model not allowed");
      }
      // Forward only the verified file + allow-listed model, nothing else.
      const forward = new FormData();
      forward.set("file", file, file.name || "audio");
      forward.set("model_id", model_id);
      const r = await upstream("/v1/speech-to-text", key,
                               { method: "POST", body: forward }, fetchImpl);
      if (!r) return fail(502, "upstream redirect refused");
      if (!r.ok) return fail(502, "transcription failed");
      const data = await r.json();
      return Response.json({ text: data.text || "",
                             language: data.language_code || null });
    }

    return fail(404, "not found");
}

// Production Worker handler: Cloudflare passes (request, env, ctx), so
// wrap the injectable helper and do NOT forward ctx as fetchImpl; the
// helper then uses the real global fetch. This is the only default
// export, and handleRequest is never the handler itself.
// https://developers.cloudflare.com/workers/runtime-apis/handlers/fetch/
export default { fetch(request, env, ctx) { return handleRequest(request, env); } };
```

Agent-side helper sketch (Python; token comes from the vault surrogate, never
from a file or environment variable you type by hand). Includes a working
`transcribe` command shape (multipart), so the helper is not missing the
command the prompt promises:

```python
#!/usr/bin/env python3
"""Voice gateway helper. Token lives in the agent's secure vault."""
import json, mimetypes, os, sys, urllib.request, uuid

HOST = "your-gateway.example.workers.dev"
MAX_AUDIO_BYTES = 25 * 1024 * 1024   # mirror the gateway bound client-side
AUDIO_TYPES = {"audio/mpeg", "audio/mp4", "audio/x-m4a", "audio/wav",
               "audio/x-wav", "audio/ogg", "audio/webm", "audio/flac"}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused: credentials not forwarded")

def build_multipart(fields, file_field, file_path):
    boundary = "----gateway" + uuid.uuid4().hex
    body = b""
    for name, value in fields.items():
        body += (f"--{boundary}\r\nContent-Disposition: form-data; "
                 f'name="{name}"\r\n\r\n{value}\r\n').encode()
    ctype = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
    if file_field == "file" and ctype not in AUDIO_TYPES:
        raise ValueError(f"unsupported audio type: {ctype}")
    if os.path.getsize(file_path) > MAX_AUDIO_BYTES:
        raise ValueError("audio file too large")   # fail before uploading
    with open(file_path, "rb") as f:
        data = f.read(MAX_AUDIO_BYTES + 1)        # bounded read, re-check
    if len(data) > MAX_AUDIO_BYTES:
        raise ValueError("audio file too large")
    body += (f"--{boundary}\r\nContent-Disposition: form-data; "
             f'name="{file_field}"; filename="{os.path.basename(file_path)}"'
             f"\r\nContent-Type: {ctype}\r\n\r\n").encode() + data
    body += f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"

def call(path, payload=None, multipart=None):
    if multipart is not None:
        data, ctype = multipart
    elif payload is not None:
        data, ctype = json.dumps(payload).encode(), "application/json"
    else:
        data, ctype = None, "application/json"
    request = urllib.request.Request(
        f"https://{HOST}{path}", data=data,
        headers={"Content-Type": ctype},
        method="POST" if data is not None else "GET",
    )
    # add_surrogate_to_request(request, "custom.voice-gateway",
    #                          allowed_hosts=[HOST])  # vault Bearer token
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
    elif cmd == "transcribe":
        # Only for recordings you have consent to send for transcription.
        body = build_multipart({"workspace": "main"}, "file", sys.argv[2])
        print(call("/v1/transcribe?workspace=main", multipart=body).decode())
```

Mock tests (fakes only; no network, no credits spent):

```python
# test_gateway_helper_mocks.py — build_multipart / NoRedirect in scope.
import os, tempfile
with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as f:
    f.write(b"fake-audio"); path = f.name
body, ctype = build_multipart({"workspace": "main"}, "file", path)
assert b"fake-audio" in body and b'name="file"' in body
assert ctype.startswith("multipart/form-data; boundary=")
# Client-side bound mirrors the gateway: oversized audio fails locally.
saved = MAX_AUDIO_BYTES
MAX_AUDIO_BYTES = 4
try:
    build_multipart({"workspace": "main"}, "file", path)
    raise AssertionError("oversized audio must be rejected")
except ValueError:
    pass
finally:
    MAX_AUDIO_BYTES = saved
os.unlink(path)
try:
    NoRedirect().redirect_request(None, None, 302, "Found", {}, "https://x.test/")
    raise AssertionError("redirect must be refused")
except RuntimeError:
    pass
print("mock tests passed")
```

Gateway-side regression tests with a mocked upstream (no network, no
credits). The key cases: an oversized upload with **no Content-Length
header** and a non-file multipart field must both be rejected with **zero
upstream requests**; the **exported** Worker handler must work when
Cloudflare passes an `ExecutionContext`-shaped third argument (stubbing
the global `fetch`, since the wrapper deliberately takes no injectable
fetch); non-object JSON bodies (`null`, arrays, primitives) must be
rejected with a sanitised `400`; and an upstream error body must never
appear in the gateway response:

```js
// test_gateway_mocks.mjs — gateway code above saved as ./gateway.mjs;
// handleRequest takes an injectable fetch so upstream can be counted,
// and the default export is the production Worker handler under test.
import worker, { handleRequest } from "./gateway.mjs";
import assert from "node:assert";

const env = { GATEWAY_TOKEN: "test-token", ELEVENLABS_KEY_MAIN: "test-key" };
let upstreamCalls = 0;
const fakeFetch = async () => {
  upstreamCalls++;
  return Response.json({ text: "hello", language_code: "en" });
};
const auth = { Authorization: "Bearer test-token" };

// 1. Oversized upload, NO Content-Length: streamed body over the bound
//    must abort with 413 before any upstream request. (A missing header
//    previously became 0 and bypassed the 25 MiB check.)
{
  const chunk = new Uint8Array(1024 * 1024).fill(65);
  const stream = new ReadableStream({
    start(controller) {
      for (let i = 0; i < 30; i++) controller.enqueue(chunk); // ~30 MiB
      controller.close();
    },
  });
  const req = new Request(
    "https://your-gateway.example.workers.dev/v1/transcribe", {
      method: "POST", duplex: "half", body: stream,
      headers: { ...auth,
                 "Content-Type": "multipart/form-data; boundary=x" },
    });
  assert.equal(req.headers.get("Content-Length"), null);
  const res = await handleRequest(req, env, fakeFetch);
  assert.equal(res.status, 413);
  assert.equal(upstreamCalls, 0);            // nothing forwarded
}

// 2. Non-file multipart field named "file": rejected, zero upstream.
{
  const form = new FormData();
  form.set("file", "not-a-file");            // plain string, not a Blob
  form.set("model_id", "scribe_v1");
  const req = new Request(
    "https://your-gateway.example.workers.dev/v1/transcribe",
    { method: "POST", headers: auth, body: form });
  const res = await handleRequest(req, env, fakeFetch);
  assert.equal(res.status, 400);
  assert.equal(upstreamCalls, 0);
}

// 3. Wrong audio type, disallowed transcription model, prototype-polluting
//    workspace name, and oversized JSON: all rejected, zero upstream.
{
  const badType = new FormData();
  badType.set("file", new Blob(["x"], { type: "text/plain" }), "x.txt");
  let res = await handleRequest(new Request(
    "https://your-gateway.example.workers.dev/v1/transcribe",
    { method: "POST", headers: auth, body: badType }), env, fakeFetch);
  assert.equal(res.status, 415);

  const badModel = new FormData();
  badModel.set("file", new Blob(["x"], { type: "audio/ogg" }), "x.ogg");
  badModel.set("model_id", "not-allow-listed");
  res = await handleRequest(new Request(
    "https://your-gateway.example.workers.dev/v1/transcribe",
    { method: "POST", headers: auth, body: badModel }), env, fakeFetch);
  assert.equal(res.status, 400);

  res = await handleRequest(new Request(
    "https://your-gateway.example.workers.dev/v1/voices?workspace=constructor",
    { headers: auth }), env, fakeFetch);
  assert.equal(res.status, 400);             // Object.hasOwn, not `in`

  res = await handleRequest(new Request(
    "https://your-gateway.example.workers.dev/v1/tts", {
      method: "POST",
      headers: { ...auth, "Content-Type": "application/json" },
      body: JSON.stringify({ voice_id: "YOUR_VOICE_ID",
                             text: "x".repeat(200_000) }),
    }), env, fakeFetch);
  assert.equal(res.status, 413);             // oversized JSON bounded too
  assert.equal(upstreamCalls, 0);
}

// 4. EXPORTED handler with a Cloudflare-shaped third argument: ctx is an
//    ExecutionContext, not fetch. The wrapper must drop it and use the
//    real (here stubbed) global fetch, so the upstream call succeeds.
//    Exporting handleRequest directly would call ctx as fetch and fail.
//    https://developers.cloudflare.com/workers/runtime-apis/handlers/fetch/
{
  const realFetch = globalThis.fetch;
  const seenUrls = [];
  globalThis.fetch = async (url) => {
    seenUrls.push(String(url));
    return Response.json({
      voices: [{ name: "Example Voice" }], has_more: false,
    });
  };
  try {
    const ctx = { waitUntil() {}, passThroughOnException() {} };
    const res = await worker.fetch(new Request(
      "https://your-gateway.example.workers.dev/v1/voices",
      { headers: auth }), env, ctx);
    assert.equal(res.status, 200);
    const data = await res.json();
    assert.equal(data.voices[0].name, "Example Voice");
    assert.equal(seenUrls.length, 1);
    assert.ok(seenUrls[0].includes("/v2/voices"));  // upstream reached
  } finally {
    globalThis.fetch = realFetch;             // always restore the stub
  }
}

// 5. JSON bodies that parse but are not objects (null, array, string,
//    number, boolean): sanitised 400 before destructuring, zero upstream.
{
  for (const rawBody of ["null", "[]", '"text"', "42", "true"]) {
    const res = await handleRequest(new Request(
      "https://your-gateway.example.workers.dev/v1/tts", {
        method: "POST",
        headers: { ...auth, "Content-Type": "application/json" },
        body: rawBody,
      }), env, fakeFetch);
    assert.equal(res.status, 400, `body ${rawBody} must be rejected`);
    assert.deepEqual(await res.json(),
                     { error: "json body must be an object" });
  }
  assert.equal(upstreamCalls, 0);
}

// 6. Upstream error stays sanitised: the upstream body (which may carry
//    account detail) is never forwarded to the caller.
{
  const marker = "upstream-internal-detail-marker";
  let errorCalls = 0;
  const failingFetch = async () => {
    errorCalls++;
    return Response.json({ detail: marker }, { status: 500 });
  };
  const res = await handleRequest(new Request(
    "https://your-gateway.example.workers.dev/v1/tts", {
      method: "POST",
      headers: { ...auth, "Content-Type": "application/json" },
      body: JSON.stringify({ voice_id: "voice12345", text: "hello" }),
    }), env, failingFetch);
  assert.equal(errorCalls, 1);
  assert.equal(res.status, 502);
  const text = await res.text();
  assert.ok(!text.includes(marker));         // no upstream body forwarded
  assert.deepEqual(JSON.parse(text), { error: "tts failed" });

  const voicesRes = await handleRequest(new Request(
    "https://your-gateway.example.workers.dev/v1/voices",
    { headers: auth }), env, failingFetch);
  assert.equal(voicesRes.status, 502);
  const voicesText = await voicesRes.text();
  assert.ok(!voicesText.includes(marker));
  assert.deepEqual(JSON.parse(voicesText), { error: "voice list failed" });
}
console.log("gateway mock tests passed");
```

Also test before deploying: missing/wrong gateway token → 401; unknown
workspace → 400; oversized text → 400; upstream 3xx → 502 with no
credential forwarded; `/v2/voices` pagination follows `next_page_token`
until `has_more` is false. (Covered by the mock suite above: the exported
handler called with an `ExecutionContext`-shaped `ctx`, non-object JSON
bodies → sanitised 400, and upstream error bodies never appearing in the
gateway response.)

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
- Cloudflare Workers invoke the exported handler as
  `fetch(request, env, ctx)`; `ctx` is an `ExecutionContext`, not a fetch
  function. Any helper with an injectable third parameter (for example
  `handleRequest(request, env, fetchImpl)` for mock tests) must sit behind
  a wrapper export and must never be exported directly as the handler, or
  live upstream calls will fail even though direct helper calls in tests
  pass: https://developers.cloudflare.com/workers/runtime-apis/handlers/fetch/

## How it was tested

Evidence status: author-reported production experience (December 2026) for
the gateway pattern below. The hardened gateway/helper code above
(validation including non-object JSON rejection, limits, sanitised errors,
redirect refusal, `/v2/voices` pagination, transcribe command, and the
wrapper export for Cloudflare's `fetch(request, env, ctx)` handler
signature) was revised on 2026-12-17 after review and is covered by the
mock tests in this file — including calling the exported handler with an
`ExecutionContext`-shaped `ctx` against a stubbed global fetch; as written
it is not live-verified. Start paid generation in dry-run/manual-approval
mode and cap per-day characters/credits in the gateway.

- Gateway connected to the agent via a Bearer-token custom connector and
  verified with a voice-list read before first generation.
- Voice notes generated through the gateway and delivered in chat; Scribe
  transcription used on incoming voice notes in a non-English language and
  compared against the chat app's automatic transcript (gateway was better).
- Talking-reel method tested end to end: gateway voice file generated first,
  then supplied to an audio-conditioned video route and the output checked;
  the result was judged clearly better than the video model's native voice.
  (A prompt alone would not have guaranteed audio preservation.)
- A library voice returning `402` on a free-plan workspace was reproduced and
  handled by routing that voice to a paid workspace / approved fallback.
