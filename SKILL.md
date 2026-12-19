---
name: stickman-studio
description: Build crisp 16:9 (X/YouTube) and 9:16 (TikTok/Shorts/Reels) animated storytelling shorts for $0 using a single JSON file, free edge-tts narration, procedural Python SFX, LilitaOne captions, and local FFmpeg rendering. Zero Blender, zero API keys, zero paid video credits.
---

# StickMan Studio (Zero-Dollar Edition)

An accessibility-first, single-command video studio created by **Real StickMan (`@0xstickman`)** so anyone can turn a short story + 4 clean illustrations into finished `16:9` and `9:16` MP4 episodes without Blender, GPUs, or paid API keys.

## Why This Skill Is Different

- **Zero heavy dependencies:** No Blender, no GPU requirement, no Whisper install, no external sound packs.
- **100% procedural SFX:** Pure Python math synthesizes `cash_ding`, `whoosh`, `crash`, `key_click`, `chime`, rhythmic background pulse, and end chord (`sfx_engine.py`).
- **Dual-format native export:** One JSON builds both `1920x1080` (`16:9`) and `1080x1920` (`9:16`) with focal-point cropping and platform-safe `LilitaOne` captions.
- **Accessibility-first:** Built to run from a single command so creators using assistive tools, switches, voice input, or a wooden mouth stick can ship episodes effortlessly.

## Agent Workflow

1. **Confirm the topic and hook.** Follow `STORY_TEMPLATE.md` (0-1.5s hook, 2-3s rhythm shifts, one reaction punch-zoom on the comedy beat, crisp payoff/cliffhanger, zero long outro).
2. **Prepare 4 clean, text-free illustrations** (`scenes/s1.jpg` .. `scenes/s4.jpg`). Never bake readable text into AI-generated images; all captions, badges, and pills are rendered crisply by `studio_kit.py`.
3. **Write an episode JSON** modeled on `episodes/demo.json`. Keep `captions` to 1-3 punchy words per beat. Set `focal` / `focal_vertical` so vertical crops keep faces centered.
4. **Verify visually first (fast, offline):**
   ```bash
   python make_episode.py episodes/my_ep.json --format both --preview-only
   ```
   Inspect every generated PNG preview in `output/`.
5. **Generate free narration (`edge-tts`):**
   ```bash
   python make_episode.py episodes/my_ep.json --tts-only
   ```
6. **Render final MP4s (offline):**
   ```bash
   python make_episode.py episodes/my_ep.json --render --format both
   ```
7. **Package the release:** Provide a cover frame, short title (<60 chars), X copy (<280 chars, no em-dashes), and a pinned comment.
