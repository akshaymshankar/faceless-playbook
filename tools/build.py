"""Steps 7-8. Resolve the timeline, make music + SFX, and render.

    python tools/build.py <slug> --stills 0.5 4 9      # cheap check frames -> build/stills/
    python tools/build.py <slug>                       # full video -> final/<slug>_vN.mp4

Inputs: episodes/<slug>/timeline.json, words.json, popins.json (+ media: build/voice.wav,
stills/, blender/, build/face/segXX/). Times in timeline.json are seconds or "w:12" (start of word 12)
or "w:12.end" (end of word 12), so the edit follows the recording.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

from common import REPO, episode_dir, episode_repo_dir, ffmpeg, load_json, probe_duration, run, save_json

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--stills", nargs="*", type=float)
ap.add_argument("--no-music", action="store_true")
a = ap.parse_args()

ep, rep = episode_dir(a.slug), episode_repo_dir(a.slug)
build = ep / "build"
TL = load_json(rep / "timeline.json")
W = load_json(rep / "words.json")
voice = build / "voice.wav"
dur = round(max(probe_duration(voice), W[-1][2]) + 0.6, 3)


_nw = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())


def find_phrase(ph):
    """'p:next the race' -> (first word idx, last word idx) of the first match in words.json."""
    toks = [_nw(x) for x in ph.split() if _nw(x)]
    norm_w = [_nw(w[0]) for w in W]
    for i in range(len(W) - len(toks) + 1):
        if norm_w[i:i + len(toks)] == toks:
            return i, i + len(toks) - 1
    sys.exit(f"phrase not found in words.json: {ph!r} (re-word it to match the recording)")


def T(v):
    """Seconds, 'w:N' / 'w:N.end' (word index), or 'p:some words' / 'p:some words.end' / 'p:some words+0.4'
    (phrase anchor: survives small differences between script and recording)."""
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v)
    m = re.fullmatch(r"(.*?)([+-]\d+(?:\.\d+)?)?", s)
    base, off = m.group(1), float(m.group(2) or 0)
    m = re.fullmatch(r"w:(\d+)(\.end)?", base)
    if m:
        return W[int(m.group(1))][2 if m.group(2) else 1] + off
    if base.startswith("p:"):
        ph, end = (base[2:-4], True) if base.endswith(".end") else (base[2:], False)
        i, j = find_phrase(ph)
        return (W[j][2] if end else W[i][1]) + off
    sys.exit(f"bad time {v!r}: use seconds, 'w:N', 'w:N.end' or 'p:phrase' (+/-offset)")


def url(p: Path) -> str:
    return p.resolve().as_uri()


VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


def frames_for(src: str):
    p = ep / src
    if not p.exists():
        sys.exit(f"missing shot source {p}")
    if p.is_dir():
        fr = sorted(x for x in p.iterdir() if x.suffix.lower() in (".png", ".jpg", ".jpeg"))
    elif p.suffix.lower() in VIDEO:
        cache = build / "frames" / p.stem
        if not cache.exists() or cache.stat().st_mtime < p.stat().st_mtime:
            cache.mkdir(parents=True, exist_ok=True)
            for old in cache.glob("*"):
                old.unlink()
            run([ffmpeg(), "-v", "error", "-i", p, "-vf", "fps=30", "-q:v", "2", cache / "%05d.jpg"])
        fr = sorted(cache.glob("*.jpg"))
    else:
        fr = [p]
    return [url(x) for x in fr]


# ---- shots ----
shots = []
for i, s in enumerate(TL["shots"]):
    start = T(s["at"])
    end = T(TL["shots"][i + 1]["at"]) if i + 1 < len(TL["shots"]) else dur
    shots.append({
        "start": start, "end": end, "frames": frames_for(s["src"]),
        "focus": s.get("focus", [0.5, 0.5]), "screen": s.get("screen", [540, 880]), "screen_to": s.get("screen_to"),
        "zoom": s.get("zoom", [1.0, 1.08]), "enter": s.get("enter", "zoom" if i else "cut"),
        "fit": s.get("fit", "cover"), "blend": s.get("blend"),
        "labels": [{**L, "t": T(L["at"])} for L in s.get("labels", [])],
    })
counters = [{**c, "t0": T(c["from"]), "t1": T(c["to"]), "t2": T(c.get("hide", c["to"])) + 0.5} for c in TL.get("counters", [])]

# ---- keywords -> word ids ----
norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())
keyword_ids = set(TL.get("keyword_ids", []))
for kw in TL.get("keywords", []):
    toks = [norm(x) for x in kw.split()]
    for i in range(len(W) - len(toks) + 1):
        if [norm(W[i + j][0]) for j in range(len(toks))] == toks:
            keyword_ids.update(range(i, i + len(toks)))

# ---- presenter pop-ins ----
popins = []
pj = rep / "popins.json"
if pj.exists():
    for k, w in enumerate(load_json(pj)["windows"]):
        d = build / "face" / f"seg{k:02d}"
        fr = sorted(d.glob("*.png")) if d.exists() else []
        if not fr:
            print(f"WARNING: no keyed face frames for pop-in {k} ({d}); run face steps or this pop-in is empty")
        popins.append({"start": w["start"], "end": w["end"], "frames": [url(x) for x in fr]})

# ---- fx: resolve every time-like key ("at", "until", "to", "check_at", "winner_at", "break_at", seq/states times) ----
TK = {"at", "until", "to", "check_at", "winner_at", "break_at", "hide", "run_from", "run_to"}


def rfx(o):
    if isinstance(o, dict):
        return {k: (T(v) if k in TK and not isinstance(v, (dict, list)) else rfx(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [rfx(x) for x in o]
    return o


fx = []
for f in TL.get("fx", []):
    f = rfx(f)
    if f.get("kind") == "flap":
        f["seq"] = [[v, T(tv)] for v, tv in f["seq"]]
    if f.get("img"):
        f["img"] = url(ep / f["img"])
    fx.append(f)

resolved = {"duration": dur, "fx": fx, "words": W, "keyword_ids": sorted(keyword_ids), "accent": TL.get("accent", "#FF6B2C"),
            "shots": shots, "counters": counters, "popins": popins, "presenter_height": TL.get("presenter_height", 640)}
save_json(build / "timeline.resolved.json", resolved)

node = ["node", str(REPO / "engine" / "render.js")]
if a.stills is not None:
    run(node + ["stills", build / "timeline.resolved.json", build / "stills"] + [str(t) for t in a.stills])
    sys.exit(0)

# ---- audio: auto SFX on cuts/labels + timeline extras, music bed, ducked mix ----
sys.path.insert(0, str(Path(__file__).parent))
import audio  # noqa: E402

ev = [["thud", 0.0, 0.6]]
for s in shots[1:]:
    if s["enter"] == "zoom":
        ev.append(["whoosh", s["start"], 0.7])
    elif s["enter"] == "cut":
        ev.append(["click", s["start"], 0.6])
for s in shots:
    ev += [["pop", L["t"], 0.6] for L in s["labels"]]
for p in popins:
    ev.append(["pop", p["start"], 0.35])
ev += [[e[0], T(e[1])] + list(e[2:]) for e in TL.get("sfx", [])]
save_json(build / "events.json", ev, compact=True)
music = audio.music(dur) if not (a.no_music or TL.get("music") is False) else audio.np.zeros(int(dur * audio.SR))
audio.save(str(build / "mix.wav"), audio.mix(audio.load(str(voice)), audio.sfx(ev, dur), music, dur))

final = ep / "final"
final.mkdir(exist_ok=True)
v = 1
while (final / f"{a.slug}_v{v}.mp4").exists():
    v += 1
out = final / f"{a.slug}_v{v}.mp4"
run(node + ["video", build / "timeline.resolved.json", build / "mix.wav", out])
print("final:", out)
