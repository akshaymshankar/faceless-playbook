"""Step 6c. Green-screen key the lip-synced clips into transparent PNG frames for the engine.

    python tools/key_face.py <slug> [--from-concat popins_synced.mp4]

lipsync.mp4 is shot on a green screen, so a colour key (no AI matting) is enough.
Writes <media>/episodes/<slug>/build/face/segXX/0000.png ... (RGBA, 30 fps, 720 wide, head-and-torso crop)
--from-concat: first split one joined lip-sync result (ElevenLabs fallback) back into segXX_synced.mp4.
"""
import argparse
import subprocess

import numpy as np
from PIL import Image

from common import episode_dir, ffmpeg, load_json, run

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--from-concat")
ap.add_argument("--top", type=float, default=0.26, help="crop: fraction of the frame height cut from the top (green above the head)")
ap.add_argument("--soft", type=float, nargs=2, default=(14, 34), help="green-dominance ramp for the key")
a = ap.parse_args()

fdir = episode_dir(a.slug) / "build" / "face"
segs = load_json(fdir / "segments.json")["segments"]

if a.from_concat:
    o = 0.0
    for s in segs:
        d = s["end"] - s["start"]
        run([ffmpeg(), "-y", "-v", "error", "-ss", f"{o:.3f}", "-i", a.from_concat, "-t", f"{d:.3f}", "-an",
             "-c:v", "libx264", "-crf", "14", fdir / f"seg{s['k']:02d}_synced.mp4"])
        o += d

W, H = 720, 1280
y0 = int(H * a.top) // 2 * 2
lo, hi = a.soft
for s in segs:
    src = fdir / f"seg{s['k']:02d}_synced.mp4"
    out = fdir / f"seg{s['k']:02d}"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    raw = subprocess.run([ffmpeg(), "-v", "error", "-i", str(src), "-vf", f"fps=30,scale={W}:{H}:flags=lanczos,crop={W}:{H - y0}:0:{y0}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    fh = H - y0
    n = len(raw) // (W * fh * 3)
    fade = np.clip((fh - np.arange(fh)) / (fh * 0.16), 0, 1)
    frames = np.frombuffer(raw, np.uint8)[: n * W * fh * 3].reshape(n, fh, W, 3)
    for i, f in enumerate(frames):
        f = f.astype(np.int32)
        r, g, b = f[..., 0], f[..., 1], f[..., 2]
        spill = g - np.maximum(r, b)
        alpha = 255 - np.clip((spill - lo) * 255 // (hi - lo), 0, 255)
        g2 = np.where(spill > 0, np.maximum(r, b) + spill // 4, g)  # despill: pull green back toward neutral
        alpha = (alpha * fade[:, None]).astype(np.int32)  # fade out the bottom (chair, legs)
        rgba = np.dstack([r, np.minimum(g, g2), b, alpha]).astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(out / f"{i:04d}.png", compress_level=1)
    print(f"seg{s['k']:02d}: {n} frames -> {out}")
