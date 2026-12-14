---
name: promotional-video
description: Direct a short promotional, pitch or demo video of a web app with the user, from brief to final export. It covers the script and beat timings, a TTS voice-over, scripted browser footage, HTML overlay graphics, music, and an ffmpeg edit. Use when the user wants a promo video, pitch video, demo reel, product teaser or hackathon submission video for a web project.
---

# Promotional video

You are the director's assistant; the user is the director. Every creative decision is theirs, so put each one to them and record their answer before building on it. A decision you make alone is a retake waiting to happen.

The process has nine stages, each ending on a **gate**: a decision the user confirms. Never start a stage while the previous gate is open.

You cannot hear audio, so you **measure** it instead. Pauses come from silencedetect, levels from ebur128, and timing from the beat timestamps. Tell the user this whenever they ask how something sounds, and ask them to listen.

## The workspace

At the start, create these in the project root:

- `promo-video/`: every script, take, graphic, and export.
- `PROMO-VIDEO-CHECKLIST.md`: the brief, every confirmed decision, the locked script, and a production checklist. This is the **single source of truth**: update it at every gate, and read it first after any context break.

Ask whether these should stay out of git. The default is out: append both paths to `$(git rev-parse --git-common-dir)/info/exclude`, then check that `git status` is clean.

Copy the bundled scripts into the workspace as each stage needs them. They live in this skill's `scripts/` folder, which has `vo/`, `capture/`, `graphics/` and `edit/`. Each script's header says how to run it.

## Stages

### 1. Brief

Use AskUserQuestion, plus follow-ups, to settle each of the following. Show the brief back to the user in the checklist.

- **Length cap** and delivery format. Defaults: ≤ 60 s, 1920×1080, 30 fps, H.264 and AAC, −14 LUFS.
- **Audience and judging criteria**: who decides, and what they score.
- **Thesis**: the one sentence the viewer should leave with.
- **Must-cover points**, in the user's own words.
- **Assets**:
  - quotes
  - screenshots
  - an inspiration piece (an article, a competitor's video)
  - logos
  - brand colours and fonts; look for these in the project itself.
- **Naming**:
  - whether to name clients or keep them generic
  - whether to say the product name aloud or leave it to the logo.
- **Tone**: serious, playful, or newsroom.
- **Captions**: short on-screen titles so the video works muted. Full captions only if asked.

Gate: the user confirms the brief.

### 2. Tools

Run `scripts/check-tools.sh`. It reports, as OK or MISSING:
- ffmpeg, and whether h264_nvenc works
- node, uv and Chrome
- the X display and its monitors

To fix anything missing, see [`references/tools.md`](references/tools.md). State each install command and get a yes before running it.

Gate: every tool reports OK.

### 3. Script

Draft a **beats table** in the checklist with columns Time, Picture and Voice.
- Budget about 2.3 words a second at 1.0× speed, and leave a 0.45 s gap between beats.
- Mark anything that is on screen only, never spoken: quotes, numbers, sources.
- The opening beat earns attention with a hook: a real-world story, a number, a problem.
- The closing beat is the line the user wants remembered.

Show the script to the user and revise it on every note, whether wording, cuts or emphasis, until they say it is locked. Number each version (v1, v2, …) and keep the earlier ones.

Gate: the user says the script is locked.

### 4. Voice

Follow [`references/voice.md`](references/voice.md) to render the script with Kokoro:
1. Render three contrasting voices at 1.0× and send them as MP3s. Ask the user to pick one.
2. Adjust the speed until the voice fits the length cap, and ask the user to confirm it.
3. Check pronunciation of product names, people and acronyms, and fix them with phoneme overrides.
4. Measure the pauses after commas. A pause under 150 ms makes a list blur together, so pad it.

Gate: the user locks the voice, the speed and the per-beat WAVs. Record each beat's length in the checklist.

### 5. Capture

Follow [`references/capture.md`](references/capture.md):
1. Plan one **take** per beat that shows the app. For each, write:
   - what is on screen
   - what happens off camera to set it up
   - which data it needs.
2. Confirm the plan with the user.
3. Confirm the setup with the user:
   - the dev server
   - the data and project to film
   - sign-in, which the user does themselves
   - which monitor to record
   - the browser zoom level
   - dev-tool bubbles to hide.
4. Record each take.
5. Review each take's contact sheet against its plan.
6. Send the user a 1080p preview of each take.

Gate: the user approves each take, or asks for a retake.

### 6. Graphics

From [`references/graphics.md`](references/graphics.md), propose overlay and card ideas, each tied to a beat and one of the brief's points. Let the user pick, cut or add ideas.

Build each graphic as an HTML page, then:
1. Review stills of each one over real footage.
2. Fix any overlap and contrast problems.
3. Render each to video: `.mp4` for full-frame cards, `.mov` with alpha for overlays.
4. Send the user a preview reel.

Gate: the user approves the graphics.

### 7. Music

Ask the user for:
- **Source**: their own track, a royalty-free track they supply, or an original bed synthesized by `scripts/edit/music.py`. It is shaped by `music.json`; start from `music.example.json`. A synthesized bed can sound plain, so offer to swap in a real track.
- **Mood**, and a reference track if they have one.
- **Shape**: where the music builds, drops and hits, tied to beats. For example, drop out on the setup line and hit on the punchline.

Gate: the user confirms the music plan. The level is confirmed by ear in stage 8.

### 8. Edit

Follow [`references/edit.md`](references/edit.md):
1. Fill in `edit/edl.json` from the beat starts and the sentence starts within each beat.
2. Speed-ramp the long waits.
3. Lay the overlays on top and duck the music under the voice.
4. Normalize loudness to the target.
5. Review a timestamped contact sheet at every sentence start.
6. Send the cut to the user.

Iterate on every note.

Gate: the user approves the cut, including the music level, which they judge by ear.

### 9. Export

Run a final check against the brief:
- the length cap
- every must-cover point
- that it works muted
- the judging criteria.

Ask whether any planned piece that is still missing should be built or dropped. Then export with faststart and verify the specs with ffprobe and ebur128. Send the file to the user, and tick the checklist.

## Throughout

- Send every deliverable as it lands (`SendUserFile`), and end each gate with one question.
- Present the app truthfully. Don't fake app behaviour in footage or graphics. A ghosted "your pack here" idea is fine if it reads as hypothetical.
- Third-party material, such as news screenshots and quotes from people, appears as cited reference. Ask the user whether they have the right to use it.
