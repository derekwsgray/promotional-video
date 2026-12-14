"""Cut the video from edl.json: footage and graphics timed to the voice, overlays on top, the voice,
sound effects and ducked music underneath, loudness normalized.

    python3 cut.py [edl.json]      # writes the "out" path; prints the timeline as it goes

edl.json (paths relative to the edl file):
{
  "out": "../export/cut.mp4",
  "size": [1920, 1080], "fps": 30, "lufs": -14,
  "vo":   [{"file": "../vo/locked/beat1.wav", "at": 0.3}, ...],
  "segments": [
    {"src": "../graphics/out/pushin.mp4", "in": 0, "out": 7.0},
    {"src": "../capture-out/A-hero-*.mp4", "in": 2.4, "out": 26.0, "speed": 4},
    {"src": "...", "in": 2, "out": 3.9, "crop": [2880, 1620, 120, 230]},     # crop w,h,x,y in source px
    {"src": "../graphics/out/endcard.mp4", "in": 0, "out": 6, "hold": 7.9}   # freeze the last frame to 7.9 s
  ],
  "overlays": [{"file": "../graphics/out/quote.mov", "at": 7.3}],
  "sfx": [{"at": 19.3}, {"at": 30, "file": "whoosh.wav", "gain": 0.5}],    # no file = a soft synthesized ping
  "music": {"file": "music.wav", "gain": 0.1}
}
A src may be a glob; the newest match wins. Segments play in order, back to back.
"""
import glob
import json
import subprocess
import sys
from pathlib import Path

EDL = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("edl.json")).resolve()
CFG = json.loads(EDL.read_text())
BASE = EDL.parent
W, H = CFG.get("size", [1920, 1080])
FPS = CFG.get("fps", 30)
SEGS = BASE / "segs"
SEGS.mkdir(exist_ok=True)


def resolve(p):
    p = str(p)
    if any(c in p for c in "*?["):
        hits = sorted((Path(h) for h in glob.glob(str(BASE / p))), key=lambda f: f.stat().st_mtime)
        if not hits:
            raise SystemExit(f"no file matches {p}")
        return hits[-1]
    return (BASE / p).resolve()


def run(args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def segment(i, s):
    out = SEGS / f"{i:02d}.mp4"
    speed = s.get("speed", 1)
    length = (s["out"] - s["in"]) / speed
    vf = []
    if s.get("crop"):
        cw, ch, cx, cy = s["crop"]
        vf.append(f"crop={cw}:{ch}:{cx}:{cy}")
    vf += [f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos",
           f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2", f"setpts=(PTS-STARTPTS)/{speed}", f"fps={FPS}"]
    hold = s.get("hold")
    if hold and hold > length:
        vf.append(f"tpad=stop_mode=clone:stop_duration={hold - length:.3f}")
        length = hold
    run(["-ss", str(s["in"]), "-to", str(s["out"]), "-i", str(resolve(s["src"])), "-vf", ",".join(vf), "-an",
         "-t", f"{length:.3f}", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(out)])
    return out, length


def main():
    parts, t = [], 0.0
    for i, s in enumerate(CFG["segments"]):
        out, length = segment(i, s)
        print(f"{t:6.2f}–{t + length:6.2f}  {Path(str(s['src'])).name} {s['in']}–{s['out']} ×{s.get('speed', 1)}")
        parts.append(out)
        t += length
    end = CFG.get("end", t)
    lst = SEGS / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    base = SEGS / "base.mp4"
    run(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(base)])

    inputs, fc = ["-i", str(base)], []
    n = 1
    last = "0:v"
    for k, o in enumerate(CFG.get("overlays", [])):
        inputs += ["-i", str(resolve(o["file"]))]
        fc.append(f"[{n}:v]setpts=PTS-STARTPTS+{o['at']}/TB[o{k}]")
        fc.append(f"[{last}][o{k}]overlay=eof_action=pass:format=auto[v{k}]")
        last, n = f"v{k}", n + 1

    voice = []
    for k, v in enumerate(CFG["vo"]):
        inputs += ["-i", str(resolve(v["file"]))]
        ms = int(v["at"] * 1000)
        fc.append(f"[{n}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,adelay={ms}|{ms},apad[vo{k}]")
        voice.append(f"[vo{k}]")
        n += 1
    for k, s in enumerate(CFG.get("sfx", [])):
        ms = int(s["at"] * 1000)
        if s.get("file"):
            inputs += ["-i", str(resolve(s["file"]))]
            src = f"[{n}:a]aresample=48000"
            n += 1
        else:  # a soft two-tone ping
            src = ("aevalsrc='0.25*sin(2*PI*1568*t)*exp(-9*t)+0.15*sin(2*PI*2093*t)*exp(-12*t)':s=48000:d=0.6")
        fc.append(f"{src},aformat=sample_fmts=fltp:channel_layouts=stereo,volume={s.get('gain', 1)},adelay={ms}|{ms},apad[sx{k}]")
        voice.append(f"[sx{k}]")
    fc.append(f"{''.join(voice)}amix=inputs={len(voice)}:normalize=0,asplit[vo][key]")

    music = CFG.get("music")
    if music:
        inputs += ["-i", str(resolve(music["file"]))]
        fc.append(f"[{n}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={music.get('gain', 0.1)}[m]")
        fc.append("[m][key]sidechaincompress=threshold=0.02:ratio=3:attack=30:release=400[md]")
        fc.append(f"[vo][md]amix=inputs=2:normalize=0,atrim=0:{end}[aout]")
    else:
        fc.append(f"[vo]atrim=0:{end}[aout]")
        fc.append("[key]anullsink")

    mixed = SEGS / "mixed.mov"
    run([*inputs, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "[aout]", "-t", f"{end}",
         "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "pcm_s16le", "-ar", "48000", str(mixed)])

    # Loudness: measure, then one linear gain to the target through a −1.5 dBTP limiter.
    meas = subprocess.run(["ffmpeg", "-i", str(mixed), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = float([l for l in meas.splitlines() if l.strip().startswith("I:")][-1].split()[1])
    gain = CFG.get("lufs", -14) - lufs
    out = resolve(CFG.get("out", "cut.mp4"))
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["-i", str(mixed), "-c:v", "copy", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
    print(f"→ {out}  {end:.2f}s  (mix {lufs:.1f} LUFS, gain {gain:+.1f} dB)")


if __name__ == "__main__":
    main()
