# 02. Voice (Akshay's own recording)

Akshay records himself reading `script.md` and drops the file (wav/mp3/m4a, any phone recorder) in
`<media_root>/episodes/<slug>/input/`. Only one audio file there.

Recording tips to give him: quiet room with soft furnishings, phone 15-20 cm from the mouth, slightly off-axis,
one take per paragraph is fine, leave a second of silence between paragraphs, re-read any fumbled sentence fully.

Then:
```
python tools/clean_voice.py <slug>            # high-pass, denoise, -16 LUFS, pauses tightened to 0.30 s
python tools/clean_voice.py <slug> --keep-pauses   # if the tightened pacing sounds rushed
```
Output: `build/voice.wav`. Listen to it before continuing. If he re-did lines in the same file, cut the bad
takes first (Audacity or ask Claude to cut by time with ffmpeg) and keep only the good ones in `input/`.
