"""Cut 3-4 reels out of a long-form episode (script long first, reels are clips of it).

    python tools/cut_reels.py <long-slug>            # reads episodes/<long-slug>/reels.json
    python tools/cut_reels.py <long-slug> --only tatkal-bots

episodes/<long-slug>/reels.json:
{"reels": [
  {"slug": "ep05r1-tatkal-bots",
   "from": "say:Half the logins", "to": "say:not people@end",       # body: a stretch of the long narration
   "pre":  ["hook_bots.wav"],                                        # optional takes recorded in the same session,
   "post": ["cta_tatkal.wav"],                                       #   in <long media>/input/takes/ (hook first, CTA last)
   "cta": "TATKAL",                                                  # adds the comment-box CTA scene over the post take
   "hook_scene": {"type": "still", "src": "stills/s01.png"}}        # optional visual under the pre take
]}

For each reel it makes a normal episode (episodes/<slug>/ + media folders) with:
  build/voice.wav   pre takes + body cut from the long voice.wav + post takes (cleaned, loudness matched)
  timeline.json     the long timeline's scenes in that range, re-timed to the reel and switched to format "reel"
                    (every library component re-lays itself out for 9:16; stills keep their focus points)
  words.json        sliced from the long words (exact) when there are no extra takes; otherwise run transcribe.py
Then: pick_popins.py <slug> (face ~20% of the reel), face steps, assemble.py <slug> --stills ..., full render.
"""
import argparse
import copy
import shutil
import sys

from assemble import Times, apply_preset, resolve_times
from common import episode_dir, episode_repo_dir, ffmpeg, load_json, probe_duration, run, save_json

PAD0, PAD1 = 0.08, 0.25

ap = argparse.ArgumentParser()
ap.add_argument("long")
ap.add_argument("--only")
a = ap.parse_args()

lrep, lmed = episode_repo_dir(a.long), episode_dir(a.long)
spec = load_json(lrep / "reels.json")
LW = load_json(lrep / "words.json")
LTL = load_json(lrep / "timeline.json")
voice = lmed / "build" / "voice.wav"
if not voice.exists():
    sys.exit(f"{voice} missing: clean the long recording first (clean_voice.py {a.long})")
long_dur = probe_duration(voice)


def long_scenes():
    """Long timeline scenes with every time in seconds."""
    T = Times(LW)
    out = []
    for s in LTL["scenes"]:
        s = resolve_times(apply_preset(s), T)
        s["start"] = float(s.pop("at", 0))
        out.append(s)
    out.sort(key=lambda s: s["start"])
    for i, s in enumerate(out):
        s["end"] = out[i + 1]["start"] if i + 1 < len(out) else long_dur
    return out, resolve_times(LTL.get("overlays", []), Times(LW))


def shift(obj, d, lo, hi):
    """Shift every time-like number in a scene by d (only keys that hold times)."""
    TIME_KEYS = {"at", "hide", "from", "to", "start", "end"}
    if isinstance(obj, dict):
        o = {}
        for k, v in obj.items():
            if k in TIME_KEYS and isinstance(v, (int, float)):
                o[k] = round(v + d, 3)
            elif k in ("open", "close", "iso", "hot", "show") and isinstance(v, list):
                o[k] = [round(x + d, 3) if isinstance(x, (int, float)) else x for x in v]
            elif k in ("focusZ", "cam") and isinstance(v, list):
                o[k] = [[round(x[0] + d, 3), *x[1:]] if isinstance(x, list) and isinstance(x[0], (int, float)) else x for x in v]
            else:
                o[k] = shift(v, d, lo, hi)
        return o
    if isinstance(obj, list):
        return [shift(x, d, lo, hi) for x in obj]
    return obj


def clean_take(src, dst):
    run([ffmpeg(), "-y", "-v", "error", "-i", src, "-af",
         "highpass=f=80,afftdn=nf=-25,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,"
         "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.2,areverse,loudnorm=I=-16:TP=-1.5:LRA=11",
         "-ac", "1", "-ar", "48000", dst])


scenes, overlays = long_scenes()
T = Times(LW)
for R in spec["reels"]:
    if a.only and a.only not in R["slug"]:
        continue
    t0, t1 = max(0.0, T(R["from"]) - PAD0), min(long_dur, T(R["to"]) + PAD1)
    slug = R["slug"]
    rep, med = episode_repo_dir(slug), episode_dir(slug)
    for sub in ("input", "stills", "blender", "build", "final"):
        (med / sub).mkdir(parents=True, exist_ok=True)
    rep.mkdir(parents=True, exist_ok=True)
    build = med / "build"

    # ---- audio: pre takes + body + post takes
    parts, pre_len, post_starts = [], 0.0, []
    takes = lmed / "input" / "takes"
    for i, name in enumerate(R.get("pre", [])):
        dst = build / f"pre{i}.wav"; clean_take(takes / name, dst); parts.append(dst); pre_len += probe_duration(dst) + 0.25
    body = build / "body.wav"
    run([ffmpeg(), "-y", "-v", "error", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", voice, "-ac", "1", "-ar", "48000", body])
    parts.append(body)
    body_end = pre_len + (t1 - t0)
    cur = body_end + 0.25
    for i, name in enumerate(R.get("post", [])):
        dst = build / f"post{i}.wav"; clean_take(takes / name, dst); parts.append(dst); post_starts.append(cur); cur += probe_duration(dst) + 0.25
    gap = build / "gap.wav"
    run([ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.25", gap])
    seq = []
    for i, p in enumerate(parts):
        seq += [p] + ([gap] if i < len(parts) - 1 and (p != body or R.get("post")) else [])
    lst = build / "concat.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in seq))
    run([ffmpeg(), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "pcm_s16le", build / "voice.wav"])

    # ---- words
    body_words = [[w, round(s - t0 + pre_len, 3), round(e - t0 + pre_len, 3)] for w, s, e in LW if s >= t0 - 0.01 and e <= t1 + 0.01]
    needs_transcribe = bool(R.get("pre") or R.get("post"))
    save_json(rep / "words.json", body_words, compact=True)

    # ---- timeline: scenes overlapping the body, re-timed; first scene starts at the body start
    d = pre_len - t0
    keep = [s for s in scenes if s["end"] > t0 and s["start"] < t1]
    out = []
    for i, s in enumerate(keep):
        s2 = shift(copy.deepcopy(s), d, t0, t1)
        s2["at"] = round(max(s["start"], t0) + d, 3) if i else round(pre_len, 3)
        s2.pop("start", None); s2.pop("end", None)
        if s["start"] < t0 and s.get("type") in ("clip", "broll"):   # joined mid-clip: start the clip later too
            s2["in"] = round(s.get("in", 0) + (t0 - s["start"]), 3)
        if i == 0 and s2.get("enter") == "dip":
            s2["enter"] = "cut"
        if s2.get("type") == "title":           # chapter cards don't belong in a reel
            continue
        out.append(s2)
    if R.get("pre"):
        hs = copy.deepcopy(R.get("hook_scene") or (out[0] if out else {"type": "solid"}))
        hs["at"] = 0
        out.insert(0, hs)
        if len(out) > 1:
            out[1]["enter"] = out[1].get("enter", "zoom")
    if R.get("cta"):
        out.append({"at": round(post_starts[0] if post_starts else max(0.0, body_end - 3.0), 3), "preset": "cta-comment", "word": R["cta"]})
    ov = [shift(o, d, t0, t1) for o in overlays if o.get("type") not in ("chapter",)
          and t0 <= o.get("at", o.get("from", -1)) <= t1]
    TL = {"engine": 2, "format": "reel", "cut_from": {"long": a.long, "from": R["from"], "to": R["to"]},
          "captions": {k: v for k, v in LTL.get("captions", {}).items() if k != "ranges"} | {"style": "speedy"},
          "music": {"mood": "trap"}, "scenes": out, "overlays": ov}
    save_json(rep / "timeline.json", TL)
    sp = rep / "script.md"
    if not sp.exists():
        narr = " ".join(w[0] for w in body_words)
        sp.write_text(f"# {slug}  (reel cut from {a.long})\n\n## Narration\n{narr}\n", encoding="utf-8")
    (rep / "status.md").write_text(f"# {slug}\nCut from `{a.long}` ({t0:.1f}-{t1:.1f} s of the long voice).\n"
                                   + "- [x] cut_reels.py\n" + ("- [ ] transcribe.py (takes were added)\n" if needs_transcribe else "")
                                   + "- [ ] pick_popins.py (face ~20%)\n- [ ] face steps (06)\n- [ ] assemble.py --stills, then full render\n- [ ] QA + Akshay OK\n",
                                   encoding="utf-8")
    # stills/blender used by the reel live in the long episode's media folder: copy what the reel references
    for sub in ("stills", "blender", "layers"):
        src = lmed / sub
        if src.exists():
            shutil.copytree(src, med / sub, dirs_exist_ok=True)
    print(f"{slug}: {probe_duration(build / 'voice.wav'):.1f} s, {len(out)} scenes"
          + ("  -> run transcribe.py " + slug + " (takes added)" if needs_transcribe else ""))
