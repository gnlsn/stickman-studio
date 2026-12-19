"""Single-command JSON-driven episode builder for StickMan Studio.

Features:
- $0 workflow: free `edge-tts` narration + procedural SFX + local FFmpeg encoding
- Dual exports: `--format 16:9` (X/YouTube), `--format 9:16` (TikTok/Shorts/Reels), or `both`
- Comedic reaction punch-zoom + micro-shake, chunky LilitaOne captions, customizable end card
- `--preview-only` mode renders crisp PNG previews immediately (even using built-in
  stylized placeholder artwork if scene image files are not added yet)

Usage:
    python make_episode.py episodes/demo.json --format both
    python make_episode.py episodes/demo.json --tts-only
    python make_episode.py episodes/demo.json --render --format 9:16
    python make_episode.py episodes/demo.json --format both --preview-only
"""

import argparse
import asyncio
import json
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

import sfx_engine as sfx
import studio_kit as sk

FPS = 24
TRANSITION_DUR = 0.16
FORMATS = {
    "16:9": (1920, 1080, 2304, 1296, False),
    "9:16": (1080, 1920, 1296, 2304, True),
}

PLACEHOLDER_PALETTES = [
    ((18, 36, 56), (16, 185, 129)),
    ((52, 20, 32), (239, 68, 68)),
    ((14, 42, 34), (52, 211, 153)),
    ((38, 28, 16), (245, 158, 11)),
]


def load_episode(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    data["_dir"] = os.path.dirname(os.path.abspath(json_path))
    data["_stem"] = os.path.splitext(os.path.basename(json_path))[0]
    return data


def _resolve_path(base_dir, maybe_rel):
    if not maybe_rel:
        return None
    if os.path.isabs(maybe_rel):
        return maybe_rel
    return os.path.normpath(os.path.join(base_dir, maybe_rel))


def make_placeholder_art(index, label, width=1920, height=1080):
    """Create a clean dark stylized studio backdrop when an episode image is missing."""
    bg, accent = PLACEHOLDER_PALETTES[index % len(PLACEHOLDER_PALETTES)]
    im = Image.new("RGBA", (width, height), (*bg, 255))
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(
        [int(width * 0.18), int(height * 0.12), int(width * 0.82), int(height * 0.88)],
        fill=(*accent, 85),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(radius=110))
    im = Image.alpha_composite(im, glow)
    d = ImageDraw.Draw(im, "RGBA")
    # Minimal stylized grid floor hint
    for k in range(1, 7):
        y = int(height * (0.58 + k * 0.07))
        d.line([(0, y), (width, y)], fill=(255, 255, 255, 18), width=2)
    # Subtle placeholder watermark
    font = sk.FONT_MONO(34)
    txt = f"SCENE {index + 1}: {label}"
    tb = d.textbbox((0, 0), txt, font=font)
    d.text((width // 2 - (tb[2] - tb[0]) // 2, int(height * 0.44)), txt, font=font, fill=(226, 232, 240, 110))
    hint = "Replace image path in episode JSON with your own 3D art"
    hf = sk.FONT_BOLD(26)
    hb = d.textbbox((0, 0), hint, font=hf)
    d.text((width // 2 - (hb[2] - hb[0]) // 2, int(height * 0.50)), hint, font=hf, fill=(148, 163, 184, 100))
    return im.convert("RGB")


def _get_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


async def generate_tts(ep, audio_dir):
    import edge_tts

    os.makedirs(audio_dir, exist_ok=True)
    ffmpeg = _get_ffmpeg()
    voice = ep.get("voice", "en-US-ChristopherNeural")
    rate = ep.get("rate", "+10%")
    fallback_voices = [voice, "en-US-AndrewMultilingualNeural", "en-US-GuyNeural"]

    for idx, sc in enumerate(ep["scenes"]):
        sid = sc.get("id", f"s{idx + 1}")
        mp3_path = os.path.join(audio_dir, f"{sid}.mp3")
        wav_path = os.path.join(audio_dir, f"{sid}.wav")
        ok = False
        for v in fallback_voices:
            try:
                comm = edge_tts.Communicate(sc["text"], v, rate=rate)
                await comm.save(mp3_path)
                if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 1024:
                    print(f"[TTS] {sid} generated with {v} ({os.path.getsize(mp3_path):,} bytes)")
                    ok = True
                    break
            except Exception as e:
                print(f"[TTS] {sid} failed with {v}: {e}")
        if not ok:
            raise RuntimeError(f"TTS generation failed for scene '{sid}'")
        subprocess.run(
            [
                ffmpeg, "-y", "-i", mp3_path,
                "-ac", "1", "-ar", str(sfx.SAMPLE_RATE),
                "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04",
                wav_path,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def build_timeline_and_audio(ep, audio_dir, preview_only=False):
    timeline = []
    vo_chunks = []
    cur = 0.0

    for idx, sc in enumerate(ep["scenes"]):
        sid = sc.get("id", f"s{idx + 1}")
        wav_path = os.path.join(audio_dir, f"{sid}.wav")
        if not preview_only and os.path.exists(wav_path):
            samples, sr = sfx.read_wav_mono(wav_path)
            if sr != sfx.SAMPLE_RATE:
                raise ValueError(f"Sample rate mismatch in {wav_path}: {sr} != {sfx.SAMPLE_RATE}")
            vo_dur = len(samples) / sfx.SAMPLE_RATE
            vo_chunks.append((cur, samples))
        else:
            words = max(1, len(sc.get("text", "").split()))
            vo_dur = float(sc.get("duration", max(2.2, words / 2.6)))

        pad_after = float(sc.get("pad_after", 0.22))
        sc_dur = vo_dur + pad_after
        timeline.append({**sc, "id": sid, "index": idx, "start": cur, "vo_dur": vo_dur, "dur": sc_dur, "end": cur + sc_dur})
        cur += sc_dur

    end_card_dur = float(ep.get("end_card", {}).get("duration", 2.6))
    end_card_start = cur
    total_dur = cur + end_card_dur
    if preview_only:
        return timeline, end_card_start, total_dur, None

    total_samples = int(math.ceil(total_dur * sfx.SAMPLE_RATE))
    mix = [0.0] * total_samples

    for t0, samples in vo_chunks:
        i0 = int(t0 * sfx.SAMPLE_RATE)
        for k, val in enumerate(samples):
            p = i0 + k
            if 0 <= p < total_samples:
                mix[p] += val * 0.96

    shift_at = timeline[2]["start"] if len(timeline) >= 3 else None
    sfx.add_cinematic_pulse(mix, 0.0, end_card_start, shift_at_s=shift_at)

    for idx, sc in enumerate(timeline):
        if idx > 0:
            sfx.add_whoosh(mix, max(0.0, sc["start"] - 0.08), amp=0.075)
        for cue in sc.get("sfx", []):
            name = cue.get("name")
            offset = float(cue.get("at", 0.2))
            amp = cue.get("amp")
            sfx.apply_sfx(mix, name, sc["start"] + offset, amp=amp)

    sfx.add_end_chord(mix, end_card_start + 0.05, dur_s=max(0.5, end_card_dur - 0.1), amp=0.095)

    peak = max(abs(x) for x in mix) or 1.0
    if peak > 0.92:
        mix = [x * (0.92 / peak) for x in mix]

    os.makedirs(audio_dir, exist_ok=True)
    mix_path = os.path.join(audio_dir, f"{ep['_stem']}_mix.wav")
    sfx.write_wav_mono(mix_path, mix)
    return timeline, end_card_start, total_dur, mix_path


def _parse_color(val, default):
    if isinstance(val, (list, tuple)) and len(val) in (3, 4):
        return tuple(int(c) for c in val)
    if isinstance(val, str):
        return val
    return default


def _draw_click_rings(draw, sc, src_size, crop_box, local_t, out_w, out_h, is_vertical):
    target = sc.get("click_target")
    if not target:
        return
    for cue in sc.get("sfx", []):
        if cue.get("name") != "key_click":
            continue
        dt = local_t - float(cue.get("at", 1.0))
        if 0.0 <= dt < 0.50:
            u = dt / 0.50
            kx, ky = sk.project_norm_to_screen(src_size, crop_box, target, out_w, out_h)
            scale = (out_w / 1080.0) if is_vertical else (out_h / 1080.0)
            rr = int((26 + u * 96) * scale)
            alpha = int(245 * (1.0 - u))
            draw.ellipse(
                [kx - rr, ky - int(rr * 0.52), kx + rr, ky + int(rr * 0.52)],
                outline=(110, 231, 183, alpha),
                width=max(2, int(6 * scale)),
            )
            fc = sk.FONT_LILITA(int(48 * scale))
            tb = draw.textbbox((0, 0), "CLICK!", font=fc)
            draw.text(
                (kx - (tb[2] - tb[0]) // 2, ky - int((78 + u * 34) * scale)),
                "CLICK!",
                font=fc,
                fill=(253, 224, 71, alpha),
            )


def render_scene_frame(sc, src_im, local_t, out_w, out_h, is_vertical):
    scale = (out_w / 1080.0) if is_vertical else (out_h / 1080.0)
    prog = min(1.0, max(0.0, local_t / max(0.05, sc["dur"])))
    zoom_pair = tuple(sc.get("zoom", [1.02, 1.10]))
    pan_raw = sc.get("pan", [[-0.01, 0.0], [0.01, -0.008]])
    pan_pair = (tuple(pan_raw[0]), tuple(pan_raw[1]))
    punch_at = sc.get("punch_at")
    punch_factor = float(sc.get("punch_factor", 1.10))

    frame, crop_box = sk.ken_burns_with_punch(
        src_im,
        prog,
        zoom_pair,
        pan_pair,
        out_w,
        out_h,
        local_t=local_t,
        punch_at=punch_at,
        punch_factor=punch_factor,
    )
    frame = sk.add_subtle_vignette(frame)
    draw = ImageDraw.Draw(frame, "RGBA")

    # Corner pill
    pill = sc.get("corner_pill")
    if pill:
        delay = float(pill.get("delay", 0.0))
        if local_t >= delay:
            fade = min(1.0, (local_t - delay) / 0.25)
            alpha = int(230 * fade)
            outline = _parse_color(pill.get("outline", "#10B981"), "#10B981")
            text_c = _parse_color(pill.get("text_color", "#6EE7B7"), "#6EE7B7")
            if isinstance(outline, str):
                outline_rgba = outline
            else:
                outline_rgba = (*outline[:3], alpha)
            if isinstance(text_c, str):
                text_rgba = text_c
            else:
                text_rgba = (*text_c[:3], alpha)
            px = int((48 if is_vertical else 42) * scale)
            py = int((96 if is_vertical else 36) * scale)
            sk.draw_corner_pill(draw, pill["text"], px, py, outline_rgba, text_rgba, scale=scale)

    # Pop badge
    badge = sc.get("badge")
    if badge:
        delay = float(badge.get("delay", 0.10))
        pop_raw = min(1.0, max(0.0, (local_t - delay) / 0.24))
        pop_s = 1.0 - (1.0 - pop_raw) ** 3
        shake_x = 0.0
        if badge.get("shake"):
            shake_x = math.sin(local_t * 32.0) * 6.0 * max(0.0, 1.0 - local_t / 1.4)
        bx_norm, by_norm = badge.get("pos_vertical", [0.5, 0.22]) if is_vertical else badge.get("pos", [0.82, 0.19])
        bg = _parse_color(badge.get("bg", [16, 185, 129, 240]), (16, 185, 129, 240))
        border = _parse_color(badge.get("border", "#064E3B"), "#064E3B")
        sk.draw_pop_badge(
            draw,
            int(out_w * bx_norm),
            int(out_h * by_norm),
            badge.get("title", ""),
            badge.get("sub", ""),
            bg,
            border,
            pop_s=pop_s,
            shake_x=shake_x,
            scale=scale * 0.92,
        )

    _draw_click_rings(draw, sc, src_im.size, crop_box, local_t, out_w, out_h, is_vertical)

    # Caption chunk + pop-in
    captions = sc.get("captions", [])
    frac = local_t / max(0.01, sc["vo_dur"])
    cap_txt = ""
    pop_u = 1.0
    for c in captions:
        c0, c1, txt = float(c[0]), float(c[1]), c[2]
        if c0 <= frac < c1:
            cap_txt = txt
            local_frac = (frac - c0) / max(0.01, c1 - c0)
            pop_u = 0.88 + 0.12 * min(1.0, local_frac * 6.0)
            break
    if not cap_txt and captions and frac >= 1.0:
        cap_txt = captions[-1][2]
    accent = sc.get("accent", "#10B981")
    sk.draw_shorts_caption(draw, cap_txt, out_w, out_h, accent=accent, is_vertical=is_vertical, pop_u=pop_u)
    return frame.convert("RGB")


def render_format(ep, fmt_name, timeline, end_card_start, total_dur, mix_path, out_dir, preview_only=False):
    out_w, out_h, hi_w, hi_h, is_vertical = FORMATS[fmt_name]
    os.makedirs(out_dir, exist_ok=True)
    ec_cfg = ep.get("end_card", {})
    ec_title = ec_cfg.get("title", "STICKMAN STUDIO")
    ec_sub = ec_cfg.get("subtitle", "Made with $0 tools and zero excuses.")
    ec_handle = ec_cfg.get("handle", "@yourhandle")
    ec_accent = tuple(ec_cfg.get("accent_rgb", [16, 185, 129]))

    loaded = {}
    for sc in timeline:
        img_path = _resolve_path(ep["_dir"], sc.get("image"))
        focal = sc.get("focal_vertical" if is_vertical else "focal", [0.5, 0.5])
        if img_path and os.path.exists(img_path):
            loaded[sc["id"]] = sk.fit_cover(img_path, hi_w, hi_h, focal_x=focal[0], focal_y=focal[1])
        else:
            raw_ph = make_placeholder_art(sc["index"], sc["id"].upper(), width=1920, height=1080)
            loaded[sc["id"]] = sk.fit_cover_image(raw_ph, hi_w, hi_h, focal_x=focal[0], focal_y=focal[1])

    tag = fmt_name.replace(":", "x")
    stem = ep["_stem"]

    if preview_only:
        for sc in timeline:
            sample_t = min(sc["dur"] * 0.55, sc["dur"] - 0.05)
            frame = render_scene_frame(sc, loaded[sc["id"]], sample_t, out_w, out_h, is_vertical)
            p_path = os.path.join(out_dir, f"{stem}_{tag}_{sc['id']}_preview.png")
            frame.save(p_path)
            print(f"[PREVIEW] {p_path}")
        ec_frame = sk.render_end_card(1.2, out_w, out_h, title=ec_title, subtitle=ec_sub, handle=ec_handle, accent_rgb=ec_accent)
        ec_path = os.path.join(out_dir, f"{stem}_{tag}_endcard_preview.png")
        ec_frame.save(ec_path)
        print(f"[PREVIEW] {ec_path}")
        return

    out_mp4 = os.path.join(out_dir, f"{stem}_{tag}.mp4")
    ffmpeg = _get_ffmpeg()
    cmd = [
        ffmpeg, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{out_w}x{out_h}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-", "-i", mix_path,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total_frames = int(math.ceil(total_dur * FPS))

    for fi in range(total_frames):
        t = fi / FPS
        if t >= end_card_start:
            frame = sk.render_end_card(
                t - end_card_start, out_w, out_h,
                title=ec_title, subtitle=ec_sub, handle=ec_handle, accent_rgb=ec_accent,
            )
            if t - end_card_start < TRANSITION_DUR and timeline:
                prev_sc = timeline[-1]
                prev_f = render_scene_frame(prev_sc, loaded[prev_sc["id"]], prev_sc["dur"], out_w, out_h, is_vertical)
                frame = Image.blend(prev_f, frame, (t - end_card_start) / TRANSITION_DUR)
        else:
            idx = next(i for i, s in enumerate(timeline) if s["start"] <= t < s["end"])
            sc = timeline[idx]
            local_t = t - sc["start"]
            frame = render_scene_frame(sc, loaded[sc["id"]], local_t, out_w, out_h, is_vertical)
            if idx > 0 and local_t < TRANSITION_DUR:
                prev_sc = timeline[idx - 1]
                prev_f = render_scene_frame(prev_sc, loaded[prev_sc["id"]], prev_sc["dur"], out_w, out_h, is_vertical)
                frame = Image.blend(prev_f, frame, local_t / TRANSITION_DUR)
        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg failed with exit code {ret}")
    print(f"[DONE] {out_mp4} ({os.path.getsize(out_mp4):,} bytes)")


def main():
    parser = argparse.ArgumentParser(description="Build StickMan 3D short videos from JSON for $0.")
    parser.add_argument("episode", help="Path to episode JSON file (e.g. episodes/demo.json)")
    parser.add_argument("--format", choices=["16:9", "9:16", "both"], default="16:9", help="Export aspect ratio")
    parser.add_argument("--tts-only", action="store_true", help="Only generate edge-tts WAV voiceovers")
    parser.add_argument("--render", action="store_true", help="Render video using existing WAV voiceovers")
    parser.add_argument("--preview-only", action="store_true", help="Render PNG preview frames only (no TTS or FFmpeg required)")
    parser.add_argument("--audio-dir", default=None, help="Directory for generated audio files")
    parser.add_argument("--out-dir", default=None, help="Directory for rendered outputs")
    args = parser.parse_args()

    if not os.path.exists(args.episode):
        print(f"Error: episode JSON not found: {args.episode}", file=sys.stderr)
        sys.exit(1)

    ep = load_episode(args.episode)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    audio_dir = args.audio_dir or os.path.join(base_dir, "audio", ep["_stem"])
    out_dir = args.out_dir or os.path.join(base_dir, "output")

    if args.tts_only:
        asyncio.run(generate_tts(ep, audio_dir))
        return

    if not args.render and not args.preview_only:
        asyncio.run(generate_tts(ep, audio_dir))

    timeline, end_card_start, total_dur, mix_path = build_timeline_and_audio(
        ep, audio_dir, preview_only=args.preview_only
    )
    print(f"[TIMELINE] {total_dur:.2f}s across {len(timeline)} scenes + end card")

    targets = ["16:9", "9:16"] if args.format == "both" else [args.format]
    for fmt in targets:
        render_format(ep, fmt, timeline, end_card_start, total_dur, mix_path, out_dir, preview_only=args.preview_only)


if __name__ == "__main__":
    main()
