// Desktop window for the Video to Markdown app.
//
// It starts app.py on the server over SSH, forwards one local port to it, and shows the
// page that app.py serves. Nothing is converted on this computer. The server program and
// the tunnel live as long as this app: quitting stops both.
//
//     npm start
//
// The server is V2MD_HOST=user@host, else the first line of a file named "host" in the
// app's settings folder, else of .v2md-host at the top of the repository (git-ignored):
// the address is kept out of the repository. Login is by SSH key only (BatchMode): the
// app never asks for or stores a password.
'use strict';

const { app, BrowserWindow, Menu, dialog, nativeTheme, session } = require('electron');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const net = require('node:net');
const path = require('node:path');

const REMOTE_DIR = '~/agent-video-converter';
const FIRST_PORT = 8775;            // 8765 is left to tools/open_app.sh, so both can run
const PORT_TRIES = 10;
const START_LIMIT_MS = 40_000;
const WEB = { contextIsolation: true, nodeIntegration: false, sandbox: true };

let win = null;
let ssh = null;                     // the running ssh process, once the page answers
let origin = null;                  // http://127.0.0.1:PORT while the server is up
let starting = false;
let asking = false;
let quitting = false;
let HOST = null;                    // user@host, or an alias from ~/.ssh/config
let server = '';

function findHost() {
  const valid = (s) => /^[A-Za-z0-9._-]+(@[A-Za-z0-9._-]+)?$/.test(s);
  if (process.env.V2MD_HOST) return valid(process.env.V2MD_HOST.trim()) ? process.env.V2MD_HOST.trim() : null;
  for (const file of [path.join(app.getPath('userData'), 'host'), path.join(__dirname, '..', '.v2md-host')]) {
    try {
      const line = fs.readFileSync(file, 'utf8').split('\n')[0].trim();
      if (valid(line)) return line;
    } catch { /* no such file */ }
  }
  return null;
}

async function noHost() {
  const file = path.join(app.getPath('userData'), 'host');
  await status('No server is set for the converter.', false);
  const { response } = await dialog.showMessageBox(win, {
    type: 'info', message: 'Which server should run the converter?',
    detail: `Write user@host on the first line of\n${file}\nor start the app with V2MD_HOST=user@host. `
      + `The server needs the repository in ${REMOTE_DIR}, with its .venv, and SSH key login.`,
    buttons: ['Try Again', 'Quit'], defaultId: 0, cancelId: 1,
  });
  if (response === 0) start();
  else leave();
}
const ours = (url) => { try { return origin !== null && new URL(url).origin === origin; } catch { return false; } };

function status(text, busy) {
  return win.loadFile(path.join(__dirname, 'status.html'), { query: { text, busy: busy ? '1' : '' } })
    .catch(() => {});               // a later load replaced this one
}

function portFree(port) {
  return new Promise((resolve) => {
    const probe = net.createServer();
    probe.once('error', () => resolve(false));
    probe.listen(port, '127.0.0.1', () => probe.close(() => resolve(true)));
  });
}

// Start app.py on the server with local PORT forwarded to the same port there.
// Resolves { ok: true, child } once the page answers, or { ok: false, output }.
function launch(port) {
  return new Promise((resolve) => {
    let output = '', settled = false, timer = null;
    const child = spawn('/usr/bin/ssh', [
      '-tt', '-o', 'BatchMode=yes', '-o', 'ExitOnForwardFailure=yes', '-o', 'ServerAliveInterval=30',
      '-o', 'ConnectTimeout=15', '-L', `127.0.0.1:${port}:127.0.0.1:${port}`, '--', HOST,
      `cd ${REMOTE_DIR} && PATH=$HOME/.local/bin:$PATH exec .venv/bin/python app.py --port ${port}`,
    ], { stdio: ['pipe', 'pipe', 'pipe'] });
    const settle = (result) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      clearTimeout(limit);
      resolve(result);
    };
    const keep = (chunk) => { output = (output + chunk).slice(-4000); };
    child.stdout.on('data', keep);
    child.stderr.on('data', keep);
    child.on('error', (err) => settle({ ok: false, output: err.message }));
    child.on('exit', () => {
      if (ssh === child) lost(output);
      settle({ ok: false, output });
    });
    const limit = setTimeout(() => {
      child.kill();
      settle({ ok: false, output: output || `No answer from ${server} in ${START_LIMIT_MS / 1000} seconds.` });
    }, START_LIMIT_MS);
    // Ready means the app.py started here says it is listening and answers as itself:
    // on a shared server the port could belong to someone else's program.
    const listening = new RegExp(`v2md app \\S+ open http://localhost:${port}\\b`);
    const ask = async () => {
      try {
        if (!listening.test(output)) throw new Error('not started yet');
        const reply = await fetch(`http://127.0.0.1:${port}/api/busy`, { signal: AbortSignal.timeout(1500) });
        if (!reply.ok || typeof (await reply.json()).active !== 'number') throw new Error('not the app');
        output = '';                // from here on, only what a later failure prints
        settle({ ok: true, child });
      } catch {
        if (!settled) timer = setTimeout(ask, 300);
      }
    };
    ask();
  });
}

// What ssh and app.py printed, without the tunnel's own noise while app.py was starting.
const lines = (output) => output.split(/\r?\n/).filter((line) => line.trim() && !/^channel \d+: open failed/.test(line));

function explain(output) {
  const text = lines(output).join('\n');
  if (/Permission denied/i.test(text)) return `${server} refused the SSH key. This app never asks for a password: set up key login for ${HOST} first.`;
  if (/Host key verification failed/i.test(text)) return `${server} is not a known host yet. Connect once from Terminal with "ssh ${HOST}", then try again.`;
  if (/Could not resolve|timed out|No route to host|Connection refused|Network is unreachable/i.test(text)) return `${server} could not be reached. Check the network or VPN.`;
  if (/No such file or directory/i.test(text)) return `The converter is not installed in ${REMOTE_DIR} on ${server}.`;
  return 'The server did not start the converter.';
}

async function start(hash = '') {
  if (starting || quitting) return;
  HOST = findHost();
  if (!HOST) return noHost();
  server = HOST.split('@').pop();
  starting = true;
  await status(`Starting the converter on ${server}`, true);
  let output = `No free port from ${FIRST_PORT} to ${FIRST_PORT + PORT_TRIES - 1}.`;
  for (let port = FIRST_PORT; port < FIRST_PORT + PORT_TRIES; port++) {
    if (!(await portFree(port))) continue;
    const result = await launch(port);
    if (quitting) {
      if (result.ok) result.child.kill();
      return;
    }
    if (result.ok) {
      ssh = result.child;
      origin = `http://127.0.0.1:${port}`;
      starting = false;
      win.loadURL(`${origin}/${hash}`).catch(() => {});
      return;
    }
    output = result.output;
    if (!/Address already in use/i.test(output)) break;   // only a taken port is worth another try
  }
  starting = false;
  stopped('The converter could not be started', explain(output), output, hash);
}

// The ssh process ended while the page was in use.
function lost(output) {
  const hash = win ? new URL(win.webContents.getURL()).hash : '';
  ssh = null;
  origin = null;
  if (!quitting) {
    stopped(`The connection to ${server} stopped`,
      'The converter on the server stops with it. A conversion that was running may be unfinished; finished ones are kept.',
      output, hash);
  }
}

async function stopped(message, detail, output, hash) {
  await status(`${message}. ${detail}`, false);
  const tail = lines(output).slice(-6).join('\n');
  const { response } = await dialog.showMessageBox(win, {
    type: 'error', message, detail: tail ? `${detail}\n\n${tail}` : detail,
    buttons: ['Try Again', 'Quit'], defaultId: 0, cancelId: 1,
  });
  if (response === 0) start(hash);
  else leave();
}

async function activeJobs() {
  if (!origin) return 0;
  try {
    const reply = await fetch(`${origin}/api/busy`, { signal: AbortSignal.timeout(1500) });
    return reply.ok ? Number((await reply.json()).active) || 0 : 0;
  } catch {
    return 0;
  }
}

// Closing the window stops app.py on the server, so say what would be lost first.
async function askToLeave() {
  if (asking) return;
  asking = true;
  const active = await activeJobs();
  if (active > 0) {
    const { response } = await dialog.showMessageBox(win, {
      type: 'warning',
      message: active === 1 ? 'A conversion is still running' : `${active} conversions are still running or waiting`,
      detail: 'Quitting stops the converter on the server, and unfinished work is lost. Finished conversions are kept.',
      buttons: ['Keep Running', 'Quit'], defaultId: 0, cancelId: 0,
    });
    if (response === 0) {
      asking = false;
      return;
    }
  }
  leave();
}

function leave() {
  quitting = true;
  app.quit();
}

function createWindow() {
  win = new BrowserWindow({
    width: 980, height: 860, minWidth: 420, minHeight: 480, title: 'Video to Markdown',
    backgroundColor: nativeTheme.shouldUseDarkColors ? '#101416' : '#f3f5f6', webPreferences: WEB,
  });
  win.on('close', (event) => {
    if (quitting) return;
    event.preventDefault();
    askToLeave();
  });
  win.on('closed', () => { win = null; });
}

// Every page stays on the app's own address; a frame opens in a window of its own.
app.on('web-contents-created', (_event, contents) => {
  const stay = (event, url) => { if (!ours(url)) event.preventDefault(); };
  contents.on('will-navigate', stay);
  contents.on('will-redirect', stay);
  contents.setWindowOpenHandler(({ url }) => (ours(url)
    ? { action: 'allow', overrideBrowserWindowOptions: { width: 960, height: 640, webPreferences: WEB } }
    : { action: 'deny' }));
});

app.on('window-all-closed', () => app.quit());
app.on('will-quit', () => { if (ssh) ssh.kill(); });

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on('second-instance', () => {
    if (!win) return;
    if (win.isMinimized()) win.restore();
    win.focus();
  });
  app.whenReady().then(() => {
    Menu.setApplicationMenu(Menu.buildFromTemplate([
      { role: 'appMenu' }, { role: 'editMenu' }, { role: 'viewMenu' }, { role: 'windowMenu' },
    ]));
    // The page may copy text; nothing else (camera, location, notifications) is granted.
    const copying = (permission, url) => permission === 'clipboard-sanitized-write' && ours(url);
    session.defaultSession.setPermissionRequestHandler((contents, permission, allow) =>
      allow(copying(permission, contents.getURL())));
    session.defaultSession.setPermissionCheckHandler((_contents, permission, requester) =>
      copying(permission, requester));
    session.defaultSession.on('will-download', (_event, item) => {
      item.setSaveDialogOptions({ defaultPath: path.join(app.getPath('downloads'), item.getFilename()) });
    });
    createWindow();
    start();
  });
}
