"""Create an episode: media folders + tracked text files from the template.

    python tools/new_episode.py ep05-irctc-tatkal            # reel (9:16)
    python tools/new_episode.py lf01-irctc-tatkal --long     # long-form (16:9, ~20 min, reels cut from it)
"""
import shutil
import sys

from common import REPO, episode_dir, episode_repo_dir

slug = sys.argv[1]
long = "--long" in sys.argv[2:]
media = episode_dir(slug)
for sub in ("input", "stills", "blender", "build", "final"):
    (media / sub).mkdir(parents=True, exist_ok=True)

repo_dir = episode_repo_dir(slug)
if not repo_dir.exists():
    shutil.copytree(REPO / "episodes" / ("_template_long" if long else "_template"), repo_dir)
print(f"media folder : {media}\n  put the raw recording in {media / 'input'} (any of wav/mp3/m4a)")
print(f"tracked files: {repo_dir}")
