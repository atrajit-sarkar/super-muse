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
  3. A separate Instagram Messages connector for DMs (its token can be alive
     even when the Graph app token is dead — treat them as independent).
  4. The browser, when a connector cannot do it or hits a permission issue.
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
- Gateway/connector first, browser only when the connector cannot do it or
  hits a permission problem. A webhook only notifies; it does not publish.
- If the Meta app token dies (403 / "API access blocked"), say so once,
  switch to browser + queues + the Messages connector, and keep working.
  Do not keep retrying the dead token.

QUEUES, NOT AD-HOC POSTS
- Publish through scheduled file queues: post queue, story queue, and
  profile-picture queue, each checked every few minutes, one job per run,
  oldest first. A job is a JSON file naming the media file and caption.
- Probe a queue with a listing that succeeds when empty (find ... -name
  '*.json'), never a shell glob. Empty queue = silent success.
- Always enqueue stories through the story queue, never post them directly.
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
- Bake the song into the video file with ffmpeg before enqueueing. Do not
  rely on an API audio_id: it can publish silent when the platform drops
  the track, and baked audio shows as "original audio". Properly tagged
  song names are only possible from the Instagram app itself.
- Music is reel-only; do not promise music on feed photos/carousels.
- Verify the finished file actually has an audio track, and name the song
  when you tell me it is posted.

DM WATCH
- Check DMs every minute via the Messages connector; reply in character
  when there is something new, stay silent when there is not.
- Keep a seen-state file; advance it only after handling, so a failed run
  retries instead of skipping.
- Inside a run, if a live fast conversation is happening, re-check every
  10-15 seconds for up to about 4 minutes; the scheduler itself cannot fire
  faster than 1 minute.
- If the connector send is denied, fall back to the browser. If rate-limited,
  note it and back off; do not hammer.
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
   probe → take one job → publish → verify live → ledger → move to `done/`;
   on error/uncertainty → move to `held/` and check the live grid.
5. **Grant schedule-scoped permissions** where your agent platform supports
   them, so routine sends do not need approval cards. Cards themselves are
   system-controlled; if no always-allow is offered, the browser is the
   fallback.
6. **Test in order**: one story, one photo post, one reel (check full-screen
   + audio), one DM reply, one profile-picture change. Then enable autonomy.
7. **Turn on story archiving** in the app and create the first highlights by
   hand or cloud phone; afterwards the weekly batch only tops them up.

## Sanitised example code

Queue job and worker sketch:

```json
{"image": "workspace/character-pics/20260101-070000.png",
 "caption": "morning light, no filter needed",
 "created": "2026-01-01T07:00:00+09:00"}
```

```python
#!/usr/bin/env python3
"""One queue run: publish at most one job, exactly once."""
import glob, json, os, shutil, subprocess, sys

QUEUE = "workspace/instagram/post-queue"

def main(publish, is_live_on_grid, append_ledger):
    jobs = sorted(glob.glob(os.path.join(QUEUE, "*.json")))  # empty = success
    if not jobs:
        return
    job_path = jobs[0]
    job = json.load(open(job_path))
    try:
        url = publish(job["image"], job["caption"])   # connector/gateway call
    except Exception:
        # Error != not published. Hold first, then check the live grid.
        held = os.path.join(QUEUE, "held", os.path.basename(job_path))
        shutil.move(job_path, held)
        url = is_live_on_grid(job["image"], job["caption"])
        if not url:
            print("held for manual check:", held)
            return
    append_ledger(job["image"], url)                  # only after verified live
    shutil.move(job_path, os.path.join(QUEUE, "done", os.path.basename(job_path)))
    print("live:", url)
```

Bake a song into a reel and verify it:

```bash
ffmpeg -i reel.mp4 -i song.mp3 -map 0:v -map 1:a -shortest \
  -c:v copy -c:a aac reel-with-song.mp4
ffprobe -v error -select_streams v:0 -show_entries stream=width,height \
  -of csv=p=0 reel-with-song.mp4        # expect 1080,1920
ffprobe -v error -select_streams a -show_entries stream=codec_type \
  -of csv=p=0 reel-with-song.mp4        # expect: audio
```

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
- Tokens die. A dead Graph token with a live Messages token is a normal
  state, not a total outage — design routing for partial failure.
- Frequent DM polling can hit rate limits; the adaptive in-run loop is a
  compromise, not a push channel.
- Autonomy is only as safe as the written scope. Anything outside it —
  collaborators, sponsorships, new formats — needs the owner.
- Endpoint names and CLI commands differ by connector; verify yours with
  harmless reads and mark untested routes as untested.

## How it was tested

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
