"""Universal Pillow compositing kit for StickMan Studio (16:9 & 9:16).

Provides:
- Cross-platform font helpers led by the bundled OFL LilitaOne-Regular.ttf
- Focal-point cover resizing for landscape (16:9) and vertical (9:16) frames
- Smooth Ken Burns camera moves with comedic reaction punch-zoom + micro-shake
- Outlined Shorts/TikTok/Reels captions in safe zones
- Pop badges, corner pills, subtle vignette, and customizable end cards
"""

import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE_DIR, "assets", "fonts")
LILITA_PATH = os.path.join(FONT_DIR, "LilitaOne-Regular.ttf")

SYSTEM_FONT_DIRS = [
    r"C:\Windows\Fonts",
    "/System/Library/Fonts",
    "/Library/Fonts",
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
]


def _load_font(candidates, size):
    for cand in candidates:
        paths = [cand] if os.path.isabs(cand) else [os.path.join(d, cand) for d in SYSTEM_FONT_DIRS]
        for full in paths:
            if os.path.exists(full):
                try:
                    return ImageFont.truetype(full, max(1, int(size)))
                except Exception:
                    pass
    return ImageFont.load_default()


def FONT_LILITA(size):
    return _load_font(
        [LILITA_PATH, "impact.ttf", "ariblk.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
        size,
    )


def FONT_BOLD(size):
    return _load_font(
        ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", LILITA_PATH],
        size,
    )


def FONT_BLACK(size):
    return _load_font(
        [LILITA_PATH, "impact.ttf", "ariblk.ttf", "DejaVuSans-Bold.ttf"],
        size,
    )


def FONT_MONO(size):
    return _load_font(
        ["consolab.ttf", "courbd.ttf", "DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf", "arialbd.ttf"],
        size,
    )


def fit_cover(path, target_w, target_h, focal_x=0.5, focal_y=0.5):
    """Resize and crop an image to fill (target_w, target_h) anchored at (focal_x, focal_y)."""
    im = Image.open(path).convert("RGB")
    return fit_cover_image(im, target_w, target_h, focal_x=focal_x, focal_y=focal_y)


def fit_cover_image(im, target_w, target_h, focal_x=0.5, focal_y=0.5):
    """Resize and crop a PIL Image to fill (target_w, target_h) anchored at (focal_x, focal_y)."""
    im = im.convert("RGB")
    sw, sh = im.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)

    cx = max(0.0, min(1.0, focal_x)) * nw
    cy = max(0.0, min(1.0, focal_y)) * nh
    ox = int(round(max(0, min(nw - target_w, cx - target_w / 2))))
    oy = int(round(max(0, min(nh - target_h, cy - target_h / 2))))
    return im.crop((ox, oy, ox + target_w, oy + target_h))


def _punch_envelope(local_t, punch_at, punch_dur):
    if punch_at is None:
        return 0.0, 0.0
    dt = local_t - punch_at
    if dt < 0.0:
        return 0.0, 0.0
    if dt <= punch_dur:
        u = dt / max(0.01, punch_dur)
        val = 1.0 - (1.0 - u) ** 3
        shake = math.sin(dt * 75.0) * (1.0 - u * 0.4)
        return val, shake
    decay = max(0.0, 1.0 - (dt - punch_dur) / 0.18)
    shake = math.sin(dt * 75.0) * decay
    return 1.0, shake


def ken_burns_with_punch(
    src_im,
    progress,
    zoom_pair,
    pan_pair,
    out_w,
    out_h,
    local_t=0.0,
    punch_at=None,
    punch_factor=1.10,
    punch_dur=0.22,
    shake_px=5.0,
):
    """Apply smooth Ken Burns motion with an optional comedic reaction punch-zoom + micro-shake."""
    sw, sh = src_im.size
    u = max(0.0, min(1.0, progress))
    u = u * u * (3.0 - 2.0 * u)

    z = zoom_pair[0] + (zoom_pair[1] - zoom_pair[0]) * u
    px = pan_pair[0][0] + (pan_pair[1][0] - pan_pair[0][0]) * u
    py = pan_pair[0][1] + (pan_pair[1][1] - pan_pair[0][1]) * u

    p_val, p_shake = _punch_envelope(local_t, punch_at, punch_dur)
    if p_val > 0.0:
        z *= 1.0 + (punch_factor - 1.0) * p_val

    crop_w = sw / z
    crop_h = sh / z
    shake_x_src = (p_shake * shake_px) * (crop_w / max(1, out_w))
    shake_y_src = (p_shake * shake_px * 0.55) * (crop_h / max(1, out_h))

    cx = sw * (0.5 + px) + shake_x_src
    cy = sh * (0.5 + py) + shake_y_src

    x1 = max(0.0, min(sw - crop_w, cx - crop_w / 2))
    y1 = max(0.0, min(sh - crop_h, cy - crop_h / 2))
    cropped = src_im.crop((int(x1), int(y1), int(x1 + crop_w), int(y1 + crop_h)))
    return cropped.resize((out_w, out_h), Image.Resampling.BILINEAR), (x1, y1, crop_w, crop_h)


def project_norm_to_screen(src_size, crop_box, norm_xy, out_w, out_h):
    sw, sh = src_size
    x1, y1, crop_w, crop_h = crop_box
    sx = norm_xy[0] * sw
    sy = norm_xy[1] * sh
    return int(round((sx - x1) / crop_w * out_w)), int(round((sy - y1) / crop_h * out_h))


def add_subtle_vignette(img):
    w, h = img.size
    band = int(h * 0.22)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    for i in range(band):
        alpha = int(125 * (i / max(1, band)) ** 1.7)
        y = h - band + i
        d.line([(0, y), (w, y)], fill=(6, 10, 16, alpha), width=1)
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def draw_pop_badge(draw, cx, cy, title, sub, bg_rgba, border_hex, pop_s=1.0, shake_x=0, scale=1.0):
    if pop_s <= 0.05:
        return
    eff = pop_s * scale
    ft = FONT_BLACK(int(68 * eff))
    fs = FONT_BOLD(int(26 * eff))
    tb = draw.textbbox((0, 0), title, font=ft)
    sb = draw.textbbox((0, 0), sub, font=fs) if sub else (0, 0, 0, 0)
    content_w = max(tb[2] - tb[0], sb[2] - sb[0])
    bw = max(int(330 * eff), content_w + int(76 * eff))
    bh = int((148 if sub else 108) * eff)
    x1 = cx - bw // 2 + int(shake_x)
    y1 = cy - bh // 2
    x2 = cx + bw // 2 + int(shake_x)
    y2 = cy + bh // 2
    draw.rounded_rectangle([x1 + 7, y1 + 8, x2 + 7, y2 + 8], radius=int(26 * eff), fill=(0, 0, 0, 125))
    draw.rounded_rectangle([x1, y1, x2, y2], radius=int(26 * eff), fill=bg_rgba, outline=border_hex, width=max(2, int(5 * eff)))
    if pop_s > 0.60:
        ty = (cy - int(bh * 0.33) - tb[1] + int(4 * eff)) if sub else (cy - (tb[3] - tb[1]) // 2 - tb[1])
        draw.text((cx + int(shake_x) - (tb[2] - tb[0]) // 2 - tb[0], ty), title, font=ft, fill="#FFFFFF")
        if sub:
            draw.text(
                (cx + int(shake_x) - (sb[2] - sb[0]) // 2 - sb[0], cy + int(bh * 0.16) - sb[1]),
                sub,
                font=fs,
                fill="#ECFDF5",
            )


def draw_corner_pill(draw, text, x, y, outline_rgba, text_rgba, bg_rgba=(10, 14, 20, 210), scale=1.0):
    fp = FONT_MONO(int(26 * scale))
    tb = draw.textbbox((0, 0), text, font=fp)
    tw = tb[2] - tb[0]
    th = tb[3] - tb[1]
    pad_x = int(24 * scale)
    pad_y = int(13 * scale)
    draw.rounded_rectangle(
        [x, y, x + tw + pad_x * 2, y + th + pad_y * 2],
        radius=int(18 * scale),
        fill=bg_rgba,
        outline=outline_rgba,
        width=max(2, int(3 * scale)),
    )
    draw.text((x + pad_x - tb[0], y + pad_y - tb[1]), text, font=fp, fill=text_rgba)


def _wrap_text(draw, text, font, max_w, stroke_width):
    words = text.split()
    if not words:
        return []
    lines = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        bb = draw.textbbox((0, 0), cand, font=font, stroke_width=stroke_width)
        if (bb[2] - bb[0]) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def draw_shorts_caption(draw, text, w, h, accent="#10B981", is_vertical=False, pop_u=1.0):
    """Draw chunky white LilitaOne captions with thick dark stroke in platform safe zones."""
    if not text:
        return
    clean_text = text.strip().upper()
    pop = max(0.55, min(1.08, pop_u))
    base_sz = int((w * 0.082) if is_vertical else (h * 0.070))
    font_sz = max(24, int(round(base_sz * pop)))
    font = FONT_LILITA(font_sz)
    stroke_w = max(4, int(round(font_sz * 0.105)))
    shadow_off = max(3, int(round(font_sz * 0.075)))

    max_w = int(w * (0.86 if is_vertical else 0.84))
    lines = _wrap_text(draw, clean_text, font, max_w, stroke_w)
    line_gap = int(font_sz * 0.14)

    bboxes, widths, heights = [], [], []
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font, stroke_width=stroke_w)
        bboxes.append(bb)
        widths.append(bb[2] - bb[0])
        heights.append(bb[3] - bb[1])

    total_h = sum(heights) + line_gap * max(0, len(lines) - 1)
    anchor_y = int(h * (0.71 if is_vertical else 0.865))
    y = anchor_y - total_h // 2

    if accent and lines:
        bar_w = min(int(w * 0.24), max(widths) // 2 + 24)
        bar_y = y + total_h + max(8, int(font_sz * 0.16))
        draw.rounded_rectangle(
            [w // 2 - bar_w // 2, bar_y, w // 2 + bar_w // 2, bar_y + max(5, int(font_sz * 0.08))],
            radius=6,
            fill=accent,
        )

    for ln, bb, lw, lh in zip(lines, bboxes, widths, heights):
        x = w // 2 - lw // 2 - bb[0]
        ty = y - bb[1]
        draw.text(
            (x + shadow_off, ty + shadow_off),
            ln,
            font=font,
            fill=(0, 0, 0, 195),
            stroke_width=stroke_w,
            stroke_fill=(0, 0, 0, 195),
        )
        draw.text(
            (x, ty),
            ln,
            font=font,
            fill="#FFFFFF",
            stroke_width=stroke_w,
            stroke_fill="#0B0F16",
        )
        y += lh + line_gap


def render_end_card(
    local_t,
    w=1920,
    h=1080,
    title="STICKMAN STUDIO",
    subtitle="Made with $0 tools and zero excuses.",
    handle="@yourhandle",
    accent_rgb=(16, 185, 129),
):
    """Render a sleek dark-slate end card with soft blurred glow scaled for 16:9 or 9:16."""
    is_vertical = h > w
    scale = (w / 1080.0) if is_vertical else (h / 1080.0)

    img = Image.new("RGBA", (w, h), (11, 15, 22, 255))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    rx = int(w * (0.48 if is_vertical else 0.29))
    ry = int(h * (0.20 if is_vertical else 0.31))
    gd.ellipse([w // 2 - rx, h // 2 - ry, w // 2 + rx, h // 2 + ry], fill=(*accent_rgb, 36))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(16, int(65 * scale))))
    img = Image.alpha_composite(img, glow)
    draw = ImageDraw.Draw(img, "RGBA")

    fade = max(0.0, min(1.0, local_t / 0.45))
    a = int(255 * fade)

    # Stylized wooden divider bar with glowing tip
    sy = int(h * (0.38 if is_vertical else 0.31))
    half_len = int(165 * scale)
    draw.line([(w // 2 - half_len, sy), (w // 2 + half_len, sy)], fill=(120, 53, 15, a), width=max(6, int(18 * scale)))
    draw.line(
        [(w // 2 - half_len + int(3 * scale), sy), (w // 2 + half_len - int(3 * scale), sy)],
        fill=(222, 184, 135, a),
        width=max(4, int(12 * scale)),
    )
    tip_r = max(4, int(9 * scale))
    draw.ellipse(
        [w // 2 + half_len - tip_r, sy - tip_r, w // 2 + half_len + tip_r, sy + tip_r],
        fill=(*accent_rgb, a),
        outline=(6, 78, 59, a),
        width=max(1, int(3 * scale)),
    )

    title_sz = int((112 if is_vertical else 132) * scale)
    f_title = FONT_LILITA(title_sz)
    tb = draw.textbbox((0, 0), title, font=f_title)
    max_title_w = int(w * 0.88)
    while (tb[2] - tb[0]) > max_title_w and title_sz > 36:
        title_sz -= 6
        f_title = FONT_LILITA(title_sz)
        tb = draw.textbbox((0, 0), title, font=f_title)
    title_y = int(h * (0.42 if is_vertical else 0.365))
    draw.text(
        (w // 2 - (tb[2] - tb[0]) // 2 - tb[0], title_y - tb[1]),
        title,
        font=f_title,
        fill=(255, 255, 255, a),
    )

    sf = max(0.0, min(1.0, (local_t - 0.30) / 0.45))
    sa = int(255 * sf)
    sub_sz = int((38 if is_vertical else 42) * scale)
    f_sub = FONT_BOLD(sub_sz)
    sub_lines = _wrap_text(draw, subtitle, f_sub, int(w * 0.84), 0)
    sub_y = int(h * (0.525 if is_vertical else 0.555))
    for ln in sub_lines:
        sb = draw.textbbox((0, 0), ln, font=f_sub)
        draw.text(
            (w // 2 - (sb[2] - sb[0]) // 2 - sb[0], sub_y - sb[1]),
            ln,
            font=f_sub,
            fill=(226, 232, 240, sa),
        )
        sub_y += int(sub_sz * 1.38)

    if handle:
        f_hdl = FONT_MONO(int(36 * scale))
        hb = draw.textbbox((0, 0), handle, font=f_hdl)
        hw = hb[2] - hb[0]
        hh = hb[3] - hb[1]
        pad_x = int(36 * scale)
        pad_y = int(18 * scale)
        pill_y = int(h * (0.635 if is_vertical else 0.655))
        draw.rounded_rectangle(
            [w // 2 - hw // 2 - pad_x, pill_y, w // 2 + hw // 2 + pad_x, pill_y + hh + pad_y * 2],
            radius=int(28 * scale),
            fill=(6, 78, 59, sa),
            outline=(52, 211, 153, sa),
            width=max(2, int(4 * scale)),
        )
        draw.text((w // 2 - hw // 2 - hb[0], pill_y + pad_y - hb[1]), handle, font=f_hdl, fill=(110, 231, 183, sa))
    return img.convert("RGB")
