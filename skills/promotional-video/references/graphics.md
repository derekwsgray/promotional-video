# Graphics

Graphics are HTML pages animated with CSS. `scripts/graphics/render.mjs` renders them frame by frame: it pauses every animation and seeks it to each frame's time, so the output is deterministic.

- `node render.mjs page.html out.mp4` makes an opaque full-frame card.
- `node render.mjs "overlay.html?kind=…" out.mov` makes an overlay, as ProRes 4444 with alpha.
- `--still <s>` writes one PNG for review.

Each page sets its own length: `<body data-duration="7">`, or `?dur=` on `overlay.html`.

Three templates are included, each set up by query parameters described in its header:
- `pushin.html`: a source push-in.
- `endcard.html`: an end card.
- `overlay.html`, which has five kinds: quote, image, callouts, badge and super.

Write a new page for anything bespoke, such as a parts diagram or an extension menu. Base it on `base.css`, and give it `data-duration`.

Copy `scripts/graphics/` to `promo-video/graphics/` and run `npm install` there, then style it:
- Put the brand in `base.css`.
- Copy the project's fonts and logos into `assets/`. Look in `node_modules/@fontsource/*`, `public/` and the theme files.
- Use listing or marketing art the project already has.

## Ideas to propose

Tie each idea to a beat and one of the brief's points. Offer five to eight, and let the user pick.

| Idea | When it earns its place |
| --- | --- |
| **Source push-in**: a slow zoom on a news article or document screenshot, with the key word underlined and a source line | The hook comes from a real story |
| **Quote card**: the words type on, then the attribution | An authority backs the thesis. On screen only, often unspoken |
| **Testimonial slide-in**: a real Slack or email screenshot with a soft ping | Social proof, from inside the team or a user |
| **Callout row**: labels that name what the app is doing (WHAT · WHY · HOW MUCH · WHO) | The app's reasoning is the point and goes by too fast |
| **Title (lower third)**: a title and subtitle | A beat needs one fact to stay readable muted ("Real data: AUC 0.95") |
| **"Sped up" badge** | Any speed-ramped wait, to stay honest |
| **Zoom on the result**: a crop of the 4K footage | The payoff rows or cells are small in the full frame |
| **Split-screen**: the app's result beside the source | Proof that the app found what the story found |
| **Ghosted extension**: dashed "your pack here" slots in a real menu | The pitch is extensibility |
| **Parts diagram**: cards for each module or pack, chips for each integration point | Modularity, reuse, "each installs alone" |
| **Number punch**: one big figure, animated | Time saved, rows scored, cost |
| **End card**: logo, the closing line, what was built, the event | Always |

## Rules

- Overlays sit in a solid panel (≥ 0.95 opacity, dark glass). Footage is busy, and semi-transparent panels turn to mush over a table.
- Put a dark backing behind any small badge. Bright-on-white disappears.
- Leave the action visible: overlays go bottom-left, or top-right away from the thing being clicked.
- Review stills composited over a real frame of the footage it will sit on, before rendering video. Rendering is slow: 4–10 s a frame for heavy pages.
- Size each overlay's length to its slot in the edit, so it fades out on time.
- To check a still over real footage:

```bash
ffmpeg -ss 5 -i take.mp4 -frames:v 1 -vf scale=1920:1080 bg.png
ffmpeg -i bg.png -i still.png -filter_complex overlay check.png
```
