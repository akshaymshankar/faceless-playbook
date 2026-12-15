"""Draft word timings from the script, before Akshay records.

    python tools/draft_words.py <slug> [--wpm 165] [--force]

Writes episodes/<slug>/words.json from the "## Narration" section of script.md at an estimated pace
(pauses after commas and full stops), so the timeline can be built and previewed on day 1 of the week.
Because timelines use "say:<phrase>" refs, the same timeline re-times itself when transcribe.py later
replaces words.json with the real recording. Never overwrites real timings without --force.
"""
import argparse
import re
import sys

from common import episode_repo_dir, save_json

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--wpm", type=float, default=165)
ap.add_argument("--force", action="store_true")
a = ap.parse_args()

rep = episode_repo_dir(a.slug)
out = rep / "words.json"
if out.exists() and not a.force and not (rep / ".words_draft").exists():
    sys.exit(f"{out} exists (real recording?). Use --force to replace it with a draft.")
txt = (rep / "script.md").read_text(encoding="utf-8")
m = re.search(r"^## Narration\s*\n(.*?)(?=^## |\Z)", txt, re.S | re.M)
if not m:
    sys.exit("script.md has no '## Narration' section")
body = "\n".join(l for l in m.group(1).splitlines() if not l.lstrip().startswith(("#", ">", "<!--", "|")))
words = re.sub(r"\[[^\]]*\]|\([^)]*\)|[*_`]", " ", body).split()
t, per, W = 0.15, 60.0 / a.wpm, []
for w in words:
    d = per * (0.75 + 0.06 * min(len(w), 10))
    W.append([w, round(t, 3), round(t + d * 0.92, 3)])
    t += d + (0.32 if w[-1:] in ".?!" else 0.14 if w[-1:] in ",;:" else 0)
save_json(out, W, compact=True)
(rep / ".words_draft").write_text("words.json is a draft from script.md; transcribe.py replaces it\n")
print(f"{len(W)} words, ~{t:.1f} s at {a.wpm:.0f} wpm -> {out} (DRAFT)")
