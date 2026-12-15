# 04. Hero stills with ChatGPT

Use ChatGPT in Akshay's signed-in browser (Claude desktop built-in browser or Claude in Chrome). No paid image APIs.

Prompt pattern (worked for tap-to-pay):
> Photo-real macro product shot of <object>, <material details>, floating in pure black void, dramatic orange
> rim light from the right, subtle warm haze, shallow depth of field, cinematic, 8k, vertical 9:16,
> object centred in the upper-middle, nothing in the bottom third, no text, no logos.

- Always "pure black background" (the engine blends plates on black) and "nothing in the bottom third"
  (that is where the face pops in).
- Exploded / cutaway views explain mechanisms best ("exploded view of a contactless card: plastic body, copper
  antenna coil, chip, separated layers").
- Real brand logos: download the official logo file, never ask ChatGPT to redraw it.
- Save as `stills/<shotid>.png` in the episode media folder. Downloading in the browser needs Akshay's OK;
  he can also save it himself.
- Note anchor points (fractions 0-1 of width/height) of parts you will label, e.g. chip at [0.24, 0.35].
  Render a still with `build.py --stills` to check where they land.
