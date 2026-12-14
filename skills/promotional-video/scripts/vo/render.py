"""Render the voice-over with Kokoro: one WAV per beat plus a joined take, per voice.

    uv run python render.py [speed] [voice ...]    # render (voices default to script.json's)
    uv run python render.py --scan [voice]         # report the raw pause at each punctuation mark

Reads script.json beside this file:
  beats    list of strings, one per beat
  voices   {"af_heart": "a", ...}  voice → language code (a = American, b = British)
  speed    default speed (1.0)
  gap      silence between beats in full.wav (0.45)
  lexicon  {"Word": "IPA"}  pronunciation overrides, applied as misaki's [Word](/IPA/)
Writes takes/<voice>-s<speed>/beat<N>.wav and full.wav (24 kHz mono).
"""
import json
import pathlib
import re
import sys

import numpy as np
import soundfile as sf
from kokoro import KPipeline

HERE = pathlib.Path(__file__).resolve().parent
CFG = json.loads((HERE / "script.json").read_text())
SR = 24000
GAP = CFG.get("gap", 0.45)
MIN_PAUSE = {",": 0.15, ";": 0.18, ":": 0.18}  # Kokoro often runs list commas together


def with_lexicon(text):
    for word, ipa in CFG.get("lexicon", {}).items():
        text = re.sub(rf"(?<![\[\w]){re.escape(word)}(?![\w\]])", f"[{word}](/{ipa}/)", text)
    return text


def silence_ms(audio, t0, t1):
    """Longest run of quiet 10 ms windows between t0 and t1, in ms."""
    seg = audio[int(max(0, t0) * SR):int(t1 * SR)]
    win = int(0.01 * SR)
    if len(seg) <= win:
        return 0
    rms = np.array([np.sqrt(np.mean(seg[i:i + win] ** 2)) for i in range(0, len(seg) - win, win)])
    thr = 0.02 * np.abs(audio).max()
    best = run = 0
    for quiet in rms < thr:
        run = run + 1 if quiet else 0
        best = max(best, run)
    return best * 10


def pad_pauses(result):
    """Insert silence at each , ; : whose pause is shorter than MIN_PAUSE, at the quietest point."""
    a = result.audio.numpy()
    toks = [t for t in result.tokens if t.start_ts is not None]
    cuts = []
    for i, t in enumerate(toks):
        if t.text not in MIN_PAUSE or i == 0 or i + 1 >= len(toks):
            continue
        t0, t1 = toks[i - 1].end_ts - 0.05, toks[i + 1].start_ts + 0.05
        need = MIN_PAUSE[t.text] - silence_ms(a, t0, t1) / 1000
        if need > 0.01:
            seg = a[int(t0 * SR):int(t1 * SR)]
            win = int(0.01 * SR)
            e = [np.sum(seg[j:j + win] ** 2) for j in range(0, max(1, len(seg) - win), win)]
            cuts.append((int(t0 * SR) + int(np.argmin(e)) * win + win // 2, need))
    for at, need in sorted(cuts, reverse=True):
        a = np.concatenate([a[:at], np.zeros(int(need * SR), dtype=a.dtype), a[at:]])
    return a, len(cuts)


def scan(voice):
    pipe = KPipeline(lang_code=CFG["voices"].get(voice, "a"), repo_id="hexgrad/Kokoro-82M")
    for n, text in enumerate(CFG["beats"], 1):
        for r in pipe(with_lexicon(text), voice=voice, speed=CFG.get("speed", 1.0)):
            a = r.audio.numpy()
            toks = [t for t in r.tokens if t.start_ts is not None]
            for i, t in enumerate(toks):
                if t.text in ",;:.—…" and 0 < i < len(toks) - 1:
                    ms = silence_ms(a, toks[i - 1].end_ts - 0.05, toks[i + 1].start_ts + 0.05)
                    flag = "  <-- runs together" if ms < 80 else ""
                    print(f"beat{n}  {toks[i - 1].text}{t.text} {toks[i + 1].text}: {ms} ms{flag}")


def render(speed, voices):
    for v in voices:
        pipe = KPipeline(lang_code=CFG["voices"].get(v, "a"), repo_id="hexgrad/Kokoro-82M")
        out = HERE / "takes" / f"{v}-s{speed}"
        out.mkdir(parents=True, exist_ok=True)
        parts, report = [], []
        for i, text in enumerate(CFG["beats"], 1):
            padded = [pad_pauses(r) for r in pipe(with_lexicon(text), voice=v, speed=speed)]
            audio = np.concatenate([p[0] for p in padded])
            sf.write(out / f"beat{i}.wav", audio, SR)
            parts += [audio, np.zeros(int(SR * GAP), dtype=audio.dtype)]
            report.append(f"beat{i}: {len(audio) / SR:5.2f}s (+{sum(p[1] for p in padded)} pauses)")
        full = np.concatenate(parts[:-1])
        sf.write(out / "full.wav", full, SR)
        print(v, f"speed {speed}", " | ".join(report), f"| TOTAL {len(full) / SR:.2f}s", f"→ {out}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--scan"]:
        scan(args[1] if len(args) > 1 else next(iter(CFG["voices"])))
    else:
        speed = float(args[0]) if args else CFG.get("speed", 1.0)
        render(speed, args[1:] or list(CFG["voices"]))
