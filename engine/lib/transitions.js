// Transitions between scenes. A scene's "enter" picks one; "enterAt":[nx,ny] (0-1 of the frame) aims zooms.
// Each: {dur, pre (share of dur before the cut), draw(X, F, A, B, p, s)} where A/B are canvases holding the
// outgoing / incoming scene already rendered, p = 0..1 across the window.
(function () {
const { clamp, lerp, E } = LIB;
function blit(X, F, C, scale = 1, cx, cy, blur = 0, alpha = 1, dx = 0, dy = 0) {
  X.save(); X.globalAlpha = alpha; if (blur > 0.4) X.filter = `blur(${blur.toFixed(1)}px)`;
  X.translate(cx + dx, cy + dy); X.scale(scale, scale); X.drawImage(C, -cx, -cy); X.restore();
}
const center = (F, s) => s.enterAt ? [s.enterAt[0] * F.W, s.enterAt[1] * F.H] : [F.hero.cx, F.hero.cy];
const T = LIB.transitions;

T.cut = { dur: 0, pre: 0, draw(X, F, A, B) { X.drawImage(B, 0, 0); } };

// speedy_devv's signature: fly into the old shot, land pulling back on the new one
T.zoom = { dur: 0.6, pre: 0.42, draw(X, F, A, B, p, s) {
  const [cx, cy] = center(F, s), k = this.pre;
  X.fillStyle = '#000'; X.fillRect(0, 0, F.W, F.H);
  if (p < k) { const z = E.in(p / k); blit(X, F, A, 1 + z * 3, cx, cy, z * 16 * F.u); X.fillStyle = `rgba(0,0,0,${z * .45})`; X.fillRect(0, 0, F.W, F.H); }
  else { const q = E.out((p - k) / (1 - k)); blit(X, F, B, lerp(1.9, 1, q), F.hero.cx, F.hero.cy, (1 - q) * 14 * F.u); X.fillStyle = `rgba(0,0,0,${(1 - q) * .45})`; X.fillRect(0, 0, F.W, F.H); }
} };

T.fade = { dur: 0.35, pre: 0, draw(X, F, A, B, p) { X.drawImage(A, 0, 0); X.globalAlpha = E.inout(p); X.drawImage(B, 0, 0); X.globalAlpha = 1; } };

T.blur = { dur: 0.5, pre: 0.5, draw(X, F, A, B, p) {
  const k = E.inout(p), b = Math.sin(Math.PI * p) * 18 * F.u;
  blit(X, F, A, 1 + k * 0.04, F.W / 2, F.H / 2, b, 1);
  blit(X, F, B, 1.04 - k * 0.04, F.W / 2, F.H / 2, b, k);
} };

// dark -> light beat. White frame peaks on the cut.
T.flash = { dur: 0.3, pre: 0.4, draw(X, F, A, B, p) {
  X.drawImage(p < this.pre ? A : B, 0, 0);
  X.fillStyle = `rgba(255,255,255,${Math.pow(Math.sin(Math.PI * clamp(p)), 2) * 0.95})`; X.fillRect(0, 0, F.W, F.H);
} };

// whip pan with motion smear. Horizontal in 16:9, vertical in 9:16 (follows the frame's long side).
T.whip = { dur: 0.32, pre: 0.5, draw(X, F, A, B, p, s) {
  const vert = (s.dir || (F.H > F.W ? 'up' : 'left')) === 'up', L = vert ? F.H : F.W, k = E.inout(p);
  for (let i = 0; i < 4; i++) {
    const kk = clamp(k - i * 0.025), o = -kk * L, al = i ? 0.22 : 1;
    const [ax, ay] = vert ? [0, o] : [o, 0], [bx, by] = vert ? [0, o + L] : [o + L, 0];
    X.globalAlpha = al; X.drawImage(A, ax, ay); X.drawImage(B, bx, by);
  }
  X.globalAlpha = 1;
} };

T.push = { dur: 0.55, pre: 0.5, draw(X, F, A, B, p, s) {
  const vert = F.H > F.W, L = vert ? F.H : F.W, k = E.inout(p), o = -k * L;
  X.drawImage(A, vert ? 0 : o, vert ? o : 0); X.drawImage(B, vert ? 0 : o + L, vert ? o + L : 0);
} };

T.iris = { dur: 0.5, pre: 0.15, draw(X, F, A, B, p, s) {
  const [cx, cy] = center(F, s), r = E.inout(p) * Math.hypot(F.W, F.H);
  X.drawImage(A, 0, 0); X.save(); X.beginPath(); X.arc(cx, cy, r, 0, 7); X.clip(); X.drawImage(B, 0, 0);
  X.restore(); X.save(); X.strokeStyle = LIB.theme.accent; X.lineWidth = 3 * F.u; X.globalAlpha = 1 - p; X.beginPath(); X.arc(cx, cy, r, 0, 7); X.stroke(); X.restore();
} };

// match: push toward a detail of the old shot while the new shot resolves out of it
T.match = { dur: 0.55, pre: 0.45, draw(X, F, A, B, p, s) {
  const [cx, cy] = center(F, s), k = E.inout(p);
  blit(X, F, A, 1 + k * 0.6, cx, cy, k * 6 * F.u, 1);
  blit(X, F, B, lerp(1.35, 1, E.out(p)), cx, cy, (1 - k) * 8 * F.u, k);
} };

// chapter changes in long-form: dip through black
T.dip = { dur: 0.7, pre: 0.5, draw(X, F, A, B, p) {
  X.fillStyle = '#000'; X.fillRect(0, 0, F.W, F.H);
  X.globalAlpha = p < .5 ? 1 - E.inout(p * 2) : E.inout(p * 2 - 1); X.drawImage(p < .5 ? A : B, 0, 0); X.globalAlpha = 1;
} };

// digital glitch: RGB split + slice offsets (use for "copied / hacked / broken" beats)
T.glitch = { dur: 0.22, pre: 0.5, draw(X, F, A, B, p) {
  const C = p < .5 ? A : B, R = LIB.rng(Math.floor(p * 20) + 3), amp = Math.sin(Math.PI * p) * 40 * F.u;
  X.drawImage(C, 0, 0);
  for (let i = 0; i < 9; i++) { const y = R() * F.H, h = (10 + R() * 80) * F.u, dx = (R() - .5) * amp * 2; X.drawImage(C, 0, y, F.W, h, dx, y, F.W, h); }
  X.save(); X.globalCompositeOperation = 'screen'; X.globalAlpha = 0.5 * Math.sin(Math.PI * p);
  X.filter = 'hue-rotate(180deg)'; X.drawImage(C, amp * .4, 0); X.restore();
} };
})();
