# 08. Render

```
python tools/build.py <slug> --stills 0.5 4 9 20    # check frames: build/stills/tNN.jpg
python tools/build.py <slug>                         # full: final/<slug>_vN.mp4 (never overwrites)
```
Look at the stills at the hook, every pop-in, each label and the CTA before a full render.
A 60 s reel renders in a few minutes. Music (96 bpm trap-lite bed) and SFX are synthesised locally and ducked
under the voice (`tools/audio.py`). `--no-music` or `"music": false` to drop the bed.
On Windows the engine uses the Chrome that puppeteer downloaded; set `CHROME_PATH` to use another.
