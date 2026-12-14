#!/usr/bin/env bash
# Report what the promotional-video workflow needs, as OK / MISSING / NOTE. Installs nothing.
# See references/tools.md for how to install each missing piece.
ok() { printf '  OK       %-16s %s\n' "$1" "$2"; }
no() { printf '  MISSING  %-16s %s\n' "$1" "$2"; MISSING=1; }
note() { printf '  NOTE     %-16s %s\n' "$1" "$2"; }
MISSING=0

echo "Tools"
if command -v ffmpeg >/dev/null; then
  ok ffmpeg "$(ffmpeg -version | head -1 | cut -d' ' -f3)"
  if [ "$(uname)" = Darwin ]; then
    ffmpeg -hide_banner -encoders 2>/dev/null | grep -qw h264_videotoolbox && ok h264_videotoolbox "hardware encoding" \
      || note h264_videotoolbox "missing: set ENCODER=libx264 and record at ≤1440p"
  elif ffmpeg -loglevel error -f lavfi -i color=s=256x256:d=0.1 -c:v h264_nvenc -f null - 2>/dev/null; then ok h264_nvenc "GPU encoding: 4K 60 fps capture"
  else note h264_nvenc "unavailable: libx264 fallback, record at ≤1440p"; fi
  [ "$(uname)" = Darwin ] && CAP=avfoundation || CAP=x11grab
  for f in $CAP ebur128 sidechaincompress silencedetect prores_ks; do
    ffmpeg -hide_banner -filters 2>/dev/null | grep -qw "$f" || ffmpeg -hide_banner -devices 2>/dev/null | grep -qw "$f" \
      || ffmpeg -hide_banner -encoders 2>/dev/null | grep -qw "$f" && ok "  $f" "" || note "  $f" "not in this ffmpeg build"
  done
else no ffmpeg "recording, edit, loudness"; fi
command -v node >/dev/null && ok node "$(node --version)" || no node "capture and graphics scripts (≥ 18)"
command -v uv >/dev/null && ok uv "$(uv --version | cut -d' ' -f2)" || no uv "Python env for voice and music"
CHROME=$(command -v google-chrome || command -v google-chrome-stable || command -v chromium || command -v chromium-browser)
[ -z "$CHROME" ] && [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ] && CHROME="Google Chrome.app"
[ -n "$CHROME" ] && ok chrome "$CHROME" || no chrome "capture browser and graphics renderer"
command -v fc-match >/dev/null && ok fontconfig "for timestamped contact sheets" || note fontconfig "drawtext needs a fontfile path"

echo "Display"
case "$(uname)" in
  Linux)
    [ -n "$DISPLAY" ] && ok DISPLAY "$DISPLAY" || no DISPLAY "x11grab needs an X display"
    [ "$XDG_SESSION_TYPE" = wayland ] && note session "Wayland: x11grab cannot see native windows; use an X11 session or OBS"
    if command -v xrandr >/dev/null; then xrandr --listmonitors | tail -n +2 | sed 's/^/           /'
    else note xrandr "not found: set SCREEN_X/Y/W/H by hand"; fi ;;
  Darwin)
    note macOS "capture is untested on macOS; grant Screen Recording to the terminal (System Settings › Privacy)"
    system_profiler SPDisplaysDataType 2>/dev/null | grep -E "^ {8}[^ ].*:$|Resolution" | sed 's/^ */           /'
    echo "           avfoundation devices (set SCREEN_DEVICE to the display's index):"
    ffmpeg -hide_banner -f avfoundation -list_devices true -i '' 2>&1 | grep -i "capture screen" | sed 's/^.*\] */             /'
    command -v fc-match >/dev/null || note fontconfig "brew install fontconfig (contact-sheet timestamps)" ;;
esac

echo
[ $MISSING = 0 ] && echo "Ready." || echo "Something is missing: see reference/tools.md."
exit $MISSING
