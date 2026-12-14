"""An original music bed, synthesized and shaped to the cut's sections.

    uv run --with numpy --with scipy python music.py [music.json]   # writes the "out" WAV (48 kHz stereo)

music.json:
{
  "out": "music.wav", "end": 56.5, "bpm": 120, "key": "A", "seed": 7,
  "sections": [
    {"from": 0,     "to": 12,    "chords": "dark", "pad": 0.2},                                  # pad only
    {"from": 12,    "to": 22.8,  "chords": "dark", "kick": true, "hats": true, "arp": 2},      # pulse
    {"from": 22.8,  "to": 33.9,  "chords": "dark", "kick": true, "hats": true, "arp": 4, "bass": true,
                                 "cutoff": [1200, 3200]},                                        # build
    {"from": 36.29, "to": 48.6,  "chords": "lift", "kick": true, "hats": true, "arp": 4, "bass": true},
    {"from": 48.6,  "to": 52.6,  "chords": "resolve", "arp": 2}
  ],
  "riser": [33.9, 34.97],     # noise riser into the hit (optional)
  "hits": [34.97],            # kick + boom + chord on the punchline (optional)
  "tail": 52.6                # last chord rings out from here to the end
}
Progressions (minor key): dark = i–VI–i–VI, lift = VI–III–VII–i, resolve = VI–III, tense = i–VII–VI–V.
Gaps between sections are silence: use them to drop out before a hit.
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

CFG_PATH = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("music.json")).resolve()
CFG = json.loads(CFG_PATH.read_text())
SR, END = 48000, CFG["end"]
BEAT = 60 / CFG.get("bpm", 120)
N = int(SR * END)
rng = np.random.default_rng(CFG.get("seed", 7))
ROOT = {"C": 48, "C#": 49, "D": 50, "D#": 51, "E": 52, "F": 53, "F#": 54, "G": 55, "G#": 56, "A": 57, "A#": 58, "B": 59}[CFG.get("key", "A")]


def triad(deg):  # scale degree in natural minor → MIDI triad
    steps = [0, 2, 3, 5, 7, 8, 10]
    notes = [ROOT + steps[(deg + k) % 7] + 12 * ((deg + k) // 7) for k in (0, 2, 4)]
    return notes


PROG = {"dark": [0, 5, 0, 5], "lift": [5, 2, 6, 0], "resolve": [5, 2], "tense": [0, 6, 5, 4]}
L, R = np.zeros(N), np.zeros(N)


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def env(n, a, r):
    e = np.ones(n)
    ai, ri = int(a * SR), int(r * SR)
    if ai:
        e[:ai] = np.linspace(0, 1, ai)
    if ri:
        e[-ri:] *= np.linspace(1, 0, ri)
    return e


def saw(f, n, detune=0.0):
    t = np.arange(n) / SR
    return sum(2 * ((t * f * (1 + d) + rng.random()) % 1) - 1 for d in (-detune, 0, detune)) / 3


def lowpass(x, cutoff):
    return sosfilt(butter(2, min(cutoff, SR / 2 - 100) / (SR / 2), output="sos"), x)


def add(x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    j = min(N, i + len(x))
    if j > i:
        L[i:j] += x[: j - i] * gain * (1 - pan) / 2 ** 0.5
        R[i:j] += x[: j - i] * gain * (1 + pan) / 2 ** 0.5


def pad(chord, at, dur, gain, cutoff):
    n = int(dur * SR)
    x = lowpass(sum(saw(hz(m), n, 0.004) for m in chord) / len(chord), cutoff) * env(n, min(0.8, dur / 3), min(1.2, dur / 2))
    add(x, at, gain, -0.3)
    add(np.roll(x, 600), at, gain, 0.3)


def kick(at, gain=0.9):
    t = np.arange(int(0.35 * SR)) / SR
    add(np.sin(2 * np.pi * np.cumsum(50 + 90 * np.exp(-t * 30)) / SR) * np.exp(-t * 9), at, gain)


def hat(at):
    n = int(0.06 * SR)
    x = rng.standard_normal(n)
    add((x - lowpass(x, 7000)) * np.exp(-np.arange(n) / SR * 70), at, 0.12, 0.25)


def pluck(note, at, pan, cutoff):
    n = int(0.45 * SR)
    add(lowpass(saw(hz(note), n) * np.exp(-np.arange(n) / SR * 7), cutoff), at, 0.07, pan)


def bass(note, at, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    add((np.sin(2 * np.pi * hz(note - 12) * t) + 0.3 * lowpass(saw(hz(note - 12), n), 400)) * env(n, 0.01, 0.1), at, 0.35)


def section(s):
    t0, t1 = s["from"], s["to"]
    chords = [triad(d) for d in PROG[s.get("chords", "dark")]]
    c0, c1 = s.get("cutoff", [900, 1300])
    bar, t, k = 4 * BEAT, t0, 0
    while t < t1 - 0.05:
        ch = chords[k % len(chords)]
        cut = c0 + (c1 - c0) * (t - t0) / max(1e-6, t1 - t0)
        pad(ch, t, min(bar, t1 - t) + 0.6, s.get("pad", 0.22), cut)
        for b in range(4):
            tb = t + b * BEAT
            if tb >= t1:
                break
            if s.get("kick"):
                kick(tb)
            if s.get("hats"):
                hat(tb + BEAT / 2)
            if s.get("bass"):
                bass(ch[0], tb, BEAT * 0.9)
            arp = s.get("arp", 0)
            for a in range(arp):
                ts = tb + a * BEAT / arp
                if ts < t1:
                    pluck(ch[(b * arp + a) % 3] + 12, ts, (-0.5, 0.5)[a % 2], cut * 2.5)
        t += bar
        k += 1


for s in CFG["sections"]:
    section(s)
if CFG.get("riser"):
    a, b = CFG["riser"]
    n = int((b - a) * SR)
    add(lowpass(rng.standard_normal(n), 2500) * np.linspace(0, 1, n) ** 2, a, 0.08)
for h in CFG.get("hits", []):
    kick(h, 1.1)
    n = int(1.4 * SR)
    add(lowpass(rng.standard_normal(n), 300) * np.exp(-np.arange(n) / SR * 3), h, 0.35)
    pad(triad(0) + [ROOT - 12], h, 1.4, 0.3, 2200)
if CFG.get("tail") is not None:
    pad([ROOT - 12] + triad(0) + [ROOT + 10], CFG["tail"], END - CFG["tail"], 0.26, 1400)

mix = np.stack([L, R], axis=1)
fade = int(2.5 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 2
mix /= np.max(np.abs(mix)) * 1.12
out = (CFG_PATH.parent / CFG.get("out", "music.wav")).resolve()
with wave.open(str(out), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print(f"→ {out} ({END}s)")
