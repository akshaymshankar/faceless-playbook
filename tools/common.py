"""Shared paths and helpers for every pipeline step.

Media never lives in git. Each machine says where its media folder is in
config.local.json (git-ignored) at the repo root:

    {"media_root": "C:\\Faceless"}

or with the env var FACELESS_MEDIA. Default: C:\\Faceless on Windows, ./media elsewhere.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# THE face source. Hard rule from Akshay: this file and nothing else, for every video.
# The real file on his PC is named "lipsync .mp4" (space before .mp4); both spellings are accepted.
FACE_SOURCE_NAMES = ("lipsync.mp4", "lipsync .mp4")


def media_root() -> Path:
    env = os.environ.get("FACELESS_MEDIA")
    if env:
        return Path(env)
    cfg = REPO / "config.local.json"
    if cfg.exists():
        root = json.loads(cfg.read_text(encoding="utf-8")).get("media_root")
        if root:
            return Path(root)
    return Path("C:/Faceless") if platform.system() == "Windows" else REPO / "media"


def face_source() -> Path:
    root = media_root()
    for name in FACE_SOURCE_NAMES:
        p = root / name
        if p.exists():
            return p
    sys.exit(f"Face source missing: put lipsync.mp4 in {root}. No other face video is allowed.")


def assert_face_source(path) -> Path:
    """Refuse any face video that is not the one lipsync.mp4."""
    p = Path(path).resolve()
    if p != face_source().resolve():
        sys.exit(f"Refusing face video {p}. Only {face_source()} may be used as the face source.")
    return p


def episode_dir(slug: str) -> Path:
    """Media folder of an episode (voice, stills, blender renders, build, final)."""
    return media_root() / "episodes" / slug


def episode_repo_dir(slug: str) -> Path:
    """Text files of an episode that are tracked in git (script, timeline, words, popins)."""
    return REPO / "episodes" / slug


def ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        sys.exit("ffmpeg not found on PATH (Windows: winget install Gyan.FFmpeg, then reopen the terminal).")
    return exe


def run(cmd, **kw):
    print("+", " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def probe_duration(path) -> float:
    exe = shutil.which("ffprobe") or "ffprobe"
    out = subprocess.run([exe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, data, compact=False):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if compact:
        txt = "[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in data) + "\n]\n"
    else:
        txt = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    Path(path).write_text(txt, encoding="utf-8")
