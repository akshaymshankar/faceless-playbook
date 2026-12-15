"""Step 3. Word timings + captions from the cleaned recording (free, local faster-whisper).

    python tools/transcribe.py <slug> [--model small.en]

Writes episodes/<slug>/words.json  -> [["word", start, end], ...]  (tracked in git)
       <media>/episodes/<slug>/build/captions.srt
If episodes/<slug>/script.md has a "## Narration" section, its spellings (IRCTC, Tatkal, UPI...)
replace whisper's where the words line up, and it is passed as a prompt to bias recognition.
GPU (CUDA) is used when present: on the Nitro this takes seconds.
"""
import argparse
import difflib
import re

from common import episode_dir, episode_repo_dir, save_json

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--model", default=None, help="default: large-v3-turbo on GPU, small.en on CPU")
a = ap.parse_args()

from faster_whisper import WhisperModel  # noqa: E402

try:
    import ctranslate2
    cuda = ctranslate2.get_cuda_device_count() > 0
except Exception:
    cuda = False
model_name = a.model or ("large-v3-turbo" if cuda else "small.en")
model = WhisperModel(model_name, device="cuda" if cuda else "cpu", compute_type="float16" if cuda else "int8")

ep, rep = episode_dir(a.slug), episode_repo_dir(a.slug)
script_words = []
sp = rep / "script.md"
if sp.exists():
    m = re.search(r"^## Narration\s*\n(.*?)(?=^## |\Z)", sp.read_text(encoding="utf-8"), re.S | re.M)
    if m:
        body = "\n".join(l for l in m.group(1).splitlines() if not l.lstrip().startswith(("#", ">", "|", "<!--")))  # chapter heads, cues
        narr = re.sub(r"\[[^\]]*\]|\([^)]*\)|[*_>#`]", " ", body)
        script_words = narr.split()

segs, _ = model.transcribe(str(ep / "build" / "voice.wav"), language="en", word_timestamps=True, vad_filter=False,
                           initial_prompt=" ".join(script_words[:200]) or None, beam_size=5)
words = [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in s.words if w.word.strip()]

if script_words:
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    sm = difflib.SequenceMatcher(a=[norm(w[0]) for w in words], b=[norm(w) for w in script_words], autojunk=False)
    fixed = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("equal", "replace") and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                if words[i1 + k][0] != script_words[j1 + k]:
                    words[i1 + k][0] = script_words[j1 + k]
                    fixed += 1
    print(f"script spellings applied to {fixed} words; match ratio {sm.ratio():.2f}"
          " (below 0.85 = recording differs from script, check captions)")

save_json(rep / "words.json", words, compact=True)
(rep / ".words_draft").unlink(missing_ok=True)  # real timings replace any draft (tools/draft_words.py)


def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")


lines, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) >= 6 or w[0][-1:] in ".?!,":
        lines.append(cur); cur = []
if cur:
    lines.append(cur)
srt = "\n".join(f"{i+1}\n{ts(l[0][1])} --> {ts(l[-1][2])}\n{' '.join(w[0] for w in l)}\n" for i, l in enumerate(lines))
(ep / "build" / "captions.srt").write_text(srt, encoding="utf-8")
print(f"{len(words)} words, model {model_name}, {'GPU' if cuda else 'CPU'} -> {rep / 'words.json'}")
