"""Step 9. QA an episode before delivery.

    python tools/check_episode.py <slug>
"""
import json
import re
import subprocess
import sys

from common import REPO, episode_dir, episode_repo_dir, face_source, load_json, probe_duration

slug = sys.argv[1]
ep, rep = episode_dir(slug), episode_repo_dir(slug)
bad = []


def check(ok, msg):
    print(("OK   " if ok else "FAIL ") + msg)
    if not ok:
        bad.append(msg)


src = face_source()
check(src.name in ("lipsync.mp4", "lipsync .mp4"), f"face source is {src}")
seg = ep / "build" / "face" / "segments.json"
if seg.exists():
    used = load_json(seg)["source"]
    check(used.replace("\\", "/").rsplit("/", 1)[-1] in ("lipsync.mp4", "lipsync .mp4"), f"segments cut from {used}")

voice = ep / "build" / "voice.wav"
check(voice.exists(), "build/voice.wav exists (Akshay's cleaned recording)")
vdur = probe_duration(voice) if voice.exists() else 0

pj = rep / "popins.json"
if pj.exists():
    P = load_json(pj)
    face = sum(w["end"] - w["start"] for w in P["windows"])
    r = face / max(vdur, 1)
    check(0.15 <= r <= 0.25, f"face on screen {100 * r:.1f}% of {vdur:.1f} s (target ~20%)")
    for k, _ in enumerate(P["windows"]):
        d = ep / "build" / "face" / f"seg{k:02d}"
        check(d.exists() and any(d.glob("*.png")), f"pop-in {k} has keyed frames")
else:
    check(False, "popins.json exists")

tl = load_json(rep / "timeline.json")
for s in tl["shots"]:
    check((ep / s["src"]).exists(), f"shot source {s['src']}")

finals = sorted((ep / "final").glob(f"{slug}_v*.mp4"), key=lambda p: p.stat().st_mtime)
if finals:
    f = finals[-1]
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(f)],
                                     capture_output=True, text=True).stdout)
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    check(bool(v) and (v[0]["width"], v[0]["height"]) == (1080, 1920), f"{f.name} is 1080x1920")
    check(bool(a), f"{f.name} has audio")
    check(abs(probe_duration(f) - vdur) < 1.5, f"{f.name} length {probe_duration(f):.1f} s vs voice {vdur:.1f} s")
else:
    check(False, "a final render exists")

# no secrets in tracked text
for p in REPO.rglob("*"):
    if p.is_file() and ".git" not in p.parts and "node_modules" not in p.parts and p.suffix in (".md", ".json", ".py", ".js", ".txt"):
        if re.search(r"(sk_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|api[_-]?key\"?\s*[:=]\s*\"[A-Za-z0-9_-]{16,})", p.read_text(encoding="utf-8", errors="ignore")):
            check(False, f"possible secret in {p.relative_to(REPO)}")

print("\nALL GOOD" if not bad else f"\n{len(bad)} problem(s)")
sys.exit(1 if bad else 0)
