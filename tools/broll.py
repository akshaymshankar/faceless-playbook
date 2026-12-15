"""B-roll library: Akshay drops clips, Claude tags them, then places them against the script.

    python tools/broll.py index                       # scan <media>/broll/ -> library/broll.json (+ thumbnails)
    python tools/broll.py sheet [--untagged]          # contact sheets <media>/broll/_sheets/*.jpg for Claude to look at
    python tools/broll.py tag <id> "train, platform, crowd, morning" --desc "Chennai Central platform, crowd boarding"
    python tools/broll.py match <slug>                # script beats -> episodes/<slug>/broll_plan.json + gap list
    python tools/broll.py place <slug> [--dry]        # plan -> broll scenes merged into timeline.json

Library: one shared folder for every episode, <media>/broll/ (subfolders are free-form; folder names become tags).
Metadata lives in git (library/broll.json) so tags are shared by both laptops; the clips stay on Google Drive.

Where B-roll goes: script.md lines starting with "> broll:" name what the beat needs
("> broll: train platform crowd, morning rush"). Beats with no cue are matched on their narration words when
--auto is passed. Each placement starts on the first word of the beat ("say:" ref, so it survives re-recording)
and lasts until the next visual. Clips are never reused inside one episode unless the library runs out.
Matching is tag overlap with synonyms + description words + fit to the beat length; anything that scores low
is listed as a GAP (with the search words to use) instead of being forced in.
"""
import argparse
import json
import re
import subprocess
import sys

from common import REPO, episode_repo_dir, ffmpeg, load_json, media_root, run, save_json

LIB = REPO / "library" / "broll.json"
VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}
STOP = set("a an the and or of to in on at for with is are was be it this that your you my our their its from by as into "
           "then than so but if just very can will would there here what when how why who which".split())
# small synonym table: words a script uses -> words clip tags use. Extend freely.
SYN = {
    "train": ["railway", "rail", "locomotive", "coach", "station"], "station": ["platform", "railway"],
    "crowd": ["people", "rush", "queue", "busy"], "queue": ["line", "crowd", "waiting"],
    "phone": ["smartphone", "mobile", "screen", "app"], "app": ["phone", "screen", "ui"],
    "server": ["datacenter", "rack", "servers", "cloud"], "datacenter": ["server", "rack"],
    "payment": ["upi", "card", "pay", "checkout", "money"], "money": ["cash", "rupee", "payment"],
    "code": ["coding", "programming", "laptop", "terminal", "developer"], "developer": ["coding", "engineer", "laptop"],
    "office": ["desk", "team", "work"], "city": ["traffic", "street", "skyline"], "night": ["dark", "lights"],
    "ticket": ["booking", "reservation"], "bot": ["automation", "script", "hacker"], "hacker": ["hoodie", "code", "dark"],
    "fast": ["speed", "timelapse", "rush"], "chip": ["semiconductor", "processor", "circuit"],
}


def toks(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1]


def expand(words):
    out = set(words)
    for w in words:
        out.update(SYN.get(w, []))
        if w.endswith("s"):
            out.add(w[:-1])
    return out


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(p)], capture_output=True, text=True)
    j = json.loads(r.stdout or "{}")
    st = (j.get("streams") or [{}])[0]
    num, den = (st.get("r_frame_rate", "30/1").split("/") + ["1"])[:2]
    return {"dur": round(float(j.get("format", {}).get("duration", 0)), 2), "w": st.get("width"), "h": st.get("height"),
            "fps": round(float(num) / float(den or 1), 2)}


def load_lib():
    return load_json(LIB) if LIB.exists() else {"clips": []}


def cmd_index(a):
    root = media_root() / "broll"
    root.mkdir(parents=True, exist_ok=True)
    lib = load_lib()
    known = {c["file"]: c for c in lib["clips"]}
    thumbs = root / "_thumbs"
    thumbs.mkdir(exist_ok=True)
    found = 0
    for p in sorted(root.rglob("*")):
        if p.suffix.lower() not in VIDEO or "_thumbs" in p.parts or "_sheets" in p.parts:
            continue
        rel = p.relative_to(root).as_posix()
        if rel in known:
            continue
        info = probe(p)
        cid = re.sub(r"[^a-z0-9]+", "-", p.stem.lower()).strip("-")[:40]
        while any(c["id"] == cid for c in lib["clips"]):
            cid += "-2"
        seed = toks(" ".join(p.relative_to(root).parent.parts) + " " + p.stem)
        clip = {"id": cid, "file": rel, **info, "orient": "v" if (info["h"] or 0) > (info["w"] or 0) else "h",
                "tags": sorted(set(t for t in seed if not t.isdigit())), "desc": "", "tagged": False}
        for k, f in enumerate((0.15, 0.5, 0.85)):
            run([ffmpeg(), "-y", "-v", "error", "-ss", f"{info['dur'] * f:.2f}", "-i", p, "-frames:v", "1",
                 "-vf", "scale=320:-2", thumbs / f"{cid}_{k}.jpg"])
        lib["clips"].append(clip)
        found += 1
    save_json(LIB, lib)
    print(f"{found} new clip(s); library has {len(lib['clips'])} ({sum(not c['tagged'] for c in lib['clips'])} untagged) -> {LIB}")
    if found:
        print("Next: python tools/broll.py sheet --untagged, look at the sheets, then tag each clip.")


def cmd_sheet(a):
    from PIL import Image, ImageDraw
    root = media_root() / "broll"
    lib = load_lib()
    clips = [c for c in lib["clips"] if not (a.untagged and c["tagged"])]
    out = root / "_sheets"
    out.mkdir(exist_ok=True)
    per = 8
    for s in range(0, len(clips), per):
        chunk = clips[s:s + per]
        sheet = Image.new("RGB", (3 * 320 + 260, len(chunk) * 190), "#111")
        d = ImageDraw.Draw(sheet)
        for r, c in enumerate(chunk):
            for k in range(3):
                t = root / "_thumbs" / f"{c['id']}_{k}.jpg"
                if t.exists():
                    im = Image.open(t)
                    im.thumbnail((320, 180))
                    sheet.paste(im, (k * 320, r * 190))
            d.text((3 * 320 + 10, r * 190 + 10), f"{c['id']}\n{c['dur']}s {c['w']}x{c['h']}\n{', '.join(c['tags'])[:90]}", fill="#FF6B2C")
        f = out / f"sheet_{s // per:02d}.jpg"
        sheet.save(f, quality=85)
        print(f)


def cmd_tag(a):
    lib = load_lib()
    for c in lib["clips"]:
        if c["id"] == a.id:
            c["tags"] = sorted(set(c["tags"]) | set(t.strip().lower() for t in a.tags.split(",") if t.strip()))
            if a.desc:
                c["desc"] = a.desc
            if a.best:
                c["best"] = a.best   # [start, end] seconds of the usable part
            c["tagged"] = True
            save_json(LIB, lib)
            print(c)
            return
    sys.exit(f"no clip {a.id}")


# ---------------------------------------------------------------- matching
def beats(slug, auto):
    """(cue words, first words of the beat, narration text) per beat in script.md ## Narration."""
    txt = (episode_repo_dir(slug) / "script.md").read_text(encoding="utf-8")
    m = re.search(r"^## Narration\s*\n(.*?)(?=^## |\Z)", txt, re.S | re.M)
    if not m:
        sys.exit("script.md has no '## Narration' section")
    out, cue = [], None
    for line in m.group(1).splitlines():
        s = line.strip()
        if s.lower().startswith("> broll:"):
            cue = s.split(":", 1)[1].strip()
            continue
        if not s or s.startswith(("#", ">", "|", "<!--")):
            continue
        for sent in re.split(r"(?<=[.?!])\s+", s):
            words = sent.split()
            if not words:
                continue
            if cue or auto:
                out.append({"cue": cue or "", "say": " ".join(words[:4]).rstrip(",.?!"), "text": sent, "auto": not cue})
            cue = None
    return out


def score(clip, want, beat_len):
    have = expand(set(clip["tags"]) | set(toks(clip.get("desc", ""))))
    hit = len(want & have)
    if not hit:
        return 0.0
    s = hit / max(3, len(want)) * 3
    usable = (clip.get("best") or [0, clip["dur"]])
    if usable[1] - usable[0] < beat_len:
        s *= 0.7          # will hold the last frame / needs a slow-mo
    return s


def cmd_match(a):
    lib = load_lib()
    if not lib["clips"]:
        sys.exit("library is empty: put clips in <media>/broll/ and run index")
    W = load_json(episode_repo_dir(a.slug) / "words.json") if (episode_repo_dir(a.slug) / "words.json").exists() else None
    plan, used, gaps = [], {}, []
    for b in beats(a.slug, a.auto):
        want = expand(set(toks(b["cue"] or b["text"])))
        n_words = len(b["text"].split())
        beat_len = n_words / 2.7                  # ~160 wpm
        ranked = sorted(lib["clips"], key=lambda c: -(score(c, want, beat_len) - 0.8 * used.get(c["id"], 0)))
        best = ranked[0]
        sc = score(best, want, beat_len) - 0.8 * used.get(best["id"], 0)
        if sc < a.min_score:
            gaps.append({"say": b["say"], "need": b["cue"] or b["text"], "search": " ".join(sorted(toks(b["cue"] or b["text"]))[:6])})
            continue
        used[best["id"]] = used.get(best["id"], 0) + 1
        t_in = (best.get("best") or [0])[0] + (0 if used[best["id"]] == 1 else min(4.0, best["dur"] / 3))
        plan.append({"say": b["say"], "clip": best["id"], "file": best["file"], "in": round(t_in, 2), "score": round(sc, 2),
                     "why": sorted(want & expand(set(best["tags"]) | set(toks(best.get("desc", "")))))[:6], "beat": b["text"][:80]})
    out = episode_repo_dir(a.slug) / "broll_plan.json"
    save_json(out, {"plan": plan, "gaps": gaps})
    print(f"{len(plan)} placement(s), {len(gaps)} gap(s) -> {out}")
    for p in plan:
        print(f"  say:{p['say']!r:32} <- {p['clip']:28} ({p['score']})  {', '.join(p['why'])}")
    if gaps:
        print("GAPS (ask Akshay for clips, search words in brackets):")
        for g in gaps:
            print(f"  say:{g['say']!r:32} needs: {g['need'][:60]}  [{g['search']}]")
    if W is None:
        print("note: no words.json yet; 'say:' refs resolve when assemble.py runs")


def cmd_place(a):
    rep = episode_repo_dir(a.slug)
    P = load_json(rep / "broll_plan.json")
    TL = load_json(rep / "timeline.json")
    TL["scenes"] = [s for s in TL["scenes"] if not s.get("auto_broll")]   # re-placing replaces earlier auto clips
    for p in P["plan"]:
        TL["scenes"].append({"at": f"say:{p['say']}", "preset": "broll-film", "src": f"broll:{p['file']}",
                             "in": p["in"], "auto_broll": True, "_why": ", ".join(p["why"])})
    if a.dry:
        print(json.dumps([s for s in TL["scenes"] if s.get("auto_broll")], indent=1))
        return
    save_json(rep / "timeline.json", TL)
    print(f"placed {len(P['plan'])} B-roll scene(s) in {rep / 'timeline.json'} (marked auto_broll; hand-edit freely)")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("index")
    s = sub.add_parser("sheet"); s.add_argument("--untagged", action="store_true")
    s = sub.add_parser("tag"); s.add_argument("id"); s.add_argument("tags"); s.add_argument("--desc"); s.add_argument("--best", nargs=2, type=float)
    s = sub.add_parser("match"); s.add_argument("slug"); s.add_argument("--auto", action="store_true"); s.add_argument("--min-score", type=float, default=0.75)
    s = sub.add_parser("place"); s.add_argument("slug"); s.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    {"index": cmd_index, "sheet": cmd_sheet, "tag": cmd_tag, "match": cmd_match, "place": cmd_place}[a.cmd](a)


if __name__ == "__main__":
    main()
