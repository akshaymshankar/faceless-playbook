// Renders build/timeline.resolved.json to video or stills. Normally called by tools/build.py.
//   node engine/render.js video <timeline.resolved.json> <mix.wav> <out.mp4>
//   node engine/render.js stills <timeline.resolved.json> <outdir> 1.5 6 12
// Chrome: CHROME_PATH env var, else the Chrome that `npm install` downloaded for puppeteer.
const puppeteer = require('puppeteer');
const fs = require('fs'), path = require('path'), { spawn } = require('child_process'), { pathToFileURL } = require('url');

(async () => {
  const [mode, tlPath, a3, ...rest] = process.argv.slice(2);
  const tl = JSON.parse(fs.readFileSync(tlPath, 'utf8'));
  const browser = await puppeteer.launch({
    headless: true, executablePath: process.env.CHROME_PATH || undefined,
    args: ['--no-sandbox', '--force-device-scale-factor=1', '--allow-file-access-from-files', '--disable-web-security'],
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1080, height: 1920 });
  page.on('console', m => console.log('PAGE', m.text()));
  page.on('pageerror', e => console.log('ERR', e.message));
  await page.goto(pathToFileURL(path.join(__dirname, 'scene.html')).href);
  const dur = await page.evaluate(t => window.init(t), tl);
  const frame = async (t, q) => {
    const d = await page.evaluate(async (t, q) => { await render(t); return grab(q); }, t, q);
    return Buffer.from(d.split(',')[1], 'base64');
  };
  if (mode === 'stills') {
    fs.mkdirSync(a3, { recursive: true });
    for (const t of rest.map(Number)) fs.writeFileSync(path.join(a3, `t${t.toFixed(2)}.jpg`), await frame(t, 0.88));
  } else {
    const [out] = rest, fps = 30, N = Math.round(fps * dur);
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '' + fps, '-c:v', 'mjpeg', '-i', '-',
      '-i', a3, '-filter_complex', '[1:a]apad[a]', '-map', '0:v', '-map', '[a]', '-t', '' + dur,
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
      '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
    const t0 = Date.now();
    for (let i = 0; i < N; i++) {
      const buf = await frame(i / fps, 0.93);
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (i % 150 === 0) console.log(`frame ${i}/${N}  ${((Date.now() - t0) / 1000).toFixed(0)} s`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
    console.log('wrote', out);
  }
  await browser.close();
})();
