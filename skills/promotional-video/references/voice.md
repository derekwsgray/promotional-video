# Voice-over (Kokoro)

## Setup

1. Copy `scripts/vo/` to `promo-video/vo/`.
2. Run `uv sync` there.
3. Put the beats in `script.json`:

```json
{
  "beats": ["Hook line…", "Second beat…"],
  "voices": { "af_heart": "a", "am_michael": "a", "bm_george": "b" },
  "speed": 1.0,
  "gap": 0.45,
  "lexicon": { "Kubernetes": "kˌubɚnˈɛtiz" }
}
```

To render, run `uv run python render.py [speed] [voice …]`. It writes `takes/<voice>-s<speed>/beat1.wav…` and `full.wav`, and prints each beat's length and the total.

Convert takes to MP3 before sending them to the user:

```bash
ffmpeg -i full.wav -b:a 160k <name>.mp3
```

## Choosing the voice

- Start with three contrasting voices: `af_heart` (warm, American female), `am_michael` (American male), `bm_george` (British male). Other good ones are `af_bella`, `am_fenrir` and `bf_emma`.
- The voice's first letter is the language code: `a` for American, `b` for British.
- Render all three at 1.0×, send them, and let the user pick.
- Then fit the length. 1.05–1.15× still sounds natural. Past that, cut words instead.
- When the script runs long, offer both choices: a faster voice, or a shorter script.

## Pronunciation

- Kokoro guesses names, often badly. "Tufte" came out as "tuft".
- List every proper noun, acronym and product name, and ask the user to listen for them.
- Fix one with a misaki override in the text: `[Word](/IPA/)`. `render.py` applies the `lexicon` map for you.
- To write the IPA, use the stressed-vowel marks Kokoro was trained on (`ˈ` before the stressed syllable). Check by re-rendering the beat that contains the word.

## Pauses

- Kokoro often runs list commas together. "why, how much" measured 0 ms of silence, and heard as one phrase.
- `render.py` pads every `,` to at least 150 ms and every `;` or `:` to at least 180 ms. It cuts the silence in at the quietest 10 ms window between the words, so the intonation is kept.
- `scan.py` reports Kokoro's raw pause at each punctuation mark, before padding.
- The user hears ellipses (`…`) as dramatic pauses. Use them sparingly, for the punchline.

## Locking

When the user locks the voice:
1. Copy that take's WAVs into `vo/locked/`, together with the exact script and settings that made them.
2. Record each beat's length in the checklist.

Everything downstream is timed to these files, so never re-render over them. A change after the lock re-opens the voice gate.
