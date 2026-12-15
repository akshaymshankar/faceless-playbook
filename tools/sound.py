"""Library v2 sound: more SFX kinds, music moods for reels and long-form, auto SFX from the edit, ducked mix.
Builds on tools/audio.py (v1, untouched). Free and local, no samples to license.

Music moods ("music": {"mood": ..., "gain": 1.0}  or  false):
  trap     96 bpm C-minor trap-lite (v1 bed, reels)
  pulse    110 bpm tense eighth-note pulse (hooks, reveals)
  ambient  slow evolving pads + soft pulse, no drums (long-form under 20 min of voice)
  minimal  sparse plucks over a pad (explainers)
Long-form: chapters (title scenes) get a short music swell and a dip, so 20 minutes never feels flat.
SFX kinds: v1 (whoosh pop ding thud click tick riser) + swish glitch type shimmer impact blip stamp sub.
"""
import sys

import numpy as np
from scipy.signal import butter, lfilter

import audio
from audio import SR, lp, note

rng = np.random.default_rng(11)


def _bp(x, lo, hi):
    b, a = butter(2, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], "band")
    return lfilter(b, a, x)


def extra(kind):
    """New SFX kinds (mono float arrays). Returns (signal, pre-roll seconds) or None."""
    if kind == "swish":  # short airy pass for whip/push transitions
        n = int(0.28 * SR); t = np.arange(n) / SR
        x = _bp(rng.standard_normal(n), 1500, 9000) * np.sin(np.pi * t / 0.28) ** 3 * 0.35
        return x, 0.14
    if kind == "glitch":
        n = int(0.22 * SR); x = np.zeros(n)
        for k in range(0, n, 900):
            if rng.random() < .6:
                f = rng.choice([180, 420, 1200, 2600]); m = min(900, n - k)
                x[k:k + m] = np.sign(np.sin(2 * np.pi * f * np.arange(m) / SR)) * 0.18
        return x, 0
    if kind == "type":   # one keyboard click (assemble repeats it per typed character)
        n = int(0.025 * SR); t = np.arange(n) / SR
        return _bp(rng.standard_normal(n), 2000, 7000) * np.exp(-t * 260) * 0.25, 0
    if kind == "shimmer":  # reveal sparkle
        n = int(1.0 * SR); t = np.arange(n) / SR
        x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * (3 + i)) for i, f in enumerate((2093, 2637, 3136, 4186)))
        return x * np.minimum(1, t / 0.02) * 0.06, 0
    if kind == "impact":  # big hit on a dark->light flash or a key number
        n = int(1.2 * SR); t = np.arange(n) / SR
        f = 45 + 70 * np.exp(-t * 18)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.5) * 0.9 + _bp(rng.standard_normal(n), 200, 4000) * np.exp(-t * 18) * 0.35
        return x, 0
    if kind == "blip":   # diagram node / packet
        n = int(0.09 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * (1200 + 600 * t / 0.09) * t) * np.exp(-t * 45) * 0.16, 0
    if kind == "stamp":  # verdict / "approved" / "rejected"
        n = int(0.35 * SR); t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 110 * t) * np.exp(-t * 22) * 0.7 + rng.standard_normal(n) * np.exp(-t * 60) * 0.3), 0
    if kind == "sub":    # low sub drop under a reveal
        n = int(1.5 * SR); t = np.arange(n) / SR
        return np.sin(2 * np.pi * (60 - 25 * t / 1.5) * t) * np.minimum(1, t / 0.03) * np.exp(-t * 1.6) * 0.8, 0
    return None


def sfx(events, dur):
    """v1 kinds go to audio.sfx, new kinds are synthesised here."""
    N = int(dur * SR) + SR
    out = np.zeros(N)
    v1 = [e for e in events if extra(e[0]) is None]
    out[:int(dur * SR)] += audio.sfx(v1, dur)
    for kind, ts, *g in events:
        r = extra(kind)
        if r is None:
            continue
        x, pre = r
        i = max(0, int((ts - pre) * SR)); m = min(len(x), N - i)
        if m > 0:
            out[i:i + m] += x[:m] * (g[0] if g else 1.0)
    return out[:int(dur * SR)]


# ---------------------------------------------------------------- music moods
def _put(out, x, ts, g=1.0):
    i = int(ts * SR)
    if i >= len(out):
        return
    m = min(len(x), len(out) - i)
    out[i:i + m] += x[:m] * g


PROG_MIN = [(130.81, [261.63, 311.13, 392.0]), (103.83, [207.65, 261.63, 311.13]),
            (77.78, [311.13, 392.0, 466.16]), (116.54, [233.08, 293.66, 349.23])]


def ambient(dur, bpm=72):
    beat = 60 / bpm; N = int(dur * SR) + SR; out = np.zeros(N)
    bar = 4 * beat
    for b in range(int(dur / bar) + 2):
        root, ch = PROG_MIN[(b // 2) % 4]
        if b % 2 == 0:
            for f in ch:
                _put(out, note(f / 2, 2 * bar + 0.8, "pad"), b * bar, 0.11)
            _put(out, note(root / 2, 2 * bar, "pad"), b * bar, 0.08)
        for s in range(8):   # soft pulse, quiet so the voice owns the mix
            _put(out, note(ch[s % 3] * 2, 0.25, "pluck"), b * bar + s * beat / 2, 0.025)
    out = out[:int(dur * SR)]
    return out / (np.abs(out).max() + 1e-9) * 0.85


def pulse(dur, bpm=110):
    beat = 60 / bpm; N = int(dur * SR) + SR; out = np.zeros(N); K = audio.kick()
    for b in range(int(dur / (4 * beat)) + 1):
        root, ch = PROG_MIN[b % 4]; t0 = b * 4 * beat
        for s in range(8):
            _put(out, note(root / 2, beat / 2, "bass"), t0 + s * beat / 2, 0.25)
        for f in ch:
            _put(out, note(f, 4 * beat, "pad"), t0, 0.06)
        _put(out, K, t0, 0.7); _put(out, K, t0 + 2 * beat, 0.5)
    out = out[:int(dur * SR)]
    return out / (np.abs(out).max() + 1e-9) * 0.85


def minimal(dur, bpm=84):
    beat = 60 / bpm; N = int(dur * SR) + SR; out = np.zeros(N)
    for b in range(int(dur / (4 * beat)) + 1):
        root, ch = PROG_MIN[b % 4]; t0 = b * 4 * beat
        _put(out, note(root, 4 * beat + 0.5, "pad"), t0, 0.07)
        for s, k in enumerate((0, 2, 1, 2)):
            _put(out, note(ch[k] * 2, 0.6, "pluck"), t0 + s * beat, 0.07)
    out = out[:int(dur * SR)]
    return out / (np.abs(out).max() + 1e-9) * 0.85


MOODS = {"trap": audio.music, "ambient": ambient, "pulse": pulse, "minimal": minimal}


def music(dur, cfg, resolved=None):
    if cfg is False or cfg is None:
        return np.zeros(int(dur * SR))
    if cfg is True:
        cfg = {}
    mood = cfg.get("mood", "trap")
    m = MOODS[mood](dur) * cfg.get("gain", 1.0)
    # chapter swells (long-form): +3 dB for 2 s after each title scene starts, short dip before it
    if resolved:
        for s in resolved["scenes"]:
            if s["type"] == "title":
                i0, i1 = int(max(0, s["start"] - 0.6) * SR), int(s["start"] * SR)
                m[i0:i1] *= np.linspace(1, 0.4, max(1, i1 - i0))[: len(m[i0:i1])]
                j1 = min(len(m), i1 + 2 * SR)
                m[i1:j1] *= np.linspace(1.6, 1.0, max(1, j1 - i1))[: len(m[i1:j1])]
    f = int(1.5 * SR)
    m[-f:] *= np.linspace(1, 0, f)
    return m


# ---------------------------------------------------------------- auto SFX from the edit
ENTER_SFX = {"zoom": ("whoosh", 0.7), "whip": ("swish", 0.8), "push": ("swish", 0.5), "flash": ("impact", 0.6),
             "glitch": ("glitch", 0.7), "iris": ("shimmer", 0.6), "match": ("whoosh", 0.4), "dip": (None, 0),
             "cut": ("click", 0.5), "fade": (None, 0), "blur": ("whoosh", 0.25)}


def auto_events(R):
    ev = [["thud", 0.0, 0.6]]
    default_enter = R.get("enter") or ("zoom" if R["format"] == "reel" else "blur")
    for i, s in enumerate(R["scenes"]):
        if i:
            kind, g = ENTER_SFX.get(s.get("enter", default_enter), (None, 0))
            if kind:
                ev.append([kind, s["start"], g])
        for L in s.get("labels", []):
            ev.append(["pop", L["at"], 0.5])
        for n in s.get("nodes", []):
            if n.get("at") is not None:
                ev.append(["blip", n["at"], 0.6])
        for m in s.get("msgs", []):
            ev.append(["blip", m["at"], 0.4])
        for it in s.get("items", []) if isinstance(s.get("items"), list) else []:
            if isinstance(it, dict) and it.get("at") is not None:
                ev.append(["tick", it["at"], 0.5])
        if s["type"] == "terminal":
            for l in s["lines"]:
                if l.get("kind") == "cmd":
                    for c in range(len(l["text"])):
                        ev.append(["type", l["at"] + c / s.get("cps", 38), 0.5])
        if s["type"] == "comment":
            at = s.get("at", s["start"])
            for c in range(len(s["word"])):
                ev.append(["type", at + 0.5 + c / 7, 0.7])
            ev.append(["pop", at + 0.7 + len(s["word"]) / 7 + 0.3, 0.6])
        if s["type"] == "title":
            ev.append(["sub", s["start"], 0.5])
        if s["type"] == "explode" and s.get("open"):
            ev.append(["whoosh", s["open"][0], 0.5])
    for o in R.get("overlays", []):
        if o["type"] == "counter":
            n = int((o["to"] - o["from"]) / 0.1)
            ev += [["tick", o["from"] + k * 0.1, 0.35] for k in range(n)]
    for p in R.get("popins", []):
        ev.append(["pop", p["start"], 0.35])
    return ev


def render_mix(voice_path, events, dur, music_cfg, resolved, out):
    v = audio.load(str(voice_path)) if voice_path else np.zeros(int(dur * SR))
    m = music(dur, music_cfg, resolved)
    gain = 0.16 if (resolved or {}).get("format") == "reel" else 0.11   # long-form bed sits lower
    N = int(dur * SR)
    pad = lambda a: np.pad(a, (0, max(0, N - len(a))))[:N]
    v, s, m = pad(v), pad(sfx(events, dur)), pad(m)
    e = lp(np.abs(v), 3); e = e / (e.max() + 1e-9); duck = 1 - 0.55 * np.clip(e * 3, 0, 1)
    mix = v + s * 0.8 + m * gain * duck if voice_path else s * 0.8 + m * 0.35
    audio.save(str(out), mix / max(1, np.abs(mix).max() / 0.97))


if __name__ == "__main__":   # python tools/sound.py demo <mood> <dur> <out.wav>
    if sys.argv[1] == "demo":
        audio.save(sys.argv[4], music(float(sys.argv[3]), {"mood": sys.argv[2]}) * 0.5)
