# 03. Word timings and captions

```
python tools/transcribe.py <slug>
```
- Local faster-whisper. GPU: `large-v3-turbo` (seconds). CPU: `small.en` (about real time).
- Uses the `## Narration` section of script.md to fix spellings (IRCTC, Tatkal, UPI).
- Writes `episodes/<slug>/words.json` (`[word, start, end]`, tracked) and `build/captions.srt`.
- If the match ratio printed is below 0.85, Akshay ad-libbed: read words.json and fix any wrong words by hand
  (keep the timings).
- The first run downloads the Whisper model from huggingface.co (one time). Claude cloud sandboxes block
  that download, so run this step on a laptop.
