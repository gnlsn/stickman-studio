# Contributing to StickMan Studio

Thank you for helping keep 3D short-form video creation free, lightweight, and accessible to everyone!

## Principles

1. **Zero bloat:** Keep mandatory dependencies minimal (`pillow`, `edge-tts`, `imageio-ffmpeg`). No Blender or GPU requirements in the core.
2. **Procedural first:** Prefer license-free pure Python math in `sfx_engine.py` over external audio packs.
3. **Dual format safe zones:** Visual helpers in `studio_kit.py` should render cleanly at both `1920x1080` (`16:9`) and `1080x1920` (`9:16`).

## Running Tests Locally

```bash
python -m unittest discover -s tests -v
```
