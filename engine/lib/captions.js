// Caption styles, all driven by words.json ([[word, start, end], ...]) from Akshay's own recording.
//   speedy   : top, light weight, grey -> white as spoken, keyword bold inside a saffron selection box (reel default)
//   subtitle : bottom, two lines max, clean YouTube look, keyword in saffron (long-form default)
//   punch    : one to three words, big and centred, pops on each word (hooks, punchlines)
//   none
// Timeline: "captions": {"style": "speedy", "ranges": [{"from": "w:0", "to": "w:9", "style": "punch"}], "keywords": [...]}
(function () {
const { clamp, E } = LIB;
const C = LIB.captions;
let W = [], KEY = new Set();
const cachePh = {};

function phrases(maxWords, maxGap = 0.35) {
  const key = maxWords + ':' + maxGap; if (cachePh[key]) return cachePh[key];
  const out = []; let cur = [];
  W.forEach((w, i) => {
    cur.push(i); const nx = W[i + 1];
    if (!nx || /[.?!]$/.test(w[0]) || cur.length >= maxWords || (nx[1] - w[2]) >= maxGap || (/[,;:]$/.test(w[0]) && cur.length >= 3)) { out.push(cur); cur = []; }
  });
  return (cachePh[key] = out);
}
function current(ph, t, hold = 0.8) {
  let k = -1; for (let i = 0; i < ph.length; i++) if (t >= W[ph[i][0]][1] - 0.05) k = i;
  if (k < 0) return null;
  const ids = ph[k], endT = W[ids.at(-1)][2], nextT = ph[k + 1] ? W[ph[k + 1][0]][1] : 1e9;
  if (t > endT + hold && t < nextT - 0.05) return null;
  return ids;
}
function layoutLines(X, ids, widths, maxw, sp) {
  const lines = [[]]; let lw = 0;
  ids.forEach((id, j) => { const w = widths[j]; if (lw + w > maxw && lines.at(-1).length) { lines.push([]); lw = 0; } lines.at(-1).push(j); lw += w + sp; });
  return lines;
}

C.speedy = (X, F, t, o) => {
  const ids = current(phrases(7), t); if (!ids) return;
  const cap = F.caption, u = F.u, size = (o.size || (F.name === 'reel' ? 52 : 46)) * u, since = t - W[ids[0]][1];
  const y0 = (o.y ? o.y * F.H : (F.name === 'reel' ? cap.y : 110 * u)) + (1 - E.out(since / .3)) * 14 * u;
  const fg = o.light ? '#111' : '#fff', dim = o.light ? '#a5a5a5' : '#5f5f5f';
  X.save(); X.textBaseline = 'alphabetic'; X.globalAlpha = clamp(since / .18);
  const sp = 14 * u, widths = ids.map(i => { LIB.font(X, KEY.has(i) ? 600 : 300, size); return LIB.textW(X, W[i][0]); });
  const lines = layoutLines(X, ids, widths, (F.name === 'reel' ? cap.maxw : 1300) * u, sp);
  let box = null;
  lines.forEach((ln, li) => {
    const tw = ln.reduce((s, j) => s + widths[j], 0) + sp * (ln.length - 1); let x = o.cx * F.W - tw / 2; const y = y0 + li * size * 1.27;
    for (const j of ln) {
      const id = ids[j], on = t >= W[id][1] - 0.02, key = KEY.has(id);
      LIB.font(X, key && on ? 600 : 300, size); X.fillStyle = on ? fg : dim; X.fillText(W[id][0], x, y);
      const ww = LIB.textW(X, W[id][0]);
      if (key && on) { if (box && box.line === li && box.last === id - 1) { box.x1 = x + ww; box.last = id; } else if (!box) box = { x0: x, x1: x + ww, y, line: li, last: id }; }
      x += widths[j] + sp;
    }
  });
  if (box) {
    const bx = box.x0 - 12 * u, by = box.y - size * 0.92, bw = box.x1 - box.x0 + 24 * u, bh = size * 1.23;
    X.strokeStyle = LIB.theme.accent; X.lineWidth = 2.5 * u; X.strokeRect(bx, by, bw, bh);
    for (const [cx, cy] of [[bx, by], [bx + bw, by], [bx, by + bh], [bx + bw, by + bh]]) { LIB.dot(X, cx, cy, 6 * u, '#fff'); X.strokeStyle = LIB.theme.accent; X.lineWidth = 2 * u; X.beginPath(); X.arc(cx, cy, 6 * u, 0, 7); X.stroke(); }
  }
  X.restore();
};

C.subtitle = (X, F, t, o) => {
  const ids = current(phrases(11, 0.5), t, 0.5); if (!ids) return;
  const u = F.u, size = (o.size || F.caption.size || 42) * u, since = t - W[ids[0]][1];
  X.save(); X.textBaseline = 'alphabetic'; X.globalAlpha = clamp(since / .12);
  const sp = 11 * u, widths = ids.map(i => { LIB.font(X, 500, size); return LIB.textW(X, W[i][0]); });
  const lines = layoutLines(X, ids, widths, (o.maxw || F.caption.maxw * 0.75) * u, sp);
  const yBase = (o.y ? o.y * F.H : F.caption.y) - (lines.length - 1) * size * 1.3;
  lines.forEach((ln, li) => {
    const tw = ln.reduce((s, j) => s + widths[j], 0) + sp * (ln.length - 1); let x = o.cx * F.W - tw / 2; const y = yBase + li * size * 1.3;
    if (!o.light) { X.shadowColor = 'rgba(0,0,0,.85)'; X.shadowBlur = 14 * u; X.shadowOffsetY = 2 * u; }
    for (const j of ln) {
      const id = ids[j], on = t >= W[id][1] - 0.02;
      LIB.font(X, 500, size); X.fillStyle = KEY.has(id) && on ? LIB.theme.accent : on ? (o.light ? '#111' : '#fff') : (o.light ? 'rgba(0,0,0,.35)' : 'rgba(255,255,255,.55)');
      X.fillText(W[id][0], x, y); x += widths[j] + sp;
    }
  });
  X.restore();
};

C.punch = (X, F, t, o) => {
  const ids = current(phrases(o.words || 3, 0.25), t, 0.25); if (!ids) return;
  const u = F.u, size = (o.size || (F.name === 'reel' ? 96 : 110)) * u;
  const shown = ids.filter(i => t >= W[i][1] - 0.02); if (!shown.length) return;
  const last = shown.at(-1), k = E.back(clamp((t - W[last][1]) / 0.22));
  const y = o.y ? o.y * F.H : (F.name === 'reel' ? F.caption.y + 40 * u : F.H * 0.82);
  X.save(); X.textAlign = 'center'; X.textBaseline = 'middle';
  const text = shown.map(i => W[i][0]).join(' ').replace(/[.,!?;:]$/, '');
  X.translate(o.cx * F.W, y); X.scale(0.86 + 0.14 * k, 0.86 + 0.14 * k);
  LIB.font(X, 800, size); X.shadowColor = 'rgba(0,0,0,.7)'; X.shadowBlur = 24 * u;
  X.fillStyle = shown.some(i => KEY.has(i)) ? LIB.theme.accent : (o.light ? '#111' : '#fff');
  LIB.wrap(X, text.toUpperCase(), F.W * 0.86).forEach((ln, i, arr) => X.fillText(ln, 0, (i - (arr.length - 1) / 2) * size * 1.05));
  X.restore();
};
C.none = () => {};

LIB.initCaptions = (words, keyIds) => { W = words || []; KEY = new Set(keyIds || []); for (const k in cachePh) delete cachePh[k]; };
LIB.drawCaptions = (X, F, t, cfg = {}, ctx = {}) => {
  if (!W.length) return;
  let style = cfg.style || F.caption.style;
  for (const r of cfg.ranges || []) if (t >= r.from && t < r.to) style = r.style;
  if (ctx.sceneOff) return;
  const o = { ...cfg, light: ctx.light, cx: ctx.cx ?? 0.5 };
  (C[style] || C.none)(X, F, t, o);
};
})();
