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

## Blender kit (v2): reusable hero scenes as code, both aspects
`blender/kit/kit.py` is the shared studio (lights, camera rig with DOF, materials, parts, render settings, track export);
`blender/kit/scenes/` are reusable shots driven by JSON specs in `blender/kit/specs/`:
- `exploded_stack.py`: device layers float apart with saffron edge glow while the camera orbits (card, phone, any stack).
- `data_flow.py`: real objects (phone, card, servers) joined by light paths, packets fly on cue, servers blink.
- `hero_turntable.py`: one built-in part or a downloaded model (.glb/.obj/.fbx/.blend), orbit + push-in + shallow DOF.
```
blender -b -P blender/kit/scenes/data_flow.py -- --preview --stills 1 120 200 --out out/          # quick check (CPU ok)
blender -b -P blender/kit/scenes/data_flow.py -- --gpu --anim --aspect long --spec blender/kit/specs/tatkal_route.json --out <media>/episodes/<slug>/blender/s05_long/
blender -b -P blender/kit/scenes/data_flow.py -- --gpu --anim --aspect reel --spec ... --out <media>/episodes/<slug>/blender/s05_reel/
```
Render every hero shot in both aspects (the camera fits the short side, so framing holds) and use
`"src": {"reel": "blender/s05_reel", "long": "blender/s05_long"}` in the timeline. Each render folder gets a
`tracks.json` (2D positions of the named anchors), so engine labels can follow 3D parts: `labels[].track = "chip"`.
New shot type? Add a scene script that imports `kit` instead of copying lighting/materials into a one-off file.
Cloud sessions can preview with the `bpy` pip module (CPU, ~1-2 s per 40% frame); finals on the Nitro GPU.
