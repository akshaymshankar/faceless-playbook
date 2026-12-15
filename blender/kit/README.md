# Blender kit

Reusable 3D hero shots as code. Read `workflow/05-blender.md` (section "Blender kit"). Catalog in `library/README.md`.
- `kit.py`: studio lights, camera rig (DOF, push, orbit, handheld), materials, parts, bloom, track export, CLI.
- `scenes/*.py`: one reusable shot each, configured by a JSON spec (`--spec`), renders `--aspect reel|long`.
- `specs/*.json`: ready specs (card_stack, phone_stack, tatkal_route, turntable_card). Copy one per episode shot.
`blender/tap_mechanism.py` (on its own branch) is the fully custom one-off version of the tap-to-pay story.
