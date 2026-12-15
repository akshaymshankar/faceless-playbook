# 07. Timeline (episodes/<slug>/timeline.json)

Times: seconds, or `"w:12"` (start of word 12 in words.json) or `"w:12.end"`. Prefer word refs: the edit then
follows the recording. Find word numbers with:
`python -c "import json;[print(i,w) for i,w in enumerate(json.load(open('episodes/<slug>/words.json')))]"`

```json
{
 "keywords": ["no battery", "tap to pay"],          // caption words that get the saffron selection box
 "music": true,
 "presenter_height": 640,
 "shots": [
  {"at": 0, "src": "stills/card.png", "focus": [0.49, 0.36], "zoom": [1.0, 1.15]},
  {"at": "w:11", "src": "blender/terminal.mp4", "enter": "zoom",
   "labels": [{"at": "w:14", "point": [0.54, 0.36], "text": "payment terminal", "dx": -60, "dy": -160}]},
  {"at": "w:30", "src": "stills/exploded.png", "enter": "fade", "focus": [0.5, 0.38], "zoom": [1.0, 1.1]}
 ],
 "counters": [{"from": "w:2", "to": "w:9", "value": [0, 35], "suffix": " LPA", "sub": "VISA INDIA"}],
 "sfx": [["ding", "w:20", 0.6]]
}
```
- `focus` = point of the image (fractions) placed at `screen` (default [540, 880]); `zoom` = start/end scale
  over the shot (slow push-in). Use `screen_to` to drift.
- `enter`: `zoom` (zoom-through, default), `fade`, `cut`. A shot lasts until the next one starts.
- `src` can be a PNG/JPG, an MP4/MOV (frames extracted once), or a folder of frames.
- SFX are automatic (whoosh on zoom cuts, pop on labels and face pop-ins); add extras in `sfx`
  (kinds: whoosh, pop, ding, thud, click, tick, riser).
