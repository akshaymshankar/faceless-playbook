// Labels pinned to the picture, and global overlays (counters, parts lists, lower thirds, chapter tags, logos, text).
// Scene labels: scenes[].labels = [{at, text, point:[fx,fy], layer:0 | screen:[nx,ny] | track:"chip",
//   dx, dy (px at 1080), style:"leader"|"elbow"|"tag"|"ring"|"box"|"arrow", sub, mono, hide, box:[w,h]}]
(function () {
const { clamp, lerp, seg, E } = LIB;
const T = () => LIB.theme;

function anchor(F, s, L) {
  if (L.track && s._track) return s._track(L.track);
  if (L.screen) return [L.screen[0] * F.W, L.screen[1] * F.H];
  if (L.point && s._map) return s._map(L.layer ?? 0, L.point);
  return [F.hero.cx, F.hero.cy];
}
function pill(X, F, text, x, y, side, a, o = {}) {
  const sz = (o.size || 30) * F.u, light = o.light;
  LIB.font(X, o.mono ? 500 : 400, sz, o.mono ? LIB.theme.mono : null);
  const tw = LIB.textW(X, text);
  let sw = 0; if (o.sub) { LIB.font(X, 400, sz * 0.62, LIB.theme.mono); sw = LIB.textW(X, o.sub); }
  const w = Math.max(tw, sw) + 40 * F.u, h = (o.sub ? 84 : 54) * F.u * (sz / (30 * F.u));
  let bx = side < 0 ? x - 10 * F.u - w : side > 0 ? x + 10 * F.u : x - w / 2;
  const m = 40 * F.u, by = Math.min(Math.max(y - h / 2, m), F.H - m - h);
  bx = Math.min(Math.max(bx, m), F.W - m - w);   // never let a label leave the frame (both formats)
  X.save(); X.globalAlpha = a;
  LIB.panel(X, bx, by, w, h, 12 * F.u, { light, glow: o.hot ? LIB.theme.accent : null });
  X.fillStyle = light ? '#111' : '#fff'; X.textBaseline = 'middle'; X.textAlign = 'left';
  LIB.font(X, o.mono ? 500 : 400, sz, o.mono ? LIB.theme.mono : null);
  X.fillText(text, bx + 20 * F.u, o.sub ? by + h * 0.36 : by + h / 2 + 1);
  if (o.sub) { LIB.font(X, 400, sz * 0.62, LIB.theme.mono); X.fillStyle = LIB.theme.accent; X.fillText(o.sub, bx + 20 * F.u, by + h * 0.72); }
  X.restore();
  return { x: bx, y: by, w, h };
}
function endDot(X, F, x, y, a, t) {
  X.save(); X.globalAlpha = a;
  LIB.dot(X, x, y, 7 * F.u, '#fff');
  const pulse = (t * 1.2) % 1;
  X.strokeStyle = `rgba(255,255,255,${.5 * (1 - pulse)})`; X.lineWidth = 1.5 * F.u; X.beginPath(); X.arc(x, y, (12 + 10 * pulse) * F.u, 0, 7); X.stroke();
  X.restore();
}

LIB.drawLabels = function (X, F, s, t, light) {
  for (const L of s.labels || []) {
    const k = seg(t, L.at, L.at + 0.45); if (k <= 0) continue;
    const out = L.hide != null ? 1 - seg(t, L.hide, L.hide + 0.3) : 1; if (out <= 0) continue;
    const p = anchor(F, s, L); if (!p) continue;
    const [x0, y0] = p, st = L.style || 'leader', e = E.out(k), a = out;
    const o = { mono: L.mono, sub: L.sub, light: light || L.light, hot: L.hot, size: L.size };
    X.save(); X.strokeStyle = light ? '#111' : '#fff'; X.lineWidth = 1.6 * F.u; X.globalAlpha = a;
    if (st === 'leader' || st === 'elbow') {
      const dx = (L.dx ?? 80) * F.u, dy = (L.dy ?? -120) * F.u, x1 = x0 + dx, y1 = y0 + dy;
      X.beginPath(); X.moveTo(x0, y0);
      if (st === 'elbow') { const mx = x0 + dx * 0.35, my = y1; const k1 = clamp(e * 2), k2 = clamp(e * 2 - 1); X.lineTo(lerp(x0, mx, k1), lerp(y0, my, k1)); if (k2 > 0) X.lineTo(lerp(mx, x1, k2), y1); }
      else X.lineTo(lerp(x0, x1, e), lerp(y0, y1, e));
      X.stroke(); X.restore(); endDot(X, F, x0, y0, a, t);
      pill(X, F, L.text, x1, y1, dx < 0 ? -1 : 1, clamp((k - .5) * 2) * a, o);
      continue;
    }
    if (st === 'tag') { X.restore(); pill(X, F, L.text, x0 + (L.dx || 0) * F.u, y0 + (L.dy || 0) * F.u, 0, E.out(k) * a, { ...o, mono: L.mono ?? true, size: L.size || 26 }); continue; }
    if (st === 'ring') {
      const r = (L.r || 60) * F.u, pulse = (t * 1.1) % 1;
      X.strokeStyle = LIB.theme.accent; X.lineWidth = 3 * F.u; X.shadowColor = LIB.theme.accent; X.shadowBlur = 20 * F.u;
      X.beginPath(); X.arc(x0, y0, r * E.back(k), 0, 7); X.stroke();
      X.globalAlpha = a * (1 - pulse) * .6; X.beginPath(); X.arc(x0, y0, r * (1 + pulse * .6), 0, 7); X.stroke(); X.restore();
      if (L.text) pill(X, F, L.text, x0 + r + 16 * F.u, y0, 1, clamp((k - .5) * 2) * a, o);
      continue;
    }
    if (st === 'box') {   // Figma-style selection box with corner handles around a region
      const w = (L.box?.[0] ?? 200) * F.u, h = (L.box?.[1] ?? 120) * F.u, bx = x0 - w / 2, by = y0 - h / 2, kk = E.out(k);
      X.strokeStyle = LIB.theme.accent; X.lineWidth = 2.5 * F.u;
      X.strokeRect(bx + w / 2 * (1 - kk), by + h / 2 * (1 - kk), w * kk, h * kk);
      for (const [cx, cy] of [[bx, by], [bx + w, by], [bx, by + h], [bx + w, by + h]]) { LIB.dot(X, lerp(x0, cx, kk), lerp(y0, cy, kk), 6 * F.u, '#fff'); }
      X.restore();
      if (L.text) pill(X, F, L.text, x0, by - 40 * F.u, 0, clamp((k - .5) * 2) * a, { ...o, mono: true, size: 24 });
      continue;
    }
    if (st === 'arrow') {
      const dx = (L.dx ?? -140) * F.u, dy = (L.dy ?? -140) * F.u, x1 = x0 + dx, y1 = y0 + dy, e2 = E.out(k);
      const xs = lerp(x1, x0, e2), ys = lerp(y1, y0, e2), ang = Math.atan2(y0 - y1, x0 - x1);
      X.strokeStyle = LIB.theme.accent; X.lineWidth = 4 * F.u; X.lineCap = 'round';
      X.beginPath(); X.moveTo(x1, y1); X.lineTo(xs, ys); X.stroke();
      X.beginPath(); X.moveTo(xs, ys); X.lineTo(xs - 22 * F.u * Math.cos(ang - .5), ys - 22 * F.u * Math.sin(ang - .5));
      X.moveTo(xs, ys); X.lineTo(xs - 22 * F.u * Math.cos(ang + .5), ys - 22 * F.u * Math.sin(ang + .5)); X.stroke(); X.restore();
      if (L.text) pill(X, F, L.text, x1, y1, dx < 0 ? -1 : 1, clamp((k - .5) * 2) * a, o);
      continue;
    }
    X.restore();
  }
};

// ---------------------------------------------------------------- global overlays
const O = LIB.overlays;
const life = (o, t, fin = .25, fout = .3) => clamp((t - o.at) / fin) * (o.hide != null ? 1 - clamp((t - o.hide) / fout) : 1);

// big ticking number with a mono subtitle (speedy: 74.0 s, 1,000,000,000)
O.counter = (X, F, o, t) => {
  const a = life({ at: o.from, hide: o.hide ?? o.to + 1.2 }, t); if (a <= 0) return;
  const v = lerp(o.value[0], o.value[1], E.out(seg(t, o.from, o.to)));
  let s = v.toFixed(o.decimals ?? 0); if (o.commas) s = Number(s).toLocaleString('en-IN');
  const pos = o.pos || (F.name === 'reel' ? [0.5, 0.62] : [0.5, 0.5]), sz = (o.size || 120) * F.u;
  X.save(); X.globalAlpha = a; X.textAlign = 'center'; X.fillStyle = o.light ? '#111' : '#fff';
  LIB.font(X, 500, sz, LIB.theme.mono); X.letterSpacing = `${-4 * F.u}px`;
  X.translate(pos[0] * F.W, pos[1] * F.H); X.scale(lerp(0.92, 1, E.back(seg(t, o.from, o.from + .35))), lerp(0.92, 1, E.back(seg(t, o.from, o.from + .35))));
  X.fillText((o.prefix || '') + s + (o.suffix || ''), 0, 0);
  if (o.sub) { X.letterSpacing = `${2 * F.u}px`; LIB.font(X, 400, 28 * F.u); X.fillStyle = LIB.theme.muted; X.fillText(o.sub, 0, 56 * F.u); }
  X.restore();
};
// numbered parts list (01 Motherboard, 02 CPU ...) — items appear on their words
O.parts = (X, F, o, t) => {
  const a = life({ at: o.items[0].at, hide: o.hide }, t); if (a <= 0) return;
  const left = (o.side || 'left') === 'left', x = left ? 70 * F.u : F.W - 70 * F.u, y0 = (o.y ?? (F.name === 'reel' ? 0.24 : 0.2)) * F.H;
  X.save(); X.globalAlpha = a; X.textAlign = left ? 'left' : 'right';
  o.items.forEach((it, i) => {
    const k = seg(t, it.at, it.at + .35); if (k <= 0) return;
    const y = y0 + i * 58 * F.u, on = o.items.findLastIndex(q => t >= q.at) === i;
    X.globalAlpha = a * E.out(k) * (on ? 1 : 0.5);
    LIB.font(X, 500, 24 * F.u, LIB.theme.mono); X.fillStyle = LIB.theme.accent;
    const num = String(i + 1).padStart(2, '0');
    X.fillText(num, x + (left ? 0 : 0) - (left ? 0 : 0), y);
    LIB.font(X, on ? 600 : 400, 32 * F.u); X.fillStyle = '#fff';
    X.fillText(it.text, left ? x + 52 * F.u : x - 52 * F.u, y + 2 * F.u);
  });
  X.restore();
};
// lower third: source / name strap (long-form mostly)
O.lowerthird = (X, F, o, t) => {
  const a = life(o, t); if (a <= 0) return;
  const k = E.out(seg(t, o.at, o.at + .5)), x = 80 * F.u, y = (F.name === 'reel' ? 0.6 : 0.8) * F.H;
  X.save(); X.globalAlpha = a;
  X.fillStyle = LIB.theme.accent; X.fillRect(x, y - 40 * F.u, 6 * F.u, 92 * F.u * k);
  LIB.font(X, 600, 40 * F.u); X.fillStyle = '#fff'; X.textBaseline = 'alphabetic';
  X.save(); X.beginPath(); X.rect(x + 20 * F.u, y - 60 * F.u, F.W, 140 * F.u); X.clip();
  X.fillText(o.title, x + 26 * F.u - (1 - k) * 300 * F.u, y);
  if (o.sub) { LIB.font(X, 400, 26 * F.u, LIB.theme.mono); X.fillStyle = LIB.theme.muted; X.fillText(o.sub, x + 26 * F.u - (1 - k) * 300 * F.u, y + 40 * F.u); }
  X.restore(); X.restore();
};
// chapter tag top-left (long-form): "02 · Seat allocation"
O.chapter = (X, F, o, t) => {
  const a = life(o, t, .4, .4); if (a <= 0) return;
  const x = 70 * F.u, y = 80 * F.u;
  X.save(); X.globalAlpha = a * .9; LIB.font(X, 500, 22 * F.u, LIB.theme.mono); X.textBaseline = 'middle';
  X.fillStyle = LIB.theme.accent; X.fillText(o.num, x, y);
  const nw = LIB.textW(X, o.num); LIB.font(X, 400, 24 * F.u); X.fillStyle = 'rgba(255,255,255,.8)'; X.fillText(o.title, x + nw + 18 * F.u, y);
  X.restore();
};
// official logo file (never AI-redrawn), e.g. over "Let's design the Tatkal system"
O.logo = async (X, F, o, t) => {
  const a = life(o, t, .35, .3); if (a <= 0) return;
  const im = await LIB.img(o.src); if (!im) return;
  const h = (o.h || 0.12) * F.H, w = h * im.width / im.height, pos = o.pos || [0.5, 0.42], k = E.back(seg(t, o.at, o.at + .45));
  X.save(); X.globalAlpha = a; X.translate(pos[0] * F.W, pos[1] * F.H); X.scale(lerp(.85, 1, k), lerp(.85, 1, k));
  if (o.glow) { X.shadowColor = 'rgba(255,107,44,.6)'; X.shadowBlur = 60 * F.u; }
  X.drawImage(im, -w / 2, -h / 2, w, h); X.restore();
};
// free text (kicker lines, big words, "12s")
O.text = (X, F, o, t) => {
  const a = life(o, t); if (a <= 0) return;
  const pos = o.pos || [0.5, 0.5], sz = (o.size || 64) * F.u, k = E.back(seg(t, o.at, o.at + .4));
  X.save(); X.globalAlpha = a; X.textAlign = o.align || 'center'; X.textBaseline = 'middle';
  X.translate(pos[0] * F.W, pos[1] * F.H + (1 - k) * 20 * F.u);
  LIB.font(X, o.weight || 600, sz, o.mono ? LIB.theme.mono : null); X.fillStyle = o.color || (o.light ? '#111' : '#fff');
  if (o.accent) X.fillStyle = LIB.theme.accent;
  LIB.wrap(X, o.text, o.maxw ? o.maxw * F.W : F.W * 0.86).forEach((ln, i, arr) => X.fillText(ln, 0, (i - (arr.length - 1) / 2) * sz * 1.15));
  X.restore();
};
})();
