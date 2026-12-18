// Renders the explainer's slides to 1920x1080 PNGs, with the numbers read from the
// stored result files. Run with the desktop app's Electron, from the repository root:
//
//     desktop/node_modules/.bin/electron docs/video/render.js
//
// Writes docs/video/build/slides/*.png and slides.json (each build's image and how long
// it stays on screen), and build/thumbnail.png (1280x720) for YouTube. Every number on the
// slides comes from bench/results-q2 (gemma4:e4b runs); claims written into the slide
// text are checked against those numbers here, and rendering stops if one no longer holds.
'use strict';

const { app, BrowserWindow } = require('electron');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.resolve(__dirname, '..', '..');
const HERE = __dirname;
const OUT = path.join(HERE, 'build', 'slides');
const ORDER = ['title', 'frames', 'file', 'how', 'settings', 'agent', 'saves', 'method',
  'r-glsc', 'r-unizor', 'r-tos', 'limits', 'short', 'credits'];

function run(name) {
  const d = JSON.parse(fs.readFileSync(path.join(ROOT, 'bench', 'results-q2', `${name}-gemma4e4b.json`), 'utf8'));
  return { frames: d.frames || 0, tokens: d.summary.prompt_tokens_first, right: d.summary.correct, n: d.summary.n };
}

function check(ok, claim) {
  if (!ok) throw new Error(`a slide says something the results no longer show: ${claim}`);
}

const pct = (part, whole) => `${Math.round((100 * part) / whole)}%`;
const fmt = (n) => n.toLocaleString('en-US');

function numbers() {
  const videos = {}, text = {};
  for (const [key, ref] of [['glsc', 'uni718'], ['unizor', 'uni622'], ['tos', 'uni734']]) {
    const r = { ref: run(`${key}-q2-${ref}`), app: run(`${key}-q2-thr60`), even: run(`${key}-q2-uni60`), none: run(`${key}-q2-none`) };
    videos[key] = {
      n: r.ref.n, runs: r,
      rows: [
        { label: 'One frame a second', sub: `${r.ref.frames} frames`, tokens: r.ref.tokens, right: r.ref.right },
        { label: "The app's default", sub: `${r.app.frames} frames, picked by change`, tokens: r.app.tokens, right: r.app.right, app: true },
        { label: 'Evenly spaced', sub: `${r.even.frames} frames`, tokens: r.even.tokens, right: r.even.right },
        { label: 'No frames', sub: 'the question alone', tokens: r.none.tokens, right: r.none.right },
      ],
    };
    text[key] = { share: pct(r.app.tokens, r.ref.tokens), ref: { tokens: fmt(r.ref.tokens) } };
  }
  const v = videos;
  // The frame-grid slide
  check(v.unizor.runs.ref.frames === 622 && v.unizor.runs.app.frames === 59, 'lecture: 622 frames at 1 fps, 59 kept');
  // Headlines and notes of the result slides
  check(v.glsc.runs.app.right >= v.glsc.runs.ref.right, 'screen recording: as many right answers');
  check(v.glsc.runs.app.right === 35 && v.glsc.runs.ref.right === 32, 'screen recording: 35 against 32');
  check(v.unizor.runs.app.right >= v.unizor.runs.ref.right, 'lecture: as many right answers');
  check(run('unizor-q2-thr20').right > v.unizor.runs.ref.right, 'lecture: did worse with 622 frames than with 20');
  check(v.tos.runs.app.right < v.tos.runs.ref.right && v.tos.runs.even.right < v.tos.runs.ref.right, 'film: fewer right answers');
  for (const k of ['glsc', 'unizor', 'tos']) {
    const share = v[k].runs.app.tokens / v[k].runs.ref.tokens;
    check(share > 0.07 && share < 0.11, `${k}: about a tenth of the tokens`);
  }
  check(v.glsc.runs.ref.right >= v.glsc.runs.none.right && v.tos.runs.app.right > v.tos.runs.none.right, 'frames beat no frames');
  const f150 = ['thr150', 'eq150', 'uni150'].map((r) => run(`tos-q2-${r}`));
  text.tos.f150 = { tokens: `about ${fmt(Math.round(Math.max(...f150.map((x) => x.tokens)) / 100) * 100)}`,
    range: `${Math.min(...f150.map((x) => x.right))} to ${Math.max(...f150.map((x) => x.right))}` };
  check(Math.max(...f150.map((x) => x.right)) < v.tos.runs.ref.right, 'film: even 150 frames fall short');
  // Where it falls short: stopping early on still video
  const early = run('glsc-q2-thr150'), full = run('glsc-q2-uni150');
  check(early.frames < 150 && early.right >= full.right, 'screen recording: 107 of 150 frames score as well');
  text.glsc.early = { frames: String(early.frames), saved: pct(full.tokens - early.tokens, full.tokens) };
  text.unizor.ref.tokens = fmt(v.unizor.runs.ref.tokens);
  return { videos, text, md: markdown() };
}

// The Markdown excerpt on the "file" slide: lines from the demo's own video.md.
function markdown() {
  const lines = fs.readFileSync(path.join(HERE, 'build', 'fuseschool.md'), 'utf8').split('\n');
  const find = (start) => lines.findIndex((l) => l.startsWith(start));
  const pick = [
    lines[0], '', find('- Duration:'), find('- Frames kept:'), find('- Converter:'), '',
    find('## Timeline'), '', find('| f0001'), find('| f0002'), find('| f0003'), find('| f0004'), '…',
    find('## Automatic captions'), '', find('**f0005**'), find('- 00:05.4'), '…',
    find('## Frames'), '', find('![f0001'), find('![f0002'),
  ].map((x) => (typeof x === 'number' ? (check(x >= 0, 'demo file has the excerpted lines'), lines[x]) : x));
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  return pick.map((l) => {
    const cut = l.length > 77 ? `${l.slice(0, 76)}…` : l;
    if (l === '…') return '<span class="dim">…</span>';
    return /^#/.test(l) ? `<span class="h">${esc(cut)}</span>` : esc(cut);
  }).join('\n');
}

async function shoot(win, slide, build, N) {
  await win.loadFile(path.join(HERE, 'slides.html'), { query: { slide, build: String(build) } });
  win.webContents.setZoomFactor(2);
  const info = await win.webContents.executeJavaScript(`fill(${JSON.stringify(N)})`);
  await win.webContents.executeJavaScript(`Promise.all([document.fonts.ready, ...[...document.images].map((i) => i.decode().catch(() => {}))])
    .then(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))))`);
  await new Promise((r) => setTimeout(r, 250));
  const image = (await win.webContents.capturePage()).resize({ width: 1920, height: 1080, quality: 'best' });
  return { image, info };
}

app.whenReady().then(async () => {
  try {
    const N = numbers();
    fs.mkdirSync(OUT, { recursive: true });
    const win = new BrowserWindow({ show: false, width: 3840, height: 2160, useContentSize: true,
      webPreferences: { offscreen: true, sandbox: true, contextIsolation: true } });
    const list = [];
    for (const slide of ORDER) {
      const builds = [];
      let total = 1;
      for (let b = 1; b <= total; b++) {
        const { image, info } = await shoot(win, slide, b, N);
        total = info.builds;
        const file = `${slide}-${b}.png`;
        fs.writeFileSync(path.join(OUT, file), image.toPNG());
        // reading time: about 3.6 words a second, at least 2.5 s, plus any extra the slide asks for
        let hold = Math.round(10 * (Math.max(2.5, 1.2 + info.words / 3.6) + info.hold)) / 10;
        if (info.cap) hold = Math.min(hold, info.cap);      // credits need not be read word by word
        builds.push({ file, hold, words: info.words });
      }
      list.push({ slide, builds });
      console.log(`${slide}: ${builds.map((b) => `${b.hold}s`).join(' + ')}`);
    }
    fs.writeFileSync(path.join(OUT, 'slides.json'), JSON.stringify(list, null, 1));
    const { image } = await shoot(win, 'thumb', 1, N);
    fs.writeFileSync(path.join(HERE, 'build', 'thumbnail.png'), image.resize({ width: 1280, height: 720, quality: 'best' }).toPNG());
    fs.writeFileSync(path.join(HERE, 'build', 'numbers.json'), JSON.stringify({ videos: N.videos, text: N.text }, null, 1));
    console.log('done');
    app.exit(0);
  } catch (e) {
    console.error(e.stack || e.message);
    app.exit(1);
  }
});
