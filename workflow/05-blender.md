# 05. Blender shots (brother)

For shots marked BLENDER in `script.md`. These are motion pieces stills can't do: exploded views animating
apart, data packets flying between servers, counters on screens, camera fly-throughs.

Delivery spec (the engine depends on this):
- 1080x1920, 30 fps, exact duration in the shot list (+0.5 s handle at the end).
- Background pure black (or transparent RGBA PNG sequence). Keep the bottom third empty for the face pop-in.
- Look: dark, photo-real, orange (#FF6B2C) rim / key light, slow camera push-in, shallow depth of field, subtle
  bloom. EEVEE is fine for most shots; Cycles for hero close-ups if render time allows.
- Output: either `blender/<shotid>.mp4` (H.264, high quality) or a PNG folder `blender/<shotid>/0001.png ...`.
- No text in the render: the engine adds labels and captions so they stay consistent.

Free assets: Poly Haven (HDRIs, materials, models, CC0), Sketchfab (check licence), BlenderKit free tier.
Tip: build a reusable `.blend` with the studio lighting, black world and camera rig, and only swap the object.

Claude can help on the Nitro: it can write Blender Python (`blender -b file.blend -P script.py -a`) to build or
render a shot headless.

## Shots built entirely in code (Claude)
`blender/tap_mechanism.py` is a full photoreal mechanism one-take (tap-to-pay: exploded card, chip module flip,
antenna coil, terminal reader coil, 13.56 MHz field, data exchange, EMV status lights). No external assets.
- Preview (any machine, even without a GPU): `blender -b -P blender/tap_mechanism.py -- --preview --stills 1 200 270 500 600 --out out/`
- Final on the Nitro: `blender -b -P blender/tap_mechanism.py -- --gpu --anim --out <media>/episodes/<slug>/blender/tap/`
  then `ffmpeg -framerate 30 -i <dir>/%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p tap.mp4`
- The cloud can run Blender too: `pip install bpy` (PyPI wheel) + `apt install libegl1 libgl1`, then
  `python blender/tap_mechanism.py -- ...` with the same flags (CPU Cycles, previews only).
Use it as the template for the next mechanism (copy, swap the models, keep lights/camera/render setup).
