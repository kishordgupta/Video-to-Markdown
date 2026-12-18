// Records the app demo for the explainer video from the desktop app's page.
//
//     cd desktop && npx electron . --remote-debugging-port=9333 --disable-backgrounding-occluded-windows
//     node docs/video/capture.mjs 9333 docs/video/build/takes CLIP.mp4 [link|file ...]
//
// The page is shown at 1024x576 CSS pixels at 1.875x, so every frame is 1920x1080, and
// only the page is captured: no window frame, desktop or server address. A cursor,
// click rings and captions are drawn into the page for the recording only. Each take
// writes frames/NNNNNN.jpg, and take.json with each frame's time and named markers.
import { mkdirSync, writeFileSync, rmSync } from 'node:fs';
import path from 'node:path';

const [port, outDir, clip, ...wanted] = process.argv.slice(2);
const LINK = 'https://www.youtube.com/watch?v=TpHv-sGE_Dk';   // FuseSchool, "Pressure in liquids", CC BY
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const now = () => Date.now() / 1000;

async function connect() {
  const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const page = list.find((t) => t.type === 'page' && /^http:\/\/127\.0\.0\.1:87\d\d\//.test(t.url));
  if (!page) throw new Error('the app page is not open');
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((ok, bad) => { ws.onopen = ok; ws.onerror = () => bad(new Error('websocket')); });
  let next = 1;
  const waiting = new Map(), handlers = new Map();
  ws.onmessage = (m) => {
    const msg = JSON.parse(m.data);
    if (msg.id && waiting.has(msg.id)) {
      const { ok, bad } = waiting.get(msg.id);
      waiting.delete(msg.id);
      msg.error ? bad(new Error(msg.error.message)) : ok(msg.result);
    } else if (msg.method && handlers.has(msg.method)) handlers.get(msg.method)(msg.params);
  };
  const send = (method, params = {}) => new Promise((ok, bad) => {
    const id = next++;
    waiting.set(id, { ok, bad });
    ws.send(JSON.stringify({ id, method, params }));
  });
  const js = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  return { send, js, on: (event, fn) => handlers.set(event, fn), close: () => ws.close() };
}

// Drawn into the page: an arrow cursor that glides, a ring on each click, a caption bar
// at the bottom and a tag at the top right.
const OVERLAY = `(() => {
  document.querySelectorAll('#demo-style, #demo-cursor, #demo-caption, #demo-tag').forEach((e) => e.remove());
  const css = document.createElement('style');
  css.id = 'demo-style';
  css.textContent = \`
    #demo-cursor { position: fixed; left: 0; top: 0; width: 30px; height: 30px; z-index: 2147483647;
      pointer-events: none; will-change: transform; filter: drop-shadow(0 1px 2px rgba(0,0,0,.35)); }
    .demo-ring { position: fixed; width: 46px; height: 46px; margin: -23px 0 0 -23px; border-radius: 50%;
      border: 3px solid #0a6a55; pointer-events: none; z-index: 2147483646;
      animation: demo-ring .55s ease-out forwards; }
    @keyframes demo-ring { from { transform: scale(.4); opacity: 1; } to { transform: scale(1.25); opacity: 0; } }
    #demo-caption { position: fixed; left: 50%; bottom: 26px; transform: translateX(-50%); max-width: 1080px;
      padding: 13px 26px; border-radius: 12px; background: rgba(20,25,29,.93); color: #fff;
      font: 600 25px/1.35 system-ui, -apple-system, sans-serif; text-align: center; z-index: 2147483645;
      pointer-events: none; opacity: 0; transition: opacity .3s; text-wrap: balance; }
    .demo-badge { display: inline-block; margin-left: 12px; padding: 2px 10px; border-radius: 6px;
      background: #63c9ab; color: #08201a; font-size: 17px; letter-spacing: .04em; vertical-align: 3px; }
    #demo-tag { position: fixed; right: 26px; top: 22px; padding: 7px 15px; border-radius: 8px;
      background: #0a6a55; color: #fff; font: 700 19px system-ui, -apple-system, sans-serif;
      letter-spacing: .03em; z-index: 2147483645; pointer-events: none; opacity: 0; transition: opacity .3s; }\`;
  document.head.append(css);
  const cursor = document.createElement('div');
  cursor.id = 'demo-cursor';
  cursor.innerHTML = '<svg viewBox="0 0 30 30" width="30" height="30"><path d="M4 2 L4 24 L9.5 18.8 L13.2 27 L17 25.3 L13.4 17.3 L21 17.3 Z" fill="#111" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>';
  const caption = Object.assign(document.createElement('div'), { id: 'demo-caption' });
  const tag = Object.assign(document.createElement('div'), { id: 'demo-tag' });
  document.body.append(cursor, caption, tag);
  let x = 560, y = 450;
  const put = () => { cursor.style.transform = 'translate(' + (x - 4) + 'px,' + (y - 2) + 'px)'; };
  put();
  const ease = (t) => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  window.__demo = {
    move(tx, ty, ms) {
      const x0 = x, y0 = y, t0 = performance.now();
      return new Promise((done) => {
        const step = (t) => {
          const k = Math.min(1, (t - t0) / ms), e = ease(k);
          x = x0 + (tx - x0) * e; y = y0 + (ty - y0) * e; put();
          k < 1 ? requestAnimationFrame(step) : done(true);
        };
        requestAnimationFrame(step);
      });
    },
    ring() {
      const r = document.createElement('div');
      r.className = 'demo-ring'; r.style.left = x + 'px'; r.style.top = y + 'px';
      document.body.append(r); setTimeout(() => r.remove(), 700); return true;
    },
    caption(text, where, badge) {
      if (!text) { caption.style.opacity = 0; return true; }
      caption.style.top = where === 'top' ? '22px' : 'auto';
      caption.style.bottom = where === 'top' ? 'auto' : '26px';
      caption.textContent = text;
      if (badge) caption.append(Object.assign(document.createElement('span'), { className: 'demo-badge', textContent: badge }));
      caption.style.opacity = 1; return true;
    },
    tag(text) { if (text) tag.textContent = text; tag.style.opacity = text ? 1 : 0; return true; },
    scroll(top, ms) {
      const y0 = scrollY, t0 = performance.now();
      return new Promise((done) => {
        const step = (t) => {
          const k = Math.min(1, (t - t0) / ms);
          window.scrollTo(0, y0 + (top - y0) * ease(k));
          k < 1 ? requestAnimationFrame(step) : done(true);
        };
        requestAnimationFrame(step);
      });
    },
    scrollInside(sel, top, ms) {
      const el = document.querySelector(sel), y0 = el.scrollTop, t0 = performance.now();
      return new Promise((done) => {
        const step = (t) => {
          const k = Math.min(1, (t - t0) / ms);
          el.scrollTop = y0 + (top - y0) * ease(k);
          k < 1 ? requestAnimationFrame(step) : done(true);
        };
        requestAnimationFrame(step);
      });
    },
  };
  return true;
})()`;

async function record(name, script) {
  const dir = path.join(outDir, name);
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(path.join(dir, 'frames'), { recursive: true });
  const c = await connect();
  await c.send('Page.enable');
  await c.send('Emulation.setDeviceMetricsOverride', { width: 1024, height: 576, deviceScaleFactor: 1.875, mobile: false });
  await c.js(OVERLAY);
  const frames = [], markers = [];
  c.on('Page.screencastFrame', ({ data, metadata, sessionId }) => {
    const file = `frames/${String(frames.length).padStart(6, '0')}.jpg`;
    writeFileSync(path.join(dir, file), Buffer.from(data, 'base64'));
    frames.push({ file, t: metadata.timestamp });
    c.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
  });
  const mark = (label) => { markers.push({ label, t: now() }); console.log(`  ${name}: ${label}`); };
  const center = (sel) => c.js(`(() => { const r = document.querySelector(${JSON.stringify(sel)}).getBoundingClientRect(); return [Math.round(r.x + r.width / 2), Math.round(r.y + r.height / 2)]; })()`);
  const point = async (sel, ms = 700) => { const [x, y] = await center(sel); await c.js(`__demo.move(${x}, ${y}, ${ms})`); return [x, y]; };
  const click = async (sel, ms) => {
    const [x, y] = await point(sel, ms);
    await sleep(120);
    await c.js('__demo.ring()');
    for (const type of ['mousePressed', 'mouseReleased']) {
      await c.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 });
    }
  };
  const say = (text, where = 'bottom', badge = '') => c.js(`__demo.caption(${JSON.stringify(text || '')}, '${where}', ${JSON.stringify(badge)})`);
  const tag = (text) => c.js(`__demo.tag(${JSON.stringify(text || '')})`);
  const until = async (expr, limitMs) => {
    const end = Date.now() + limitMs;
    while (Date.now() < end) { if (await c.js(expr)) return true; await sleep(200); }
    throw new Error(`timed out waiting for ${expr}`);
  };
  await c.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 });
  await sleep(300);
  mark('start');
  try {
    await script({ c, mark, point, click, say, tag, until });
  } finally {
    await sleep(400);
    mark('end');
    await c.send('Page.stopScreencast');
    await sleep(300);
    writeFileSync(path.join(dir, 'take.json'), JSON.stringify({ name, size: [1920, 1080], frames, markers }, null, 1));
    console.log(`  ${name}: ${frames.length} frames over ${(markers.at(-1).t - markers[0].t).toFixed(1)} s`);
    c.close();
  }
}

// Put the page back to its first state: top of the page, nothing open, defaults set.
async function reset(c, describe) {
  await c.js(`(() => { history.replaceState(null, '', location.pathname); dispatchEvent(new HashChangeEvent('hashchange'));
    scrollTo(0, 0); document.getElementById('link').value = '';
    document.querySelector('#limits input[value="60"]').checked = true;
    document.getElementById('describe').checked = ${describe};
    localStorage.removeItem('v2md-recent'); drawRecents(); return true; })()`);
}

const takes = {
  async link({ c, mark, point, click, say, tag, until }) {
    await reset(c, true);                 // the app's default: descriptions on
    await sleep(1200);
    await say('Paste a YouTube link');
    await click('#link', 900);
    await sleep(350);
    await c.send('Input.insertText', { text: LINK });
    await sleep(1600);
    await say('Choose how many frames to keep: 20, 60 or 150');
    await point('#limits label:nth-child(2)', 800);
    await sleep(2300);
    await say('Frame descriptions by a local model are optional. Off here, to keep it quick');
    await click('#describe', 800);
    await sleep(2800);
    await say('Convert');
    await click('#go', 800);
    mark('convert');
    await sleep(600);
    await say('');
    await c.js(`__demo.scroll(document.getElementById('job').offsetTop - 24, 1000)`);
    await c.js('__demo.move(960, 300, 700)');
    await say('The server fetches the video, keeps the frames where the picture changes, and writes the timeline', 'top', 'SPED UP');
    await until(`!document.getElementById('result').hidden || !document.getElementById('job-error').hidden`, 300000);
    if (await c.js(`!document.getElementById('job-error').hidden`)) throw new Error(await c.js(`document.getElementById('job-error').textContent`));
    mark('done');
    await say('');
    await sleep(300);
    await say('Done: a Markdown file, and a ZIP with the frames it links to');
    await c.js(`__demo.scroll(document.getElementById('job').offsetTop - 24, 1200)`);
    await point('#get-md', 900);
    await sleep(3200);
    await say('The frames it kept, each with its time in the video');
    await c.js(`__demo.scroll(document.getElementById('sheet-title').offsetTop - 24, 1400)`);
    await c.js('__demo.move(930, 520, 700)');
    await sleep(3600);
    await say('And the Markdown file your agent reads: the timeline first');
    await c.js(`__demo.scroll(document.getElementById('md').offsetTop - 70, 1400)`);
    await sleep(3400);
    await say("YouTube's own captions go in a section of their own, marked as not deterministic");
    const top = await c.js(`(() => { const pre = document.getElementById('md'), node = pre.firstChild;
      const r = document.createRange(), i = node.data.indexOf('## Automatic captions');
      r.setStart(node, i); r.setEnd(node, i + 1);
      return Math.round(r.getBoundingClientRect().top - pre.getBoundingClientRect().top + pre.scrollTop - 10); })()`);
    await c.js(`__demo.scrollInside('#md', ${top}, 2600)`);
    await sleep(4200);
    await say('');
    await sleep(500);
  },
  async file({ c, mark, point, click, say, until }) {
    await reset(c, false);                // as the link take left it
    await sleep(1000);
    await say('Or choose a video file, or drop one onto the window');
    await point('#pick', 900);
    await sleep(500);
    await c.js('__demo.ring()');
    mark('choose');
    const { root } = await c.send('DOM.getDocument');
    const { nodeId } = await c.send('DOM.querySelector', { nodeId: root.nodeId, selector: '#file' });
    await c.send('DOM.setFileInputFiles', { nodeId, files: [path.resolve(clip)] });
    await c.js('__demo.move(930, 520, 900)');
    await until(`!document.getElementById('result').hidden || !document.getElementById('job-error').hidden`, 120000);
    if (await c.js(`!document.getElementById('job-error').hidden`)) throw new Error(await c.js(`document.getElementById('job-error').textContent`));
    mark('done');
    await say('A 43-second clip, done in a few seconds');
    await c.js(`__demo.scroll(document.getElementById('job').offsetTop - 24, 1200)`);
    await sleep(2400);
    await say('The app tells you how big the result is for a model, in tokens');
    await point('#facts', 900);
    await sleep(3800);
    await say('');
    await sleep(400);
  },
};

mkdirSync(outDir, { recursive: true });
for (const name of wanted.length ? wanted : Object.keys(takes)) {
  console.log(`take ${name}`);
  await record(name, takes[name]);
}
