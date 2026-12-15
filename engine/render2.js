// Library v2 renderer: build/<format>/timeline.resolved.json -> video / stills / contact sheet.
// Normally called by tools/assemble.py.
//   node engine/render2.js video  <resolved.json> <mix.wav|-> <out.mp4> [--workers N] [--from S --to S] [--q 0.92]
//   node engine/render2.js stills <resolved.json> <outdir> 1.5 6 12
// Long-form (20 min) renders in parallel: N Chrome pages each encode a slice, then ffmpeg concatenates and adds audio.
// Chrome: CHROME_PATH env var, else the Chrome that `npm install` downloaded for puppeteer.
const puppeteer = require('puppeteer');
const fs = require('fs'), path = require('path'), os = require('os'), { spawn } = require('child_process'), { pathToFileURL } = require('url');

const argv = process.argv.slice(2);
const opt = (name, def) => { const i = argv.indexOf('--' + name); if (i < 0) return def; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const workers = +opt('workers', Math.max(1, Math.min(4, os.cpus().length - 1)));
const from = opt('from'), to = opt('to'), quality = +opt('q', 0.92);
const [mode, tlPath, a3, ...rest] = argv;
const tl = JSON.parse(fs.readFileSync(tlPath, 'utf8'));
const W = tl.format === 'long' ? 1920 : 1080, H = tl.format === 'long' ? 1080 : 1920, FPS = 30;

const run = (cmd, args) => new Promise((res, rej) => { const p = spawn(cmd, args, { stdio: 'inherit' }); p.on('close', c => (c ? rej(new Error(cmd + ' exit ' + c)) : res())); });

async function openPage(browser) {
  const page = await browser.newPage();
  await page.setViewport({ width: W, height: H });
  page.on('console', m => { const s = m.text(); if (!s.startsWith('missing ') || !openPage.seen?.has(s)) { (openPage.seen ||= new Set()).add(s); console.log('PAGE', s); } });
  page.on('pageerror', e => console.log('ERR', e.message));
  await page.goto(pathToFileURL(path.join(__dirname, 'stage.html')).href);
  const dur = await page.evaluate(t => window.init(t), tl);
  return { page, dur };
}
const frame = async (page, t, q) => {
  const d = await page.evaluate(async (t, q) => { await render(t); return grab(q); }, t, q);
  return Buffer.from(d.split(',')[1], 'base64');
};

async function encodeSlice(browser, f0, f1, out, tag) {
  const { page } = await openPage(browser);
  const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '' + FPS, '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const t0 = Date.now();
  for (let i = f0; i < f1; i++) {
    const buf = await frame(page, i / FPS, quality);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if ((i - f0) % 300 === 0) console.log(`[${tag}] frame ${i - f0}/${f1 - f0}  ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); await page.close();
}

(async () => {
  const browser = await puppeteer.launch({
    headless: true, executablePath: process.env.CHROME_PATH || undefined, protocolTimeout: 0,
    args: ['--no-sandbox', '--force-device-scale-factor=1', '--allow-file-access-from-files', '--disable-web-security'],
  });
  if (mode === 'stills') {
    const { page } = await openPage(browser);
    fs.mkdirSync(a3, { recursive: true });
    for (const t of rest.map(Number)) fs.writeFileSync(path.join(a3, `${tl.format}_t${t.toFixed(2)}.jpg`), await frame(page, t, 0.9));
    console.log('stills ->', a3);
  } else {
    const [out] = rest, dur = tl.duration;
    const F0 = Math.round((from ? +from : 0) * FPS), F1 = Math.round((to ? Math.min(+to, dur) : dur) * FPS), N = F1 - F0;
    const n = Math.max(1, Math.min(workers, Math.ceil(N / 150))), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'r2-'));
    const parts = [...Array(n)].map((_, i) => [F0 + Math.floor(N * i / n), F0 + Math.floor(N * (i + 1) / n), path.join(tmp, `part${i}.mp4`)]);
    console.log(`${N} frames, ${n} worker(s), ${tl.format} ${W}x${H}`);
    const t0 = Date.now();
    await Promise.all(parts.map(([a, b, o], i) => encodeSlice(browser, a, b, o, 'w' + i)));
    fs.writeFileSync(path.join(tmp, 'list.txt'), parts.map(p => `file '${p[2].replace(/\\/g, '/')}'`).join('\n'));
    const audio = a3 && a3 !== '-' ? ['-ss', '' + F0 / FPS, '-i', a3] : [];
    await run('ffmpeg', ['-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', path.join(tmp, 'list.txt'), ...audio,
      '-map', '0:v', ...(audio.length ? ['-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-af', 'apad'] : []), '-c:v', 'copy', '-t', '' + N / FPS, '-movflags', '+faststart', out]);
    fs.rmSync(tmp, { recursive: true, force: true });
    console.log(`wrote ${out} in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  }
  await browser.close();
})();
