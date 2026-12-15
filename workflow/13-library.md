# 13. Timeline v2 (library engine, reels + long-form)

New episodes use v2: `episodes/<slug>/timeline.json` with `"engine": 2`, rendered by `tools/assemble.py`.
(v1 `shots` timelines still render with `tools/build.py`; don't convert an episode mid-production.)
Component catalog: `library/README.md`. Working example: `episodes/_demo/timeline.json` (reel) and
`episodes/_demo-long/` (long-form, chapters, B-roll, reel cuts).

```json
{
 "engine": 2,
 "format": "reel",                       // or "long"; --format overrides at render time
 "captions": {"keywords": ["no battery", "tap to pay"], "ranges": [{"from": 0, "to": "say:pay?@end", "style": "punch"}]},
 "music": {"mood": "trap"},              // false = no bed
 "presenter": {"place": "bottom-center"},// optional; defaults per format
 "fx": {"dust": 1, "grain": 1, "vignette": 1, "leak": 0},
 "scenes": [
  {"at": 0, "preset": "hero-still", "src": "stills/s01.png", "focus": [0.49, 0.38]},
  {"at": "say:So how does", "type": "parallax", "dof": 1, "focusZ": [["say:So how", -0.25], ["say:half", 0.35]],
   "layers": [{"src": "stills/s02.png", "z": 0.35, "fit": 0.95, "blend": "lighten"}, {"src": "stills/card_cut.png", "z": -0.25, "fit": 0.6}]},
  {"at": "say:Let's design", "type": "title", "kicker": "Let's design", "title": "Tap to pay", "enter": "flash"},
  {"at": "say:Inside the card", "preset": "exploded-3", "open": ["say:Inside", "say:copper coil"],
   "layers": [{"src": "layers/plastic.png"}, {"src": "layers/coil.png"}, {"src": "layers/chip.png"}],
   "labels": [{"at": "say:copper coil", "layer": 1, "point": [0.88, 0.2], "text": "copper coil", "dx": 40, "dy": -150}]},
  {"at": "say:sends it to your bank", "preset": "bright-flow", "nodes": [...], "edges": [...]},
  {"at": "say:Comment TAP", "preset": "cta-comment", "word": "TAP"}
 ],
 "overlays": [{"type": "counter", "from": "say:under half", "to": "say:second?@end", "value": [0, 0.3], "decimals": 2, "suffix": " s", "sub": "TAP TO APPROVED"}],
 "sfx": [["impact", "say:three hundred"]]
}
```

## Times
Anywhere: seconds, `"w:12"` / `"w:12.end"`, or **`"say:<phrase>"`** (first word of the phrase, searched forward from the
previous time; `@end` = end of the phrase; `+0.3` / `-0.2` offsets). Use `say:` refs: the timeline is written on script
day against draft timings (`tools/draft_words.py`) and re-times itself when the real recording is transcribed.
If a phrase repeats, quote more words. A fuzzy match prints a WARNING: check it.

## Sources
`stills/x.png`, `blender/x.mp4` or `blender/x/` (frames + tracks.json), `layers/x.png` = episode media folder.
`lib:stills/...` = shared still library, `broll:...` = shared B-roll library. `{"reel": "...", "long": "..."}` = per-format file.
Plates on black get feathered edges automatically when they don't fill the frame, so one square plate works in both formats.

## Checks before a full render
```
python tools/assemble.py <slug> --sheet 2               # contact sheet every 2 s -> build/<format>/sheet_<format>.jpg
python tools/assemble.py <slug> --stills 0.5 4 9        # exact frames
python tools/assemble.py <slug> --format reel --sheet 3 # long timeline seen as a reel (layout sanity)
python tools/assemble.py <slug> --range 300 360         # 1 minute of a long render
```
assemble prints **MISSING MEDIA** and **PACE** warnings (nothing new on screen for > 3.6 s in a reel / > 9 s long-form:
add a label, a beat, split the scene, or set `long_ok` when holding is intended, e.g. a chapter card).
Full render: `python tools/assemble.py <slug> [--workers 4]` → `final/<slug>_<format>_vN.mp4` (never overwrites).
On the Nitro a 60 s reel renders in about a minute; a 20 min long-form in roughly 30-60 min with 4 workers.
