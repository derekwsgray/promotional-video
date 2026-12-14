// Render an animated HTML page to video, frame by frame (deterministic: CSS animations are paused
// and seeked, so nothing depends on how fast the machine is).
//
//   node render.mjs <page.html[?query]> <out.mp4|out.mov> [--fps 30] [--scale 1] [--still 2.5]
//
// .mov renders with transparency (ProRes 4444) for overlays; .mp4 is opaque H.264.
// The page sets its length with <body data-duration="7">. --still <s> writes one PNG instead.
import { chromium } from 'playwright-core';
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const [pageArg, out, ...rest] = process.argv.slice(2);
const opt = (name, dflt) => {
  const i = rest.indexOf(`--${name}`);
  return i >= 0 ? Number(rest[i + 1]) : dflt;
};
const fps = opt('fps', 30);
const scale = opt('scale', 1);
const still = opt('still', NaN);
if (!pageArg || !out) {
  console.error('usage: node render.mjs <page.html[?query]> <out.mp4|out.mov|out.png> [--fps 30] [--scale 1] [--still s]');
  process.exit(1);
}
const alpha = out.endsWith('.mov') || out.endsWith('.png');
const [file, query = ''] = pageArg.split('?');
const url = `file://${path.resolve(file)}${query ? `?${query}` : ''}`;

const browser = await chromium.launch({ channel: 'chrome', headless: true });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: scale });
await page.goto(url);
await page.evaluate(() => document.fonts.ready);
await page.addStyleTag({ content: '*,*::before,*::after{animation-play-state:paused!important}' });
const duration = Number(await page.evaluate(() => document.body.dataset.duration ?? 5));
const seek = (ms) =>
  page.evaluate((t) => document.getAnimations().forEach((a) => (a.currentTime = t)), ms);

if (!Number.isNaN(still)) {
  await seek(still * 1000);
  await page.screenshot({ path: out, omitBackground: alpha });
  console.log(`still ${out} @ ${still}s`);
  await browser.close();
  process.exit(0);
}

const dir = mkdtempSync(path.join(tmpdir(), 'pitch-frames-'));
const frames = Math.round(duration * fps);
for (let f = 0; f < frames; f++) {
  await seek((f / fps) * 1000);
  await page.screenshot({ path: path.join(dir, `${String(f).padStart(5, '0')}.png`), omitBackground: alpha });
  if (f % fps === 0) process.stdout.write(`\r${path.basename(out)}: ${f}/${frames}`);
}
await browser.close();

const codec = alpha
  ? ['-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le']
  : ['-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p'];
await new Promise((resolve, reject) => {
  const ff = spawn('ffmpeg', ['-loglevel', 'error', '-y', '-framerate', String(fps), '-i', path.join(dir, '%05d.png'), ...codec, out], { stdio: 'inherit' });
  ff.on('close', (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg ${code}`))));
});
rmSync(dir, { recursive: true, force: true });
console.log(`\r${out}: ${frames} frames, ${duration}s at ${fps} fps${alpha ? ', with alpha' : ''}`);
