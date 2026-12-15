// 2.5D rigs: the photo-real look. Stills that never stop moving, layered depth with real parallax,
// depth-of-field focus pulls, exploded layer stacks with glowing edges, video clips and B-roll.
// Every scene type has:  prep(s, t) -> Promise (load what this frame needs)   draw(X, F, s, t) (sync)
// and sets s._map(layerIndex, [fx, fy]) -> [x, y] so labels can pin to points on the picture.
(function () {
const { clamp, lerp, seg, E, track } = LIB;

// ---------------------------------------------------------------- camera
// Positions are in "hero units": 1 = hero height, origin = hero centre. Same numbers work in 9:16 and 16:9.
// push: how far the camera has moved toward the focal plane (0.1 = focal plane 11% bigger).
const CAM = {
  push:     { push: [0, 0.07], x: [0, 0.006] },
  pushfast: { push: [0, 0.16] },
  pull:     { push: [0.12, 0] },
  hold:     { push: [0, 0.025] },
  left:     { push: [0.02, 0.05], x: [0.05, -0.05] },
  right:    { push: [0.02, 0.05], x: [-0.05, 0.05] },
  rise:     { push: [0.02, 0.06], y: [0.04, -0.04] },
  sink:     { push: [0.02, 0.06], y: [-0.04, 0.04] },
  orbit:    { push: [0.02, 0.07], x: [-0.06, 0.06], rot: [-1.6, 1.6] },
  dolly:    { push: [-0.05, 0.22] },
};
LIB.CAM = CAM;
LIB.camAt = (s, t) => {
  const k = E.inout(seg(t, s.start, s.end));
  const c = { x: 0, y: 0, push: 0, rot: 0 };
  if (Array.isArray(s.cam)) {               // custom keys: [[time, {x,y,push,rot}], ...] (absolute times)
    for (const f of ['x', 'y', 'push', 'rot']) c[f] = track(s.cam.map(([tt, v]) => [tt, v[f] ?? 0]), t);
  } else {
    const p = CAM[s.cam || s.rig || 'push'] || CAM.push, amt = s.amount ?? 1;
    for (const f in p) c[f] = lerp(p[f][0], p[f][1], k) * amt;
  }
  if (s.handheld) { const a = s.handheld * 0.004; c.x += Math.sin(t * 1.3) * a + Math.sin(t * 2.9) * a * .4; c.y += Math.cos(t * 1.1) * a; }
  c.y += Math.sin(t * 1.3) * 0.002;          // the always-on float (nothing on screen is ever dead still)
  return c;
};

// project a point in hero units at depth z through camera c
LIB.project = (F, c, x, y, z = 0) => {
  const s = 1 / Math.max(0.05, 1 + z - c.push), H = F.hero.h;
  return { x: F.hero.cx + (x - c.x) * s * H, y: F.hero.cy + (y - c.y) * s * H, s };
};

// base size of an image in hero units (height), from fit rules
function fitMode(F, im, L) {
  const fit = L.fit ?? L.size ?? 'auto';
  return fit === 'auto' ? (Math.abs(Math.log((im.width / im.height) / (F.W / F.H))) < 0.18 ? 'cover' : 'contain') : fit;
}
function baseSize(F, im, L) {
  const ia = im.width / im.height, fa = F.W / F.H;
  const fit = fitMode(F, im, L);
  const H = F.hero.h;
  if (fit === 'cover') return Math.max(F.W / ia, F.H) / H;
  if (fit === 'contain') return ia < fa ? F.H * 1.04 / H : Math.min(F.W * 1.3 / ia, F.H * 1.04) / H;
  return +fit;                                // number = height as a fraction of hero height
}
// should this plate be feathered (black-background plate not filling the frame)?
const feathers = (F, im, L) => L.feather ?? (fitMode(F, im, L) !== 'cover');

// draw one image layer; returns the image-fraction -> screen mapping
function drawPlate(X, F, im, L, c, t, opt = {}) {
  const z = (L.z ?? 0) + (L.zAnim ? track(L.zAnim, t) : 0);
  const h = baseSize(F, im, L) * (L.scale ?? 1), w = h * im.width / im.height;
  // full-frame plates are centred on the frame, not the hero zone, so they always bleed to every edge
  const cover = fitMode(F, im, L) === 'cover';
  const pos = L.pos || (cover ? [0, (F.H / 2 - F.hero.cy) / F.hero.h] : [0, 0]), f = L.focus || [0.5, 0.5];
  // the image's focus point sits at pos (hero units)
  const P = LIB.project(F, c, pos[0], pos[1], z);
  const sc = P.s * F.hero.h, dw = w * sc, dh = h * sc;
  let x0 = P.x - f[0] * dw, y0 = P.y - f[1] * dh;
  if (cover && !L.noclamp) {   // keep a full-frame plate covering every edge whatever the focus point
    if (dw >= F.W) x0 = clamp(x0, F.W - dw, 0);
    if (dh >= F.H) y0 = clamp(y0, F.H - dh, 0);
  }
  const blur = opt.blur ?? 0, src = feathers(F, im, L) ? LIB.feathered(im, L.featherAmt ?? 0.62) : im;
  X.save();
  X.globalAlpha = (L.opacity ?? 1) * (opt.alpha ?? 1);
  if (L.blend) X.globalCompositeOperation = L.blend;
  if (blur > 0.4) X.filter = `blur(${blur.toFixed(1)}px)`;
  const rot = ((L.rot || 0) + c.rot * (1 / (1 + z))) * Math.PI / 180;
  if (rot) { X.translate(P.x, P.y); X.rotate(rot); X.translate(-P.x, -P.y); }
  if (L.glow) { X.shadowColor = L.glow === true ? LIB.theme.accent : L.glow; X.shadowBlur = 40 * F.u; }
  X.drawImage(src, x0, y0, dw, dh);
  X.restore();
  return p => {
    let x = x0 + p[0] * dw, y = y0 + p[1] * dh;
    if (rot) { const dx = x - P.x, dy = y - P.y; x = P.x + dx * Math.cos(rot) - dy * Math.sin(rot); y = P.y + dx * Math.sin(rot) + dy * Math.cos(rot); }
    return [x, y];
  };
}

// depth of field: blur grows with distance from the focus depth. s.dof = strength (0 off, 1 ≈ f/2.8 look)
const dofBlur = (F, s, z, t) => {
  if (!s.dof) return 0;
  const fz = Array.isArray(s.focusZ) ? track(s.focusZ, t) : (s.focusZ ?? 0);
  return Math.abs(z - fz) * s.dof * 26 * F.u;
};

// ---------------------------------------------------------------- still: one plate + camera
// {type:"still", src, focus:[fx,fy], pos:[x,y], fit, cam:"push"|..., amount, glow, labels:[...]}
LIB.scenes.still = {
  async prep(s) { s._im = await LIB.img(s.src); },
  draw(X, F, s, t) {
    const c = LIB.camAt(s, t);
    if (!s._im) return;
    const L = { ...s, z: 0 };
    const m = drawPlate(X, F, s._im, L, c, t, { blur: s.focusPull ? lerp(s.focusPull, 0, E.out(seg(t, s.start, s.start + 0.9))) * F.u : 0 });
    s._map = (_, p) => m(p);
  },
};

// ---------------------------------------------------------------- parallax: several plates at different depths
// {type:"parallax", cam:"push", dof:0.8, focusZ:[[t0,0.6],[t1,0]],
//  layers:[{src, z:-0.25, pos:[x,y], focus, fit:0.9, blend:"lighten", glow, opacity}, ...]}   far first, near last
// z: 0 = focal plane, >0 farther (moves less, smaller), <0 nearer (moves more). Typical: bg 1.5, hero 0, foreground -0.3.
LIB.scenes.parallax = {
  async prep(s) { await Promise.all(s.layers.map(async L => { L._im = L.src ? await LIB.img(L.src) : null; })); },
  draw(X, F, s, t) {
    const c = LIB.camAt(s, t), maps = [];
    const order = s.layers.map((L, i) => i).sort((a, b) => (s.layers[b].z ?? 0) - (s.layers[a].z ?? 0));
    for (const i of order) {
      const L = s.layers[i];
      if (L.show && (t < L.show[0] || t > (L.show[1] ?? 1e9))) continue;
      const z = (L.z ?? 0) + (L.zAnim ? track(L.zAnim, t) : 0);
      if (L._im) maps[i] = drawPlate(X, F, L._im, L, c, t, { blur: dofBlur(F, s, z, t) + (L.blur || 0), alpha: L.fadeIn ? E.out(seg(t, L.fadeIn[0], L.fadeIn[1])) : 1 });
      else if (L.haze) { // atmospheric light shaft / haze layer
        const P = LIB.project(F, c, ...(L.pos || [0, 0]), z), r = (L.r || 0.6) * F.hero.h * P.s;
        const g = X.createRadialGradient(P.x, P.y, 0, P.x, P.y, r);
        g.addColorStop(0, L.haze); g.addColorStop(1, 'rgba(0,0,0,0)');
        X.save(); X.globalCompositeOperation = 'screen'; X.fillStyle = g; X.fillRect(P.x - r, P.y - r, 2 * r, 2 * r); X.restore();
      }
    }
    s._map = (i, p) => (maps[i ?? 0] || maps.find(Boolean) || (q => [F.W * q[0], F.H * q[1]]))(p);
  },
};

// ---------------------------------------------------------------- explode: layer stack separating in fake 3D
// {type:"explode", open:[t0,t1], close:[t2,t3]?, iso:[t0,t1] (tilt from front view to 3/4), gap:0.16, tiltDeg:42, squash:0.56,
//  layers:[{src}|{slab:{w,h,color,r}}, label:"chip", glow:true], cam:"push", edge:true}
// Bottom layer first. slab w/h are hero units. Leader labels: labels[].layer = index, point = [fx, fy] on that layer.
LIB.scenes.explode = {
  async prep(s) { await Promise.all(s.layers.map(async L => { L._im = L.src ? await LIB.img(L.src) : null; })); },
  draw(X, F, s, t) {
    const c = LIB.camAt(s, t), n = s.layers.length, H = F.hero.h;
    const open = s.open ? E.inout(seg(t, s.open[0], s.open[1])) : 1, close = s.close ? E.inout(seg(t, s.close[0], s.close[1])) : 0;
    const spread = open * (1 - close), iso = s.iso ? E.inout(seg(t, s.iso[0], s.iso[1])) : 1;
    const a = (s.tiltDeg ?? 42) * Math.PI / 180 * iso, q = lerp(1, s.squash ?? 0.56, iso);
    const M = [Math.cos(a), Math.sin(a) * q, -Math.sin(a), Math.cos(a) * q];
    const gap = (s.gap ?? 0.16), maps = [];
    const P0 = LIB.project(F, c, ...(s.pos || [0, 0.02]), 0), sc = P0.s * H;
    for (let i = 0; i < n; i++) {
      const L = s.layers[i], off = (i - (n - 1) / 2) * gap * spread;
      const appear = L.appear ? E.back(seg(t, L.appear, L.appear + 0.4)) : 1;
      if (appear <= 0) continue;
      const cx = P0.x, cy = P0.y - off * sc - (1 - appear) * 0.08 * sc;
      let w, h;
      if (L._im) { h = (L.size ?? s.size ?? 0.55) * sc; w = h * L._im.width / L._im.height; }
      else { w = (L.slab?.w ?? 0.7) * sc; h = (L.slab?.h ?? 0.7) * sc; }
      const thick = (L.thick ?? s.thick ?? (L._im ? 0 : 0.022)) * sc * iso;
      const hot = L.hot ? clamp((t - L.hot[0]) * 4) * clamp((L.hot[1] - t) * 4) : 0;
      X.save();
      X.globalAlpha = clamp(appear);
      X.setTransform(M[0], M[1], M[2], M[3], cx, cy);
      if (L._im) {
        if (s.edge !== false && L.glow !== false) { X.shadowColor = hot ? LIB.theme.accent : 'rgba(255,107,44,.55)'; X.shadowBlur = (18 + 40 * hot) * F.u; }
        if (L.blend) X.globalCompositeOperation = L.blend;
        X.drawImage(L._im, -w / 2, -h / 2, w, h);
      } else {
        const r = (L.slab?.r ?? 0.04) * sc, col = L.slab?.color || '#1a1a1d';
        // side faces (thickness), then top face, then glowing rim
        X.setTransform(1, 0, 0, 1, 0, 0); X.translate(cx, cy + thick); X.transform(M[0], M[1], M[2], M[3], 0, 0);
        X.fillStyle = shade(col, -0.45); LIB.rrect(X, -w / 2, -h / 2, w, h, r); X.fill();
        X.setTransform(M[0], M[1], M[2], M[3], cx, cy);
        const g = X.createLinearGradient(-w / 2, -h / 2, w / 2, h / 2); g.addColorStop(0, shade(col, 0.18)); g.addColorStop(1, shade(col, -0.12));
        X.fillStyle = g; LIB.rrect(X, -w / 2, -h / 2, w, h, r); X.fill();
        if (L.slab?.grid) { X.strokeStyle = 'rgba(255,255,255,.06)'; X.lineWidth = 1; for (let k = 1; k < 8; k++) { X.beginPath(); X.moveTo(-w / 2 + k * w / 8, -h / 2); X.lineTo(-w / 2 + k * w / 8, h / 2); X.stroke(); X.beginPath(); X.moveTo(-w / 2, -h / 2 + k * h / 8); X.lineTo(w / 2, -h / 2 + k * h / 8); X.stroke(); } }
        if (L.slab?.text) { X.fillStyle = 'rgba(255,255,255,.92)'; LIB.font(X, 600, 0.07 * sc); X.textAlign = 'center'; X.textBaseline = 'middle'; X.fillText(L.slab.text, 0, 0); }
        X.shadowColor = LIB.theme.accent; X.shadowBlur = (8 + 36 * hot) * F.u;
        X.strokeStyle = hot ? LIB.theme.accent : 'rgba(255,140,90,.55)'; X.lineWidth = (1.4 + 1.6 * hot) * F.u; LIB.rrect(X, -w / 2, -h / 2, w, h, r); X.stroke();
      }
      X.restore();
      const mm = [...M];
      maps[i] = p => { const u = (p[0] - 0.5) * w, v = (p[1] - 0.5) * h; return [cx + mm[0] * u + mm[2] * v, cy + mm[1] * u + mm[3] * v]; };
    }
    s._map = (i, p) => (maps[i ?? 0] || (() => [P0.x, P0.y]))(p);
  },
};
function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16); let r = n >> 16, g = (n >> 8) & 255, b = n & 255;
  const f = v => Math.round(clamp(k >= 0 ? v + (255 - v) * k : v * (1 + k), 0, 255));
  return `rgb(${f(r)},${f(g)},${f(b)})`;
}
LIB.shade = shade;

// ---------------------------------------------------------------- clip / broll: frame sequences
// {type:"clip", frames:[urls] (assemble.py extracts them), fps:30, fit:"cover"|"contain", cam:"hold",
//  tracks:{name:[[x,y] per frame]} (Blender anchor export), loop:false}
// broll = clip with a film grade + gentle push by default. grade: "film" | "dark" | "none".
const GRADES = { film: 'saturate(.85) contrast(1.08) brightness(.88)', dark: 'saturate(.7) contrast(1.1) brightness(.62)', none: 'none' };
function frameIndex(s, t) {
  const n = s.frames.length, i = Math.floor((t - s.start) * (s.speed ?? 1) * 30);
  return s.loop ? ((i % n) + n) % n : clamp(i, 0, n - 1);
}
const clipScene = (defaults) => ({
  async prep(s, t) { s.frames = s.frames || []; s._im = s.frames.length ? await LIB.img(s.frames[frameIndex(s, t)]) : null; },
  draw(X, F, s, t) {
    const S = { ...defaults, ...s };
    const c = LIB.camAt(S, t);
    if (!s._im) { X.fillStyle = '#111'; X.fillRect(0, 0, F.W, F.H); return; }
    const g = GRADES[S.grade || 'none'];
    X.save(); if (g !== 'none') X.filter = g;
    const m = drawPlate(X, F, s._im, { ...S, fit: S.fit || 'cover', z: 0 }, c, t);
    X.restore();
    if (S.grade && S.grade !== 'none') {   // tie B-roll into the dark look: warm low-end, crushed corners
      X.save(); X.globalCompositeOperation = 'soft-light'; X.fillStyle = 'rgba(255,107,44,.10)'; X.fillRect(0, 0, F.W, F.H); X.restore();
    }
    const fi = frameIndex(s, t);
    s._map = (_, p) => m(p);
    s._track = name => { const tr = s.tracks && s.tracks[name]; if (!tr) return null; const p = tr[clamp(fi, 0, tr.length - 1)]; return p ? m(p) : null; };
  },
});
LIB.scenes.clip = clipScene({ cam: 'hold', amount: 0.4 });
LIB.scenes.broll = clipScene({ cam: 'push', amount: 0.8, grade: 'film' });

// ---------------------------------------------------------------- solid: plain backdrop (for text / diagram-only beats)
// {type:"solid", light:true} -> the bright beat (speedy flips to white once or twice per video)
LIB.scenes.solid = { async prep() {}, draw(X, F, s) { X.fillStyle = s.light ? LIB.theme.light.bg : (s.color || '#000'); X.fillRect(0, 0, F.W, F.H); s._map = (_, p) => [p[0] * F.W, p[1] * F.H]; } };

// backdrop helper used by diagram scenes: soft spotlight floor so vector scenes still feel lit
LIB.backdrop = (X, F, light, t = 0) => {
  if (light) { X.fillStyle = LIB.theme.light.bg; X.fillRect(0, 0, F.W, F.H); return; }
  X.fillStyle = '#050505'; X.fillRect(0, 0, F.W, F.H);
  const g = X.createRadialGradient(F.hero.cx, F.hero.cy - 0.1 * F.hero.h, 0, F.hero.cx, F.hero.cy, F.hero.h * 0.9);
  g.addColorStop(0, 'rgba(255,107,44,.10)'); g.addColorStop(0.5, 'rgba(255,107,44,.03)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  X.fillStyle = g; X.fillRect(0, 0, F.W, F.H);
  // faint dot grid, drifting slowly (blueprint feel without clutter)
  X.save(); X.fillStyle = 'rgba(255,255,255,.05)'; const step = 54 * F.u, ox = (t * 6) % step;
  for (let y = step / 2; y < F.H; y += step) for (let x = step / 2 - ox; x < F.W; x += step) X.fillRect(x, y, 2 * F.u, 2 * F.u);
  X.restore();
};
})();
