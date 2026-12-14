# Tools

`scripts/check-tools.sh` reports each tool as OK or MISSING. Install only what it reports missing, and only after the user says yes. State the exact command first.

| Tool | Used for | Install (Debian/Ubuntu/Mint) | macOS |
| --- | --- | --- | --- |
| ffmpeg ≥ 5 | recording, the edit, loudness | `sudo apt install ffmpeg` | `brew install ffmpeg` |
| uv | the Python environment for the voice-over and music | `curl -LsSf https://astral.sh/uv/install.sh \| sh` | `brew install uv` |
| Node ≥ 18 | capture and graphics scripts | the project's own version manager (mise, nvm), else `sudo apt install nodejs npm` | `brew install node` |
| Google Chrome or Chromium | the capture browser; headless rendering of the graphics | `google-chrome-stable` from Google's apt repository | `brew install --cask google-chrome` |
| playwright-core | driving Chrome over CDP | `npm install` in `promo-video/capture` (from the bundled package.json) | same |
| Kokoro, misaki, torch (CPU) | text-to-speech | `uv sync` in `promo-video/vo`; first run downloads the model (about 330 MB) | same |
| numpy, scipy | the synthesized music bed | `uv run --with numpy --with scipy python music.py` | same |

These need no separate install:
- **espeak-ng**: misaki bundles it through `espeakng-loader`.
- **The torch CPU index**: the bundled `vo/pyproject.toml` points at it, which keeps the install under 1 GB. The CUDA build would pull 3 GB or more.

## Recording backends

- **Linux / X11:** `x11grab`. The recorder uses `h264_nvenc` when it works, which handles 4K at 60 fps. libx264 drops to about 40 fps at 4K, so fall back to 1440p or 1080p capture with it.
- **Linux / Wayland:** x11grab cannot see native Wayland windows. Have the user log into an X11 session, or record with OBS and drop the files into `capture-out/`.
- **macOS (untested):** `avfoundation` with `h264_videotoolbox`. Apple Silicon uses constant quality; Intel uses a fixed 60 Mb/s.
  - Grant the terminal Screen Recording permission first, in System Settings › Privacy.
  - avfoundation records one whole display, so set `SCREEN_DEVICE` to that display's index. `check-tools.sh` lists the indexes.
  - Set `SCREEN_W` and `SCREEN_H` to the display's pixel size. `SCREEN_X` and `SCREEN_Y` are ignored on macOS.
  - Chrome's kiosk mode opens on whichever display it starts on. To use another display:
    1. Run `node browser.mjs --window`.
    2. Drag the window to the capture display.
    3. Press Ctrl+Cmd+F.
  - Run the rig test first.
- **macOS setup:**
  - `brew install fontconfig` provides `fc-match` for the contact-sheet commands.
  - If `uv sync` in `vo/` fails resolving torch, delete the `[tool.uv.sources]` and `[[tool.uv.index]]` blocks in `pyproject.toml`. PyPI's macOS torch is already the CPU/MPS build.

## Monitors

`xrandr --listmonitors` gives each monitor's geometry, such as `3840/600x2160/340+3840+0`. Capture on a 4K monitor at `--force-device-scale-factor=2`: the page lays out at 1920×1080 CSS pixels, with 4K detail for zoom-ins. With one monitor, the capture browser takes over the screen while recording, so warn the user.
