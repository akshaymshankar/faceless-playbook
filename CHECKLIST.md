# Per-episode checklist

Copy into `episodes/<slug>/status.md` and tick as you go.

## Pre-production
- [ ] `python tools/new_episode.py <slug>`
- [ ] Topic picked (physical mechanisms and relatable systems beat company lists)
- [ ] `script.md` written: hook (opens with the thing, ≤ 4 s), one concrete story, simple steps, CTA "Comment X"
- [ ] Shot list in `script.md`: every 1.5-3 s a new visual; each shot marked STILL (ChatGPT) or BLENDER
- [ ] Akshay approved the script

## Voice
- [ ] Akshay recorded the narration in one quiet room, phone close, read from `script.md`
- [ ] File dropped in `<media>/episodes/<slug>/input/`
- [ ] `clean_voice.py` run, listened to `build/voice.wav` (no clipping, pauses tight)
- [ ] `transcribe.py` run, `words.json` spot-checked (names spelled right, match ratio ≥ 0.85)

## Face (≈ 20 %)
- [ ] `pick_popins.py`: hook + CTA + 2-3 moments, total 18-22 %
- [ ] `face_segments.py` (source is `lipsync.mp4`, nothing else)
- [ ] `lipsync.py` (LatentSync on the Nitro; ElevenLabs only if Akshay OKs credits)
- [ ] `key_face.py`, one keyed frame checked (no green fringe, no chair)

## Visuals
- [ ] ChatGPT stills generated from the prompts in `script.md`, saved to `stills/` with the shot names
- [ ] Blender shots rendered to `blender/` (1080x1920, 30 fps, names match the shot list)
- [ ] `timeline.json` written: shots, labels, counters, keywords

## Render + QA
- [ ] `build.py --stills` at hook, each pop-in and CTA: framing OK, captions readable, nothing hidden by the face
- [ ] Full render `build.py` → `final/<slug>_vN.mp4`
- [ ] `check_episode.py` passes
- [ ] Watched end to end with sound: lips match, music under voice, no dead air
- [ ] Akshay approved → post
