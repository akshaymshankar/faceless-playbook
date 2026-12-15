"""Create an episode: media folders + tracked text files from the template.

    python tools/new_episode.py ep05-irctc-tatkal
"""
import shutil
import sys

from common import REPO, episode_dir, episode_repo_dir

slug = sys.argv[1]
media = episode_dir(slug)
for sub in ("input", "stills", "blender", "build", "final"):
    (media / sub).mkdir(parents=True, exist_ok=True)

repo_dir = episode_repo_dir(slug)
if not repo_dir.exists():
    shutil.copytree(REPO / "episodes" / "_template", repo_dir)
print(f"media folder : {media}\n  put the raw recording in {media / 'input'} (any of wav/mp3/m4a)")
print(f"tracked files: {repo_dir}")
