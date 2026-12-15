"""Step 6b. Lip-sync every face segment to its voice slice.

    python tools/lipsync.py <slug> [--engine latentsync|copy] [--steps 20] [--only 0,2]

latentsync (default, FREE, local GPU): LatentSync 1.5 needs ~8 GB VRAM (RTX 4060 laptop OK).
    Set in config.local.json:  "latentsync_dir": "C:\\tools\\LatentSync",
                               "latentsync_python": "C:\\Users\\<you>\\miniconda3\\envs\\latentsync\\python.exe",
                               "latentsync_version": "1.5"   ("1.6" only with 18 GB+ VRAM)
copy: no lip-sync, just copies the face clip (for layout previews only; never publish this).
Fallback when no GPU: ElevenLabs lip-sync on popins_face.mp4 + popins_voice.wav (see workflow/06-face-popins.md);
it costs ~20 credits per second, so only ever send the pop-in segments, one take.
Writes segXX_synced.mp4 next to the inputs.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from common import REPO, episode_dir, load_json, run

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--engine", default="latentsync", choices=["latentsync", "copy"])
ap.add_argument("--steps", type=int, default=20)
ap.add_argument("--guidance", type=float, default=1.5)
ap.add_argument("--only", help="comma list of segment numbers to (re)do")
a = ap.parse_args()

fdir = episode_dir(a.slug) / "build" / "face"
segs = load_json(fdir / "segments.json")["segments"]
only = {int(x) for x in a.only.split(",")} if a.only else None
cfg = json.loads((REPO / "config.local.json").read_text(encoding="utf-8")) if (REPO / "config.local.json").exists() else {}

for s in segs:
    if only is not None and s["k"] not in only:
        continue
    face, voice = fdir / s["face"], fdir / s["voice"]
    out = fdir / f"seg{s['k']:02d}_synced.mp4"
    if a.engine == "copy":
        shutil.copy(face, out)
        continue
    ls_dir = Path(cfg.get("latentsync_dir", ""))
    py = cfg.get("latentsync_python", sys.executable)
    if not (ls_dir / "scripts" / "inference.py").exists():
        sys.exit("Set latentsync_dir in config.local.json (see workflow/00-setup-windows.md).")
    unet_cfg = "configs/unet/stage2_512.yaml" if cfg.get("latentsync_version") == "1.6" else "configs/unet/stage2.yaml"
    run([py, "-m", "scripts.inference", "--unet_config_path", unet_cfg,
         "--inference_ckpt_path", "checkpoints/latentsync_unet.pt",
         "--inference_steps", a.steps, "--guidance_scale", a.guidance, "--enable_deepcache",
         "--video_path", face.resolve(), "--audio_path", voice.resolve(), "--video_out_path", out.resolve()], cwd=ls_dir)
print("done; next: python tools/key_face.py", a.slug)
