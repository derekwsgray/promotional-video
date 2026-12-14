# Edit

The edit is `scripts/edit/cut.py`, driven by `edit/edl.json`; start from `edl.example.json`, a real 56.5 s pitch layout. To make a cut:
1. Copy `scripts/edit/` to `promo-video/edit/`.
2. Fill in the EDL.
3. Run `python3 cut.py`. It renders each segment, joins them, lays the overlays on top, mixes the voice, music and sound effects, and normalizes loudness. It prints the timeline as it goes.

## Timing to the voice

1. **Beat starts.** Beat 1 starts at about 0.3 s. Each later beat starts at the previous start, plus that beat's length, plus the gap (0.45 s).
2. **Sentence starts within a beat.** Find them with silencedetect, then match each pause to the script's punctuation. Picture changes land on these points.

```bash
ffmpeg -i beatN.wav -af silencedetect=n=-40dB:d=0.12 -f null - 2>&1 | grep silence_
```

3. **Segment lengths.** Each segment's length is `(out − in) / speed`. Choose speeds so the segments in a slot add up to the slot's length. Check the timeline `cut.py` prints against the beat starts.

## Pacing

- Speed-ramp waits (AI thinking, jobs, page loads) at 3–5×, and put the "Sped up" badge over them.
- Keep the key action at 1× or slow it a little: a column moving, a colour landing, the result appearing.
- Jump-cut a long take into 1–1.5 s moments: prompt, reaction, prompt, result.
- Hold the last frame of a graphic (`hold` in the EDL) rather than stretching it.
- Before cutting into a take, find any reload skeleton or spinner in it, and cut past it.

## Sound

- **Ducking.** The music is sidechain-compressed by the voice.
- **Music level.** Set `music.gain` in the EDL so the music sits about 10 dB under the voice before ducking. As a guide, the voice is about −25 LUFS raw and the music about −35 LUFS. The first mix had the music louder than the voice; measure both:

```bash
ffmpeg -i x.wav -af ebur128 -f null - 2>&1 | grep "I:"
```

- **The user's ear.** They make the final call on the music level, so change `music.gain` in steps of about 2 dB (×1.26). Final loudness is fixed afterwards, so raising the music makes the voice slightly quieter.
- **Sound effects.** `sfx` entries play a synthesized ping, or a WAV file, at a set time.
- **Loudness.** `cut.py` measures the mix, then applies one linear gain to the target (−14 LUFS) through a −1.5 dBTP limiter. Single-pass `loudnorm` misses the target by about 1 LU.

## Review

1. Pull a timestamped contact sheet at each sentence start, at the reveal, and at each graphic. Check:
   - the picture matches the words
   - overlays are readable
   - no loading states made it in.
2. Send the cut to the user. Ask them to judge the sync and the music by ear, and to watch once muted.

## Final export

1. Run `ffmpeg -i cut.mp4 -c copy -movflags +faststart final.mp4`.
2. Verify the length, resolution, frame rate and codecs with ffprobe.
3. Verify integrated loudness and true peak with `ebur128=peak=true`.
