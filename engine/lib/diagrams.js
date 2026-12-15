// Explainer components drawn as clean vector UI, timed to words, laid out per format
// (rows in 16:9, columns in 9:16). All share one look: dark glass panels, 1px borders, saffron for "active".
(function () {
const { clamp, lerp, seg, E } = LIB;
const S = LIB.scenes;
const U = F => F.u;

// slow push on every diagram so vector scenes never sit dead still
function stage(X, F, s, t, body) {
  LIB.backdrop(X, F, s.light, t);
  const k = E.inout(seg(t, s.start, s.end)), z = 1 + (s.push ?? 0.04) * k;
  X.save(); X.translate(F.hero.cx, F.hero.cy); X.scale(z, z); X.translate(-F.hero.cx, -F.hero.cy);
  body(); X.restore();
  s._map = (_, p) => [p[0] * F.W, p[1] * F.H];
}
const appear = (t, at, d = 0.4) => (at == null ? 1 : E.out(seg(t, at, at + d)));
const pop = (t, at) => (at == null ? 1 : E.back(seg(t, at, at + 0.45)));
const fg = s => (s.light ? '#111' : '#fff');
const icon = async (o) => { if (o.icon) o._icon = await LIB.img(o.icon); };

// ---------------------------------------------------------------- title / chapter card
// {type:"title", num:"01", kicker:"CHAPTER", title:"The 10 AM stampede", at, light}
S.title = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const at = s.at ?? s.start, cx = F.W / 2, cy = F.hero.cy, u = U(F);
    X.textAlign = 'center'; X.textBaseline = 'middle';
    if (s.num) { X.globalAlpha = appear(t, at); LIB.font(X, 500, 150 * u, LIB.theme.mono); X.fillStyle = LIB.theme.accent; X.fillText(s.num, cx, cy - 150 * u + (1 - appear(t, at)) * 30 * u); }
    if (s.kicker) { X.globalAlpha = appear(t, at + .15); LIB.font(X, 500, 34 * u, LIB.theme.mono); X.letterSpacing = `${8 * u}px`; X.fillStyle = s.light ? '#666' : LIB.theme.muted; X.fillText(s.kicker.toUpperCase(), cx, cy - 40 * u); X.letterSpacing = '0px'; }
    const k = appear(t, at + .25, .6); X.globalAlpha = 1;
    LIB.font(X, 600, (s.size || (F.name === 'reel' ? 118 : 104)) * u); X.fillStyle = fg(s);
    const lines = LIB.wrap(X, s.title, F.W * 0.82);
    const lh = (s.size || (F.name === 'reel' ? 118 : 104)) * 1.12 * u;
    lines.forEach((ln, i) => { X.save(); X.beginPath(); X.rect(0, cy + 10 * u + i * lh, F.W, lh + 10 * u); X.clip(); X.fillText(ln, cx, cy + 10 * u + lh * 0.55 + i * lh + (1 - k) * lh); X.restore(); });
    const lw = Math.min(F.W * 0.5, 420 * u) * E.inout(seg(t, at + .5, at + 1.1)); X.fillStyle = LIB.theme.accent;
    X.fillRect(cx - lw / 2, cy + 30 * u + lines.length * lh, lw, 4 * u);
  });
} };

// ---------------------------------------------------------------- flow: nodes + edges + travelling packets
// {type:"flow", dir:"auto"|"row"|"col", nodes:[{id,label,sub,icon,at,hot:[t0,t1]}],
//  edges:[{from,to,at,label,packets:true,back:false}], pos:{reel:{id:[nx,ny]}, long:{...}}, light}
function layoutNodes(F, s) {
  const custom = s.pos && s.pos[F.name]; const n = s.nodes.length, P = {};
  let dir = s.dir || 'auto'; if (dir === 'auto') dir = F.W > F.H ? 'row' : (n > 4 ? 'zig' : 'col');
  s.nodes.forEach((nd, i) => {
    if (custom && custom[nd.id]) { P[nd.id] = [custom[nd.id][0] * F.W, custom[nd.id][1] * F.H]; return; }
    if (dir === 'row') P[nd.id] = [F.W * (0.5 + (i - (n - 1) / 2) * Math.min(0.24, 0.84 / Math.max(1, n - 1))), F.hero.cy];
    else if (dir === 'col') P[nd.id] = [F.W / 2, F.hero.cy + (i - (n - 1) / 2) * Math.min(260, 900 / Math.max(1, n - 1)) * F.u];
    else { const r = Math.floor(i / 2), c = i % 2, rows = Math.ceil(n / 2); P[nd.id] = [F.W * (r % 2 ? (c ? .28 : .72) : (c ? .72 : .28)), F.hero.cy + (r - (rows - 1) / 2) * 300 * F.u]; }
  });
  return P;
}
const NODE_FS = F => (F.name === 'reel' ? 44 : 40) * F.u;
function nodeBox(X, F, nd) {
  const u = U(F); LIB.font(X, 600, NODE_FS(F));
  const k = NODE_FS(F) / (36 * u), w = Math.max(LIB.textW(X, nd.label) + 70 * u, (nd._icon ? 240 : 200) * u * k), h = (nd._icon ? 250 : (nd.sub ? 120 : 96)) * u * k;
  return [w, h];
}
function edgePts(a, b, A, B) {  // from border of box A to border of box B
  const dx = b[0] - a[0], dy = b[1] - a[1], cut = (p, box, sgn) => {
    const tx = Math.abs(dx) > 1e-6 ? (box[0] / 2) / Math.abs(dx) : 1e9, ty = Math.abs(dy) > 1e-6 ? (box[1] / 2) / Math.abs(dy) : 1e9, k = Math.min(tx, ty);
    return [p[0] + sgn * dx * k, p[1] + sgn * dy * k];
  };
  return [cut(a, A, 1), cut(b, B, -1)];
}
S.flow = {
  async prep(s) { await Promise.all(s.nodes.map(icon)); },
  draw(X, F, s, t) {
    stage(X, F, s, t, () => {
      const u = U(F), P = layoutNodes(F, s), box = {};
      s.nodes.forEach(nd => { box[nd.id] = nodeBox(X, F, nd); });
      // edges under nodes
      for (const e of s.edges || []) {
        const a = P[e.from], b = P[e.to]; if (!a || !b) continue;
        const k = E.inout(seg(t, e.at ?? s.start, (e.at ?? s.start) + 0.5)); if (k <= 0) continue;
        const [p0, p1] = edgePts(a, b, box[e.from], box[e.to]), pe = [lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k)];
        X.save(); X.strokeStyle = s.light ? 'rgba(0,0,0,.35)' : 'rgba(255,255,255,.35)'; X.lineWidth = 2 * u; if (e.dashed) X.setLineDash([10 * u, 8 * u]);
        X.beginPath(); X.moveTo(...p0); X.lineTo(...pe); X.stroke(); X.setLineDash([]);
        if (k >= 1) { const ang = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]); X.fillStyle = s.light ? '#333' : '#ddd'; X.beginPath(); X.moveTo(...p1); X.lineTo(p1[0] - 16 * u * Math.cos(ang - .45), p1[1] - 16 * u * Math.sin(ang - .45)); X.lineTo(p1[0] - 16 * u * Math.cos(ang + .45), p1[1] - 16 * u * Math.sin(ang + .45)); X.fill(); }
        // packets: glowing dots that travel the edge while it is live
        if (e.packets !== false && k >= 1 && (e.stop == null || t < e.stop)) {
          const L = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]), sp = 380 * u, n = Math.max(1, Math.round(L / (260 * u)));
          for (let i = 0; i < n; i++) {
            let f = (((t - e.at) * sp / L) + i / n) % 1; if (e.back) f = 1 - f;
            const x = lerp(p0[0], p1[0], f), y = lerp(p0[1], p1[1], f);
            X.shadowColor = e.color || LIB.theme.accent; X.shadowBlur = 18 * u; LIB.dot(X, x, y, 6 * u, e.color || LIB.theme.accent);
          }
          X.shadowBlur = 0;
        }
        if (e.label && k >= 1) { X.restore(); const mx = (p0[0] + p1[0]) / 2, my = (p0[1] + p1[1]) / 2; tagAt(X, F, e.label, mx, my - (Math.abs(p1[1] - p0[1]) < 5 ? 34 * u : 0), appear(t, e.at + .5), s.light); continue; }
        X.restore();
      }
      for (const nd of s.nodes) {
        const [x, y] = P[nd.id], [w, h] = box[nd.id], k = pop(t, nd.at ?? s.start); if (k <= 0) continue;
        const hot = nd.hot ? clamp((t - nd.hot[0]) * 5) * clamp(((nd.hot[1] ?? 1e9) - t) * 5) : 0, bad = nd.bad && t >= (nd.bad === true ? -1 : nd.bad);
        X.save(); X.translate(x, y); X.scale(k, k); X.globalAlpha = clamp(k);
        LIB.panel(X, -w / 2, -h / 2, w, h, 18 * u, { light: s.light, glow: bad ? LIB.theme.bad : hot ? LIB.theme.accent : null });
        X.textAlign = 'center'; X.textBaseline = 'middle';
        let ty = 0;
        if (nd._icon) { const ih = 140 * u, iw = ih * nd._icon.width / nd._icon.height; X.save(); X.globalCompositeOperation = s.light ? 'multiply' : 'lighten'; X.drawImage(nd._icon, -iw / 2, -h / 2 + 18 * u, iw, ih); X.restore(); ty = h / 2 - 50 * u; }
        else ty = nd.sub ? -NODE_FS(F) * 0.45 : 0;
        LIB.font(X, 600, NODE_FS(F)); X.fillStyle = fg(s); X.fillText(nd.label, 0, ty);
        if (nd.sub) { LIB.font(X, 400, NODE_FS(F) * 0.62, LIB.theme.mono); X.fillStyle = LIB.theme.accent; X.fillText(nd.sub, 0, ty + NODE_FS(F) * 1.05); }
        X.restore();
      }
    });
  },
};
function tagAt(X, F, text, x, y, a, light) {
  const u = U(F); X.save(); X.globalAlpha = a; LIB.font(X, 500, 22 * u, LIB.theme.mono);
  const w = LIB.textW(X, text) + 28 * u, h = 40 * u; LIB.panel(X, x - w / 2, y - h / 2, w, h, 20 * u, { light, shadow: false });
  X.fillStyle = light ? '#111' : '#fff'; X.textAlign = 'center'; X.textBaseline = 'middle'; X.fillText(text, x, y + 1); X.restore();
}

// ---------------------------------------------------------------- seq: sequence diagram (system design classic)
// {type:"seq", actors:[{id,label,icon}], msgs:[{from,to,text,at,reply:false,bad:false}], visible:6}
S.seq = {
  async prep(s) { await Promise.all(s.actors.map(icon)); },
  draw(X, F, s, t) {
    stage(X, F, s, t, () => {
      const u = U(F), n = s.actors.length, wide = F.W > F.H;
      const span = wide ? Math.min(0.78, 0.26 * (n - 1)) : 0.8, top = wide ? 0.16 * F.H : 0.26 * F.H, bot = wide ? 0.9 * F.H : 0.84 * F.H;
      const X0 = i => F.W * (0.5 + (n > 1 ? (i / (n - 1) - 0.5) * span : 0)), idx = {};
      s.actors.forEach((a, i) => { idx[a.id] = i; });
      s.actors.forEach((a, i) => {
        const k = pop(t, a.at ?? s.start), x = X0(i); LIB.font(X, 600, (wide ? 32 : 30) * u);
        const w = Math.max(LIB.textW(X, a.label) + 48 * u, 170 * u), h = 74 * u;
        X.save(); X.globalAlpha = clamp(k);
        X.strokeStyle = s.light ? 'rgba(0,0,0,.2)' : 'rgba(255,255,255,.18)'; X.setLineDash([8 * u, 10 * u]); X.lineWidth = 2 * u;
        X.beginPath(); X.moveTo(x, top + h / 2); X.lineTo(x, top + h / 2 + (bot - top) * E.inout(seg(t, a.at ?? s.start, (a.at ?? s.start) + .8))); X.stroke(); X.setLineDash([]);
        X.translate(x, top); X.scale(k, k); LIB.panel(X, -w / 2, -h / 2, w, h, 14 * u, { light: s.light });
        X.fillStyle = fg(s); X.textAlign = 'center'; X.textBaseline = 'middle'; X.fillText(a.label, 0, 1); X.restore();
      });
      const shown = s.msgs.filter(m => t >= m.at), vis = s.visible || (wide ? 7 : 8), first = Math.max(0, shown.length - vis);
      const rowH = (bot - top - 90 * u) / vis;
      shown.slice(first).forEach((m, j) => {
        const a = X0(idx[m.from]), b = X0(idx[m.to]), y = top + 110 * u + j * rowH, k = E.inout(seg(t, m.at, m.at + .45));
        const col = m.bad ? LIB.theme.bad : m.reply ? (s.light ? '#555' : '#bbb') : LIB.theme.accent;
        X.save(); X.strokeStyle = col; X.fillStyle = col; X.lineWidth = 2.5 * u; if (m.reply) X.setLineDash([10 * u, 8 * u]);
        const xe = lerp(a, b, k); X.beginPath(); X.moveTo(a, y); X.lineTo(xe, y); X.stroke(); X.setLineDash([]);
        const dir = Math.sign(b - a) || 1; X.beginPath(); X.moveTo(xe, y); X.lineTo(xe - dir * 16 * u, y - 9 * u); X.lineTo(xe - dir * 16 * u, y + 9 * u); X.fill();
        if (a === b) { X.beginPath(); X.arc(a + 30 * u, y, 22 * u, -Math.PI / 2, Math.PI / 2); X.stroke(); }
        X.globalAlpha = appear(t, m.at + .2); LIB.font(X, 400, (wide ? 26 : 24) * u, m.mono === false ? null : LIB.theme.mono);
        X.fillStyle = s.light ? '#222' : '#eee'; X.textAlign = 'center'; X.fillText(m.text, (a + b) / 2 + (a === b ? 120 * u : 0), y - 16 * u);
        X.restore();
      });
    });
  },
};

// ---------------------------------------------------------------- bars: animated comparison
// {type:"bars", title, unit:"ms", items:[{label,value,at,hot}], max}  vertical bars in 16:9, horizontal in 9:16
S.bars = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), n = s.items.length, max = s.max || Math.max(...s.items.map(i => i.value)), wide = F.W > F.H;
    if (s.title) { X.textAlign = 'center'; LIB.font(X, 600, 44 * u); X.fillStyle = fg(s); X.globalAlpha = appear(t, s.start); X.fillText(s.title, F.W / 2, (wide ? 0.14 : 0.25) * F.H); X.globalAlpha = 1; }
    s.items.forEach((it, i) => {
      const k = E.out(seg(t, it.at ?? s.start, (it.at ?? s.start) + 0.8)), v = it.value * k, col = it.hot ? LIB.theme.accent : (s.light ? '#2a2a2a' : '#e8e8e8');
      const label = (it.prefix || '') + (v.toFixed(it.decimals ?? 0)) + (s.unit ? ' ' + s.unit : '');
      X.globalAlpha = appear(t, it.at ?? s.start);
      if (wide) {
        const bw = Math.min(180 * u, F.W * 0.6 / n), gapw = F.W * 0.7 / n, x = F.W / 2 + (i - (n - 1) / 2) * gapw, base = 0.74 * F.H, hmax = 0.46 * F.H, h = hmax * v / max;
        X.fillStyle = col; LIB.rrect(X, x - bw / 2, base - h, bw, h, 10 * u); X.fill();
        X.textAlign = 'center'; LIB.font(X, 500, 34 * u, LIB.theme.mono); X.fillText(label, x, base - h - 24 * u);
        LIB.font(X, 400, 30 * u); X.fillStyle = s.light ? '#444' : LIB.theme.muted; X.fillText(it.label, x, base + 46 * u);
      } else {
        const bh = 74 * u, y = F.hero.cy + (i - (n - 1) / 2) * 150 * u, x0 = 90 * u, wmax = F.W - 2 * x0, w = wmax * v / max;
        LIB.font(X, 400, 30 * u); X.fillStyle = s.light ? '#444' : LIB.theme.muted; X.textAlign = 'left'; X.fillText(it.label, x0, y - bh / 2 - 14 * u);
        X.fillStyle = col; LIB.rrect(X, x0, y - bh / 2, Math.max(w, 2), bh, 10 * u); X.fill();
        LIB.font(X, 500, 34 * u, LIB.theme.mono); X.fillStyle = it.hot ? '#fff' : (s.light ? '#fff' : '#111'); X.textAlign = 'right';
        if (w > 220 * u) X.fillText(label, x0 + w - 18 * u, y + 12 * u); else { X.fillStyle = fg(s); X.textAlign = 'left'; X.fillText(label, x0 + w + 16 * u, y + 12 * u); }
      }
    });
    X.globalAlpha = 1;
  });
} };

// ---------------------------------------------------------------- compare: A vs B (side by side in 16:9, stacked in 9:16)
// {type:"compare", left:{title, items:["+ fast", "- costly"], at}, right:{...}, verdict:{at, side:"right"}}
S.compare = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), wide = F.W > F.H;
    [s.left, s.right].forEach((c, i) => {
      const at = c.at ?? s.start, k = pop(t, at); if (k <= 0) return;
      const w = wide ? F.W * 0.38 : F.W * 0.84, h = wide ? F.H * 0.62 : F.H * 0.3;
      const cx = wide ? F.W * (i ? 0.72 : 0.28) : F.W / 2, cy = wide ? F.H * 0.5 : F.hero.cy + (i ? 1 : -1) * (h / 2 + 24 * u);
      const win = s.verdict && t >= s.verdict.at && (s.verdict.side === (i ? 'right' : 'left'));
      X.save(); X.translate(cx, cy); X.scale(k, k); X.globalAlpha = clamp(k);
      LIB.panel(X, -w / 2, -h / 2, w, h, 22 * u, { light: s.light, glow: win ? LIB.theme.accent : null });
      X.textAlign = 'left'; LIB.font(X, 600, 46 * u); X.fillStyle = win ? LIB.theme.accent : fg(s); X.fillText(c.title, -w / 2 + 40 * u, -h / 2 + 76 * u);
      (c.items || []).forEach((it, j) => {
        const ia = appear(t, (c.itemsAt?.[j]) ?? at + 0.3 + j * 0.35); if (ia <= 0) return;
        const good = it.startsWith('+'), bad = it.startsWith('-'), txt = it.replace(/^[+-]\s*/, ''), y = -h / 2 + 150 * u + j * 62 * u;
        X.globalAlpha = ia; LIB.font(X, 700, 34 * u); X.fillStyle = good ? LIB.theme.good : bad ? LIB.theme.bad : LIB.theme.muted;
        X.fillText(good ? '✓' : bad ? '✕' : '•', -w / 2 + 40 * u, y);
        LIB.font(X, 400, 34 * u); X.fillStyle = fg(s); X.fillText(txt, -w / 2 + 88 * u, y);
      });
      X.restore();
    });
    if (s.vs !== false) { const k = pop(t, (s.right.at ?? s.start)); X.save(); X.globalAlpha = clamp(k); X.textAlign = 'center'; X.textBaseline = 'middle'; LIB.font(X, 600, 34 * u, LIB.theme.mono); X.fillStyle = LIB.theme.accent; X.fillText('VS', F.W / 2, wide ? F.H / 2 : F.hero.cy); X.restore(); }
  });
} };

// ---------------------------------------------------------------- terminal: typed commands + output
// {type:"terminal", title:"bash", lines:[{at, text, kind:"cmd"|"out"|"ok"|"err"}], cps:40}
S.terminal = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), wide = F.W > F.H, w = wide ? F.W * 0.66 : F.W * 0.88, h = wide ? F.H * 0.68 : F.H * 0.44;
    const x = (F.W - w) / 2, y = F.hero.cy - h / 2, k = pop(t, s.start);
    X.save(); X.translate(F.W / 2, F.hero.cy); X.scale(k, k); X.translate(-F.W / 2, -F.hero.cy);
    LIB.panel(X, x, y, w, h, 18 * u, { fill: 'rgba(10,10,12,.94)' });
    X.fillStyle = 'rgba(255,255,255,.06)'; LIB.rrect(X, x, y, w, 56 * u, [18 * u, 18 * u, 0, 0]); X.fill();
    ['#FF5F57', '#FEBC2E', '#28C840'].forEach((c, i) => LIB.dot(X, x + 34 * u + i * 30 * u, y + 28 * u, 8 * u, c));
    LIB.font(X, 500, 22 * u, LIB.theme.mono); X.fillStyle = LIB.theme.muted; X.textAlign = 'center'; X.fillText(s.title || 'terminal', x + w / 2, y + 36 * u);
    X.textAlign = 'left'; const lh = 46 * u, fs = (wide ? 30 : 28) * u, maxRows = Math.floor((h - 100 * u) / lh);
    const shown = s.lines.filter(l => t >= l.at), rows = shown.slice(-maxRows);
    rows.forEach((l, i) => {
      const cps = s.cps || 38, n = l.kind === 'cmd' ? Math.floor((t - l.at) * cps) : 1e9, txt = l.text.slice(0, n);
      const yy = y + 100 * u + i * lh; LIB.font(X, 500, fs, LIB.theme.mono);
      let xx = x + 34 * u;
      if (l.kind === 'cmd') { X.fillStyle = LIB.theme.accent; X.fillText('$', xx, yy); xx += 34 * u; }
      X.fillStyle = l.kind === 'ok' ? LIB.theme.good : l.kind === 'err' ? LIB.theme.bad : l.kind === 'cmd' ? '#fff' : '#b5b5b5';
      X.fillText(txt, xx, yy);
      if (i === rows.length - 1 && Math.floor(t * 2) % 2 === 0) { const cw = LIB.textW(X, txt); X.fillStyle = '#fff'; X.fillRect(xx + cw + 6 * u, yy - fs * 0.8, fs * 0.55, fs); }
    });
    X.restore();
  });
} };

// ---------------------------------------------------------------- code: syntax-coloured block with line highlights
// {type:"code", title:"seat_lock.py", code:"...", highlight:[{at, lines:[3,4]}], typeAt}
const KW = /\b(def|return|if|else|elif|for|while|in|import|from|class|async|await|const|let|var|function|SELECT|FROM|WHERE|UPDATE|SET|BEGIN|COMMIT|FOR|LOCK|try|except|with|as|not|and|or|None|True|False|null|true|false)\b/g;
S.code = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), wide = F.W > F.H, lines = s.code.split('\n'), fs = (wide ? 36 : 27) * u, lh = fs * 1.55;
    const w = wide ? F.W * 0.7 : F.W * 0.9, h = Math.min(F.H * 0.8, lines.length * lh + 120 * u), x = (F.W - w) / 2, y = F.hero.cy - h / 2;
    LIB.panel(X, x, y, w, h, 18 * u, { fill: 'rgba(12,12,14,.94)' });
    LIB.font(X, 500, 22 * u, LIB.theme.mono); X.fillStyle = LIB.theme.muted; X.fillText(s.title || '', x + 30 * u, y + 40 * u);
    const hl = (s.highlight || []).filter(hh => t >= hh.at).at(-1);
    lines.forEach((ln, i) => {
      const yy = y + 90 * u + i * lh, on = hl && hl.lines.includes(i + 1);
      X.globalAlpha = (s.typeAt != null ? appear(t, s.typeAt + i * 0.12, .2) : 1) * (hl && !on ? 0.4 : 1);
      if (on) { X.fillStyle = 'rgba(255,107,44,.14)'; X.fillRect(x + 8 * u, yy - fs * 0.95, w - 16 * u, lh); X.fillStyle = LIB.theme.accent; X.fillRect(x + 8 * u, yy - fs * 0.95, 4 * u, lh); }
      LIB.font(X, 500, fs, LIB.theme.mono); X.fillStyle = '#555'; X.textAlign = 'right'; X.fillText(String(i + 1), x + 70 * u, yy); X.textAlign = 'left';
      // tokenise: comments, strings, keywords, numbers
      let xx = x + 96 * u; const parts = ln.split(/(#.*$|\/\/.*$|"[^"]*"|'[^']*'|\b\d+\b)/);
      for (const p of parts) { if (!p) continue;
        if (/^(#|\/\/)/.test(p)) { X.fillStyle = '#6b6b6b'; X.fillText(p, xx, yy); xx += LIB.textW(X, p); continue; }
        if (/^["']/.test(p)) { X.fillStyle = '#FFB38A'; X.fillText(p, xx, yy); xx += LIB.textW(X, p); continue; }
        if (/^\d+$/.test(p)) { X.fillStyle = '#7FD1FF'; X.fillText(p, xx, yy); xx += LIB.textW(X, p); continue; }
        for (const q of p.split(/(\b\w+\b)/)) { if (!q) continue; X.fillStyle = KW.test(q) ? LIB.theme.accent : '#e6e6e6'; KW.lastIndex = 0; X.fillText(q, xx, yy); xx += LIB.textW(X, q); }
      }
    });
    X.globalAlpha = 1;
  });
} };

// ---------------------------------------------------------------- comment: our CTA ("Comment TATKAL")
// {type:"comment", word:"TATKAL", at, handle:"you", prompt:"Comment for the prep materials"}
S.comment = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), at = s.at ?? s.start, w = Math.min(F.W * 0.86, 900 * u), h = 150 * u, x = (F.W - w) / 2, y = F.hero.cy - h / 2;
    const k = pop(t, at), typed = s.word.slice(0, Math.max(0, Math.floor((t - at - 0.5) * 7))), sent = t > at + 0.7 + s.word.length / 7 + 0.3;
    if (s.prompt) { X.textAlign = 'center'; X.globalAlpha = appear(t, at); LIB.font(X, 400, 34 * u); X.fillStyle = LIB.theme.muted; X.fillText(s.prompt, F.W / 2, y - 70 * u); X.globalAlpha = 1; }
    X.save(); X.translate(F.W / 2, F.hero.cy); X.scale(k, k); X.translate(-F.W / 2, -F.hero.cy);
    if (!sent) {
      LIB.panel(X, x, y, w, h, h / 2, { glow: 'rgba(255,107,44,.6)' });
      LIB.dot(X, x + h / 2, y + h / 2, 42 * u, '#2a2a2e'); LIB.font(X, 600, 34 * u); X.fillStyle = '#fff'; X.textAlign = 'center'; X.textBaseline = 'middle'; X.fillText((s.handle || 'you')[0].toUpperCase(), x + h / 2, y + h / 2 + 2);
      X.textAlign = 'left'; LIB.font(X, 600, 52 * u); X.fillStyle = typed ? '#fff' : '#666'; X.fillText(typed || 'Add a comment…', x + h + 10 * u, y + h / 2 + 2);
      if (typed && Math.floor(t * 2.5) % 2 === 0) { const cw = LIB.textW(X, typed); X.fillStyle = LIB.theme.accent; X.fillRect(x + h + 16 * u + cw, y + h / 2 - 30 * u, 4 * u, 60 * u); }
      const ready = typed.length === s.word.length; LIB.dot(X, x + w - h / 2, y + h / 2, 44 * u, ready ? LIB.theme.accent : '#2a2a2e');
      X.strokeStyle = '#fff'; X.lineWidth = 5 * u; X.lineCap = 'round'; X.beginPath(); X.moveTo(x + w - h / 2, y + h / 2 + 18 * u); X.lineTo(x + w - h / 2, y + h / 2 - 18 * u); X.lineTo(x + w - h / 2 - 14 * u, y + h / 2 - 4 * u); X.moveTo(x + w - h / 2, y + h / 2 - 18 * u); X.lineTo(x + w - h / 2 + 14 * u, y + h / 2 - 4 * u); X.stroke();
    } else {
      const q = E.back(seg(t, at + 0.7 + s.word.length / 7 + 0.3, at + 1.5 + s.word.length / 7)), hh = 200 * u, yy = y - 30 * u;
      X.globalAlpha = clamp(q); X.translate(0, (1 - q) * 40 * u);
      LIB.panel(X, x, yy, w, hh, 28 * u);
      LIB.dot(X, x + 70 * u, yy + 70 * u, 36 * u, '#2a2a2e'); LIB.font(X, 600, 28 * u); X.fillStyle = '#fff'; X.textAlign = 'center'; X.textBaseline = 'middle'; X.fillText((s.handle || 'you')[0].toUpperCase(), x + 70 * u, yy + 72 * u);
      X.textAlign = 'left'; LIB.font(X, 600, 28 * u); X.fillStyle = LIB.theme.muted; X.fillText(s.handle || 'you', x + 126 * u, yy + 56 * u);
      LIB.font(X, 700, 64 * u); X.fillStyle = '#fff'; X.fillText(s.word, x + 126 * u, yy + 120 * u);
      const hk = pop(t, at + 1.4 + s.word.length / 7); X.save(); X.translate(x + w - 70 * u, yy + hh / 2); X.scale(hk, hk);
      X.fillStyle = LIB.theme.accent; X.beginPath(); X.moveTo(0, 18 * u); X.bezierCurveTo(-40 * u, -10 * u, -20 * u, -40 * u, 0, -20 * u); X.bezierCurveTo(20 * u, -40 * u, 40 * u, -10 * u, 0, 18 * u); X.fill(); X.restore();
    }
    X.restore();
  });
} };

// ---------------------------------------------------------------- list: steps that light up one by one
// {type:"list", title, items:[{at,text}], numbered:true}
S.list = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), wide = F.W > F.H, n = s.items.length, lh = (wide ? 92 : 110) * u, x = wide ? F.W * 0.27 : 90 * u, y0 = F.hero.cy - (n - 1) * lh / 2 + (s.title ? 50 * u : 0);
    if (s.title) { X.globalAlpha = appear(t, s.start); LIB.font(X, 600, 50 * u); X.fillStyle = fg(s); X.textAlign = 'left'; X.fillText(s.title, x, y0 - 120 * u); }
    const cur = s.items.findLastIndex(it => t >= it.at);
    s.items.forEach((it, i) => {
      const k = appear(t, it.at); if (k <= 0) return;
      const y = y0 + i * lh, on = i === cur;
      X.globalAlpha = k * (on ? 1 : 0.45); X.save(); X.translate((1 - k) * 30 * u, 0);
      LIB.panel(X, x, y - 36 * u, 72 * u, 72 * u, 36 * u, { light: s.light, glow: on ? LIB.theme.accent : null, shadow: false });
      LIB.font(X, 500, 28 * u, LIB.theme.mono); X.fillStyle = on ? LIB.theme.accent : fg(s); X.textAlign = 'center'; X.textBaseline = 'middle';
      X.fillText(s.numbered === false ? '•' : String(i + 1).padStart(2, '0'), x + 36 * u, y + 1);
      LIB.font(X, on ? 600 : 400, (wide ? 44 : 40) * u); X.fillStyle = fg(s); X.textAlign = 'left'; X.fillText(it.text, x + 100 * u, y + 2);
      X.restore();
    });
    X.globalAlpha = 1;
  });
} };

// ---------------------------------------------------------------- timeline: events on a time axis (horizontal 16:9, vertical 9:16)
// {type:"timeline", events:[{at, time:"10:00:00", text}]}
S.timeline = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), wide = F.W > F.H, n = s.events.length;
    const a = wide ? [F.W * 0.1, F.hero.cy] : [F.W * 0.2, F.H * 0.25], b = wide ? [F.W * 0.9, F.hero.cy] : [F.W * 0.2, F.H * 0.8];
    const P = i => [lerp(a[0], b[0], n > 1 ? i / (n - 1) : .5), lerp(a[1], b[1], n > 1 ? i / (n - 1) : .5)];
    X.strokeStyle = 'rgba(255,255,255,.18)'; X.lineWidth = 3 * u; X.beginPath(); X.moveTo(...a); X.lineTo(...b); X.stroke();
    const cur = s.events.findLastIndex(e => t >= e.at);
    if (cur >= 0) { const pe = P(cur); X.strokeStyle = LIB.theme.accent; X.lineWidth = 4 * u; X.shadowColor = LIB.theme.accent; X.shadowBlur = 16 * u; X.beginPath(); X.moveTo(...a); X.lineTo(...pe); X.stroke(); X.shadowBlur = 0; }
    s.events.forEach((e, i) => {
      const k = pop(t, e.at), [x, y] = P(i), on = i === cur; if (k <= 0) { LIB.dot(X, x, y, 6 * u, '#333'); return; }
      X.save(); X.globalAlpha = clamp(k) * (on ? 1 : 0.6);
      LIB.dot(X, x, y, (on ? 14 : 9) * u * k, on ? LIB.theme.accent : '#fff');
      LIB.font(X, 500, 28 * u, LIB.theme.mono); X.fillStyle = LIB.theme.accent; X.textAlign = wide ? 'center' : 'left';
      const tx = wide ? x : x + 50 * u, ty = wide ? y + (i % 2 ? 70 : -90) * u : y - 10 * u;
      X.fillText(e.time || '', tx, ty); LIB.font(X, on ? 600 : 400, 34 * u); X.fillStyle = '#fff';
      LIB.wrap(X, e.text, wide ? F.W * 0.75 / n : F.W * 0.66).forEach((ln, j) => X.fillText(ln, tx, ty + 44 * u + j * 40 * u));
      X.restore();
    });
  });
} };

// ---------------------------------------------------------------- stats: grid of big numbers
// {type:"stats", items:[{at, value:"3 lakh", label:"logins per minute"}]}
S.stats = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), wide = F.W > F.H, n = s.items.length, cols = wide ? Math.min(n, 3) : 1, rows = Math.ceil(n / cols);
    const cw = wide ? F.W * 0.27 : F.W * 0.82, ch = wide ? 260 * u : 210 * u;
    s.items.forEach((it, i) => {
      const r = Math.floor(i / cols), c = i % cols, cx = F.W / 2 + (c - (cols - 1) / 2) * (cw + 40 * u), cy = F.hero.cy + (r - (rows - 1) / 2) * (ch + 34 * u), k = pop(t, it.at ?? s.start);
      if (k <= 0) return; X.save(); X.translate(cx, cy); X.scale(k, k); X.globalAlpha = clamp(k);
      LIB.panel(X, -cw / 2, -ch / 2, cw, ch, 22 * u, { light: s.light, glow: it.hot ? LIB.theme.accent : null });
      X.textAlign = 'center'; LIB.font(X, 500, 76 * u, LIB.theme.mono); X.fillStyle = it.hot ? LIB.theme.accent : fg(s); X.fillText(it.value, 0, 6 * u);
      LIB.font(X, 400, 30 * u); X.fillStyle = s.light ? '#555' : LIB.theme.muted; X.fillText(it.label, 0, 62 * u); X.restore();
    });
  });
} };

// ---------------------------------------------------------------- phone: notification stack (relatable failure moments)
// {type:"phone", screen:"stills/app.png"?, notifs:[{at, app:"IRCTC", title:"Payment successful", body:"₹1,245 debited", bad:false}]}
S.phone = {
  async prep(s) { s._screen = s.screen ? await LIB.img(s.screen) : null; },
  draw(X, F, s, t) {
    stage(X, F, s, t, () => {
      const u = U(F), h = (F.W > F.H ? 0.78 : 0.62) * F.H, w = h * 0.49, x = F.W / 2 - w / 2, y = F.hero.cy - h / 2, k = pop(t, s.start);
      X.save(); X.translate(F.W / 2, F.hero.cy); X.scale(lerp(0.9, 1, k), lerp(0.9, 1, k)); X.translate(-F.W / 2, -F.hero.cy); X.globalAlpha = clamp(k);
      X.shadowColor = 'rgba(255,107,44,.25)'; X.shadowBlur = 80 * u; X.fillStyle = '#0c0c0e'; LIB.rrect(X, x, y, w, h, 64 * u); X.fill(); X.shadowBlur = 0;
      X.strokeStyle = '#3a3a3e'; X.lineWidth = 6 * u; X.stroke();
      X.save(); LIB.rrect(X, x + 14 * u, y + 14 * u, w - 28 * u, h - 28 * u, 52 * u); X.clip();
      if (s._screen) X.drawImage(s._screen, x, y, w, h); else { const g = X.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, '#1b1410'); g.addColorStop(1, '#060606'); X.fillStyle = g; X.fillRect(x, y, w, h); }
      LIB.font(X, 600, 80 * u); X.fillStyle = 'rgba(255,255,255,.9)'; X.textAlign = 'center'; X.fillText(s.clock || '11:00', F.W / 2, y + 190 * u);
      (s.notifs || []).filter(nn => t >= nn.at).reverse().slice(0, 4).forEach((nn, j) => {
        const q = E.back(seg(t, nn.at, nn.at + .45)), ny = y + 260 * u + j * 150 * u, nw = w - 50 * u, nx = F.W / 2 - nw / 2;
        X.save(); X.globalAlpha = clamp(q); X.translate(0, (1 - q) * -60 * u);
        LIB.panel(X, nx, ny, nw, 130 * u, 26 * u, { fill: 'rgba(40,40,44,.92)', glow: nn.bad ? LIB.theme.bad : null });
        X.textAlign = 'left'; LIB.font(X, 500, 20 * u, LIB.theme.mono); X.fillStyle = nn.bad ? LIB.theme.bad : LIB.theme.accent; X.fillText((nn.app || '').toUpperCase(), nx + 26 * u, ny + 36 * u);
        LIB.font(X, 600, 30 * u); X.fillStyle = '#fff'; X.fillText(nn.title, nx + 26 * u, ny + 76 * u);
        LIB.font(X, 400, 24 * u); X.fillStyle = '#bbb'; X.fillText(nn.body || '', nx + 26 * u, ny + 110 * u); X.restore();
      });
      X.restore(); X.restore();
    });
  },
};

// ---------------------------------------------------------------- browser: search / web page mock
// {type:"browser", url:"google.com", query:"irctc tatkal timing", at, results:[{at,title,url}]}
S.browser = { async prep() {}, draw(X, F, s, t) {
  stage(X, F, s, t, () => {
    const u = U(F), wide = F.W > F.H, w = wide ? F.W * 0.7 : F.W * 0.9, h = wide ? F.H * 0.78 : F.H * 0.5, x = (F.W - w) / 2, y = F.hero.cy - h / 2;
    LIB.panel(X, x, y, w, h, 18 * u, { light: true, fill: '#fafafa' });
    X.fillStyle = '#e9e9ea'; LIB.rrect(X, x, y, w, 60 * u, [18 * u, 18 * u, 0, 0]); X.fill();
    X.fillStyle = '#fff'; LIB.rrect(X, x + 120 * u, y + 12 * u, w - 160 * u, 36 * u, 18 * u); X.fill();
    LIB.font(X, 400, 20 * u, LIB.theme.mono); X.fillStyle = '#666'; X.textAlign = 'left'; X.fillText(s.url || '', x + 140 * u, y + 37 * u);
    const at = s.at ?? s.start, q = (s.query || '').slice(0, Math.max(0, Math.floor((t - at) * 16)));
    X.strokeStyle = '#ddd'; X.lineWidth = 2 * u; X.fillStyle = '#fff'; LIB.rrect(X, x + 60 * u, y + 110 * u, w - 120 * u, 76 * u, 38 * u); X.fill(); X.stroke();
    LIB.font(X, 400, 32 * u); X.fillStyle = '#111'; X.fillText(q, x + 100 * u, y + 158 * u);
    if (q.length < (s.query || '').length && Math.floor(t * 2.5) % 2 === 0) { X.fillStyle = LIB.theme.accent; X.fillRect(x + 104 * u + LIB.textW(X, q), y + 128 * u, 3 * u, 40 * u); }
    (s.results || []).forEach((r, i) => {
      const k = appear(t, r.at); if (k <= 0) return; const yy = y + 260 * u + i * 120 * u; X.globalAlpha = k;
      LIB.font(X, 400, 22 * u, LIB.theme.mono); X.fillStyle = '#4d7a4d'; X.fillText(r.url || '', x + 60 * u, yy);
      LIB.font(X, 500, 34 * u); X.fillStyle = r.hot ? LIB.theme.accent : '#1a0dab'; X.fillText(r.title, x + 60 * u, yy + 44 * u); X.globalAlpha = 1;
    });
  });
} };
})();
