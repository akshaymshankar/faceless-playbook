# faceless-playbook

Production playbook + tools for Akshay's faceless tech reels. Claude Code reads `CLAUDE.md` and follows it,
so any session (on Akshay's PC, the brother's Acer Nitro V4, or a Claude cloud project) works the same way.

**Git holds the brain** (instructions, scripts, engine, per-episode text).
**Google Drive holds the media** (recordings, `lipsync.mp4`, stills, Blender renders, finals), synced to the
same folder on both laptops. Never put media in git: `lipsync.mp4` alone is over GitHub's 100 MB file limit.

## First-time setup on the Nitro (Windows)
Follow `workflow/00-setup-windows.md`. Short version:
1. Install Git, Python 3.11, Node 20+, FFmpeg, Blender, Claude Code, Google Drive for desktop.
2. `git clone https://github.com/akshaymshankar/faceless-playbook` and `cd faceless-playbook`
3. `pip install -r requirements.txt` and `cd engine && npm install`
4. Copy `config.local.example.json` to `config.local.json` and set `media_root` to the synced Faceless folder.
5. Optional but recommended (free lip-sync): install LatentSync 1.5 (workflow/06).
6. Run `claude` in the repo and say: "new episode <topic>".

## Daily use
- Akshay: record the narration, drop it in `<media_root>/episodes/<slug>/input/`, tell Claude.
- Claude: runs the pipeline in `CLAUDE.md`, shows stills first, then renders.
- Brother: Blender shots from the shot list in `episodes/<slug>/script.md` (workflow/05).
