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
