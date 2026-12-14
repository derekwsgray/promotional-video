// Start the capture browser and leave it running: kiosk on the capture monitor at SCALE, with its own
// profile and a debugging port the takes attach to. The user signs in here once; many sign-ins use
// session-only cookies, so keep it open between takes. Run in the background; close with Alt+F4.
//   node browser.mjs [--window]      (--window: a normal 1920x1080 window instead of kiosk)
import { spawn, spawnSync } from 'node:child_process';
import { CONFIG, CDP_PORT } from './kit.mjs';

const kiosk = !process.argv.includes('--window');
const candidates = process.platform === 'darwin'
  ? ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
  : ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser'];
const bin = candidates.find((c) => spawnSync(c, ['--version']).status === 0);
if (!bin) throw new Error('No Chrome or Chromium found; see reference/tools.md');

const { x, y } = CONFIG.screen;
const chrome = spawn(bin, [
  `--user-data-dir=${CONFIG.profileDir}`,
  `--remote-debugging-port=${CDP_PORT}`,
  `--window-position=${x},${y}`,
  `--force-device-scale-factor=${CONFIG.scale}`,
  '--no-first-run',
  '--no-default-browser-check',
  '--disable-features=Translate,MediaRouter',
  '--disable-session-crashed-bubble',
  kiosk ? '--kiosk' : '--window-size=1920,1080',
  CONFIG.appUrl,
], { stdio: 'ignore' });
console.log(`Capture browser (${bin}) on port ${CDP_PORT}${kiosk ? ', kiosk' : ''}. Sign in there if asked, and leave it open.`);
if (process.platform === 'darwin' && kiosk)
  console.log('macOS: kiosk fills whichever display the window opens on. If that is the wrong one, start with --window, drag it to the capture display, and press Ctrl+Cmd+F.');
chrome.on('exit', (code) => {
  console.log(`Capture browser closed (${code}).`);
  process.exit(0);
});
process.on('SIGINT', () => chrome.kill('SIGTERM'));
