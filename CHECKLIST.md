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

# Long-form episode (16:9) + its reels (v2)

## Script day
- [ ] `week.py new` (or `new_episode.py <slug> --long`)
- [ ] `script.md`: chapters, one story, cues (`> broll:` / `> still:` / `> 3d:`), Shots table (3D only for 3-5 hero moments)
- [ ] 3-4 reel stretches in `reels.json` + hook and CTA takes listed
- [ ] Akshay approved the script
- [ ] `draft_words.py` + `timeline.json` (`say:` refs) + `assemble.py --silent --sheet 5` in both formats
- [ ] `week.py pack`: recording sheet, image session, blender brief, B-roll needs

## Production
- [ ] Recording session done (long + takes, names as on the sheet)
- [ ] Image session done, stills saved by shot id; reusable ones added to `library/stills.json`
- [ ] 3D hero shots rendered in both aspects (tracks.json next to frames)
- [ ] `clean_voice` → `transcribe` (match ratio ≥ 0.85) → `broll.py match` (gaps sent to Akshay) → `broll.py place`
- [ ] `pick_popins` (~20%, bottom-right) → face steps
- [ ] `assemble.py --sheet 5`: no MISSING MEDIA, PACE warnings fixed, captions readable, nothing under the face
- [ ] `--range` spot checks at the cold open, one chapter change, one 3D shot, the CTA; then full render

## Reels from it
- [ ] `cut_reels.py <long>`; per reel: transcribe (if takes), `pick_popins`, face, `assemble.py --sheet 2`, render
- [ ] Each reel: hook opens with the thing (≤ 4 s), new visual every 1.5-3 s, CTA comment box
- [ ] Akshay approved long + reels
