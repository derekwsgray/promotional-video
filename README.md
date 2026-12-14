# promotional-video

An [Agent Skill](https://agentskills.io) that turns a coding agent into a director's assistant for a short promotional, pitch or demo video of a web app — from brief to final export.

It walks you through nine gated stages, each ending on a decision you confirm:

1. **Brief** — length, audience, thesis, must-cover points, assets, tone
2. **Tools** — checks ffmpeg, Node, uv, Chrome and your display
3. **Script** — a timed beats table, revised until you lock it
4. **Voice** — TTS voice-over with [Kokoro](https://github.com/hexgrad/kokoro), pronunciation fixes, pause measurement
5. **Capture** — scripted browser footage with Playwright
6. **Graphics** — HTML overlays and cards rendered to video (with alpha)
7. **Music** — your track, or a synthesized bed shaped to the beats
8. **Edit** — an EDL-driven ffmpeg cut with ducking and loudness normalization
9. **Export** — checked against the brief, verified with ffprobe and ebur128

## Install

### Any agent (Claude Code, Codex, Cursor, Copilot, Gemini CLI, …)

```bash
npx skills add derekwsgray/promotional-video
```

Uses the [`skills`](https://github.com/vercel-labs/skills) CLI, which asks which agents to install into. Add `-g` to install for your user rather than the current project.

### Claude Code plugin

```
/plugin marketplace add derekwsgray/promotional-video
/plugin install promotional-video@derekwsgray-skills
```

### Manually

Copy `skills/promotional-video/` into your agent's skills folder, e.g. `~/.claude/skills/` or `.claude/skills/` in a project.

## Use

Ask your agent for a promo video, e.g. *"Let's make a 60-second pitch video for this app."*

## Requirements

ffmpeg, Node.js, [uv](https://docs.astral.sh/uv/) (Python 3.12+), and Chrome/Chromium. Screen capture targets Linux (X11) and macOS. The skill's `scripts/check-tools.sh` reports what's missing; `references/tools.md` explains how to install it.

## License

MIT
