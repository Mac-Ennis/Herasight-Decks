#!/usr/bin/env node
/* Herasight deck render check.
   Usage: node render_check.js ROOT [--assets assets.json] [--only id,id] [--no-shots]
   ROOT is the folder deck.py build wrote (it holds project/). Renders every slide at 1920x1080 and reports:
     OVER     content runs past the footer rule (y > 930) or off the canvas
     WIDE     an element sticks out past the right margin
     ORPHAN   a paragraph or headline ends in a single short word on its own line
     SMALL    visible text under 24px
     CLIP     text is cut off inside its box
   Writes ROOT/shots/<n>-<id>.png and ROOT/shots/contact-<k>.png (12 slides per sheet).
   Icons and shapes from the Slides runtime are drawn as plain stand-ins here; they render properly once published. */
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const args = process.argv.slice(2);
const ROOT = path.resolve(args[0] || '.');
const opt = (k) => { const i = args.indexOf(k); return i > -1 ? args[i + 1] : null; };
const BRAND = path.join(__dirname, '..', 'assets', 'brand');
const P = path.join(ROOT, 'project');
const deck = JSON.parse(fs.readFileSync(path.join(P, 'deck.json'), 'utf8'));
const css = fs.readFileSync(path.join(P, 'deck.css'), 'utf8');
const AP = opt('--assets') || path.join(ROOT, 'assets.json');
const assets = fs.existsSync(AP) ? JSON.parse(fs.readFileSync(AP, 'utf8')) : {};
const only = opt('--only') ? opt('--only').split(',') : null;
const shots = !args.includes('--no-shots');
const dataUri = (f) => 'data:image/' + (f.endsWith('.png') ? 'png' : 'jpeg') + ';base64,' + fs.readFileSync(f).toString('base64');
const map = {};
const brand = { logo_navy: 'logo-navy.png', logo_white: 'logo-white.png', qr: 'qr-booking.png' };
const ph = (k) => '/_blob/' + k.toUpperCase().replace(/[^A-Z0-9]/g, '');
for (const [k, f] of Object.entries(brand)) { map[ph(k)] = dataUri(path.join(BRAND, f)); }
for (const [k, v] of Object.entries(assets)) {
  if (!v || typeof v !== 'object' || !v.file || !fs.existsSync(v.file)) continue;
  map[ph(k)] = dataUri(v.file); if (v.url) map[v.url] = dataUri(v.file);
}

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const out = []; const pngs = []; let problems = 0;
  let n = 0;
  for (const id of deck.order) {
    n++;
    if (only && !only.includes(id)) continue;
    let h = fs.readFileSync(path.join(P, 'slides', id + '.html'), 'utf8').replace(/<aside>[\s\S]*<\/aside>/, '');
    h = h.replace(/src="(\/_blob\/[^"]+)"/g, (m, u) => 'src="' + (map[u] || '') + '"');
    h = h.replace(/ hidden>/, '>');
    const page = `<html><head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;1,400&family=Google+Sans+Flex:wght@300..700&display=swap">
<style>*{margin:0}body{background:#fff}section{width:1920px;height:1080px;position:relative;overflow:hidden}img[src='']{background:#C9D0D4}
x-icon{display:block;width:36px;height:36px;border:3px solid currentColor;border-radius:50%;box-sizing:border-box}
x-shape{display:block;width:44px;height:6px;background:#3F6FA8}
${css}
.rise,.fadein{animation:none!important;opacity:1!important;transform:none!important}.fragment{opacity:1!important}</style></head><body>${h}</body></html>`;
    await p.setContent(page, { waitUntil: 'networkidle' }).catch(() => {});
    await p.evaluate(() => document.fonts.ready);
    const r = await p.evaluate(() => {
      const s = document.querySelector('section'); const flags = []; let mx = 0;
      const skip = (e) => e.closest('.ft') || e.closest('.foot') || e.closest('.legal') || e.closest('.motif') || e.closest('.secnum') || e.closest('.tracker') || e.closest('.coverfoot') || (e.closest('svg') && e.tagName !== 'svg');
      const name = (e) => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '');
      const isClose = !!s.querySelector('.legal'); const isBare = s.classList.contains('cover') || s.classList.contains('divider') || s.classList.contains('statement') || s.classList.contains('quote') || isClose;
      s.querySelectorAll('*').forEach((e) => {
        const b = e.getBoundingClientRect(); if (!b.width || !b.height) return;
        if (b.right > 1921 || b.bottom > 1081 || b.left < -1) { if (!e.closest('.motif') && !e.closest('.secnum')) flags.push('OVER   ' + name(e) + ' leaves the canvas'); return; }
        if (skip(e)) return;
        const cs0 = getComputedStyle(e); const boxy = cs0.backgroundColor !== 'rgba(0, 0, 0, 0)' || parseFloat(cs0.borderBottomWidth) > 0;
        const leaf = !e.children.length || e.tagName === 'svg' || e.tagName === 'IMG';
        if ((leaf || boxy) && b.bottom > mx) mx = b.bottom;
        if (b.right > 1794 && !isBare) flags.push('WIDE   ' + name(e) + ' right edge ' + Math.round(b.right));
      });
      if (!isBare && mx > 930) flags.push('OVER   content bottom at ' + Math.round(mx) + ' (footer rule is at 948; keep above 930)');
      const lg = s.querySelector('.legal');
      if (lg) { const lt = lg.getBoundingClientRect().top; let m2 = 0; s.querySelectorAll('.row *').forEach((e) => { const b = e.getBoundingClientRect(); if (b.bottom > m2) m2 = b.bottom; }); if (m2 > lt - 16) flags.push('OVER   close content meets the legal line'); }
      s.querySelectorAll('p,h1,h2,h3,td,th').forEach((e) => {
        if (e.closest('svg')) return;
        const cs = getComputedStyle(e); const fs = parseFloat(cs.fontSize);
        const own = Array.from(e.childNodes).some((c) => c.nodeType === 3 && c.textContent.trim());
        if (own && fs < 23.5) flags.push('SMALL  ' + name(e) + ' at ' + fs + 'px: "' + e.textContent.trim().slice(0, 40) + '"');
        if (e.scrollWidth > e.clientWidth + 2 && cs.overflow !== 'visible') flags.push('CLIP   ' + name(e) + ': "' + e.textContent.trim().slice(0, 40) + '"');
        if (!own || e.tagName === 'TD' || e.tagName === 'TH') return;
        const rg = document.createRange(); rg.selectNodeContents(e);
        const rects = Array.from(rg.getClientRects()).filter((x) => x.width > 1);
        const lines = []; rects.forEach((x) => { const l = lines.find((y) => Math.abs(y.top - x.top) < fs * 0.5); if (l) { l.left = Math.min(l.left, x.left); l.right = Math.max(l.right, x.right); } else lines.push({ top: x.top, left: x.left, right: x.right }); });
        if (lines.length >= 2) {
          lines.sort((a, c) => a.top - c.top); const last = lines[lines.length - 1]; const widest = Math.max(...lines.map((l) => l.right - l.left));
          const words = e.innerText.trim().split(/\n/).pop().trim().split(/\s+/);
          if (last.right - last.left < Math.min(widest * 0.22, fs * 5.2) && !/<br>\s*[^<]{1,14}$/.test(e.innerHTML.trim())) flags.push('ORPHAN ' + name(e) + ': "…' + words.slice(-3).join(' ') + '"');
        }
      });
      return { mx: Math.round(mx), flags: Array.from(new Set(flags)).slice(0, 8) };
    });
    problems += r.flags.length;
    out.push(String(n).padStart(3) + '  ' + id.padEnd(22) + (r.flags.length ? '' : 'ok') + r.flags.map((f) => '\n       ' + f).join(''));
    if (shots) { fs.mkdirSync(path.join(ROOT, 'shots'), { recursive: true }); const f = path.join(ROOT, 'shots', String(n).padStart(2, '0') + '-' + id + '.png'); await p.screenshot({ path: f }); pngs.push([n, id, f]); }
  }
  if (shots && pngs.length) {
    const per = 12;
    for (let i = 0; i < pngs.length; i += per) {
      const cells = pngs.slice(i, i + per).map(([n, id, f]) => `<div><img src="${dataUri(f)}"><p>${n} · ${id}</p></div>`).join('');
      await p.setViewportSize({ width: 1960, height: Math.ceil(Math.min(per, pngs.length - i) / 3) * 392 + 20 });
      await p.setContent(`<style>body{margin:10px;display:grid;grid-template-columns:repeat(3,640px);gap:10px;background:#888;font:16px Arial}img{width:640px;height:360px;display:block}p{margin:2px 0;color:#fff}</style>${cells}`);
      await p.screenshot({ path: path.join(ROOT, 'shots', 'contact-' + (i / per + 1) + '.png') });
    }
  }
  console.log(out.join('\n'));
  console.log(`\n${problems} things to look at across ${out.length} slides.` + (shots ? ` Screenshots: ${path.join(ROOT, 'shots')}` : ''));
  await b.close();
})();
