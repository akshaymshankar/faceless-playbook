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

## Phrase anchors (prefer these)
`"p:next the race"` = start of the first match of those words in words.json, `"p:too late.end"` = its end,
`"p:So next time+0.5"` = with an offset. Punctuation and case are ignored. Phrase anchors survive small
differences between the script and the recording, so a timeline can be written before the voice arrives.

## fx (code-drawn motion graphics over the hero)
`"fx": [{"kind": ..., "at": ..., "until": ..., ...}]`, positions in screen px (1080x1920; keep 400-1250 clear of
captions and the face). Kinds (see `FX` in engine/scene.html):
- `title` logo (`img`) + typed `text` + `sub`; `dim` black overlay (`alpha`); `flash` (`rgb`, `alpha`, `dur`)
- `text` big mono number/word (`size`, `color`, `sub`) or a `pill` chip (step labels, buttons)
- `swarm` dots converging on `target` (optional `winner_at`, `winner_text`)
- `packets` bot (red, bounce off `shield_x`) vs human (orange, pass) traffic
- `otp` digits typing into boxes at `center`, then a tick
- `flap` split-flap digit at `pos`, `seq: [["1", t], ["0", t]]`
- `phones` two code-drawn phones (`names`, `states: [{at, left:{big|icon|text}, right:{...}}]`)
- `stamp` slammed text; `screen` phone-screen states (`rect`, `states` with icon tick/cross/rupee, title, sub, sms, glitch)
- `path` beams between `points` with `names`, a travelling packet (`move: {at, to, slow, text}`), `break_at` flicker
- `timer` countdown ring (`run_from`/`run_to` drive the clock, `at`/`until` only show it)
- `ledger` two-column match rows (`bad` row unmatched); `route` stations line with segment `fills`; `checkbox`
Example: episodes/ep04-irctc-tatkal/timeline.json.
