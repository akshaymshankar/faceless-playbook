# Component library (v2)

Every video is assembled from these parts. One timeline renders as a **reel (1080x1920)** or **long-form
(1920x1080)**: each component lays itself out for the format (rows in 16:9, columns in 9:16; captions top in
reels, bottom in long-form; face bottom-centre in reels, bottom-right in long-form). Quality bar: speedy_devv
(photo-real hero every beat, camera never still, quiet frame, every move on a word). Branding: ours (saffron `#FF6B2C`,
Inter + JetBrains Mono, dark).

Code: `engine/lib/*.js` (renderer `engine/stage.html`, driver `tools/assemble.py`). Timeline reference: `workflow/13-library.md`.
Try it: `python tools/assemble.py _demo --silent --sheet 2` and the same with `--format long`.

## Scenes (`"type"`)
| type | what | key params |
|------|------|-----------|
| `still` | photo-real plate, push-in, soft focus-in | `src, focus:[fx,fy], cam, amount, fit, focusPull, glow` |
| `parallax` | 2-4 plates at different depths, real parallax + depth-of-field focus pull | `layers:[{src,z,pos,fit,blend}], dof, focusZ:[[t,z],...], cam` |
| `explode` | layer stack opening into a 3/4 exploded view with saffron edge glow (cut-outs or text slabs) | `layers:[{src}|{slab:{w,h,color,text}}], open:[t0,t1], close, iso, gap, size, hot` |
| `clip` | Blender render / any frame sequence; labels can pin to 3D tracks | `src (mp4 or frame folder), in, speed, loop, labels[].track` |
| `broll` | Akshay's B-roll with our film grade and slow push (placed by `broll.py`) | `src: "broll:<file>", in, grade: film|dark|none` |
| `solid` | plain dark or light backdrop for text beats | `light` |
| `title` | chapter / "Let's design X" card: mono number, kicker, title wipe, underline | `num, kicker, title, light` |
| `flow` | nodes + edges + travelling packets; rows in 16:9, column/zigzag in 9:16 | `nodes:[{id,label,sub,icon,at,hot,bad}], edges:[{from,to,at,label,back,dashed}], dir, pos:{reel:{},long:{}}` |
| `seq` | sequence diagram (system-design requests/replies) | `actors:[{id,label}], msgs:[{from,to,text,at,reply,bad}]` |
| `bars` | animated comparison (vertical in 16:9, horizontal in 9:16) | `title, unit, items:[{label,value,at,hot}]` |
| `compare` | A vs B cards with ✓/✕ rows and a verdict glow | `left:{title,items:["+ fast","- costly"]}, right, verdict:{at,side}` |
| `stats` | grid of big numbers | `items:[{at,value,label,hot}]` |
| `list` | numbered steps lighting up one by one | `title, items:[{at,text}]` |
| `timeline` | events on a time axis | `events:[{at,time,text}]` |
| `terminal` | typed commands + output | `title, lines:[{at,text,kind:cmd|out|ok|err}], cps` |
| `code` | syntax-coloured code, line highlights | `title, code, highlight:[{at,lines}]` |
| `phone` | phone with notification stack (relatable failures: "payment done, berth not allotted") | `clock, screen, notifs:[{at,app,title,body,bad}]` |
| `browser` | search bar typing + results | `url, query, results:[{at,title,url,hot}]` |
| `comment` | our CTA: comment box types the word, sends, heart pops | `word, prompt` |

Every scene also takes: `at` (start), `enter` (transition), `enterAt`, `light` (bright beat), `captions:false`, `fx:{}`, `labels:[]`, `long_ok`.

## Camera moves (`"cam"`) for still / parallax / explode / clip / broll
`push` (default, 7% over the shot) · `pushfast` · `pull` · `hold` · `left` · `right` · `rise` · `sink` · `orbit` (drift + roll) · `dolly` ·
custom keys `[[time, {x,y,push,rot}], ...]` · `amount` scales any preset · `handheld: 1` adds breathing.

## Transitions (`"enter"`)
`zoom` (reel default: fly into the old shot, land on the new) · `blur` (long-form default) · `cut` · `fade` · `flash` (dark→light,
white peak) · `whip` (follows the long side of the frame) · `push` · `iris` (aim with `enterAt`) · `match` (push into a detail
while the next shot resolves) · `dip` (chapter changes) · `glitch` (copied / hacked / broken beats). Each brings its SFX.

## Labels (`scene.labels[]`, `style`)
`leader` (1 px line, dot, dark pill: the speedy look) · `elbow` · `tag` (mono pill) · `ring` (pulsing highlight) ·
`box` (Figma selection box with handles) · `arrow`. Pin with `point:[fx,fy]` + `layer`, `screen:[nx,ny]`, `track:"name"`
(Blender) or `"anchor:chip"` (library still). Labels never leave the frame.

## Overlays (`timeline.overlays[]`)
`counter` (ticking number + mono subtitle) · `parts` (01 Motherboard list) · `lowerthird` · `chapter` (top-left tag, long-form) ·
`logo` (official file only) · `text`.

## Captions (`timeline.captions`)
`speedy` (reel default: top, light, grey→white, keyword bold in a saffron handle box) · `subtitle` (long default: bottom, two lines,
keyword saffron) · `punch` (1-3 big words, for hooks) · `none`. `keywords` list, `ranges:[{from,to,style}]`.

## Presets (`library/presets/*.json`, use `"preset": "<name>"` and override any field)
`hero-still` · `hero-orbit` · `macro-detail` · `depth-pull` · `exploded-3` · `stack-slabs` · `blender-shot` · `broll-film` ·
`chapter-card` · `bright-flow` · `cta-comment`. Add a preset whenever a scene setup gets reused twice.

## Sound (`tools/sound.py`)
Music moods: `trap` (reels), `ambient` (long-form), `pulse`, `minimal`; chapter swells in long-form. SFX are automatic from the edit
(whoosh on zooms, swish on whips, impact on flashes, pop on labels, blips on diagram nodes, typing on terminals/CTA, ticks on counters)
plus `timeline.sfx` extras: whoosh pop ding thud click tick riser swish glitch type shimmer impact blip stamp sub.

## 3D hero shots (`blender/kit/`)
Scenes as code, both aspects: `exploded_stack.py` (device layers apart with edge glow), `data_flow.py` (real objects + light paths +
packets), `hero_turntable.py` (any built-in part or downloaded model, orbit + push + DOF). Studio, materials and parts in `kit.py`.
Writes `tracks.json` so engine labels follow 3D objects. Specs in `blender/kit/specs/`. Use only for hero moments.

## Shared media libraries (Google Drive, catalogs in git)
- Stills: `<media>/library/stills/...` + `library/stills.json` (tags, anchors). Use `"src": "lib:stills/..."`.
- B-roll: `<media>/broll/...` + `library/broll.json` (tags, descriptions, best range). Managed by `tools/broll.py`.
