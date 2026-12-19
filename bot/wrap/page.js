// StickBiz Brief · daily 5 PM market wrap (16:9) — data-driven page. bot/wrap/build_show.py writes run/wrap/show.json
// (every shot, line and time, from the approved script + the voice lengths); this page only draws it. Canvas 2D,
// deterministic render(t). Look: bright TV news package (sting -> bug, rundown, lower-third strap, white chart panels).
// The voice (out/vo, ElevenLabs Shyam) sets the clock: assets/dur.json gives each line's length, TIMELINE() places
// every line, and every shot animates on its lines' start times. No burned-in subtitles; the strap holds the headline.
const W = 1920, H = 1080;
const cv = document.getElementById('out'); const ctx = cv.getContext('2d');

const C = {
  ink: '#121417', bg: '#F3F6FB', ink2: '#FFFFFF', ink3: '#E9EDF3', line: '#D5DBE5',
  lemon: '#F2CF1D', lemonL: '#F8DE4A', lemonD: '#D8B30C', gold: '#9A7410',
  paper: '#1B2430', white: '#121417', grey: '#4A5260', grey2: '#7A8290',
  up: '#12A150', down: '#E23D2E', olive: '#6E5A1E', acc: '#1E5BD8', snow: '#FFFFFF',
};
const F = {
  b8: s => `${s}px Bebas`, p7: s => `700 ${s}px Pop`, p6: s => `600 ${s}px Pop`, p5: s => `500 ${s}px Pop`, mono: s => `${s}px Mono`,
};
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const seg = (t, a, b) => clamp((t - a) / (b - a));
const lerp = (a, b, k) => a + (b - a) * k;
const eo = x => 1 - Math.pow(1 - x, 3);
const eio = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const back = (x, s = 1.70158) => 1 + (s + 1) * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2);
function hash(n) { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
const fmt = (v, d = 0) => v.toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d });
const sgn = (v, d = 2) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d) + '%';

// ———————————————————————— text registry (readcheck) ————————————————————————
let TX = [];
function text(s, x, y, font, color, align = 'left', ls = 0, id = null) {
  ctx.font = font; ctx.fillStyle = color; ctx.textAlign = align; ctx.textBaseline = 'alphabetic';
  ctx.letterSpacing = ls + 'px'; ctx.fillText(s, x, y);
  const w = ctx.measureText(s).width; ctx.letterSpacing = '0px';
  if (id && ctx.globalAlpha > .5) {
    const m = ctx.getTransform(); const x0 = align === 'left' ? x : align === 'right' ? x - w : x - w / 2; const fs = parseInt(font.match(/(\d+)px/)[1]);
    const p0 = m.transformPoint({ x: x0, y: y - fs }), p1 = m.transformPoint({ x: x0 + w, y: y + 8 });
    TX.push({ id, text: s, x0: Math.min(p0.x, p1.x), y0: Math.min(p0.y, p1.y), x1: Math.max(p0.x, p1.x), y1: Math.max(p0.y, p1.y) });
  }
  return w;
}
function tw(s, font, ls = 0) { ctx.font = font; ctx.letterSpacing = ls + 'px'; const w = ctx.measureText(s).width; ctx.letterSpacing = '0px'; return w; }

// ———————————————————————— timeline from the voice ————————————————————————
let CUR = null; const IMG = {}; let PHOTOCRED = {};
function studioBg(t, glow = .16) {
  const g0 = ctx.createLinearGradient(0, 0, 0, H); g0.addColorStop(0, '#F7F9FD'); g0.addColorStop(1, '#E6ECF6');
  ctx.fillStyle = g0; ctx.fillRect(0, 0, W, H);
  const im = CUR && CUR.photo && IMG[CUR.photo];
  if (im) {
    const k = seg(t, CUR.t0, CUR.t1), s0 = Math.max(W / im.width, H / im.height) * lerp(1.04, 1.12, k);
    const ox = (W - im.width * s0) / 2 + lerp(-20, 20, k), oy = (H - im.height * s0) / 2;
    ctx.save(); ctx.filter = 'blur(6px)'; ctx.drawImage(im, ox, oy, im.width * s0, im.height * s0); ctx.restore();   // soft blur: no readable tickers or prices in photos (SEBI)
    const wsh = ctx.createLinearGradient(0, 0, W, 0); wsh.addColorStop(0, 'rgba(246,248,252,.90)'); wsh.addColorStop(.55, 'rgba(246,248,252,.78)'); wsh.addColorStop(1, 'rgba(246,248,252,.55)');
    ctx.fillStyle = wsh; ctx.fillRect(0, 0, W, H);
  }
  for (let i = 0; i < 6; i++) {
    const x = ((i * 420 + t * (26 + i * 5)) % 2600) - 400, w = 40 + hash(i) * 110;
    ctx.fillStyle = `rgba(242,207,29,${.05 + hash(i + 9) * .05})`;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x + w, 0); ctx.lineTo(x + w - 500, H); ctx.lineTo(x - 500, H); ctx.fill();
  }
}
function panel(x, y, w, h) { ctx.fillStyle = 'rgba(20,30,50,.10)'; ctx.fillRect(x + 10, y + 12, w, h); ctx.fillStyle = '#FFFFFF'; ctx.fillRect(x, y, w, h); ctx.fillStyle = C.lemon; ctx.fillRect(x, y, w, 6); }
// Brand plate: lemon parallelogram, ink + gold bars on the left, STICKBIZ in Bebas
function plate(cx, cy, s, glint = -1, drop = 1) {
  const w = 560 * s, h = 180 * s, k = h * .28;
  ctx.save(); ctx.translate(cx, cy);
  const path = new Path2D(); path.moveTo(-w / 2 + k, -h / 2); path.lineTo(w / 2 + k, -h / 2); path.lineTo(w / 2 - k, h / 2); path.lineTo(-w / 2 - k, h / 2); path.closePath();
  const g = ctx.createLinearGradient(0, -h / 2, 0, h / 2); g.addColorStop(0, C.lemonL); g.addColorStop(1, C.lemonD);
  ctx.fillStyle = g; ctx.fill(path);
  ctx.save(); ctx.clip(path);
  const gx = -w / 2 - k;
  ctx.fillStyle = C.ink; ctx.beginPath(); ctx.moveTo(gx + 2 * k, -h / 2); ctx.lineTo(gx + 2 * k + w * .08, -h / 2); ctx.lineTo(gx + w * .08, h / 2); ctx.lineTo(gx, h / 2); ctx.fill();
  ctx.fillStyle = C.gold; ctx.beginPath(); ctx.moveTo(gx + 2 * k + w * .08, -h / 2); ctx.lineTo(gx + 2 * k + w * .1, -h / 2); ctx.lineTo(gx + w * .1, h / 2); ctx.lineTo(gx + w * .08, h / 2); ctx.fill();
  ctx.font = F.b8(h * .78); ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  let x = -w * .3;
  'STICKBIZ'.split('').forEach((Lt, i) => {
    const d = clamp(drop * 8 - i); const yy = h * .29 + (1 - eo(d)) * -h * 1.1;
    ctx.save(); ctx.globalAlpha *= clamp(d * 3); ctx.fillStyle = C.ink; ctx.fillText(Lt, x, yy); ctx.restore();
    x += ctx.measureText(Lt).width + h * .02;
  });
  if (glint >= 0 && glint <= 1) {
    const gx2 = lerp(-w, w, glint); const gg = ctx.createLinearGradient(gx2 - 80 * s, 0, gx2 + 80 * s, 0);
    gg.addColorStop(0, 'rgba(255,255,255,0)'); gg.addColorStop(.5, 'rgba(255,255,255,.6)'); gg.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = gg; ctx.fillRect(-w, -h, w * 2, h * 2);
  }
  ctx.restore(); ctx.restore();
}
function wordmark(x, y, size, align = 'center') {
  const parts = [['STICKBIZ ', C.white], ['BRIEF', C.acc]], ls = size * .12;
  const tot = parts.reduce((a, [s]) => a + tw(s, F.b8(size), ls), 0);
  let cx = align === 'center' ? x - tot / 2 : align === 'right' ? x - tot : x;
  for (const [s, c] of parts) cx += text(s, cx, y, F.b8(size), c, 'left', ls);
}
const BUG = { x: 1730, y: 86, s: .3 };
function bug(t) {
  if (t < SHOW.sting + 1.5 || t > SHOW.end_t - .05) return;
  ctx.save(); ctx.globalAlpha = .95; plate(BUG.x, BUG.y, BUG.s, -1, 1);
  ctx.restore();
}

// Per-shot package: strap (tab + headline + Hinglish line), source line, corner tag
function strap(P) {
  if (!P || !P.strap) return;
  const [tab, head, sub] = P.strap;
  const x0 = 96, ty = 856, by = 904, bh = 104, bw = 1250;
  ctx.save();
  ctx.fillStyle = 'rgba(0,0,0,.3)'; ctx.fillRect(x0 + 8, by + 8, bw, bh);
  ctx.fillStyle = '#121417'; ctx.fillRect(x0, by, bw, bh);
  ctx.fillStyle = C.lemon; ctx.fillRect(x0, by, 14, bh);
  ctx.fillStyle = C.lemon; ctx.fillRect(x0 + bw, by, 150, bh); ctx.fillStyle = C.ink; ctx.fillRect(x0 + bw, by, 150, 6);
  text('STICKBIZ', x0 + bw + 75, by + 66, F.b8(40), C.ink, 'center', 2);
  ctx.save(); ctx.beginPath(); ctx.rect(x0 + 14, by, bw - 14, bh); ctx.clip();
  text(head, x0 + 44, by + 56, F.p7(40), C.snow, 'left', 0, 'strap');
  if (sub) text(sub, x0 + 46, by + 90, F.p5(23), C.lemon, 'left', .5, 'straps');
  ctx.restore();
  const tabW = 40 + tw(tab, F.b8(36), 3);
  ctx.fillStyle = C.lemon; ctx.fillRect(x0, ty, tabW, by - ty);
  text(tab, x0 + 20, ty + 38, F.b8(36), C.ink, 'left', 3);
  ctx.restore();
}
function source(P) {
  if (!P) return;
  ctx.save(); ctx.globalAlpha = .92;
  if (P.src) { text(P.src, 1846, 950, F.mono(14), C.paper, 'right', .5); text(SHOW.date_label + ' · CLOSING REPORTS', 1846, 974, F.mono(14), C.gold, 'right', .5); }
  if (P.photo_credit) text(('PHOTO: ' + P.photo_credit).toUpperCase().slice(0, 60), 1846, 998, F.mono(13), C.grey, 'right', .5);
  ctx.restore();
}
function cornerTag(P) {
  if (!P || !P.tag) return;
  const x = 96, y = 56, h = 56;
  const w = 44 + tw(P.tag, F.mono(18), 2);
  ctx.fillStyle = 'rgba(18,20,23,.85)'; ctx.fillRect(x, y, w, h);
  ctx.fillStyle = C.gold; ctx.fillRect(x, y, 8, h);
  text(P.tag, x + 26, y + 36, F.mono(18), C.lemon, 'left', 2);
}
function wipeBand(bx) { ctx.fillStyle = C.lemon; ctx.fillRect(bx - 84, 0, 84, H); ctx.fillStyle = C.ink; ctx.fillRect(bx, 0, 5, H); ctx.fillStyle = C.gold; ctx.fillRect(bx + 5, 0, 14, H); }

// ———————————————————————— reusable graphics ————————————————————————
function flipTile(x, y, w, h, from, to, t0, t, font, col, bgT = '#EEF1F6', bgB = '#E3E8EF') {
  const p = from === null ? 1 : seg(t, t0, t0 + .26);
  const half = (s, top, sc = 1) => {
    if (s === null) return;
    ctx.save(); ctx.beginPath(); ctx.rect(x, top ? y : y + h / 2, w, h / 2); ctx.clip();
    ctx.translate(0, y + h / 2); ctx.scale(1, sc); ctx.translate(0, -(y + h / 2));
    ctx.fillStyle = top ? bgT : bgB; ctx.fillRect(x, y, w, h);
    text(s, x + w / 2, y + h * .8, font, col, 'center');
    ctx.restore();
  };
  if (p >= 1) { half(to, true); half(to, false); }
  else if (p <= 0) { half(from, true); half(from, false); }
  else { half(to, true); half(from, false); if (p < .5) half(from, true, 1 - p * 2); else half(to, false, (p - .5) * 2); }
  ctx.fillStyle = 'rgba(20,30,40,.25)'; ctx.fillRect(x, y + h / 2 - 1.5, w, 3);
}
function card(x, y, w, h, accent = C.lemon) {
  ctx.fillStyle = 'rgba(20,30,50,.12)'; ctx.fillRect(x + 10, y + 12, w, h);
  ctx.fillStyle = C.ink2; ctx.fillRect(x, y, w, h); ctx.fillStyle = accent; ctx.fillRect(x, y, w, 6);
}
function stamp(t, t0, x, y, label, rot = -.08, fill = C.lemon, ink = C.ink, size = 50) {
  const k = seg(t, t0, t0 + .16); if (k <= 0) return;
  const w = tw(label, F.b8(size), 3) + 70, h = size * 1.7;
  const s = 1 + .9 * (1 - eo(k)); ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); ctx.globalAlpha = clamp(k * 3);
  ctx.fillStyle = fill; ctx.fillRect(-w / 2, -h / 2, w, h); ctx.strokeStyle = ink; ctx.lineWidth = 3; ctx.strokeRect(-w / 2 + 9, -h / 2 + 9, w - 18, h - 18);
  text(label, 0, size * .36, F.b8(size), ink, 'center', 3, 'stamp' + label);
  ctx.restore();
  const rr = seg(t, t0 + .05, t0 + .5); if (rr > 0 && rr < 1) { ctx.strokeStyle = `rgba(242,207,29,${.8 * (1 - rr)})`; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(x, y, w / 2 + rr * 140, h / 2 + rr * 60, rot, 0, Math.PI * 2); ctx.stroke(); }
}
function eyebrow(x, y, s, t, t0) { ctx.save(); ctx.globalAlpha = eo(seg(t, t0, t0 + .25)); text(s, x, y, F.mono(22), C.gold, 'left', 3, 'eb' + s.slice(0, 8)); ctx.restore(); }
function pushTitle(s, x, y, size, col, t, t0, clipW = 1700, id = null) {
  const k = eo(seg(t, t0, t0 + .32)); if (k <= 0) return 0;
  ctx.save(); ctx.beginPath(); ctx.rect(x - 10, y - size * 1.05, clipW, size * 1.3); ctx.clip();
  const w = text(s, x, y + (1 - k) * size * 1.3, F.b8(size), col, 'left', 2, id || ('pt' + s.slice(0, 10))); ctx.restore(); return w;
}
// Paper document flying in from a point on an arc
function doc(t, t0, fx, fy, x, y, w, h, rot, lines) {
  const k = seg(t, t0, t0 + .5); if (k <= 0) return;
  const e = eo(k), s = lerp(.08, 1, e);
  const cx = lerp(fx, x + w / 2, e), cy = lerp(fy, y + h / 2, e) - Math.sin(e * Math.PI) * 140;
  ctx.save(); ctx.translate(cx, cy); ctx.rotate(lerp(rot * 4, rot, e)); ctx.scale(s, s);
  ctx.fillStyle = 'rgba(20,30,50,.10)'; ctx.fillRect(-w / 2 + 12, -h / 2 + 14, w, h);
  ctx.fillStyle = '#FFFFFF'; ctx.fillRect(-w / 2, -h / 2, w, h); ctx.strokeStyle = '#D5DBE5'; ctx.lineWidth = 2; ctx.strokeRect(-w / 2, -h / 2, w, h);
  ctx.fillStyle = C.ink; ctx.fillRect(-w / 2, -h / 2, w, 64);
  text(lines[0], -w / 2 + 28, -h / 2 + 44, F.mono(20), C.lemon, 'left', 2, 'dh' + lines[0].slice(0, 6));
  let yy = -h / 2 + 64 + 64;
  for (let i = 1; i < lines.length; i++) {
    const [s2, f, c] = lines[i];
    if (s2 === '—') { ctx.fillStyle = C.grey; ctx.fillRect(-w / 2 + 28, yy - 22, w - 56, 2); yy += 22; continue; }
    text(s2, -w / 2 + 28, yy, f, c, 'left', 0, 'd' + i + s2.slice(0, 6)); yy += parseInt(f.match(/(\d+)px/)[1]) * 1.28;
  }
  ctx.restore();
}
// Horizontal sector bars on one scale (zero line, up = green to the right, down = red to the left)
function hbars(t, t0, rows, opt = {}) {
  const x0 = opt.x0 || 560, y0 = opt.y0 || 170, rh = opt.rh || 74, sc = opt.sc || 200, zx = opt.zx || 1010;
  ctx.fillStyle = C.paper; ctx.fillRect(zx - 1, y0 - 20, 3, rows.length * rh + 10);
  rows.forEach((r, i) => {
    const [name, v, hl] = r, y = y0 + i * rh, a = t0 + i * .08, k = eo(seg(t, a, a + .45)); if (k <= 0) return;
    const dim = opt.focus && !hl ? .38 : 1;
    ctx.save(); ctx.globalAlpha = dim * clamp(k * 3);
    if (v >= 0) text(name, zx - 30, y + 36, F.p6(28), hl ? C.white : C.grey, 'right', 0, 'hb' + name);
    else text(name, zx + 30, y + 36, F.p6(28), hl ? C.white : C.grey, 'left', 0, 'hb' + name);
    const L0 = Math.abs(v) * sc * k, col = v >= 0 ? C.up : C.down;
    ctx.fillStyle = hl ? (v >= 0 ? C.lemon : C.down) : col; if (hl && v >= 0) ctx.fillStyle = C.lemon;
    if (v >= 0) ctx.fillRect(zx + 2, y + 6, L0, rh - 26); else ctx.fillRect(zx - 1 - L0, y + 6, L0, rh - 26);
    text(sgn(v, opt.dec ?? 2), v >= 0 ? zx + 16 + L0 : zx - 16 - L0 - (0), y + 42, F.b8(46), hl ? C.acc : C.paper, v >= 0 ? 'left' : 'right', 1);
    ctx.restore();
  });
}
// One time→x / value→y mapping per chart, so labels follow the line
function chartMap(pts, X0, X1, Y0, Y1, vmin, vmax) {
  const tx = p => lerp(X0, X1, p), vy = v => lerp(Y1, Y0, (v - vmin) / (vmax - vmin));
  return { tx, vy, P: pts.map(p => [tx(p[0]), vy(p[1]), p[1]]) };
}
function drawPath(P, upto, col = C.paper, lw = 5) {   // upto = fractional point index
  if (upto <= 0) return null;
  const n = Math.floor(upto), f = upto - n; const pts = P.slice(0, n + 1).map(p => [p[0], p[1]]);
  if (n + 1 < P.length && f > 0) pts.push([lerp(P[n][0], P[n + 1][0], f), lerp(P[n][1], P[n + 1][1], f)]);
  ctx.lineJoin = 'round'; ctx.lineCap = 'round'; ctx.strokeStyle = col; ctx.lineWidth = lw;
  ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke();
  return pts[pts.length - 1];
}
function headDot(p, col = C.paper, r = 10) { if (!p) return; ctx.fillStyle = col; ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, Math.PI * 2); ctx.fill(); }
function chip(x, y, s, fill, ink, size = 40, id = null) {
  const w = tw(s, F.b8(size), 2) + 36, h = size * 1.35;
  ctx.fillStyle = fill; ctx.fillRect(x, y - h / 2, w, h); text(s, x + 18, y + size * .36, F.b8(size), ink, 'left', 2, id); return w;
}
function ring(t, t0, x, y, r0 = 20, r1 = 260) { const rb = seg(t, t0, t0 + .6); if (rb > 0 && rb < 1) { ctx.strokeStyle = `rgba(242,207,29,${1 - rb})`; ctx.lineWidth = 8 * (1 - rb) + 1; ctx.beginPath(); ctx.arc(x, y, r0 + rb * r1, 0, Math.PI * 2); ctx.stroke(); } }
function shake(t, t0, amp = 14, d = .4) { const sh = t > t0 && t < t0 + d ? (1 - seg(t, t0, t0 + d)) : 0; ctx.translate(Math.sin(t * 83) * amp * sh, Math.cos(t * 71) * amp * .7 * sh); }

// ———————————————————————— show (from run/wrap/show.json) ————————————————————————
let SHOW = null, DUR = 60;
const sgn1 = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(Math.abs(v) >= 10 ? 1 : 2) + '%';
function vbars(t, t0, items, opt = {}) {   // vertical bars from a zero line (up or down)
  const zy = opt.zy || 600, sc = opt.sc || 60, x0 = opt.x0 || 300, gap = opt.gap || 300, bw = opt.bw || 180;
  ctx.fillStyle = C.paper; ctx.fillRect(x0 - 60, zy - 1, items.length * gap + 40, 3);
  items.forEach(([name, v], i) => {
    const a = t0 + i * .45, k = eo(seg(t, a, a + .5)); if (k <= 0) return;
    const x = x0 + i * gap, h = Math.abs(v) * sc * k, c = v >= 0 ? C.up : C.down;
    ctx.fillStyle = c; if (v >= 0) ctx.fillRect(x, zy - h, bw, h); else ctx.fillRect(x, zy + 2, bw, h);
    text(sgn1(v), x + bw / 2, v >= 0 ? zy - h - 18 : zy + h + 60, F.b8(54), C.white, 'center', 1, 'vb' + name);
    text(name, x + bw / 2, v >= 0 ? zy + 50 : zy - 20, F.b8(36), C.paper, 'center', 2, 'vbn' + name);
  });
}
function wrapText(s, font, maxW) { const w = String(s).split(' '), out = []; let cur = ''; for (const x of w) { const t2 = cur ? cur + ' ' + x : x; if (tw(t2, font) > maxW && cur) { out.push(cur); cur = x; } else cur = t2; } if (cur) out.push(cur); return out; }
const TONE = { up: C.up, down: C.down, neutral: C.acc };

function drawGraphic(sh, t) {
  const D = sh.data || {}, t0 = sh.t0, ty = D.type;
  studioBg(t, .1);
  ctx.save(); ctx.translate(0, 30);
  if (ty === 'board') {
    eyebrow(150, 150, (SHOW.date_label + ' · CLOSING').toUpperCase(), t, t0 + .05);
    pushTitle(D.title || "TODAY'S CLOSE", 150, 236, 92, C.white, t, t0 + .1);
    (D.rows || []).slice(0, 5).forEach((r, i) => {
      const a = t0 + .4 + i * .7, k = eo(seg(t, a - .1, a + .2)); if (k <= 0) return; const y = 290 + i * 98;
      ctx.save(); ctx.globalAlpha = clamp(k * 3); ctx.translate((1 - k) * -60, 0);
      ctx.fillStyle = C.ink2; ctx.fillRect(150, y, 1620, 84); ctx.fillStyle = C.lemon; ctx.fillRect(150, y, 8, 84);
      text(String(r.name).toUpperCase(), 184, y + 58, F.b8(48), C.white, 'left', 2, 'bn' + i);
      if (r.level) [...String(r.level)].forEach((ch, j) => flipTile(790 + j * 50, y + 10, 44, 64, ' ', ch, a + .1 + j * .04, t, F.b8(56), C.paper));
      if (typeof r.pct === 'number') [...sgn1(r.pct)].forEach((ch, j) => flipTile(1390 + j * 50, y + 10, 44, 64, ' ', ch, a + .35 + j * .05, t, F.b8(56), r.pct >= 0 ? C.up : C.down));
      ctx.restore();
    });
  } else if (ty === 'bars') {
    eyebrow(150, 140, (D.title || 'SECTOR INDICES · DAY').toUpperCase(), t, t0);
    panel(130, 190, 1660, 640);
    const rows = (D.rows || []).slice(0, 10), mx = Math.max(.5, ...rows.map(r => Math.abs(r.value))), sc = 520 / mx, zx = 860, rh = Math.min(60, 600 / Math.max(1, rows.length));
    ctx.fillStyle = C.paper; ctx.fillRect(zx - 1, 210, 3, rows.length * rh + 10);
    rows.forEach((r, i) => { const y = 220 + i * rh, a = t0 + .3 + i * .08, k = eo(seg(t, a, a + .45)); if (k <= 0) return; const v = r.value, Lb = Math.abs(v) * sc * k;
      ctx.save(); ctx.globalAlpha = (r.hl ? 1 : .45) * clamp(k * 3);
      if (v >= 0) text(String(r.name).toUpperCase(), zx - 26, y + rh * .62, F.p6(Math.min(28, rh * .5)), C.white, 'right', 0, 'hb' + i);
      else text(String(r.name).toUpperCase(), zx + 26, y + rh * .62, F.p6(Math.min(28, rh * .5)), C.white, 'left', 0, 'hb' + i);
      ctx.fillStyle = r.hl ? (v >= 0 ? C.lemon : C.down) : (v >= 0 ? C.up : C.down);
      if (v >= 0) ctx.fillRect(zx + 2, y + 6, Lb, rh - 18); else ctx.fillRect(zx - 1 - Lb, y + 6, Lb, rh - 18);
      text(sgn1(v), v >= 0 ? zx + 16 + Lb : zx - 16 - Lb, y + rh * .68, F.b8(Math.min(46, rh * .8)), r.hl ? C.acc : C.paper, v >= 0 ? 'left' : 'right', 1);
      ctx.restore(); });
  } else if (ty === 'movers') {
    eyebrow(150, 150, (D.title || 'NIFTY 50 · TOP MOVERS').toUpperCase(), t, t0);
    panel(130, 190, 1660, 640);
    const G = (D.gainers || []).slice(0, 4).map(r => [String(r.name).toUpperCase(), r.pct]), Lz = (D.losers || []).slice(0, 4).map(r => [String(r.name).toUpperCase(), r.pct]);
    const mx = Math.max(1, ...[...G, ...Lz].map(r => Math.abs(r[1])));
    text('GAINERS', 200, 260, F.b8(44), C.up, 'left', 3); text('LOSERS', 1000, 260, F.b8(44), C.down, 'left', 3);
    vbars(t, t0 + .3, G, { zy: 680, sc: 340 / mx, x0: 230, gap: 190, bw: 140 });
    vbars(t, t0 + .3 + G.length * .45, Lz, { zy: 330, sc: 340 / mx, x0: 1030, gap: 190, bw: 140 });
  } else if (ty === 'bignum') {
    eyebrow(150, 240, (D.kicker || '').toUpperCase(), t, t0);
    const k = seg(t, t0 + .2, t0 + .5); if (k > 0) { const s = back(k, 1.6); ctx.save(); ctx.translate(150, 520); ctx.scale(s, s); text(String(D.value), 0, 0, F.b8(260), TONE[D.tone] || C.acc, 'left', 2, 'bigv'); ctx.restore(); }
    ctx.save(); ctx.globalAlpha = eo(seg(t, t0 + .6, t0 + .9)); text(String(D.label || ''), 156, 610, F.p7(48), C.white, 'left', 0, 'bigl'); ctx.restore();
  } else if (ty === 'compare') {
    eyebrow(150, 150, (D.title || '').toUpperCase(), t, t0);
    panel(150, 200, 1000, 620);
    const l = D.left || {}, r = D.right || {}, mx = Math.max(.5, Math.abs(l.value || 0), Math.abs(r.value || 0));
    vbars(t, t0 + .4, [[String(l.label || '').toUpperCase(), l.value || 0], [String(r.label || '').toUpperCase(), r.value || 0]], { zy: 510, sc: 230 / mx, x0: 330, gap: 400, bw: 240 });
  } else if (ty === 'doc') {
    pushTitle(String(D.title || '').toUpperCase(), 150, 230, 80, C.white, t, t0);
    doc(t, t0 + .3, 1700, 200, 200, 280, 1000, 440, -.02, [String(D.head || 'REPORTED').toUpperCase(), ...(D.lines || []).slice(0, 4).map(s => [s, F.p7(40), C.ink]), ['—'], [D.source || '', F.p5(22), C.olive]]);
  } else if (ty === 'chain') {
    pushTitle(String(D.title || 'WHY IT MATTERS').toUpperCase(), 150, 270, 84, C.white, t, t0);
    (D.items || []).slice(0, 3).forEach((s, i) => { const k = seg(t, t0 + .6 + i * 1.0, t0 + .9 + i * 1.0); if (k <= 0) return; const x = 150 + i * 580, y = 400;
      ctx.save(); ctx.translate(x, y); ctx.scale(back(k, 2), back(k, 2)); ctx.fillStyle = i === 0 ? C.down : C.ink2; ctx.fillRect(0, 0, 480, 160); ctx.fillStyle = C.lemon; ctx.fillRect(0, 0, 480, 6);
      text(String(s).toUpperCase(), 240, 104, F.b8(Math.min(52, 900 / Math.max(8, String(s).length))), i === 0 ? C.snow : C.white, 'center', 2, 'ch' + i); ctx.restore();
      if (i) { ctx.fillStyle = C.lemon; ctx.beginPath(); ctx.moveTo(x - 80, 470); ctx.lineTo(x - 40, 480); ctx.lineTo(x - 80, 490); ctx.fill(); ctx.fillRect(x - 96, 476, 24, 8); } });
  } else if (ty === 'dates') {
    pushTitle(String(D.title || 'DATES TO KNOW').toUpperCase(), 150, 230, 92, C.white, t, t0);
    const it = (D.items || []).slice(0, 3), w = 520, gx = (1660 - it.length * w) / Math.max(1, it.length - 1 || 1);
    it.forEach((d, i) => doc(t, t0 + .4 + i * 1.2, 960, 160, 130 + i * (w + Math.min(70, gx)), 290, w, 440, (i % 2 ? .02 : -.02),
      [String(d.date || '').toUpperCase(), [String(d.title || '').toUpperCase(), F.b8(52), C.ink], ['—'], ...wrapText(d.sub || '', F.p6(30), w - 60).slice(0, 3).map(s => [s, F.p6(30), C.ink])]));
  } else {   // title
    eyebrow(150, 220, (D.kicker || '').toUpperCase(), t, t0);
    pushTitle(String(D.title || '').toUpperCase(), 150, 330, 100, C.white, t, t0 + .1);
    ctx.save(); ctx.globalAlpha = eo(seg(t, t0 + .6, t0 + .9)); wrapText(D.sub || '', F.p6(40), 1500).slice(0, 3).forEach((s, i) => text(s, 156, 430 + i * 56, F.p6(40), C.grey, 'left', 0, 'tsub' + i)); ctx.restore();
  }
  ctx.restore();
  (sh.stamps || []).forEach((st, i) => stamp(t, st.t, 1460, 640 - i * 150, String(st.text).toUpperCase(), -.07, st.tone === 'down' ? C.down : st.tone === 'up' ? C.up : C.lemon, st.tone === 'down' || st.tone === 'up' ? C.snow : C.ink, 52));
}
function shotSting(t) {
  studioBg(t);
  const u = t - SHOW.sting;
  [[.04, .3, 22, -60], [.1, .36, 8, 40]].forEach(([a, b, h, dy]) => { const k = seg(u, a, b); if (k <= 0 || k >= 1) return;
    ctx.save(); ctx.translate(960, 470 + dy); ctx.rotate(-.14); ctx.fillStyle = C.lemon; ctx.fillRect(lerp(-1900, 1900, eio(k)) - 700, -h / 2, 1400, h); ctx.restore(); });
}
function stingLogo(t) {
  const u = t - SHOW.sting; if (u < 0 || u > 1.6) return;
  const k = seg(u, .16, .42), fly = eio(seg(u, 1.12, 1.5));
  const shk = u > .42 && u < .7 ? Math.sin(u * 90) * 14 * (1 - seg(u, .42, .7)) : 0;
  const cx = lerp(960, BUG.x, fly) + shk, cy = lerp(450, BUG.y, fly), s = lerp(back(k, 2.2), BUG.s, fly);
  if (k > 0) plate(cx, cy, s, seg(u, .85, 1.12) || -1, seg(u, .3, .75));
  const r = seg(u, .42, .8); if (r > 0 && r < 1) { ctx.strokeStyle = `rgba(242,207,29,${1 - r})`; ctx.lineWidth = 6 * (1 - r) + 1; ctx.beginPath(); ctx.ellipse(960, 450, 300 + r * 700, 120 + r * 300, 0, 0, Math.PI * 2); ctx.stroke(); }
  const wa = seg(u, .5, .8), wo = 1 - seg(u, 1.05, 1.18);
  if (wa > 0 && wo > 0) { ctx.save(); ctx.globalAlpha = wo; ctx.beginPath(); ctx.rect(960 - 560 * eo(wa), 560, 1120 * eo(wa), 170); ctx.clip();
    wordmark(960, 645, 76, 'center'); text(`MARKET WRAP · ${SHOW.date_label} · 5 PM`, 960, 698, F.mono(22), C.gold, 'center', 3); ctx.restore(); }
}
function rundown(sh, t, close) {
  studioBg(t);
  const A0 = sh.t0 - .2, m = (a, b) => close ? 1 : eo(seg(t, A0 + a, A0 + b));
  ctx.save(); ctx.translate(0, 40);
  const x = 120, tabTxt = close ? 'RECAP · TICKED OFF' : "TODAY'S RUNDOWN", tabW = 40 + tw(tabTxt, F.b8(36), 3), ta = m(0, .25);
  ctx.fillStyle = C.lemon; ctx.fillRect(x, 170, tabW * ta, 54); if (ta > .9) text(tabTxt, x + 20, 210, F.b8(36), C.ink, 'left', 3, 'rtab');
  const r = (y, h, k, fn) => { if (k <= 0) return; ctx.save(); ctx.beginPath(); ctx.rect(0, y - h, 760, h + 24); ctx.clip(); ctx.translate(0, (1 - k) * (h + 24)); fn(); ctx.restore(); };
  r(410, 200, m(.3, .6), () => text(SHOW.day, x - 6, 410, F.b8(240), C.white, 'left', 2, 'rdate'));
  r(500, 90, m(.45, .75), () => text(SHOW.mon_year, x, 500, F.b8(96), C.acc, 'left', 4, 'rmon'));
  ctx.globalAlpha = m(.7, 1.0); text(`${SHOW.weekday.toUpperCase()} · MARKET WRAP`, x, 552, F.mono(22), C.gold, 'left', 3, 'rwk'); ctx.globalAlpha = 1;
  r(640, 70, m(.8, 1.1), () => text(`${SHOW.rundown.length} STORIES`, x, 640, F.b8(72), C.white, 'left', 3, 'rtt'));
  const X0 = 760, RW = 1060, RH = 112;
  SHOW.rundown.forEach((row, i) => {
    const a = close ? 0 : A0 + 1.2 + i * .35, y = 130 + i * 128, k = close ? 1 : seg(t, a, a + .3); if (k <= 0) return;
    const sy = close ? 1 : back(k, 2.0);
    ctx.save(); ctx.translate(0, y); ctx.scale(1, Math.max(.02, sy)); ctx.translate(0, -y);
    ctx.fillStyle = 'rgba(20,30,50,.10)'; ctx.fillRect(X0 + 10, y + 10, RW, RH); ctx.fillStyle = C.ink2; ctx.fillRect(X0, y, RW, RH); ctx.fillStyle = C.lemon; ctx.fillRect(X0, y, 130, RH);
    text(String(i + 1).padStart(2, '0'), X0 + 65, y + 86, F.b8(80), C.ink, 'center');
    text(String(row.title).toUpperCase(), X0 + 160, y + 56, F.b8(50), C.white, 'left', 2, 'row' + i);
    text(String(row.sub || ''), X0 + 162, y + 92, F.p5(24), C.gold, 'left', 0, 'rows' + i);
    text(String(row.tag || '').toUpperCase(), X0 + RW - 26, y + 92, F.mono(16), C.grey2, 'right', 2);
    if (close) { const ck = seg(t, sh.t0 + .5 + i * .45, sh.t0 + .72 + i * .45); if (ck > 0) { const s = back(ck, 2.6); ctx.save(); ctx.translate(X0 + RW - 70, y + 42); ctx.scale(s, s);
      ctx.fillStyle = C.lemon; ctx.beginPath(); ctx.arc(0, 0, 28, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = C.ink; ctx.lineWidth = 7; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      ctx.beginPath(); ctx.moveTo(-12, 1); ctx.lineTo(-3, 10); ctx.lineTo(14, -9); ctx.stroke(); ctx.restore(); } }
    ctx.restore();
  });
  ctx.restore();
}
function shotDisc(sh, t) {
  studioBg(t, .06); const a = sh.t0 + .2;
  ctx.save(); ctx.translate(0, 40); card(180, 170, 1560, 560);
  text('IMPORTANT', 230, 250, F.mono(24), C.gold, 'left', 3, 'dsc0');
  ['For educational purposes only.', 'Not investment advice.', 'I am not a SEBI-registered advisor.', 'Do your own research or consult a', 'SEBI-registered investment adviser.']
    .forEach((s, i) => { ctx.save(); ctx.globalAlpha = eo(seg(t, a - .1 + i * .15, a + .2 + i * .15)); text(s, 230, 340 + i * 76, F.p7(48), i < 2 ? C.white : C.grey, 'left', 0, 'dsc' + (i + 1)); ctx.restore(); });
  ctx.restore();
}
let MASCOT = null;
function shotEnd(sh, t) {
  const a = sh.t0;
  const g = ctx.createLinearGradient(0, 0, W, H); g.addColorStop(0, '#F7F9FD'); g.addColorStop(1, '#E6ECF6'); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
  ctx.fillStyle = C.lemon; ctx.beginPath(); ctx.moveTo(1240, 0); ctx.lineTo(1270, 0); ctx.lineTo(1130, H); ctx.lineTo(1100, H); ctx.fill();
  const m = (x, y) => eo(seg(t, a + x, a + y));
  ctx.globalAlpha = m(.1, .3); text(`STICKBIZ BRIEF · MARKET WRAP · ${SHOW.date_label}`, 150, 170, F.mono(24), C.gold, 'left', 3, 'en0'); ctx.globalAlpha = 1;
  const q = seg(t, a + .1, a + .45);
  if (q > 0) { ctx.save(); ctx.translate(150, 230); ctx.scale(1, back(q, 1.8)); ctx.fillStyle = C.lemon; ctx.fillRect(0, 0, 900, 280);
    text('YOUR TURN', 40, 66, F.b8(48), C.ink, 'left', 3, 'q0'); wrapText(SHOW.ask, F.p7(40), 820).slice(0, 3).forEach((s, i) => text(s, 40, 136 + i * 54, F.p7(40), C.ink, 'left', 0, 'q' + (i + 1))); ctx.restore(); }
  const sb = seg(t, sh.follow_t - .1, sh.follow_t + .2);
  if (sb > 0) { const pulse = 1 + .03 * Math.sin((t - sh.follow_t) * 6); ctx.save(); ctx.translate(150, 590); ctx.scale(back(sb, 2) * pulse, back(sb, 2) * pulse);
    ctx.fillStyle = '#E62117'; ctx.beginPath(); ctx.roundRect(0, 0, 420, 100, 14); ctx.fill(); text('SUBSCRIBE', 210, 70, F.b8(64), C.snow, 'center', 4, 'sub'); ctx.restore();
    ctx.globalAlpha = sb; text('Market wrap · Mon–Fri · 5 PM', 150, 760, F.p6(38), C.paper, 'left', 0, 'sch'); ctx.globalAlpha = 1; }
  ctx.globalAlpha = m(.2, .6); plate(1560, 210, .62, seg(t, a + .8, a + 1.2) || -1, seg(t, a + .2, a + .7)); wordmark(1560, 340, 48, 'center'); ctx.globalAlpha = 1;
  if (MASCOT) { const mk = eo(seg(t, a + .4, a + .9)), h = 560, w = MASCOT.width * h / MASCOT.height; ctx.save(); ctx.globalAlpha = mk; ctx.drawImage(MASCOT, 1560 - w / 2, 420 + (1 - mk) * 80 + Math.sin(t * 2) * 4, w, h); ctx.restore(); }
  ctx.globalAlpha = m(.5, .8); ctx.fillStyle = C.line; ctx.fillRect(150, 900, 900, 1);
  text(('Not investment advice · Sources: ' + SHOW.sources).slice(0, 110), 150, 940, F.p5(20), C.grey, 'left', 0); TX.push({ id: 'fine', text: 'fine', x0: 150, y0: 920, x1: 1100, y1: 950, pass: true });
  text('Voice: ElevenLabs · Fonts: Bebas Neue, Poppins, Space Mono (OFL)', 150, 972, F.p5(20), C.grey, 'left', 0);
  ctx.globalAlpha = 1;
  if (t > DUR - .8) { ctx.fillStyle = `rgba(0,0,0,${seg(t, DUR - .8, DUR - .1)})`; ctx.fillRect(0, 0, W, H); }
}
function drawShot(sh, t) {
  if (sh.kind === 'sting') { shotSting(t); return; }
  if (sh.kind === 'rundown') { rundown(sh, t, false); return; }
  if (sh.kind === 'recap') { rundown(sh, t, true); return; }
  if (sh.kind === 'disc') { shotDisc(sh, t); return; }
  if (sh.kind === 'end') { shotEnd(sh, t); return; }
  drawGraphic(sh, t);
}
function layer(sh, t) { CUR = sh; drawShot(sh, t); if (sh.kind === 'graphic') { cornerTag(sh); source(sh); strap(sh); } }
function scene(t) {
  const S = SHOW.shots; let i = S.findIndex(s => t >= s.t0 && t < s.t1); if (i < 0) i = S.length - 1;
  const sh = S[i], nx = S[i + 1];
  if (sh.kind === 'sting') { layer(sh, t); stingLogo(t); return; }
  if (nx && (nx.wipe || nx.kind === 'sting') && t > nx.t0 - .3) {
    const a = nx.t0 - .3, b = nx.t0, bx = lerp(-140, W + 140, eio(seg(t, a, b)));
    const n0 = TX.length; layer(nx, t); const NEW = TX.splice(n0);
    ctx.save(); ctx.beginPath(); ctx.rect(bx, 0, W, H); ctx.clip(); layer(sh, t); ctx.restore();
    const OLD = TX.splice(n0); TX.push(...(seg(t, a, b) < .5 ? OLD : NEW)); wipeBand(bx); return;
  }
  layer(sh, t);
}
// Owner, 20 Dec 2026: a SUBSCRIBE / COMMENT crawl along the bottom edge for the whole video (after the sting, until the end card)
function crawl(t) {
  const a = SHOW.sting + 1.6, b = SHOW.end_t - .2; if (t < a || t > b) return;
  const k = eo(seg(t, a, a + .5)) * (1 - eo(seg(t, b - .5, b))), y = 1080 - 46 * k;
  ctx.save(); ctx.fillStyle = 'rgba(18,20,23,.94)'; ctx.fillRect(0, y, W, 46); ctx.fillStyle = C.lemon; ctx.fillRect(0, y, W, 3);
  ctx.beginPath(); ctx.rect(300, y, W - 300, 46); ctx.clip();
  const msg = `SUBSCRIBE for the daily 5 PM market wrap     •     COMMENT: ${SHOW.ask}     •     Like & share with a friend who tracks the market     •     `;
  const wd = tw(msg, F.p6(24)); let x = 300 - ((t - a) * 110) % wd;
  for (; x < W; x += wd) text(msg, x, y + 31, F.p6(24), C.snow, 'left');
  ctx.restore();
  ctx.save(); ctx.fillStyle = '#E62117'; ctx.beginPath(); ctx.roundRect(14, y + 6, 270, 34, 8); ctx.fill();
  const pulse = .5 + .5 * Math.sin(t * 4); ctx.fillStyle = `rgba(255,255,255,${.12 * pulse})`; ctx.beginPath(); ctx.roundRect(14, y + 6, 270, 34, 8); ctx.fill();
  ctx.fillStyle = C.snow; ctx.beginPath(); ctx.moveTo(32, y + 14); ctx.lineTo(48, y + 23); ctx.lineTo(32, y + 32); ctx.fill();   // play triangle
  text('SUBSCRIBE · COMMENT', 58, y + 31, F.b8(28), C.snow, 'left', 2);
  TX.push({ id: 'crawl', text: 'crawl', x0: 0, y0: y, x1: W, y1: y + 46, pass: true });
  ctx.restore();
}
function render(t) { TX = []; ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.filter = 'none'; scene(t); bug(t); crawl(t); }
(async () => {
  const q = new URLSearchParams(location.search), showUrl = q.get('show') || '/run/wrap/show.json';
  SHOW = await fetch(showUrl).then(r => r.json()); DUR = SHOW.DUR;
  const photos = [...new Set(SHOW.shots.map(s => s.photo).filter(Boolean))];
  await Promise.all(photos.map(p => new Promise(ok => { const i = new Image(); i.onload = () => { IMG[p] = i; ok(); }; i.onerror = () => ok(); i.src = `/media/images/${p}.jpg`; })));
  MASCOT = await new Promise(ok => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = '/bot/wrap/mascot.png'; });
  await Promise.all([F.b8(40), F.p7(40), F.p6(40), F.p5(40), F.mono(40)].map(f => document.fonts.load(f, 'Aa₹')));
  window.DUR = DUR; window.EV = SHOW.ev; window.render = render; window.TEXTS = t => { render(t); return TX; };
  render(0); window.READY = true;
})();
