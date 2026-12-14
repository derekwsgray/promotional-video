// Check the rig: opens a test card in the capture browser, glides and clicks, records 3 s.
// Then check the file: placement on the right monitor, full-frame fill, the drawn cursor and ripple.
//   node test-rig.mjs
import { launch, record, glide, click, sleep } from './kit.mjs';

const { page } = await launch();
const test = await page.context().newPage();
await test.bringToFront();
const html = `<body style="margin:0;height:100vh;display:grid;place-items:center;
  background:linear-gradient(135deg,#0a0f1e,#3b1d5a);font:700 64px system-ui;color:#fff">
  <button id="b" style="font:inherit;padding:24px 48px;border-radius:16px">Rig test: corners should touch the frame</button>
  <i style="position:fixed;inset:0;border:8px solid #38e1ff;pointer-events:none"></i></body>`;
// A real navigation, so the cursor init script runs (setContent would wipe its listeners).
await test.goto('data:text/html,' + encodeURIComponent(html));
const rec = record('rig-test');
await sleep(500);
await glide(test, { x: 200, y: 200 });
await click(test, test.locator('#b'));
await sleep(1500);
await rec.stop();
await test.close();
process.exit(0);
