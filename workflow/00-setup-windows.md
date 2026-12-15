# 00. Setup on Windows (Acer Nitro V4 or Akshay's PC)

Open PowerShell and install (winget ships with Windows 11):
```powershell
winget install Git.Git Python.Python.3.11 OpenJS.NodeJS.LTS Gyan.FFmpeg BlenderFoundation.Blender Google.GoogleDrive
npm install -g @anthropic-ai/claude-code
```
Close and reopen PowerShell so PATH updates, then:
```powershell
cd $HOME
git clone https://github.com/akshaymshankar/faceless-playbook
cd faceless-playbook
pip install -r requirements.txt
cd engine; npm install; cd ..
copy config.local.example.json config.local.json
notepad config.local.json   # set media_root to the synced Faceless folder
```

## Media sync (Google Drive for desktop)
- On Akshay's PC: sign in to Google Drive for desktop, add `C:\Faceless` under "Folders from your computer"
  (or move it into My Drive), share that folder with the brother's Google account.
- On the Nitro: sign in, set the shared Faceless folder to "Available offline", point `media_root` at it
  (for example `G:\My Drive\Faceless` or `G:\Shared with me\Faceless` via a shortcut in My Drive).
- Check: `python -c "import sys; sys.path.insert(0,'tools'); import common; print(common.face_source())"`
  must print the path of `lipsync .mp4`.

## GPU check (for free lip-sync + fast captions)
```powershell
nvidia-smi
```
Note the GPU name and memory. LatentSync 1.5 needs about 8 GB (RTX 4060 / RTX 5050 laptop = 8 GB OK;
RTX 4050 = 6 GB, may not fit: then use MuseTalk or the ElevenLabs fallback, see 06).
RTX 50-series cards need PyTorch built for CUDA 12.8 (see 06). If GPU Whisper errors on them, run
`python tools/transcribe.py <slug> --model small.en` after `set CUDA_VISIBLE_DEVICES=` (CPU, still free). For GPU Whisper also run:
`pip install nvidia-cublas-cu12 nvidia-cudnn-cu12==9.*`

## Claude Code
Run `claude` inside the repo folder and log in. It reads CLAUDE.md automatically.
Give it the browser (Claude desktop app or Claude in Chrome) for ChatGPT stills.
