# 11. B-roll (Akshay supplies clips, Claude tags and places them)

One shared library for every episode: `<media>/broll/<topic>/<clip>.mp4` (Google Drive). Metadata in git:
`library/broll.json`. Folder and file names seed the tags, so `trains/platform_crowd_morning.mp4` starts tagged.

1. **Index** new clips: `python tools/broll.py index` (probes duration/size, makes 3 thumbnails each).
2. **Tag**: `python tools/broll.py sheet --untagged`, open `<media>/broll/_sheets/sheet_NN.jpg` (Read the image), then per clip
   `python tools/broll.py tag <id> "railway, platform, crowd, morning" --desc "Chennai Central, crowd boarding" [--best 2 9]`.
   Tags = what is visibly in frame (objects, place, mood, time of day). `--best` = usable seconds (skip shaky starts).
3. **Match** against the script: `python tools/broll.py match <slug>` reads `> broll:` cues in `## Narration`
   (`--auto` also tries uncued sentences) and writes `episodes/<slug>/broll_plan.json`: one clip per beat, never reused
   in an episode while others fit, scored on tag/description overlap with synonyms and on length.
   Low scores become **GAPS** with search words: list them to Akshay (`week.py pack` writes them to `broll_needs.md`).
4. **Place**: `python tools/broll.py place <slug>` adds `broll-film` scenes at `say:<first words of the beat>`;
   re-running replaces earlier auto placements (`auto_broll: true`), hand-placed scenes are kept.
5. Check with `assemble.py <slug> --sheet 5`. In reels B-roll is centre-cropped to 9:16: if the subject is off-centre,
   set `"focus": [fx, fy]` on that scene.

Rules: B-roll supports the story, it never replaces the hero. Use it for context beats (crowds, places, people using the
thing); mechanisms are explained with stills, diagrams and 3D. Only clips Akshay supplied or that are free to use (Pexels,
Pixabay, own footage); note the source in the clip `desc`.
