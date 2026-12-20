# StickMan Studio ($0 Zero-Bloat Edition)

> Built by **Real StickMan (`@0xstickman`)**, paralyzed from the neck down for 20 years and coding every day with a wooden stick in his mouth.

Turn one short story JSON + 4 clean illustrations into polished **16:9 (X / YouTube)** and **9:16 (TikTok / Shorts / Reels)** animated shorts for **$0**.

No Blender. No GPU. No paid video credits. No API keys. No external audio packs.

## Why This Edition Is Different

Most stickman video kits rely on either heavy local 3D suites (Blender 4.2+, huge TTS model downloads) or credit-burning video generation APIs. **StickMan Studio** takes the opposite path:

| Feature | Heavy 3D / API Kits | StickMan Studio (`@0xstickman`) |
| --- | --- | --- |
| Cost per video | Paid credits or high GPU time | **$0** (free `edge-tts` + local Python/FFmpeg) |
| Dependencies | Blender, Whisper, 340MB+ models, API keys | **3 lightweight Python packages** (`pillow`, `edge-tts`, `imageio-ffmpeg`) |
| Sound effects & music | External packs or licensing checks | **100% procedural pure-Python SFX** (`sfx_engine.py`) |
| Dual aspect ratios | Often single format only | **One command exports both `16:9` and `9:16`** with focal cropping |
| Captions & polish | Basic static overlays | **Bundled OFL `LilitaOne` captions**, safe zones, punch-zoom + shake |
| Accessibility | Multi-step manual editing | **Single-command JSON CLI** built for assistive workflows |
| AI agent support | Often tied to one tool | Clean, portable **`SKILL.md`** for any coding agent |

## Quickstart (3 Steps)

### 1. Install dependencies (or editable package)

```bash
pip install -e .
# or: pip install -r requirements.txt
```

Once installed via `pip install -e .`, you can invoke either `stickman-studio` or `python make_episode.py`.

### 2. Test immediately with built-in previews (no images or network needed)

```bash
python make_episode.py episodes/demo.json --format both --preview-only
```

You will get crisp `1920x1080` (`16:9`) and `1080x1920` (`9:16`) preview PNGs inside `output/` using clean stylized placeholder backdrops until you drop in your own artwork.

### 3. Add your 4 images and render both videos

Place your 4 text-free illustrations at `episodes/scenes/s1.jpg` .. `s4.jpg` (or update `"image"` paths in your JSON), then run:

```bash
python make_episode.py episodes/demo.json --format both
```

Prefer separate steps (for offline rendering or regenerating audio only)?

```bash
python make_episode.py episodes/demo.json --tts-only
python make_episode.py episodes/demo.json --render --format both
```

## Project Layout

```text
stickman-studio-oss/
├── make_episode.py       # Single-command JSON-driven CLI (16:9 / 9:16 / both)
├── studio_kit.py         # Focal cropping, punch-zoom, LilitaOne captions, end card
├── sfx_engine.py         # Pure-Python procedural SFX & rhythmic pulse synthesizer
├── SKILL.md              # Portable AI-agent skill definition
├── STORY_TEMPLATE.md     # 5-beat viral short structure & packaging checklist
├── episodes/
│   └── demo.json         # Complete 4-scene starter episode schema
├── assets/
│   └── fonts/
│       ├── LilitaOne-Regular.ttf
│       └── OFL-LilitaOne.txt
├── requirements.txt
└── LICENSE               # MIT
```

## Built-in Procedural SFX Cues

Use any of these inside `"sfx": [{"name": "...", "at": 0.25, "amp": 0.10}]`:

- `cash_ding`: bright double-bell register chime
- `whoosh`: automatic soft transition swoosh between scenes
- `crash`: punchy low impact + filtered burst
- `key_click`: crisp mechanical key switch (pairs with `"click_target": [x, y]` for an animated `CLICK!` ring)
- `chime`: uplifting two-note reveal chime

## Episode JSON Quick Reference

Each scene in `episodes/*.json` supports:

- `id`, `image`, `text` (spoken line), `pad_after`
- `captions`: list of `[start_frac, end_frac, "SHORT TEXT"]` beats
- `focal` / `focal_vertical`: `[x, y]` anchor (`0.0` to `1.0`) so vertical crops stay centered
- `zoom`: `[start, end]`, `pan`: `[[x0, y0], [x1, y1]]`
- `punch_at`, `punch_factor`: optional comedic reaction punch-zoom + micro-shake
- `click_target`: optional `[x, y]` normalized coordinates for animated `CLICK!` rings
- `corner_pill`: top-left badge with auto-fit width
- `badge`: animated pop badge with optional `"shake": true`

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## Companion Open-Source Projects

Part of the **Real StickMan (`@0xstickman`)** accessibility suite:

- [`onekey-cli`](https://github.com/gnlsn/onekey-cli): Zero-dependency, single-key accessibility layer for AI coding agents (Claude Code, OpenAI Codex) and terminals.
- [`a11y-stick-mcp`](https://github.com/gnlsn/a11y-stick-mcp): Zero-dependency MCP server & CLI that audits web apps for keyboard-only, single-switch, and mouth-stick accessibility (WCAG 2.2).

## Story & Attribution

Created by **GünaL Şen (`@0xstickman`)**, Founder of `@Stick_Dao`.
Licensed under the **MIT License**. The bundled `LilitaOne` font is licensed under the SIL Open Font License (`assets/fonts/OFL-LilitaOne.txt`).
