// Takes: copy to take.mjs and add one function per take, then `node take.mjs <NAME>`.
// Each take: an off-camera reset (idempotent), a recording with handles at both ends, human-paced
// actions, waits on real UI state, never fixed sleeps for async work.
import { launch, record, activeRecording, click, type, glide, blur, sleep, waitForIdle } from './kit.mjs';

const [name] = process.argv.slice(2);
const { page } = await launch();

// Every busy state the app shows while it works. Find them all: a wait that watches one is a wait
// that ends early. Example for a chat UI:
const BUSY = [
  page.getByRole('button', { name: 'Stop', exact: true }),
  page.getByText(/^(Thinking|Planning)/),
  page.getByLabel(/typing|loading/i),
];

/** Example: ask a chat something on camera. */
async function ask(text) {
  const box = page.getByPlaceholder(/ask|message/i);
  await type(page, box, text);
  await page.keyboard.press('Enter');
  await waitForIdle(page, BUSY, {
    approve: page.getByRole('button', { name: /execute|approve|confirm/i }),
    onApprove: async (btn) => { await sleep(1200); await click(page, btn); },
  });
}

const TAKES = {
  /** A: the hero view, a slow pass. */
  async A() {
    // Off camera: reset to the state the take needs.
    await page.goto(process.env.APP_URL ?? page.url());
    await page.waitForLoadState('networkidle');
    await blur(page);

    const rec = record('A-hero');
    await sleep(1500); // head handle
    await glide(page, { x: 900, y: 400 }, { ms: 1200 });
    await sleep(3500); // tail handle
    await rec.stop();
  },
};

try {
  if (!TAKES[name]) throw new Error(`unknown take ${name}; one of ${Object.keys(TAKES).join(', ')}`);
  await TAKES[name]();
} catch (e) {
  console.error(`✗ take ${name} failed:`, e.message);
  process.exitCode = 1;
} finally {
  await activeRecording?.stop();
  process.exit();
}
