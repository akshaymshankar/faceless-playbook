// Face pop-ins. Source frames come ONLY from lipsync.mp4 (keyed PNGs made by tools/key_face.py).
// Reel: bottom-centre, ~1/3 height, small overshoot. Long-form: bottom-right corner, captions shift left.
// Timeline: "presenter": {"place": "bottom-center"|"bottom-right"|"bottom-left", "h": 640}
(function () {
const { clamp, seg, E } = LIB;
LIB.presenterAmount = (popins, t) => {
  for (const p of popins || []) if (t >= p.start - 0.2 && t <= p.end + 0.25) return E.back(seg(t, p.start - 0.2, p.start + 0.12)) * (1 - E.inout(seg(t, p.end, p.end + 0.25)));
  return 0;
};
LIB.drawPresenter = async (X, F, t, popins, cfg = {}) => {
  for (const p of popins || []) {
    if (t < p.start - 0.2 || t > p.end + 0.25 || !p.frames.length) continue;
    const fi = clamp(Math.floor((t - p.start) * 30), 0, p.frames.length - 1), im = await LIB.img(p.frames[fi]); if (!im) return;
    const k = LIB.presenterAmount([p], t), place = cfg.place || F.presenter.place;
    const h = (cfg.h || F.presenter.h) * F.u, s = h / im.height, w = im.width * s;
    let x = F.W / 2 - w / 2;
    if (place === 'bottom-right') x = F.W - w * 0.78 - 30 * F.u;
    if (place === 'bottom-left') x = -w * 0.22 + 30 * F.u;
    const y = F.H - h + (1 - k) * h * 0.45;
    X.save();
    // ground the cut-out: soft dark gradient (reel: full width; long: corner)
    if (place === 'bottom-center') {
      const g = X.createLinearGradient(0, F.H - h * 0.9, 0, F.H); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${.75 * k})`);
      X.fillStyle = g; X.fillRect(0, F.H - h * 0.9, F.W, h * 0.9);
    } else {
      const cx = x + w / 2, g = X.createRadialGradient(cx, F.H, 0, cx, F.H, h * 1.1); g.addColorStop(0, `rgba(0,0,0,${.7 * k})`); g.addColorStop(1, 'rgba(0,0,0,0)');
      X.fillStyle = g; X.fillRect(cx - h * 1.1, F.H - h * 1.1, h * 2.2, h * 1.1);
    }
    // faint saffron rim so the cut-out sits in our lighting
    X.globalAlpha = clamp(k * 1.5); X.shadowColor = 'rgba(255,107,44,.35)'; X.shadowBlur = 30 * F.u;
    X.drawImage(im, x, y, w, h); X.restore();
    return;
  }
};
})();
