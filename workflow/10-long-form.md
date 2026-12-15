# 10. Long-form (16:9, ~20 min) and the reels cut from it

Agreed with Akshay (2026-12-15): **script the long video first, then cut 3-4 reels from it.** Two long videos a week.

## Script (script day)
`python tools/new_episode.py <slug> --long` → `episodes/<slug>/script.md` from `_template_long`.
- Chapters `### NN Title` (4-7 per video). Say the chapter title aloud: it opens with a chapter card.
- Same voice rules as reels: one concrete relatable story, one mechanism per step, clean Indian English, no fillers.
- Cue lines (not read): `> broll: what it shows`, `> still: s07`, `> 3d: s12`, `> diagram: ...`.
- Write 3-4 **reel-able stretches**: 30-60 s passages that make sense alone. Put them in `## Reel cuts` and in
  `episodes/<slug>/reels.json` (from/to as `say:` refs), each with a hook take and the CTA take.
- `## Shots` table: STILL / 3D / DIAGRAM / BROLL. **Full 3D only for 3-5 hero moments**; long-form leans on 2.5D stills,
  diagrams and B-roll. Hero 3D shots get reused in the reels.

## Pacing (different from reels)
- New visual every 4-8 s (reels: 1.5-3 s). Something still moves every frame (push-ins, packets, typing).
- Chapter card + `chapter` overlay tag top-left for each chapter. A bright beat (`light:true`) every chapter or two.
- Captions `subtitle` style at the bottom; `punch` only for the cold open.
- Face pop-ins bottom-right, about 20% of runtime: chapter openers, the big claim of each chapter, the CTA.
- Music `ambient` (sits lower than in reels), swells on chapter cards automatically.

## Build
Same steps as a reel (`CLAUDE.md`), with `assemble.py` instead of `build.py`:
draft timings (`draft_words.py`) → timeline → `assemble.py --sheet 5` → record → `clean_voice` → `transcribe` →
`broll.py match/place` (workflow/11) → `pick_popins` → face → `assemble.py --range` spot checks → full render `--workers 4`.

## Cut the reels
```
python tools/cut_reels.py <long-slug>
```
For each reel in `reels.json`: cuts the long voice + adds the hook/CTA takes, re-times the long timeline's scenes into a
9:16 reel timeline (chapter cards dropped, captions → speedy, music → trap, CTA comment box added), copies the stills.
Then per reel: `transcribe.py` (only if takes were added), `pick_popins.py`, face steps, `assemble.py <reel> --sheet 2`,
tighten anything that holds too long for a reel (PACE warnings), render.
