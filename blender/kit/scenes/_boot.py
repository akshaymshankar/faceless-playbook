# Makes `import kit` work whether run as `blender -b -P blender/kit/scenes/x.py` or `python blender/kit/scenes/x.py`.
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
