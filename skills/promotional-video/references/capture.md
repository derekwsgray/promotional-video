# Capture

The capture rig is a long-lived Chrome window. Take scripts attach to it over CDP, drive it like a person would, and record the screen with ffmpeg.

## Rig

Copy `scripts/capture/` to `promo-video/capture/` and run `npm install`. On macOS, read the macOS notes in [`tools.md`](tools.md) first: capture there is untested, and records one whole display chosen by `SCREEN_DEVICE`. The rig's settings are environment variables, read in `kit.mjs`:

| Variable | Sets | Default |
| --- | --- | --- |
| `APP_URL` | the page to film | |
| `SCREEN_X`, `SCREEN_Y`, `SCREEN_W`, `SCREEN_H` | the monitor's geometry | 3840×2160 at +0+0 |
| `SCALE` | device scale factor | 2 |
| `CDP_PORT` | CDP port | 9333 |

1. **Start the capture browser once**, in the background: `node browser.mjs` (`--window` for a normal window). It opens in kiosk mode on the chosen monitor, with its own profile and a CDP port.
2. **The user signs in** in that window themselves. Many sign-ins (Keycloak, for one) set session-only cookies, so closing the browser logs the user out.
3. **Zoom.** If text is too small for video, the user sets Chrome's zoom (Ctrl + =). Chrome remembers it per site. CSS zoom and CDP device-metrics emulation both break pop-ups and click targets, so use real zoom only.
4. **Test the rig.** `node test-rig.mjs` records 3 s of a test page. Check the output's placement, its full-frame fill and the drawn cursor.

## Writing a take

Copy `take-template.mjs` to `take.mjs` and add one function per take. Each take has three parts:
- **Off camera:** reset everything the take depends on (sort, filters, old rules, open panels, a new chat), and blur focus.
- **On camera:** call `record(name)`, then act with `glide`, `click` and `type`. Pause about 1.5 s at the start and 3–4 s at the end, as handles for the edit.
- **Always:** stop the recording in `finally`, and print errors (`✗ take X failed`). A swallowed error leaves a silent failure or a runaway recording.

Run it with `node take.mjs <TAKE>`. Run long takes in the background.

### Things that went wrong before

- **Waiting on async UI.** Chat, AI and jobs are only done when the app says so. Find every busy signal the UI shows (a Stop button, "Planning…", spinners, progress text, approval buttons) and wait until all have been gone for a few seconds. One signal is not enough: a recording once stopped mid-answer because only the spinner was watched. `waitForIdle(page, busySignals, { onApprove })` handles this.
- **Approval gates.** If the app pauses for a button click (Execute, Confirm), click it on camera, after a beat, so the viewer sees it.
- **Lingering tooltips** after a dialog closes come from refocus. Blur (`document.activeElement.blur()`) and park the cursor.
- **State left by a failed run** spoils the next one. Make the off-camera reset idempotent.
- **Take order** matters when a take changes data. A take that writes a field needs a clean project. Record such takes last, or note how to reset.
- Dev-mode overlays, such as the Vue DevTools bubble or the Next.js indicator, are hidden by `kit.mjs`'s CSS. Add the project's own if it has others.
- Fixed waits in a take script make it fragile. Wait on UI states instead.

## Reviewing a take

1. Build a timestamped contact sheet and read it:

```bash
FONT=$(fc-match -f '%{file}' "DejaVu Sans:bold")
ffmpeg -i take.mp4 -vf "fps=1,scale=640:-1,drawtext=fontfile=$FONT:text='%{pts\:hms}':x=8:y=8:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.8,tile=6x5" -frames:v 1 sheet.png
```

2. Check the sheet against the take's plan. Every planned moment must be visible, readable and complete.
3. Send the user a 1080p preview:

```bash
ffmpeg -i take.mp4 -vf scale=1920:-2 -c:v libx264 -crf 20 -r 30 -an preview.mp4
```

4. Keep the sheet's timestamps for the edit list.
5. Delete failed takes once a good one exists.
