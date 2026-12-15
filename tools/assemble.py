"""Library v2 build: one timeline -> reel (1080x1920) or long-form (1920x1080) video.

    python tools/assemble.py <slug> --stills 0.5 4 9          # check frames -> build/<format>/stills/
    python tools/assemble.py <slug> --sheet 2                  # contact sheet, one frame every 2 s
    python tools/assemble.py <slug>                            # full render -> final/<slug>_<format>_vN.mp4
    python tools/assemble.py <slug> --format reel              # render a long timeline as 9:16 (layout check)
    python tools/assemble.py <slug> --range 60 120             # render only 60-120 s (long-form spot check)
    python tools/assemble.py <slug> --silent --duration 12     # no voice yet (layout tests, demos)

Reads episodes/<slug>/timeline.json ("engine": 2, see workflow/13-library.md), words.json, popins.json,
and media from <media>/episodes/<slug>/ (build/voice.wav, stills/, blender/, broll/ or lib: library assets).
Times anywhere in the timeline: seconds, "w:12" / "w:12.end" (word 12), or "say:lower berth" (first word of
that phrase, searched forward from the previous time), "say:lower berth@end", with optional "+0.3" / "-0.2".
"""
import argparse
import copy
import difflib
import re
import sys
from pathlib import Path

from common import REPO, episode_dir, episode_repo_dir, ffmpeg, load_json, media_root, probe_duration, run, save_json

VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
SRC_KEYS = {"src", "icon", "screen"}
FORMATS = {"reel": (1080, 1920), "long": (1920, 1080)}
PACE = {"reel": 3.6, "long": 9.0}   # max seconds a single visual should hold (speedy bar / long-form bar)


def parse():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--format", choices=FORMATS)
    ap.add_argument("--stills", nargs="*", type=float)
    ap.add_argument("--sheet", type=float, help="contact sheet: one frame every N seconds")
    ap.add_argument("--range", nargs=2, type=float)
    ap.add_argument("--workers", type=int)
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--silent", action="store_true", help="no voice.wav (layout tests)")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--out", help="output file (default final/<slug>_<format>_vN.mp4)")
    return ap.parse_args()


# ---------------------------------------------------------------- time references
_norm = lambda x: re.sub(r"[^a-z0-9]", "", x.lower())


class Times:
    def __init__(self, words):
        self.W = words
        self.toks = [_norm(w[0]) for w in words]
        self.cursor = 0
        self.warn = []

    def find(self, phrase):
        q = [_norm(x) for x in phrase.split() if _norm(x)]
        n = len(q)
        if not n or not self.W:
            raise SystemExit(f"say:{phrase!r} needs words.json")
        for start in (self.cursor, 0):
            for i in range(start, len(self.toks) - n + 1):
                if self.toks[i:i + n] == q:
                    return i, i + n - 1
        # fuzzy fallback: best window by similarity
        best, bi = 0, 0
        for i in range(len(self.toks) - n + 1):
            r = difflib.SequenceMatcher(a=" ".join(self.toks[i:i + n]), b=" ".join(q)).ratio()
            if r > best:
                best, bi = r, i
        if best < 0.6:
            raise SystemExit(f"say:{phrase!r} not found in words.json (best match {best:.2f}). Check the wording.")
        self.warn.append(f"say:{phrase!r} matched fuzzily ({best:.2f}) at word {bi}: {' '.join(w[0] for w in self.W[bi:bi + n])}")
        return bi, bi + n - 1

    def __call__(self, v):
        if isinstance(v, (int, float)):
            return float(v)
        s = str(v).strip()
        if s.startswith("p:"):            # v1 phrase-anchor spelling (tools/build.py): "p:words", "p:words.end+0.5"
            mo = re.search(r"([+-]\d+(?:\.\d+)?)$", s)
            core, tail = (s[2:mo.start()], mo.group(1)) if mo else (s[2:], "")
            s = "say:" + (core[:-4] + "@end" if core.endswith(".end") else core) + tail
        off = 0.0
        m = re.search(r"([+-]\d+(?:\.\d+)?)$", s)
        if m and (s.startswith("w:") or s.startswith("say:")):
            off, s = float(m.group(1)), s[:m.start()]
        m = re.fullmatch(r"w:(\d+)(\.end)?", s)
        if m:
            i = int(m.group(1))
            if i >= len(self.W):
                raise SystemExit(f"{v!r}: words.json has only {len(self.W)} words")
            self.cursor = i
            return self.W[i][2 if m.group(2) else 1] + off
        if s.startswith("say:"):
            phrase, end = s[4:], False
            if phrase.endswith("@end"):
                phrase, end = phrase[:-4], True
            i0, i1 = self.find(phrase)
            self.cursor = i0
            return (self.W[i1][2] if end else self.W[i0][1]) + off
        raise SystemExit(f"bad time {v!r}")

    @staticmethod
    def is_ref(v):
        return isinstance(v, str) and (re.fullmatch(r"w:\d+(\.end)?([+-]\d+(\.\d+)?)?", v.strip()) or v.startswith(("say:", "p:")))


def resolve_times(obj, T, skip=SRC_KEYS):
    if isinstance(obj, dict):
        return {k: (v if k in skip else resolve_times(v, T, skip)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve_times(x, T, skip) for x in obj]
    return T(obj) if Times.is_ref(obj) else obj


# ---------------------------------------------------------------- presets + sources
def deep_merge(base, over):
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def apply_preset(scene):
    name = scene.get("preset")
    if not name:
        return scene
    p = REPO / "library" / "presets" / f"{name}.json"
    if not p.exists():
        raise SystemExit(f"unknown preset {name!r} (library/presets/)")
    base = load_json(p)
    base.pop("_doc", None)
    return deep_merge(base, {k: v for k, v in scene.items() if k != "preset"})


class Sources:
    def __init__(self, ep, fmt, build):
        self.ep, self.fmt, self.build = ep, fmt, build
        self.missing = []

    def path(self, src):
        if isinstance(src, dict):
            src = src.get(self.fmt) or src.get("any") or next(iter(src.values()))
        if src.startswith("lib:"):        # shared still / logo library: <media>/library/...
            return media_root() / "library" / src[4:]
        if src.startswith("broll:"):      # shared B-roll library: <media>/broll/...
            return media_root() / "broll" / src[6:]
        p = Path(src)
        return p if p.is_absolute() else self.ep / src

    def url(self, src):
        p = self.path(src)
        if not p.exists():
            self.missing.append(str(p))
        return p.resolve().as_uri()

    def frames(self, src, t_in=0.0, dur=None):
        """Video -> JPEG frames at 30 fps, scaled to cover the output frame, only the used range. Folder -> its images."""
        p = self.path(src)
        if not p.exists():
            self.missing.append(str(p))
            return []
        if p.is_dir():
            return [x.resolve().as_uri() for x in sorted(p.iterdir()) if x.suffix.lower() in (".png", ".jpg", ".jpeg")]
        if p.suffix.lower() not in VIDEO:
            return [p.resolve().as_uri()]
        W, H = FORMATS[self.fmt]
        span = f"{t_in:.2f}-{(dur or 0):.2f}"
        cache = self.build / "frames" / f"{p.stem}_{span}_{self.fmt}"
        if not cache.exists() or cache.stat().st_mtime < p.stat().st_mtime or not any(cache.iterdir()):
            cache.mkdir(parents=True, exist_ok=True)
            for old in cache.glob("*"):
                old.unlink()
            cmd = [ffmpeg(), "-v", "error", "-ss", f"{t_in:.3f}", "-i", p]
            if dur:
                cmd += ["-t", f"{dur + 0.5:.3f}"]
            cmd += ["-vf", f"fps=30,scale={W}:{H}:force_original_aspect_ratio=increase", "-q:v", "3", cache / "%05d.jpg"]
            run(cmd)
        return [x.resolve().as_uri() for x in sorted(cache.glob("*.jpg"))]

    def tracks(self, src):
        """Blender anchor tracks exported by blender/kit (shot.tracks.json next to the video or in the frame folder)."""
        p = self.path(src)
        for c in (p.with_suffix(".tracks.json"), p / "tracks.json" if p.is_dir() else None):
            if c and c.exists():
                return load_json(c).get("tracks")
        return None


_STILLS = None


def resolve_anchors(scene, src):
    """labels[].point = "anchor:chip" -> the anchor stored for that library still in library/stills.json."""
    global _STILLS
    if not isinstance(src, str) or not src.startswith("lib:"):
        return
    if _STILLS is None:
        p = REPO / "library" / "stills.json"
        _STILLS = {x["file"]: x for x in load_json(p)["stills"]} if p.exists() else {}
    entry = _STILLS.get(src[4:], {})
    if "focus" not in scene and "center" in entry.get("anchors", {}):
        scene["focus"] = entry["anchors"]["center"]
    for L in scene.get("labels", []):
        if isinstance(L.get("point"), str) and L["point"].startswith("anchor:"):
            name = L["point"][7:]
            if name not in entry.get("anchors", {}):
                raise SystemExit(f"{src}: no anchor {name!r} in library/stills.json")
            L["point"] = entry["anchors"][name]


def walk_sources(obj, S):
    if isinstance(obj, dict):
        for k in list(obj):
            if k in SRC_KEYS and isinstance(obj[k], (str, dict)) and k != "src":
                obj[k] = S.url(obj[k])
            elif isinstance(obj[k], (dict, list)):
                walk_sources(obj[k], S)
    elif isinstance(obj, list):
        for x in obj:
            walk_sources(x, S)


# ---------------------------------------------------------------- main
def main():
    a = parse()
    rep, ep = episode_repo_dir(a.slug), episode_dir(a.slug)
    TL = load_json(rep / "timeline.json")
    if TL.get("engine") != 2 or "scenes" not in TL:
        sys.exit("timeline.json is v1 (shots). Use tools/build.py, or convert it to v2 scenes (workflow/13-library.md).")
    fmt = a.format or TL.get("format", "reel")
    build = ep / "build" / fmt
    build.mkdir(parents=True, exist_ok=True)
    W = load_json(rep / "words.json") if (rep / "words.json").exists() else []
    voice = ep / "build" / "voice.wav"
    silent = a.silent or not voice.exists()
    if silent and not a.silent:
        print(f"NOTE: no {voice}; rendering without voice")
    if a.duration:
        dur = a.duration
    elif not silent:
        dur = round(max(probe_duration(voice), W[-1][2] if W else 0) + 0.6, 3)
    else:
        dur = float(TL.get("duration") or (W[-1][2] + 0.6 if W else 10))

    T = Times(W)
    S = Sources(ep, fmt, build)

    # scenes: presets -> times -> order -> durations -> sources
    raw = [apply_preset(s) for s in TL["scenes"]]
    scenes = []
    for s in raw:
        s = resolve_times(s, T)
        s["start"] = float(s.pop("at", 0))
        scenes.append(s)
    scenes.sort(key=lambda s: s["start"])
    for i, s in enumerate(scenes):
        s["end"] = scenes[i + 1]["start"] if i + 1 < len(scenes) else dur
        if s["type"] in ("clip", "broll"):
            t_in = float(s.get("in", 0))
            s["frames"] = S.frames(s["src"], t_in, (s["end"] - s["start"]) * s.get("speed", 1) + 0.6)
            tr = S.tracks(s["src"])
            if tr:
                k0 = int(round(t_in * 30))
                s["tracks"] = {k: v[k0:] for k, v in tr.items()}
        elif "src" in s:
            resolve_anchors(s, s["src"])
            s["src"] = S.url(s["src"])
        walk_sources(s, S)
        for L in s.get("layers", []):
            if "src" in L:
                L["src"] = S.url(L["src"])

    overlays = resolve_times(TL.get("overlays", []), T)
    walk_sources(overlays, S)
    for o in overlays:
        if "src" in o:
            o["src"] = S.url(o["src"])
    cap = resolve_times(TL.get("captions", {}), T)

    keyword_ids = set(cap.get("keyword_ids", []))
    for kw in cap.get("keywords", []) + TL.get("keywords", []):
        toks = [_norm(x) for x in kw.split()]
        for i in range(len(W) - len(toks) + 1):
            if [_norm(W[i + j][0]) for j in range(len(toks))] == toks:
                keyword_ids.update(range(i, i + len(toks)))

    popins = []
    pj = rep / "popins.json"
    if pj.exists() and TL.get("presenter", {}).get("enabled", True):
        for k, w in enumerate(load_json(pj)["windows"]):
            d = ep / "build" / "face" / f"seg{k:02d}"
            fr = sorted(d.glob("*.png")) if d.exists() else []
            if not fr:
                print(f"WARNING: no keyed face frames for pop-in {k} ({d}); that pop-in will be empty")
            popins.append({"start": w["start"], "end": w["end"], "frames": [x.resolve().as_uri() for x in fr]})

    resolved = {"format": fmt, "duration": dur, "words": W, "keyword_ids": sorted(keyword_ids), "accent": TL.get("accent", "#FF6B2C"),
                "scenes": scenes, "overlays": overlays, "captions": cap, "popins": popins, "presenter": TL.get("presenter", {}),
                "fx": TL.get("fx", {}), "enter": TL.get("enter")}
    save_json(build / "timeline.resolved.json", resolved)

    # quality gates: missing media, pacing (a visual must change every few seconds)
    for w in T.warn:
        print("WARNING:", w)
    if S.missing:
        print("MISSING MEDIA (rendered as gaps):\n  " + "\n  ".join(sorted(set(S.missing))))
    slow = []
    for s in scenes:
        if s["type"] in ("clip", "broll") or s.get("long_ok"):
            continue
        beats = sorted({s["start"], s["end"], *[b for b in beat_times(s) if s["start"] < b < s["end"]]})
        gap = max(b - a for a, b in zip(beats, beats[1:]))
        if gap > PACE[fmt]:
            slow.append((round(s["start"], 1), round(gap, 1), s["type"]))
    if slow:
        print(f"PACE: nothing new happens for more than {PACE[fmt]} s in these scenes (add a label/beat, split, or set long_ok):")
        for x in slow:
            print("   scene at %6.1f s  longest still gap %4.1f s  %s" % x)

    node = ["node", str(REPO / "engine" / "render2.js")]
    if a.stills is not None or a.sheet:
        times = a.stills or [round(x * a.sheet, 2) for x in range(int(dur / a.sheet) + 1)]
        out = build / "stills"
        run(node + ["stills", build / "timeline.resolved.json", out] + [str(t) for t in times])
        if a.sheet:
            make_sheet(out, fmt, times, build / f"sheet_{fmt}.jpg")
        return

    # audio: voice + auto SFX from the edit + music bed, ducked
    sys.path.insert(0, str(Path(__file__).parent))
    import sound  # noqa: E402
    events = sound.auto_events(resolved) + [[e[0], T(e[1])] + list(e[2:]) for e in TL.get("sfx", [])]
    save_json(build / "events.json", events, compact=True)
    mix = build / "mix.wav"
    music_cfg = TL.get("music", {"mood": "trap" if fmt == "reel" else "ambient"})
    if a.no_music:
        music_cfg = False
    sound.render_mix(None if silent else voice, events, dur, music_cfg, resolved, mix)

    final = ep / "final"
    final.mkdir(exist_ok=True)
    if a.out:
        out = Path(a.out)
    else:
        v = 1
        while (final / f"{a.slug}_{fmt}_v{v}.mp4").exists():
            v += 1
        out = final / f"{a.slug}_{fmt}_v{v}.mp4"
    cmd = node + ["video", build / "timeline.resolved.json", mix, out]
    if a.workers:
        cmd += ["--workers", str(a.workers)]
    if a.range:
        cmd += ["--from", str(a.range[0]), "--to", str(a.range[1])]
    run(cmd)
    print("final:", out)


def beat_times(obj):
    """Every moment something new appears inside a scene (labels, nodes, lines, items, explode open...)."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("at", "hide") and isinstance(v, (int, float)):
                out.append(float(v))
            elif k in ("open", "close", "iso") and isinstance(v, list):
                out += [float(x) for x in v if isinstance(x, (int, float))]
            elif isinstance(v, (dict, list)) and k not in ("frames", "tracks"):
                out += beat_times(v)
    elif isinstance(obj, list):
        for x in obj:
            out += beat_times(x)
    return out


def make_sheet(folder, fmt, times, out):
    from PIL import Image, ImageDraw
    ims = [Image.open(folder / f"{fmt}_t{t:.2f}.jpg") for t in times]
    if not ims:
        return
    tw = 270 if fmt == "reel" else 480
    th = int(ims[0].height * tw / ims[0].width)
    cols = 6 if fmt == "reel" else 4
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 24)), "#111")
    d = ImageDraw.Draw(sheet)
    for i, (im, t) in enumerate(zip(ims, times)):
        x, y = (i % cols) * tw, (i // cols) * (th + 24)
        sheet.paste(im.resize((tw, th)), (x, y))
        d.text((x + 6, y + th + 4), f"{t:.1f}s", fill="#FF6B2C")
    sheet.save(out, quality=88)
    print("sheet ->", out)


if __name__ == "__main__":
    main()
