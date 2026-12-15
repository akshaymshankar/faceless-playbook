"""Step 6a. Cut lip-sync inputs for each pop-in: a face clip from lipsync.mp4 + the matching voice slice.

    python tools/face_segments.py <slug> [--concat]

Face source is ALWAYS <media_root>/lipsync.mp4 (common.face_source). There is no option to pass another video.
Writes <media>/episodes/<slug>/build/face/seg00_face.mp4, seg00_voice.wav, ... and face/segments.json.
Each face clip is taken from a different part of lipsync.mp4 so gestures don't repeat.
--concat also writes popins_face.mp4 + popins_voice.wav (all segments joined) for the one-call
ElevenLabs fallback; split the result back with key_face.py --from-concat.
"""
import argparse

from common import episode_dir, episode_repo_dir, face_source, ffmpeg, load_json, probe_duration, run, save_json

ap = argparse.ArgumentParser()
ap.add_argument("slug")
ap.add_argument("--concat", action="store_true")
a = ap.parse_args()

src = face_source()
src_dur = probe_duration(src)
ep, rep = episode_dir(a.slug), episode_repo_dir(a.slug)
wins = load_json(rep / "popins.json")["windows"]
voice = ep / "build" / "voice.wav"
out = ep / "build" / "face"
out.mkdir(parents=True, exist_ok=True)

cursor, segs = 1.0, []
for k, w in enumerate(wins):
    d = w["end"] - w["start"]
    if cursor + d > src_dur - 0.5:
        cursor = 1.0 + 2.3 * k % 7  # wrap, shifted so loops don't line up
    off = round(cursor, 3)
    cursor += d + 4.0
    face, vo = out / f"seg{k:02d}_face.mp4", out / f"seg{k:02d}_voice.wav"
    run([ffmpeg(), "-y", "-v", "error", "-ss", off, "-i", src, "-t", f"{d:.3f}", "-an",
         "-vf", "fps=30,scale=720:1280:flags=lanczos", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", face])
    run([ffmpeg(), "-y", "-v", "error", "-i", voice, "-ss", w["start"], "-t", f"{d:.3f}", "-ac", "1", "-ar", "16000", vo])
    segs.append({"k": k, "start": w["start"], "end": w["end"], "face_offset": off, "face": face.name, "voice": vo.name})

save_json(out / "segments.json", {"source": str(src), "segments": segs})
if a.concat:
    lst = out / "concat.txt"
    lst.write_text("".join(f"file '{s['face']}'\n" for s in segs), encoding="utf-8")
    run([ffmpeg(), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out / "popins_face.mp4"])
    run([ffmpeg(), "-y", "-v", "error"] + sum([["-i", out / s["voice"]] for s in segs], []) +
        ["-filter_complex", "".join(f"[{i}:a]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=0:a=1",
         "-ar", "44100", out / "popins_voice.wav"])
    print(f"fallback inputs: {out / 'popins_face.mp4'} + {out / 'popins_voice.wav'}")
print(f"{len(segs)} segments, {sum(s['end'] - s['start'] for s in segs):.1f} s of face -> {out}")
