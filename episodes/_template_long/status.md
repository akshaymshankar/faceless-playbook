# Status (long-form)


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
