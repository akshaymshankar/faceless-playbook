// faceless library v2: core helpers shared by every component.
// Classic script (no ES modules) so it loads over file:// in headless Chrome. Everything hangs off window.LIB.
(function () {
const LIB = window.LIB = window.LIB || {};

// ---------------------------------------------------------------- formats
// One timeline renders in either format. Components never hard-code pixels: they read the format box.
//   u      = pixel unit (1 at 1080 short side), so sizes written as "px at 1080" scale the same in both.
//   hero   = where the main visual sits. caption = caption anchor. presenter = face pop-in placement.
LIB.FORMATS = {
  reel: {
    name: 'reel', W: 1080, H: 1920, u: 1,
    hero: { x: 0, y: 360, w: 1080, h: 1060, cx: 540, cy: 880 },
    caption: { style: 'speedy', y: 250, maxw: 900, size: 52 },
    presenter: { place: 'bottom-center', h: 640 },
    pace: [1.5, 3.0],               // seconds per visual (speedy_devv bar)
  },
  long: {
    name: 'long', W: 1920, H: 1080, u: 1,
    hero: { x: 0, y: 0, w: 1920, h: 1080, cx: 960, cy: 520 },
    caption: { style: 'subtitle', y: 975, maxw: 1350, size: 42 },
    presenter: { place: 'bottom-right', h: 600 },
    pace: [4.0, 8.0],
  },
};

LIB.theme = {
  accent: '#FF6B2C', accent2: '#FFB38A', bg: '#000', fg: '#fff', dim: '#5f5f5f', muted: '#8a8a8a',
  panel: 'rgba(16,16,18,.86)', line: 'rgba(255,255,255,.14)', good: '#3DDC84', bad: '#FF4D4D',
  light: { bg: '#F4F2EE', fg: '#111', dim: '#9a9a9a', panel: 'rgba(255,255,255,.92)', line: 'rgba(0,0,0,.12)' },
  font: 'Inter', mono: 'JBM',
};

// ---------------------------------------------------------------- math + easing
const clamp = LIB.clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = LIB.lerp = (a, b, k) => a + (b - a) * k;
LIB.seg = (t, a, b) => (b <= a ? (t >= a ? 1 : 0) : clamp((t - a) / (b - a)));
LIB.E = {
  linear: x => clamp(x),
  inout: x => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; },
  out: x => 1 - Math.pow(1 - clamp(x), 3),
  out5: x => 1 - Math.pow(1 - clamp(x), 5),
  in: x => Math.pow(clamp(x), 3),
  back: x => { x = clamp(x); const c = 1.4; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); },
  // critically-damped-ish spring with a small overshoot, for pop-ins
  spring: x => { x = clamp(x); return 1 - Math.exp(-7 * x) * Math.cos(9 * x); },
  sine: x => .5 - .5 * Math.cos(Math.PI * clamp(x)),
};
LIB.ease = (name) => LIB.E[name] || LIB.E.inout;
// keyframe track: [[t, value], ...] (t in seconds or 0-1) -> value at t, eased between keys
LIB.track = (keys, t, easing = 'inout') => {
  if (!keys || !keys.length) return 0;
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) {
    const [t0, v0] = keys[i - 1], [t1, v1] = keys[i], k = LIB.ease(keys[i][2] || easing)((t - t0) / (t1 - t0));
    return Array.isArray(v0) ? v0.map((v, j) => lerp(v, v1[j], k)) : lerp(v0, v1, k);
  }
  return keys.at(-1)[1];
};
// deterministic RNG (renders are frame-exact and repeatable)
LIB.rng = (seed = 7) => { let s = seed % 2147483647 || 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; };
LIB.hash = (str) => { let h = 2166136261; for (const c of String(str)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return (h >>> 0) % 2147483647 || 1; };

// ---------------------------------------------------------------- images (lazy, bounded cache)
const cache = new Map();
LIB.img = (url) => {
  if (!url) return Promise.resolve(null);
  if (cache.has(url)) { const v = cache.get(url); cache.delete(url); cache.set(url, v); return v; }
  const p = new Promise(r => { const im = new Image(); im.onload = () => r(im); im.onerror = () => { console.log('missing ' + url); r(null); }; im.src = url; });
  cache.set(url, p);
  if (cache.size > 160) cache.delete(cache.keys().next().value);
  return p;
};
// derived canvases (masks, glows) cached per source image
const derived = new Map();
LIB.derive = (key, make) => { if (!derived.has(key)) { derived.set(key, make()); if (derived.size > 60) derived.delete(derived.keys().next().value); } return derived.get(key); };
LIB.canvas = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w)); c.height = Math.max(1, Math.round(h)); return c; };

// Feathered version of a plate shot on black: soft radial alpha so plate edges never show in either aspect.
LIB.feathered = (im, feather = 0.62) => LIB.derive('f' + feather + im.src, () => {
  const c = LIB.canvas(im.width, im.height), x = c.getContext('2d');
  x.drawImage(im, 0, 0);
  x.globalCompositeOperation = 'destination-in';
  const r = Math.max(im.width, im.height) / 2, g = x.createRadialGradient(im.width / 2, im.height / 2, r * feather, im.width / 2, im.height / 2, r * 1.02);
  g.addColorStop(0, '#000'); g.addColorStop(1, 'rgba(0,0,0,0)');
  x.save(); x.translate(im.width / 2, im.height / 2); x.scale(im.width / (2 * r), im.height / (2 * r)); x.translate(-im.width / 2, -im.height / 2);
  x.fillStyle = g; x.fillRect(-r, -r, im.width + 2 * r, im.height + 2 * r); x.restore();
  return c;
});

// ---------------------------------------------------------------- drawing helpers
LIB.rrect = (X, x, y, w, h, r) => { X.beginPath(); X.roundRect(x, y, w, h, r); };
LIB.font = (X, weight, size, fam) => { X.font = `${weight} ${size}px ${fam || LIB.theme.font}`; };
LIB.textW = (X, s) => X.measureText(s).width;
LIB.wrap = (X, text, maxw) => {
  const out = [[]]; let lw = 0; const sp = X.measureText(' ').width;
  for (const w of String(text).split(/\s+/)) { const ww = X.measureText(w).width; if (lw + ww > maxw && out.at(-1).length) { out.push([]); lw = 0; } out.at(-1).push(w); lw += ww + sp; }
  return out.map(l => l.join(' '));
};
// dark glass panel used by labels, nodes, cards (one look everywhere)
LIB.panel = (X, x, y, w, h, r, o = {}) => {
  const T = o.light ? LIB.theme.light : LIB.theme;
  X.save();
  if (o.shadow !== false) { X.shadowColor = 'rgba(0,0,0,.55)'; X.shadowBlur = 30; X.shadowOffsetY = 10; }
  X.fillStyle = o.fill || T.panel; LIB.rrect(X, x, y, w, h, r); X.fill();
  X.shadowColor = 'transparent';
  X.strokeStyle = o.stroke || T.line; X.lineWidth = o.lw || 1; X.stroke();
  if (o.glow) { X.shadowColor = o.glow; X.shadowBlur = 26; X.strokeStyle = o.glow; X.lineWidth = 2; X.stroke(); }
  X.restore();
};
LIB.dot = (X, x, y, r, c) => { X.fillStyle = c; X.beginPath(); X.arc(x, y, r, 0, 7); X.fill(); };

// ---------------------------------------------------------------- registry
// Components register here; the stage dispatches by name. Library catalog: library/README.md.
LIB.scenes = {};      // full-frame scene types (still, parallax, explode, clip, broll, flow, ...)
LIB.transitions = {}; // enter effects between scenes
LIB.captions = {};    // caption styles
LIB.overlays = {};    // things drawn over scenes (labels, counters, lower thirds, chapter tags)
})();
