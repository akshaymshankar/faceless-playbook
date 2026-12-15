# <Title>  (slug: <slug>, format: long 16:9, ~20 min)

Title / thumbnail options:
1.
2.

## Narration
<!-- Exact words Akshay reads. Chapters as "### NN Title" (each opens with a chapter card; say the title).
     Cue lines (not read aloud):  > broll: what the B-roll shows   > still: s07   > 3d: s12   > diagram: flow of X
     Write reel-able stretches as self-contained 30-60 s passages: they get cut into reels. -->
### 01 <Chapter title>
<Chapter title.>
> broll: railway platform crowd, morning
<Paragraph per beat. One concrete story, one mechanism per step.>

### 02 <Chapter title>
<Chapter title.>

## Reel cuts
<!-- 3-4 reels cut from this narration (tools/cut_reels.py reads episodes/<slug>/reels.json; keep both in sync).
     Each needs a hook take (opens with the thing, <= 4 s) and the CTA take, recorded in the same session. -->
| reel slug | from (first words) | to (last words) | hook take | CTA |
|-----------|--------------------|-----------------|-----------|-----|
| <slug>-r1 | "..." | "..." | hook_r1.wav: "<hook line>" | TATKAL |

## Takes to record after the long narration
- hook_r1.wav: "<hook line>"
- cta_tatkal.wav: "Comment TATKAL and I'll send you the prep materials."

## Shots
<!-- type: STILL (ChatGPT, image session) | 3D (Blender kit, hero moments only) | DIAGRAM (library component) |
     BROLL (Akshay's clips, placed by broll.py) | CLIP (screen recording etc.). Full 3D only for 3-5 hero moments. -->
| id | type | covers (words) | prompt / brief |
|----|------|----------------|----------------|
| s01 | STILL | "It is ten" → "same second." | Photo-real ... pure black void ... square 1:1, object centred, no text |
| s02 | 3D | "one database" → "each seat." | data_flow: phone → gateway → seat db (spec tatkal_route.json) |
| s03 | DIAGRAM | "in a single step" | code: seat_lock.sql, highlight lines 2-3 |

## Face moments (suggestions for popins.json)
- chapter openers, the big claim of each chapter, the CTA
