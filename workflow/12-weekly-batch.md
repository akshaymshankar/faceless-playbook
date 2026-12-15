# 12. The weekly batch

Agreed workflow (2026-12-15): **one script day, one recording session, one ChatGPT image session per week**;
the long video is scripted first and 3-4 reels are cut from it; full 3D only for hero moments.

```
python tools/week.py new 2026-w51 --long lf01-irctc-tatkal --reels lf01r1-bots lf01r2-seat-lock lf01r3-payment
# script day: write episodes/lf01-irctc-tatkal/script.md (+ reels.json), Akshay approves
python tools/draft_words.py lf01-irctc-tatkal      # draft timings -> build the timeline now, preview both formats
python tools/week.py pack 2026-w51                 # recording_sheet.md, image_session.md, blender_brief.md, broll_needs.md
python tools/week.py status 2026-w51
```

| Session | Sheet | Notes |
|---------|-------|-------|
| Script day (Mon) | `script.md`, `reels.json` | Long first. Mark reel stretches, hooks and the CTA word. Timeline drafted the same day with `say:` refs. |
| Recording (Tue, one sitting) | `recording_sheet.md` | Long narration chapter by chapter, then all hook and CTA takes, saved with the listed names. |
| Images (Tue, one sitting) | `image_session.md` | Every STILL for the week, deduped against `library/stills.json`. Square 1:1 plates on black work in both formats. Add good reusable ones to the still library. |
| 3D (Tue-Thu, brother) | `blender_brief.md` | Only hero moments, both aspects, from `blender/kit`. |
| B-roll (any time) | `broll_needs.md` | Akshay drops clips in `<media>/broll/`; Claude indexes, tags, places. |

Reuse first: before writing a new still prompt or 3D brief, check `library/stills.json`, `library/presets/` and
`blender/kit/specs/`. Anything made twice becomes a library item.
