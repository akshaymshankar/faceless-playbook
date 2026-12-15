"""Weekly batch: one long video + 3-4 reels cut from it, made in three batched sessions.

    python tools/week.py new 2026-w51 --long lf01-irctc-tatkal --reels lf01r1-bots lf01r2-seat-lock lf01r3-payment
    python tools/week.py pack 2026-w51        # build the three session sheets from the scripts
    python tools/week.py status 2026-w51      # one line per episode: where it is

Writes weeks/<week>/ (tracked in git):
  plan.md              the week, day by day, with who does what
  recording_sheet.md   ONE recording session: long narration by chapter, then every hook and CTA take, file names
  image_session.md     ONE ChatGPT session: every STILL prompt for the long video and its reels, deduped against
                       the shared still library (library/stills.json), with the file name to save each as
  blender_brief.md     the brother's list: only the 3D hero shots, each mapped to a kit scene + spec
  broll_needs.md       B-roll the script asks for that the library can't cover yet (from broll.py match)
"""
import argparse
import re
import sys
from pathlib import Path

from common import REPO, episode_repo_dir, load_json, save_json

WEEKS = REPO / "weeks"


def section(txt, name):
    m = re.search(rf"^## {re.escape(name)}\s*\n(.*?)(?=^## |\Z)", txt, re.S | re.M)
    return m.group(1).strip() if m else ""


def table(md):
    rows = []
    lines = [l for l in md.splitlines() if l.strip().startswith("|")]
    if len(lines) < 3:
        return rows
    head = [h.strip().lower() for h in lines[0].strip("|").split("|")]
    for l in lines[2:]:
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        rows.append(dict(zip(head, cells)))
    return rows


def script(slug):
    p = episode_repo_dir(slug) / "script.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def cmd_new(a):
    import subprocess
    d = WEEKS / a.week
    d.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(Path(__file__).parent / "new_episode.py"), a.long, "--long"], check=True)
    rj = episode_repo_dir(a.long) / "reels.json"
    R = load_json(rj) if rj.exists() else {"reels": []}
    have = {r["slug"] for r in R["reels"]}
    for i, r in enumerate(a.reels):
        if r not in have:
            R["reels"].append({"slug": r, "from": "say:<first words>", "to": "say:<last words>@end",
                               "pre": [f"hook_r{i + 1}.wav"], "post": ["cta.wav"], "cta": "<WORD>"})
    save_json(rj, R)
    save_json(d / "week.json", {"week": a.week, "long": a.long, "reels": a.reels})
    (d / "plan.md").write_text(PLAN.format(week=a.week, long=a.long, reels=", ".join(a.reels) or "(add 3-4)"), encoding="utf-8")
    print(f"week {a.week}: {d / 'plan.md'}\nNext: write episodes/{a.long}/script.md (long first), then week.py pack {a.week}")


PLAN = """# Week {week}

Long video: `{long}` (16:9, ~20 min). Reels cut from it: {reels}.
Rule: script the long one first; reels are 30-60 s stretches of it plus a recorded hook and CTA.

| Day | Session | Who | Output |
|-----|---------|-----|--------|
| Mon | **Script day** | Claude drafts, Akshay approves | long `script.md` with chapters, cues, shots; `reels.json` ranges; hooks + CTAs |
| Mon | Timeline draft | Claude | `draft_words.py` → `timeline.json` with `say:` refs → `assemble.py --sheet` preview of both formats |
| Tue | **Recording session** (one sitting) | Akshay | long narration by chapter, then every hook/CTA take (`recording_sheet.md`) |
| Tue | **Image session** (one sitting) | Claude in ChatGPT | every still in `image_session.md`, saved to `stills/` |
| Tue-Thu | 3D hero shots | Brother (Nitro) | only the shots in `blender_brief.md` (kit scenes, GPU) |
| Wed | Voice + timings + B-roll | Claude | `clean_voice` → `transcribe` → `broll.py match/place` → face pop-ins |
| Thu | Long render | Claude | `assemble.py {long} --stills ...` then full render (`--workers 4`) |
| Fri | Reels | Claude | `cut_reels.py {long}` → per reel: `transcribe`, `pick_popins`, face, `assemble` |
| Fri | QA + approve | Akshay | long + reels; post schedule |

Full 3D is for 3-5 hero moments of the long video (they are reused in the reels). Everything else:
2.5D stills, diagrams, B-roll.
"""


def cmd_pack(a):
    d = WEEKS / a.week
    W = load_json(d / "week.json")
    slugs = [W["long"]] + W["reels"]
    long_txt = script(W["long"])
    # ---- recording sheet
    narr = section(long_txt, "Narration")
    read = [l for l in narr.splitlines() if not l.strip().startswith((">", "<!--"))]
    takes = section(long_txt, "Takes to record after the long narration")
    rec = [f"# Recording sheet: week {a.week}\n",
           "One sitting, same room, phone 15-20 cm away, same distance all session. Read each chapter in one take;",
           "if you fluff a line, pause two seconds and re-read the whole sentence (the pause marks the cut).",
           f"Save the long take(s) to `<media>/episodes/{W['long']}/input/` and the short takes to `input/takes/` "
           "with exactly these file names.\n",
           "## 1. Long narration\n", "\n".join(read).strip(), "\n## 2. Hook and CTA takes (after the long narration)\n",
           takes or "(none listed in script.md)"]
    (d / "recording_sheet.md").write_text("\n".join(rec) + "\n", encoding="utf-8")
    # ---- image session + blender brief from every script's Shots table
    lib = load_json(REPO / "library" / "stills.json") if (REPO / "library" / "stills.json").exists() else {"stills": []}
    have = {s["prompt_key"]: s for s in lib["stills"] if s.get("prompt_key")}
    stills, hero3d, seen = [], [], set()
    for slug in slugs:
        for r in table(section(script(slug), "Shots")):
            typ, sid, brief = r.get("type", "").upper(), r.get("id", ""), r.get("prompt / brief", "")
            key = re.sub(r"[^a-z0-9]+", " ", brief.lower()).strip()[:80]
            if typ == "STILL":
                if key in seen:
                    continue
                seen.add(key)
                stills.append((slug, sid, brief, have.get(key)))
            elif typ in ("3D", "BLENDER"):
                hero3d.append((slug, sid, r.get("covers (words)", r.get("words (from → to)", "")), brief))
    img = [f"# Image session: week {a.week}\n",
           "ChatGPT in Akshay's signed-in browser, one sitting. Every prompt keeps: pure black background, object centred,",
           "nothing important near the edges (the engine crops 9:16 and 16:9 from the same plate), no text, no logos.",
           "Ask for **square 1:1** for objects (works in both formats); ask for 16:9 AND 9:16 only for full-frame scenes.",
           "Save each as `<media>/episodes/<slug>/stills/<id>.png`. Real brand logos: download the official file instead.\n"]
    for slug, sid, brief, hit in stills:
        img.append(f"- [ ] **{slug}/{sid}**: {brief}" + (f"  \n  _already in library: `lib:{hit['file']}`, skip_" if hit else ""))
    (d / "image_session.md").write_text("\n".join(img) + "\n", encoding="utf-8")
    bl = [f"# Blender brief: week {a.week}\n",
          "Hero moments only (3-5 per long video). Each maps to a kit scene in `blender/kit/scenes/`; preview with",
          "`--preview --stills`, then final on the Nitro GPU in BOTH aspects:",
          "`blender -b -P blender/kit/scenes/<scene>.py -- --gpu --anim --aspect long --spec <spec> --out <media>/episodes/<slug>/blender/<id>_long/`",
          "and the same with `--aspect reel` into `<id>_reel/`. tracks.json is written next to the frames (labels pin to it).\n"]
    for slug, sid, covers, brief in hero3d:
        bl.append(f"- [ ] **{slug}/{sid}** ({covers}): {brief}")
    (d / "blender_brief.md").write_text("\n".join(bl) + "\n", encoding="utf-8")
    # ---- B-roll gaps
    plan = episode_repo_dir(W["long"]) / "broll_plan.json"
    gaps = load_json(plan)["gaps"] if plan.exists() else None
    cues = [l.split(":", 1)[1].strip() for l in narr.splitlines() if l.strip().lower().startswith("> broll:")]
    br = [f"# B-roll needs: week {a.week}\n"]
    if gaps is None:
        br.append(f"Run `python tools/broll.py match {W['long']}` after indexing to see what the library already covers. Cues in the script:\n")
        br += [f"- {c}" for c in cues]
    else:
        br.append("The library has nothing good for these beats. Drop clips into `<media>/broll/<topic>/`, then `broll.py index`.\n")
        br += [f"- [ ] \"{g['say']}…\": {g['need']}  (search: {g['search']})" for g in gaps]
    (d / "broll_needs.md").write_text("\n".join(br) + "\n", encoding="utf-8")
    print(f"{len(stills)} stills, {len(hero3d)} 3D shots, {len(cues)} B-roll cues -> {d}")


def cmd_status(a):
    W = load_json(WEEKS / a.week / "week.json")
    for slug in [W["long"]] + W["reels"]:
        st = episode_repo_dir(slug) / "status.md"
        if not st.exists():
            print(f"{slug:32} not created yet")
            continue
        t = st.read_text(encoding="utf-8")
        done, total = t.count("- [x]"), t.count("- [")
        nxt = re.search(r"- \[ \] (.+)", t)
        print(f"{slug:32} {done}/{total}  next: {nxt.group(1) if nxt else 'done'}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("new"); s.add_argument("week"); s.add_argument("--long", required=True); s.add_argument("--reels", nargs="*", default=[])
    s = sub.add_parser("pack"); s.add_argument("week")
    s = sub.add_parser("status"); s.add_argument("week")
    a = ap.parse_args()
    {"new": cmd_new, "pack": cmd_pack, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
