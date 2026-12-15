// Always-on finish: warm dust motes, film grain, vignette, optional light leak and letterbox.
// Timeline "fx": {"dust": 1, "grain": 1, "vignette": 1, "leak": 0, "bars": 0}  (multipliers, 0 = off)
(function () {
const { clamp } = LIB;
let P = null, G = null;
function init(F) {
  const R = LIB.rng(7), n = Math.round(70 * (F.W * F.H) / (1080 * 1920));
  P = [...Array(n)].map(() => ({ x: R() * F.W, y: R() * F.H, r: 1 + R() * 2.5, z: R(), vx: (R() - .5) * 12, vy: -4 - R() * 10 }));
  G = LIB.canvas(F.W / 4, F.H / 4);
}
LIB.fx = function (X, F, t, cfg = {}, light = false) {
  if (!P) init(F);
  const dust = cfg.dust ?? 1, grain = cfg.grain ?? 1, vig = cfg.vignette ?? 1;
  if (dust && !light) for (const p of P) {
    const x = ((p.x + p.vx * t * (.5 + p.z)) % F.W + F.W) % F.W, y = ((p.y + p.vy * t * (.5 + p.z)) % F.H + F.H) % F.H;
    X.fillStyle = `rgba(255,${200 + p.z * 40 | 0},${170 + p.z * 60 | 0},${(.08 + .22 * p.z) * dust})`;
    X.beginPath(); X.arc(x, y, p.r * (1 + p.z) * F.u, 0, 7); X.fill();
  }
  if (cfg.leak) {   // slow warm light leak drifting across one corner
    const k = (Math.sin(t * 0.35) + 1) / 2, cx = F.W * (0.85 - 0.2 * k), cy = F.H * (0.1 + 0.1 * k), r = Math.max(F.W, F.H) * 0.55;
    const g = X.createRadialGradient(cx, cy, 0, cx, cy, r); g.addColorStop(0, `rgba(255,120,50,${0.16 * cfg.leak})`); g.addColorStop(1, 'rgba(255,120,50,0)');
    X.save(); X.globalCompositeOperation = 'screen'; X.fillStyle = g; X.fillRect(0, 0, F.W, F.H); X.restore();
  }
  if (vig) {
    const r0 = Math.min(F.W, F.H) * 0.46, r1 = Math.hypot(F.W, F.H) * 0.58;
    const v = X.createRadialGradient(F.hero.cx, F.hero.cy, r0, F.hero.cx, F.hero.cy, r1);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, `rgba(0,0,0,${(light ? .18 : .62) * vig})`);
    X.fillStyle = v; X.fillRect(0, 0, F.W, F.H);
  }
  if (grain) {
    const GX = G.getContext('2d'), im = GX.createImageData(G.width, G.height); let q = (Math.floor(t * 30) * 9301 + 49297) % 233280;
    for (let i = 0; i < im.data.length; i += 4) { q = (q * 9301 + 49297) % 233280; im.data[i] = im.data[i + 1] = im.data[i + 2] = q / 233280 * 255; im.data[i + 3] = 255; }
    GX.putImageData(im, 0, 0); X.save(); X.globalAlpha = .05 * grain; X.globalCompositeOperation = 'overlay'; X.drawImage(G, 0, 0, F.W, F.H); X.restore();
  }
  if (cfg.bars) { const h = F.H * 0.06 * cfg.bars; X.fillStyle = '#000'; X.fillRect(0, 0, F.W, h); X.fillRect(0, F.H - h, F.W, h); }
};
})();
