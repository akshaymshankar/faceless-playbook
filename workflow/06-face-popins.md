# 06. Face pop-ins (lip-sync from lipsync.mp4 only)

The ONLY face source is `lipsync.mp4` in the media root (Akshay's PC: `C:\Faceless\lipsync .mp4`;
88 s, green screen, 1440x2560). Never use any other face footage.

```
python tools/face_segments.py <slug>        # cuts a face clip + voice slice per pop-in
python tools/lipsync.py <slug>              # LatentSync, free, local GPU
python tools/key_face.py <slug>             # green screen -> transparent PNG frames
```

## LatentSync 1.5 install (once, on the Nitro)
Needs ~8 GB VRAM. In "Anaconda Prompt" (install Miniconda first: `winget install Anaconda.Miniconda3`):
```
cd C:\tools
git clone https://github.com/bytedance/LatentSync
cd LatentSync
conda create -y -n latentsync python=3.10.13
conda activate latentsync
pip install -r requirements.txt
huggingface-cli download ByteDance/LatentSync-1.5 whisper/tiny.pt --local-dir checkpoints
huggingface-cli download ByteDance/LatentSync-1.5 latentsync_unet.pt --local-dir checkpoints
```
Then in `config.local.json` set `latentsync_dir` (C:\tools\LatentSync) and `latentsync_python`
(`...\miniconda3\envs\latentsync\python.exe`). Test on one segment: `python tools/lipsync.py <slug> --only 0`.
If the mouth looks soft, try `--steps 30`; if it jitters, lower `--guidance` to 1.2.
If the repo's requirements fail on Windows, use WSL2 Ubuntu with the same commands (`source setup_env.sh`).

## Fallbacks
- Under 8 GB VRAM: MuseTalk 1.5 (lighter, real-time class) or the ElevenLabs route below.
- ElevenLabs lip-sync (costs ~20 credits per second, ask Akshay first, one take):
  `python tools/face_segments.py <slug> --concat` → upload `build/face/popins_face.mp4` + `popins_voice.wav`
  to an ElevenLabs flow, lip-sync with veed-lipsync, download the result as `build/face/popins_synced.mp4`,
  then `python tools/key_face.py <slug> --from-concat <path to popins_synced.mp4>`.
- Layout preview only: `python tools/lipsync.py <slug> --engine copy` (mouth not synced, never publish).

## Look
Presenter sits bottom-centre, about a third of the frame tall, pops up with a small overshoot, fades out at the
bottom so the chair never shows. Same placement for every pop-in (speedy_devv style).
