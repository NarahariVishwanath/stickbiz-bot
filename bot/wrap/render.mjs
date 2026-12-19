// Render the market-wrap page (bot/wrap/page.html + run/wrap/show.json) frame by frame in headless Chrome, then
// encode with ffmpeg together with run/wrap/mix.wav (loudness -14 LUFS) -> run/wrap/final.mp4.
//   node bot/wrap/render.mjs [--fps 24] [--workers 2] [--still 12.5,40]     (CHROME_PATH = optional browser exe)
import { chromium } from 'playwright-core';
import http from 'http'; import fs from 'fs'; import path from 'path'; import { spawnSync } from 'child_process'; import { fileURLToPath } from 'url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const RUN = process.env.STICKBIZ_RUN || path.join(ROOT, 'run'), OUT = path.join(RUN, 'wrap');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const FPS = +arg('--fps', 24), WORKERS = +arg('--workers', 2), STILL = arg('--still', null);
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.ttf': 'font/ttf' };
const server = http.createServer((req, res) => {
  let u = decodeURIComponent(req.url.split('?')[0]);
  const f = u.startsWith('/run/') ? path.join(RUN, u.slice(5)) : path.join(ROOT, u);
  fs.readFile(f, (e, b) => { if (e) { res.writeHead(404); res.end(); return; } res.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream' }); res.end(b); });
}).listen(0);
const PORT = server.address().port, URL = `http://127.0.0.1:${PORT}/bot/wrap/page.html`;
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || undefined, args: ['--disable-gpu', '--force-color-profile=srgb'] });
async function page() {
  const p = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  p.on('pageerror', e => { console.error('page error:', e.message); process.exit(1); });
  await p.goto(URL); await p.waitForFunction('window.READY === true', null, { timeout: 180000 });
  return p;
}
const grab = (p, t) => p.evaluate(t => { window.render(t); return document.getElementById('out').toDataURL('image/jpeg', .9); }, t);
if (STILL) {
  const p = await page(); fs.mkdirSync(path.join(OUT, 'stills'), { recursive: true });
  for (const t of STILL.split(',').map(Number)) { const d = await grab(p, t); fs.writeFileSync(path.join(OUT, 'stills', `t_${t}.jpg`), Buffer.from(d.split(',')[1], 'base64')); console.log('still', t); }
  await browser.close(); server.close(); process.exit(0);
}
const p0 = await page(); const DUR = await p0.evaluate('window.DUR'); const N = Math.ceil(DUR * FPS);
const FR = path.join(OUT, 'frames'); fs.rmSync(FR, { recursive: true, force: true }); fs.mkdirSync(FR, { recursive: true });
const pages = [p0]; for (let i = 1; i < WORKERS; i++) pages.push(await page());
let next = 0, done = 0; const t0 = Date.now();
await Promise.all(pages.map(async p => { while (true) { const i = next++; if (i >= N) return; const d = await grab(p, i / FPS);
  fs.writeFileSync(path.join(FR, `${String(i).padStart(6, '0')}.jpg`), Buffer.from(d.split(',')[1], 'base64'));
  if (++done % 500 === 0) console.log(`${done}/${N} frames, ${((Date.now() - t0) / 1000).toFixed(0)} s`); } }));
await browser.close(); server.close();
const FF = process.env.FFMPEG || 'ffmpeg';
const r = spawnSync(FF, ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', path.join(FR, '%06d.jpg'), '-i', path.join(OUT, 'mix.wav'),
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k',
  '-shortest', '-movflags', '+faststart', path.join(OUT, 'final.mp4')], { stdio: 'inherit' });
if (r.status !== 0) { console.error('ffmpeg failed'); process.exit(1); }
fs.rmSync(FR, { recursive: true, force: true });
console.log(`done ${N} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s -> ${path.join(OUT, 'final.mp4')}`);
