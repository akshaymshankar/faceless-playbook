"""Step 2. Clean Akshay's raw recording into build/voice.wav (48 kHz mono, -16 LUFS).

    python tools/clean_voice.py <slug> [--keep-pauses] [--pause 0.30]

- high-pass 80 Hz, light FFT denoise, loudness normalise
- trims silence at the start and end
- by default shortens every pause longer than --pause seconds down to --pause (reel pacing)
Free and local. Never send the recording to a paid voice changer.
"""
import argparse
import sys

from common import episode_dir, ffmpeg, probe_duration, run

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--keep-pauses", action="store_true")
ap.add_argument("--pause", type=float, default=0.30)
ap.add_argument("--input", help="raw recording (default: the only audio file in <episode>/input)")
a = ap.parse_args()

ep = episode_dir(a.slug)
src = a.input
if not src:
    found = [p for p in (ep / "input").glob("*") if p.suffix.lower() in (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".mp4")]
    if len(found) != 1:
        sys.exit(f"Expected exactly one recording in {ep / 'input'}, found: {[p.name for p in found]}")
    src = found[0]

f = ["highpass=f=80", "afftdn=nf=-25",
     # trim leading silence
     "silenceremove=start_periods=1:start_duration=0:start_threshold=-45dB:start_silence=0.08"]
if not a.keep_pauses:
    f.append(f"silenceremove=stop_periods=-1:stop_duration={a.pause}:stop_threshold=-42dB:stop_silence={a.pause}")
# trim trailing silence (reverse trick)
f += ["areverse", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.25", "areverse",
      "loudnorm=I=-16:TP=-1.5:LRA=11"]
out = ep / "build" / "voice.wav"
out.parent.mkdir(parents=True, exist_ok=True)
run([ffmpeg(), "-y", "-v", "error", "-i", src, "-af", ",".join(f), "-ac", "1", "-ar", "48000", out])
print(f"{out}  ({probe_duration(out):.2f} s, raw was {probe_duration(src):.2f} s)")
