# Faceless reels: agent instructions

You are producing short vertical reels (1080x1920, 30 fps, 45-90 s) for Akshay's tech-breakdown channel
("Let's design X"). Read this file, then only the workflow step you are on. Do not re-derive the pipeline.

## Hard rules (never break)
1. **Voice = Akshay's own raw recording.** He uploads it; you never generate narration with TTS.
2. **Face = only `lipsync.mp4`** in the media root (on Akshay's PC it is `C:\Faceless\lipsync .mp4`, with a space).
   No other face video, photo or avatar, ever. `tools/common.py` enforces this.
3. **Face on screen ≈ 20% of the duration**, as pop-ins at the bottom (hook, CTA, 2-3 credibility moments).
   Never the whole video. `tools/pick_popins.py` does this.
4. **Hero visuals:** photo-real stills from ChatGPT (Akshay's signed-in browser, no paid image APIs) +
   Blender motion graphics / 3D shots (brother, on the Acer Nitro). The engine adds push-ins, labels, captions.
5. **Spend nothing by default.** Whisper, lip-sync (LatentSync on the Nitro GPU), music and SFX are free and local.
   ElevenLabs is a fallback for lip-sync only, pop-in segments only, one take, after asking Akshay.
6. **Never commit secrets or media.** Keys live in env vars / `config.local.json` (git-ignored).
   Media lives in the media root (synced by Google Drive), not in git.
7. Style: dark, cinematic, speedy_devv quality bar, original branding (saffron `#FF6B2C`). See `style/style-guide.md`.
   Hooks open with the company/thing, never "Bro". CTA: "Comment X and I'll send you the prep materials."

## Where things are
- `CHECKLIST.md`: the per-episode checklist. Copy its boxes into `episodes/<slug>/status.md` and tick as you go.
- `workflow/NN-*.md`: one short guide per step. Read only the one you need.
- `tools/`: one script per step (Python 3.10+). `engine/`: canvas renderer (Node + puppeteer).
- `episodes/<slug>/`: tracked text for an episode (script.md, timeline.json, words.json, popins.json, status.md).
- Media root (`config.local.json` → `media_root`, default `C:\Faceless`):
  `lipsync .mp4` and `episodes/<slug>/{input,stills,blender,build,final}/`.

## Pipeline (commands run from the repo root)
| # | Step | Who | Command / action |
|---|------|-----|------------------|
| 0 | New episode | Claude | `python tools/new_episode.py <slug>` |
| 1 | Script + shot list | Claude, Akshay approves | fill `episodes/<slug>/script.md` (workflow/01) |
| 2 | Record + clean voice | Akshay records, Claude cleans | drop file in `input/`, `python tools/clean_voice.py <slug>` |
| 3 | Word timings + captions | Claude | `python tools/transcribe.py <slug>` |
| 4 | Pick face moments (20%) | Claude | `python tools/pick_popins.py <slug>` |
| 5 | Hero stills | Claude via ChatGPT in browser | save PNGs to `stills/` (workflow/04) |
| 5b| Blender shots | Brother | render to `blender/` (workflow/05) |
| 6 | Face pop-ins | Claude on the Nitro | `face_segments.py` → `lipsync.py` → `key_face.py` (workflow/06) |
| 7 | Timeline | Claude | write `episodes/<slug>/timeline.json` (workflow/07) |
| 8 | Check frames, then render | Claude | `python tools/build.py <slug> --stills 1 5 12`, then `python tools/build.py <slug>` |
| 9 | QA + deliver | Claude, Akshay approves | `python tools/check_episode.py <slug>` (workflow/09) |

## Working style
- Akshay writes casually; reply in short plain sentences. He is in India (IST).
- Show cheap previews first (`--stills`, a 10 s test) before full renders.
- After each step, update `episodes/<slug>/status.md` and commit text files (`git add episodes/<slug> && git commit`).
- If a rule here is wrong or a step changed, fix this repo in the same session so the next session inherits it.

## Two formats, one library (v2, from 2026-12-15)
- **Long-form 16:9 (~20 min, 2 a week) is scripted first; 3-4 reels (9:16) are cut from each.** `workflow/10-long-form.md`.
- **Batch the week**: one script day, one recording session, one ChatGPT image session (`tools/week.py`, `workflow/12-weekly-batch.md`).
- **Full 3D only for hero moments** (3-5 per long video, reused in its reels). Elsewhere: 2.5D stills, diagrams, B-roll.
- New episodes use the library engine: `timeline.json` with `"engine": 2` + `tools/assemble.py` (`workflow/13-library.md`).
  Each video is assembly: components and presets in `library/README.md`, 3D scenes in `blender/kit/`. If a setup is
  built twice, make it a preset or kit spec. v1 (`build.py` + `scene.html`) stays for episodes already in progress.
- Write times as `"say:<phrase>"` and draft timings with `tools/draft_words.py` so the timeline exists before recording.
- B-roll: Akshay supplies clips in `<media>/broll/`; Claude indexes, tags (looks at contact sheets), matches and places
  them with `tools/broll.py` and lists gaps (`workflow/11-broll.md`).
- Check `assemble.py --sheet` in BOTH formats before full renders; fix every PACE and MISSING MEDIA warning.

| # | Step (v2) | Command |
|---|-----------|---------|
| 0 | Week + episodes | `python tools/week.py new <week> --long <slug> --reels <r1> <r2> <r3>` |
| 1 | Long script, reels.json, timeline on draft timings | `python tools/draft_words.py <slug>`, `python tools/assemble.py <slug> --silent --sheet 5` |
| 1b| Session sheets | `python tools/week.py pack <week>` |
| 2-4 | Voice, timings, face moments | as v1 (clean_voice, transcribe, pick_popins) |
| 5 | Stills / 3D / B-roll | image session, `blender/kit` (brother), `python tools/broll.py index / match / place <slug>` |
| 8 | Check + render | `python tools/assemble.py <slug> --sheet 5`, `--range a b`, then full `--workers 4` |
| 10 | Reels | `python tools/cut_reels.py <long-slug>`, then per reel: transcribe (if takes), pick_popins, face, assemble |
