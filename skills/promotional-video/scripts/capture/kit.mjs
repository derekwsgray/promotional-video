// Capture kit: attach to the capture browser, act like a person (drawn cursor, eased glides,
// visible clicks), wait for async UI to settle, and record the screen with ffmpeg.
//
// Configure with environment variables:
//   APP_URL       the page the capture browser opens          (default http://localhost:5173)
//   SCREEN_X/Y/W/H the monitor to record, from `xrandr --listmonitors` (default 0,0,3840,2160)
//   SCALE         device scale factor; 2 lays a 4K screen out at 1920x1080 CSS px (default 2)
//   CDP_PORT      the capture browser's debugging port         (default 9333)
//   ENCODER       h264_nvenc | libx264 | h264_videotoolbox      (default: nvenc if it works, else libx264)
//   SCREEN_DEVICE macOS only: the avfoundation index of the display to record, e.g. "1"
//                 (list them: ffmpeg -f avfoundation -list_devices true -i ""). macOS records one
//                 whole display, so SCREEN_X/Y are ignored there and SCREEN_W/H are that display's
//                 pixel size (Retina: physical pixels, e.g. 3024x1964). Untested on macOS.
import { chromium } from 'playwright-core';
import { spawn, spawnSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import path from 'node:path';

const env = process.env;
export const CONFIG = {
  appUrl: env.APP_URL ?? 'http://localhost:5173',
  screen: { x: Number(env.SCREEN_X ?? 0), y: Number(env.SCREEN_Y ?? 0), w: Number(env.SCREEN_W ?? 3840), h: Number(env.SCREEN_H ?? 2160) },
  scale: Number(env.SCALE ?? 2),
  profileDir: path.resolve('profile'),
  outDir: path.resolve('../capture-out'),
};
export const CDP_PORT = Number(env.CDP_PORT ?? 9333);

/** Attach to the running capture browser (start it with `node browser.mjs`). */
export async function launch() {
  let browser;
  try {
    browser = await chromium.connectOverCDP(`http://127.0.0.1:${CDP_PORT}`);
  } catch {
    throw new Error(`No capture browser on port ${CDP_PORT}. Start it first: node browser.mjs`);
  }
  const context = browser.contexts()[0];
  await context.addInitScript(cursorOverlay);
  const page = context.pages().find((p) => !p.url().startsWith('devtools:')) ?? (await context.newPage());
  await page.bringToFront();
  return { browser, context, page };
}

// A drawn arrow cursor with a click ripple: Playwright's mouse never moves the real pointer, so the
// recording hides the OS cursor and shows this one. Also hides dev-mode overlays; add the project's own.
function cursorOverlay() {
  const install = () => {
    if (document.getElementById('__promo-cursor')) return;
    const style = document.createElement('style');
    style.textContent = `
      #__vue-devtools-container__,.vue-devtools__anchor,nextjs-portal,#__next-build-watcher,
      #vite-error-overlay,[data-nextjs-toast]{display:none!important}
      #__promo-cursor{position:fixed;left:0;top:0;width:22px;height:22px;z-index:2147483647;pointer-events:none;
        transform:translate(-100px,-100px)}
      #__promo-cursor svg{filter:drop-shadow(0 1px 2px rgba(0,0,0,.45))}
      .__promo-ripple{position:fixed;z-index:2147483646;pointer-events:none;width:34px;height:34px;margin:-17px 0 0 -17px;
        border-radius:50%;border:3px solid rgba(214,40,96,.85);animation:__pr .45s ease-out forwards}
      @keyframes __pr{from{transform:scale(.3);opacity:1}to{transform:scale(1.4);opacity:0}}`;
    document.documentElement.appendChild(style);
    const c = document.createElement('div');
    c.id = '__promo-cursor';
    c.innerHTML =
      '<svg width="22" height="22" viewBox="0 0 22 22"><path d="M2 1 L2 18 L6.5 13.8 L9.6 20.5 L12.6 19.2 L9.6 12.6 L15.6 12.6 Z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    document.documentElement.appendChild(c);
  };
  const cursor = () => {
    if (!document.getElementById('__promo-cursor')) install();
    return document.getElementById('__promo-cursor');
  };
  addEventListener('mousemove', (e) => (cursor().style.transform = `translate(${e.clientX}px,${e.clientY}px)`), true);
  addEventListener('mousedown', (e) => {
    cursor();
    const r = document.createElement('div');
    r.className = '__promo-ripple';
    r.style.left = `${e.clientX}px`;
    r.style.top = `${e.clientY}px`;
    document.documentElement.appendChild(r);
    setTimeout(() => r.remove(), 500);
  }, true);
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', install);
  else install();
}

// --- Human-paced input -------------------------------------------------------------------------

let pointer = { x: 960, y: 540 };
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** Glide the cursor to a locator (or {x,y}) with ease-in-out, like a hand would. */
export async function glide(page, target, { ms = 650 } = {}) {
  let to = target;
  if (typeof target.boundingBox === 'function') {
    await target.scrollIntoViewIfNeeded();
    const b = await target.boundingBox();
    if (!b) throw new Error('glide: target not visible');
    to = { x: b.x + b.width / 2, y: b.y + b.height / 2 };
  }
  const from = { ...pointer };
  const steps = Math.max(12, Math.round(ms / 16));
  for (let i = 1; i <= steps; i++) {
    const t = i / steps;
    const e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
    await page.mouse.move(from.x + (to.x - from.x) * e, from.y + (to.y - from.y) * e);
    await sleep(ms / steps);
  }
  pointer = to;
}

export async function click(page, target, opts = {}) {
  await glide(page, target, opts);
  await sleep(opts.settle ?? 180);
  await page.mouse.down();
  await sleep(70);
  await page.mouse.up();
  await sleep(opts.after ?? 350);
}

export async function type(page, target, text, { delay = 55 } = {}) {
  await click(page, target);
  await target.pressSequentially(text, { delay });
}

/** Drop focus so tooltips and focus rings left by closed dialogs disappear. */
export const blur = (page) => page.evaluate(() => document.activeElement?.blur?.());

/** True while any of the busy-signal locators is visible. */
export async function busy(signals) {
  for (const s of signals) if (await s.first().isVisible().catch(() => false)) return true;
  return false;
}

/**
 * Wait until none of `signals` (locators for every busy state the UI shows: Stop buttons, "Thinking…",
 * spinners, progress text) has been visible for `quietMs`. If `approve` (a locator for an approval
 * button the app pauses on) becomes visible and enabled, `onApprove(locator)` is called and the wait goes on.
 */
export async function waitForIdle(page, signals, { timeout = 10 * 60_000, quietMs = 3000, approve, onApprove } = {}) {
  const end = Date.now() + timeout;
  await sleep(1500);
  let quietSince = Date.now();
  while (Date.now() < end) {
    if (approve && onApprove && (await approve.last().isVisible().catch(() => false)) && (await approve.last().isEnabled().catch(() => false))) {
      await onApprove(approve.last());
      quietSince = Date.now();
    } else if (await busy(signals)) quietSince = Date.now();
    else if (Date.now() - quietSince > quietMs) return;
    await sleep(250);
  }
  throw new Error('UI did not go idle');
}

// --- Recorder ----------------------------------------------------------------------------------

function pickEncoder() {
  if (env.ENCODER) return env.ENCODER;
  if (process.platform === 'darwin') return 'h264_videotoolbox';
  const probe = spawnSync('ffmpeg', ['-loglevel', 'error', '-f', 'lavfi', '-i', 'color=s=256x256:d=0.1', '-c:v', 'h264_nvenc', '-f', 'null', '-']);
  return probe.status === 0 ? 'h264_nvenc' : 'libx264';
}
const ENCODER = pickEncoder();
const ENCODER_ARGS = {
  h264_nvenc: ['-c:v', 'h264_nvenc', '-preset', 'p5', '-rc', 'vbr', '-cq', '17'],
  // -q:v (constant quality) needs Apple Silicon; Intel Macs get a fixed high bitrate.
  h264_videotoolbox: process.arch === 'arm64'
    ? ['-c:v', 'h264_videotoolbox', '-q:v', '70']
    : ['-c:v', 'h264_videotoolbox', '-b:v', '60M'],
  libx264: ['-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '16'],
};

export let activeRecording = null;

/** Record the capture monitor (60 fps). Returns { file, stop() }; stop() is safe to call twice. */
export function record(name, { drawMouse = false, fps = 60 } = {}) {
  mkdirSync(CONFIG.outDir, { recursive: true });
  const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
  const file = path.join(CONFIG.outDir, `${name}-${stamp}.mp4`);
  const { x, y, w, h } = CONFIG.screen;
  const input = process.platform === 'darwin'
    ? ['-f', 'avfoundation', '-capture_cursor', drawMouse ? '1' : '0', '-framerate', String(fps),
       '-pixel_format', 'uyvy422', '-i', `${env.SCREEN_DEVICE ?? '1'}:none`,
       // avfoundation gives the whole display: scale it to the configured size, no desktop offset.
       '-vf', `scale=${w}:${h}`]
    : ['-f', 'x11grab', '-draw_mouse', drawMouse ? '1' : '0', '-framerate', String(fps), '-video_size', `${w}x${h}`,
       '-i', `${env.DISPLAY ?? ':0'}.0+${x},${y}`];
  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', ...input, ...(ENCODER_ARGS[ENCODER] ?? ['-c:v', ENCODER]), '-pix_fmt', 'yuv420p', file],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  console.log(`● recording ${file} (${ENCODER})`);
  let stopped = false;
  return (activeRecording = {
    file,
    stop: () =>
      stopped ? Promise.resolve(file) : ((stopped = true), new Promise((resolve) => {
        ff.on('close', () => {
          console.log(`■ saved ${file}`);
          resolve(file);
        });
        ff.stdin.write('q');
      })),
  });
}
