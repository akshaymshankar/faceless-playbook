"""Step 4. Choose when Akshay's face pops in: about 20% of the video, at sentence boundaries.

    python tools/pick_popins.py <slug> [--ratio 0.20] [--force]

Reads episodes/<slug>/words.json, writes episodes/<slug>/popins.json:
  {"ratio": 0.2, "duration": 61.3, "windows": [{"w0": 0, "w1": 14, "start": 0.0, "end": 3.9}, ...]}
Rules (speedy_devv style, credibility moments only):
  - the hook (first sentence) and the CTA (last sentence) always get the face
  - the rest are 1.5-4 s phrases spread evenly, at least 5 s apart
  - total face time = ratio x duration (+-2%), never the whole video
Edit the file by hand if a moment matters more (e.g. a punchline); keep w0/w1 and re-run with --resnap.
"""
import argparse
import sys

from common import episode_repo_dir, load_json, save_json

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--ratio", type=float, default=0.20)
ap.add_argument("--force", action="store_true", help="overwrite an existing popins.json")
ap.add_argument("--resnap", action="store_true", help="keep chosen w0/w1, recompute start/end from words.json")
a = ap.parse_args()

rep = episode_repo_dir(a.slug)
W = load_json(rep / "words.json")
dur = W[-1][2] + 0.3
PRE, POST, MIN, MAX, GAP, HOOK_MAX = 0.12, 0.20, 1.5, 4.0, 5.0, 5.5


def span(w0, w1):
    return max(0.0, W[w0][1] - PRE), min(dur, W[w1][2] + POST)


out_path = rep / "popins.json"
if out_path.exists() and not (a.force or a.resnap):
    sys.exit(f"{out_path} exists (hand edits?). Use --force to re-pick or --resnap to re-time.")
if a.resnap:
    old = load_json(out_path)
    wins = [dict(w0=w["w0"], w1=w["w1"]) for w in old["windows"]]
else:
    # phrases: break on punctuation or a pause >= 0.25 s
    phrases, s = [], 0
    for i, w in enumerate(W):
        end = i == len(W) - 1 or w[0][-1:] in ".?!,;:" or W[i + 1][1] - w[2] >= 0.25
        if end:
            phrases.append((s, i)); s = i + 1
    # candidate windows: runs of consecutive phrases lasting MIN..MAX seconds
    cands = []
    for p in range(len(phrases)):
        for q in range(p, len(phrases)):
            a0, a1 = span(phrases[p][0], phrases[q][1])
            if a1 - a0 > (HOOK_MAX if phrases[p][0] == 0 or q == len(phrases) - 1 else MAX):
                break
            if a1 - a0 >= MIN:
                cands.append((phrases[p][0], phrases[q][1], a0, a1))
    if not cands:
        sys.exit("no 1.5-4 s phrases found; check words.json")
    target = a.ratio * dur
    chosen = []

    def fits(c):
        return all(c[2] >= o[3] + GAP or c[3] <= o[2] - GAP for o in chosen)

    def total():
        return sum(c[3] - c[2] for c in chosen)

    full = lambda c: W[c[1]][0][-1:] in ".?!"  # ends a sentence
    hook = max((c for c in cands if c[0] == 0), key=lambda c: (full(c), -(c[3] - c[2])), default=None)
    cta = max((c for c in cands if c[1] == len(W) - 1), key=lambda c: c[3] - c[2], default=None)
    # prefer windows that end a sentence over ones that stop mid-sentence
    starts = lambda c: c[0] == 0 or W[c[0] - 1][0][-1:] in ".?!"
    near = lambda c, t: abs((c[2] + c[3]) / 2 - t) + (0 if full(c) else 4.0) + (0 if starts(c) else 4.0)
    for c in (hook, cta):
        if c and fits(c):
            chosen.append(c)
    # fill the middle near evenly spaced anchor times
    n_more = max(0, round((target - total()) / 2.8))
    anchors = [dur * (k + 1) / (n_more + 1) for k in range(n_more)]
    for t in anchors:
        if total() >= target * 0.98:
            break
        pool = [c for c in cands if fits(c) and total() + (c[3] - c[2]) <= target * 1.02 + 0.5]
        if pool:
            chosen.append(min(pool, key=lambda c: near(c, t)))
    while total() < target * 0.98:
        pool = [c for c in cands if fits(c) and total() + (c[3] - c[2]) <= target * 1.02 + 0.5]
        if not pool:
            break
        # biggest empty stretch first
        edges = sorted([0.0] + [x for c in chosen for x in (c[2], c[3])] + [dur])
        gaps = sorted(((edges[i + 1] - edges[i], (edges[i] + edges[i + 1]) / 2) for i in range(0, len(edges) - 1, 2)), reverse=True)
        mid = gaps[0][1]
        chosen.append(min(pool, key=lambda c: near(c, mid)))
    wins = [dict(w0=c[0], w1=c[1]) for c in sorted(chosen, key=lambda c: c[2])]

for w in wins:
    w["start"], w["end"] = (round(x, 3) for x in span(w["w0"], w["w1"]))
    w["text"] = " ".join(x[0] for x in W[w["w0"]:w["w1"] + 1])
face = sum(w["end"] - w["start"] for w in wins)
save_json(out_path, {"ratio": round(face / dur, 3), "duration": round(dur, 3), "windows": wins})
for w in wins:
    print(f"{w['start']:6.2f}-{w['end']:6.2f}  {w['text']}")
print(f"face on screen {face:.1f} s of {dur:.1f} s = {100 * face / dur:.1f}%  -> {out_path}")
