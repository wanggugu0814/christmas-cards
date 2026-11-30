#!/usr/bin/env python3
"""Visual & typographic enhancements for interactive Christmas greeting cards.

Provides:
1. Luxury multi-stop metallic foil photo frame renderer (Snell Roundhand + Didot serif
   pairing, double-line foil border, corner diamond/star filigree, cinema vignette).
2. Stage atmosphere (radial velvet spotlight shader, warm Bokeh lights & multi-depth
   snowfall canvas, refined typography & glassmorphism dock CSS).
3. Inside-card decorator JS (cotton paper texture, real 3D metallic foil double borders,
   corner ornaments, vintage Christmas postage stamp, embossed crimson wax seal,
   inside-left poetic emblem, and poised calligraphy typography).
4. Tactile wax-seal envelope opening overlay (unlocks mobile audio on tap).
"""

import math
import os

_ASSETS_FONTS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'fonts'
)

SCRIPT_TITLE_FONTS = [
    ('/System/Library/Fonts/Supplemental/SnellRoundhand.ttc', 1),
    ('/System/Library/Fonts/Supplemental/Apple Chancery.ttf', 0),
    (os.path.join(_ASSETS_FONTS, 'GreatVibes-Regular.ttf'), 0),
]

SERIF_SUB_FONTS = [
    ('/System/Library/Fonts/Supplemental/Didot.ttc', 0),
    ('/System/Library/Fonts/Supplemental/Bodoni 72 Smallcaps Book.ttf', 0),
    ('/System/Library/Fonts/Supplemental/Baskerville.ttc', 0),
    (os.path.join(_ASSETS_FONTS, 'Cinzel-Regular.ttf'), 0),
]

FOIL_PALETTES = {
    'gold': {
        'stops': [
            (0.00, (255, 244, 204)),
            (0.28, (242, 201, 112)),
            (0.54, (198, 146, 52)),
            (0.78, (252, 226, 152)),
            (1.00, (216, 168, 76)),
        ],
        'pick': [242, 204, 118],
    },
    'silver': {
        'stops': [
            (0.00, (255, 255, 255)),
            (0.30, (218, 226, 238)),
            (0.55, (158, 170, 190)),
            (0.80, (242, 246, 252)),
            (1.00, (192, 202, 218)),
        ],
        'pick': [224, 230, 240],
    },
    'rose': {
        'stops': [
            (0.00, (255, 234, 224)),
            (0.30, (238, 176, 158)),
            (0.56, (192, 122, 108)),
            (0.80, (248, 204, 188)),
            (1.00, (212, 148, 132)),
        ],
        'pick': [236, 178, 162],
    },
}


def _load_font(candidates, size):
    from PIL import ImageFont
    for path, idx in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size, index=idx)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_four_point_star(draw, cx, cy, r_outer, r_inner, fill):
    pts = []
    for i in range(8):
        angle = i * (math.pi / 4.0)
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
    draw.polygon(pts, fill=fill)


def _draw_corner_filigree(draw, x, y, sx, sy, size, fill):
    """Draw a delicate L-bracket + diamond filigree at a card corner."""
    arm = size
    inner = int(size * 0.42)
    draw.line([(x, y), (x + sx * arm, y)], fill=fill, width=2)
    draw.line([(x, y), (x, y + sy * arm)], fill=fill, width=2)
    draw.line([(x + sx * 10, y + sy * 10), (x + sx * inner, y + sy * 10)], fill=fill, width=1)
    draw.line([(x + sx * 10, y + sy * 10), (x + sx * 10, y + sy * inner)], fill=fill, width=1)
    _draw_four_point_star(draw, x + sx * 10, y + sy * 10, 7, 2.2, fill)


def _make_metallic_gradient(w, h, stops):
    """Generate a diagonal multi-stop metallic foil RGB image."""
    from PIL import Image
    grad = Image.new('RGB', (w, h))
    # Build a 1D LUT along diagonal coordinate t in [0, 1]
    lut_len = 512
    lut = []
    for i in range(lut_len):
        t = i / (lut_len - 1)
        c0 = stops[0][1]
        c1 = stops[-1][1]
        for k in range(len(stops) - 1):
            t0, col0 = stops[k]
            t1, col1 = stops[k + 1]
            if t0 <= t <= t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                c0 = tuple(int(col0[c] + (col1[c] - col0[c]) * u) for c in range(3))
                break
        lut.append(c0)

    # Create 1D diagonal ramp via resized small image for speed
    ramp_w, ramp_h = 256, 256
    ramp = Image.new('RGB', (ramp_w, ramp_h))
    px = ramp.load()
    for y in range(ramp_h):
        for x in range(ramp_w):
            t = (x * 0.65 + y * 0.35) / (ramp_w * 0.65 + ramp_h * 0.35)
            idx = min(lut_len - 1, max(0, int(t * (lut_len - 1))))
            px[x, y] = lut[idx]
    return ramp.resize((w, h), Image.BILINEAR)


def _draw_spaced_text(draw, cx, cy, text, font, fill, tracking=0.28):
    """Draw horizontally centered text with editorial letter-spacing."""
    chars = list(text)
    if not chars:
        return 0
    widths = [draw.textlength(ch, font=font) for ch in chars]
    gap = (sum(widths) / len(widths)) * tracking
    total_w = sum(widths) + gap * max(0, len(chars) - 1)
    cur_x = cx - total_w / 2.0
    for ch, cw_char in zip(chars, widths):
        draw.text((cur_x + cw_char / 2.0, cy), ch, fill=fill, font=font, anchor='mm')
        cur_x += cw_char + gap
    return total_w


def render_luxury_photo_frame(card, base_dir, skill_mod, tmp_dir):
    """Compose a luxury metallic-foil frame & typographic overlay onto a photo card."""
    pf = card.get('_photoFrame')
    if not pf:
        return card
    from PIL import Image, ImageDraw, ImageFilter

    opts = pf if isinstance(pf, dict) else {}
    title = str(opts.get('title', 'Merry Christmas'))
    subtitle = str(opts.get('subtitle', '2026'))
    eyebrow = str(opts.get('eyebrow', "SEASON'S GREETINGS"))
    foil_color = str(opts.get('foilColour') or opts.get('foilColor') or 'gold').lower()
    palette = FOIL_PALETTES.get(foil_color, FOIL_PALETTES['gold'])

    img_path = card['image'] if os.path.isabs(card['image']) else os.path.join(base_dir, card['image'])
    im = skill_mod.open_upright(img_path)
    iw, ih = im.size
    shape = card.get('shape', 'portrait')
    cw, ch = skill_mod.card_size(iw, ih, shape)
    cx, cy, sw, sh = skill_mod.cut_box(iw, ih, shape)
    cropped = im.crop((round(cx), round(cy), round(cx + sw), round(cy + sh))).resize((cw, ch), Image.LANCZOS)

    # Recessed museum mat-board (Passe-partout) frame so the photo feels physically inset
    mat_pad = int(cw * 0.042)
    mat_color = (22, 28, 26) if foil_color == 'gold' else (24, 22, 28) if foil_color == 'silver' else (30, 20, 22)
    mat_bg = Image.new('RGBA', (cw, ch), (*mat_color, 255))
    inner_w = cw - mat_pad * 2
    inner_h = ch - mat_pad * 2
    inset_photo = cropped.resize((inner_w, inner_h), Image.LANCZOS).convert('RGBA')
    mat_bg.paste(inset_photo, (mat_pad, mat_pad))

    # Crisp inner bevel shadow around the recessed photo cutout
    bevel = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bevel)
    for k in range(6):
        a = int(110 * (1.0 - k / 6.0))
        bd.rectangle(
            [mat_pad + k, mat_pad + k, cw - mat_pad - k, ch - mat_pad - k],
            outline=(6, 8, 10, a),
            width=1,
        )
    # Subtle warm highlight along the inner mat cut edge
    bd.rectangle(
        [mat_pad - 1, mat_pad - 1, cw - mat_pad + 1, ch - mat_pad + 1],
        outline=(255, 244, 220, 48),
        width=1,
    )
    rgba = Image.alpha_composite(mat_bg, bevel)

    # Top & bottom cinema vignette so metallic foil pops cleanly over snow or bright skies
    grad = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    top_end = int(ch * 0.14)
    for y in range(0, top_end):
        t = 1.0 - (y / max(1, top_end))
        alpha = int(105 * (t ** 1.6))
        gd.line([(0, y), (cw, y)], fill=(10, 14, 18, alpha))
    band_top = int(ch * 0.68)
    band_h = ch - band_top
    for y in range(band_top, ch):
        t = (y - band_top) / max(1, band_h)
        alpha = int(172 * (t ** 1.5))
        gd.line([(0, y), (cw, y)], fill=(10, 14, 18, alpha))
    rgba = Image.alpha_composite(rgba, grad)

    # Fonts: flowing script title + tracked luxury serif eyebrow/subtitle
    title_font = _load_font(SCRIPT_TITLE_FONTS, int(cw * 0.106))
    sub_font = _load_font(SERIF_SUB_FONTS, int(cw * 0.032))
    eye_font = _load_font(SERIF_SUB_FONTS, int(cw * 0.023))

    title_y = int(ch * 0.862)
    sub_y = int(ch * 0.928)
    top_y = int(ch * 0.056)

    # Build crisp white alpha mask for all foil elements (frame, corners, stars, typography)
    mask = Image.new('L', (cw, ch), 0)
    md = ImageDraw.Draw(mask)

    # Outer & inner double-line frame
    pad_o = int(cw * 0.032)
    pad_i = int(cw * 0.044)
    md.rectangle([pad_o, pad_o, cw - pad_o, ch - pad_o], outline=235, width=2)
    md.rectangle([pad_i, pad_i, cw - pad_i, ch - pad_i], outline=160, width=1)

    # Corner filigree
    c_len = int(cw * 0.055)
    _draw_corner_filigree(md, pad_o + 6, pad_o + 6, 1, 1, c_len, 255)
    _draw_corner_filigree(md, cw - pad_o - 6, pad_o + 6, -1, 1, c_len, 255)
    _draw_corner_filigree(md, pad_o + 6, ch - pad_o - 6, 1, -1, c_len, 255)
    _draw_corner_filigree(md, cw - pad_o - 6, ch - pad_o - 6, -1, -1, c_len, 255)

    # Top eyebrow + flanking stars & hairlines
    if eyebrow:
        ew = _draw_spaced_text(md, cw // 2, top_y, eyebrow.upper(), eye_font, 240, tracking=0.34)
        line_gap = ew / 2 + 24
        line_len = 56
        if cw // 2 - line_gap - line_len > pad_i + 24:
            md.line([(cw // 2 - line_gap - line_len, top_y), (cw // 2 - line_gap, top_y)], fill=200, width=1)
            md.line([(cw // 2 + line_gap, top_y), (cw // 2 + line_gap + line_len, top_y)], fill=200, width=1)
        _draw_four_point_star(md, cw // 2 - line_gap + 10, top_y, 7, 2.0, 255)
        _draw_four_point_star(md, cw // 2 + line_gap - 10, top_y, 7, 2.0, 255)

    # Main script title + flanking 4-point sparkle stars
    md.text((cw // 2, title_y), title, fill=255, font=title_font, anchor='mm')
    bbox = md.textbbox((cw // 2, title_y), title, font=title_font, anchor='mm')
    star_lx = max(pad_i + 34, bbox[0] - 32)
    star_rx = min(cw - pad_i - 34, bbox[2] + 32)
    _draw_four_point_star(md, star_lx, title_y - 4, 15, 3.6, 255)
    _draw_four_point_star(md, star_rx, title_y - 4, 15, 3.6, 255)
    _draw_four_point_star(md, star_lx - 20, title_y + 15, 7, 2.0, 220)
    _draw_four_point_star(md, star_rx + 20, title_y + 15, 7, 2.0, 220)

    # Tracked serif subtitle + side hairlines
    if subtitle:
        sw_txt = _draw_spaced_text(md, cw // 2, sub_y, subtitle.upper(), sub_font, 245, tracking=0.36)
        half_s = sw_txt / 2 + 22
        md.line([(half_s and (cw // 2 - half_s - 76), sub_y), (cw // 2 - half_s, sub_y)], fill=210, width=2)
        md.line([(cw // 2 + half_s, sub_y), (cw // 2 + half_s + 76, sub_y)], fill=210, width=2)

    # Soft drop-shadow behind the foil mask
    shadow_alpha = mask.filter(ImageFilter.GaussianBlur(radius=7))
    shadow_layer = Image.new('RGBA', (cw, ch), (8, 10, 14, 0))
    shadow_layer.putalpha(shadow_alpha.point(lambda a: int(a * 0.68)))
    # Offset shadow down by 3px
    shadow_shifted = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    shadow_shifted.paste(shadow_layer, (0, 3))
    rgba = Image.alpha_composite(rgba, shadow_shifted)

    # Apply multi-stop metallic foil gradient through the mask
    foil_rgb = _make_metallic_gradient(cw, ch, palette['stops'])
    foil_rgba = foil_rgb.convert('RGBA')
    foil_rgba.putalpha(mask)
    rgba = Image.alpha_composite(rgba, foil_rgba)

    final_rgb = rgba.convert('RGB')
    framed_path = os.path.join(tmp_dir, 'framed-cover.jpg')
    final_rgb.save(framed_path, 'JPEG', quality=94, optimize=True)

    updated = dict(card)
    updated['image'] = framed_path
    updated['foil'] = {
        'colour': foil_color,
        'on': 'colour',
        'pick': palette['pick'],
        'amount': 0.22,
        'border': False,
        'area': [
            [pad_o - 4, pad_o - 4, cw - (pad_o - 4) * 2, int(ch * 0.11)],
            [pad_o - 4, int(ch * 0.78), cw - (pad_o - 4) * 2, int(ch * 0.20)],
            [pad_o - 4, pad_o - 4, int(cw * 0.03), ch - (pad_o - 4) * 2],
            [cw - pad_o - int(cw * 0.025), pad_o - 4, int(cw * 0.03), ch - (pad_o - 4) * 2],
        ],
    }
    return updated


STAGE_CSS = """
:root {
  --serif-lux: 'Didot', 'Bodoni MT', 'Baskerville', 'Songti SC', 'Noto Serif SC', Georgia, serif;
}
.gc-canvas {
  z-index: 1;
}
.gc-atmosphere {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 2;
  mix-blend-mode: screen;
  opacity: 0;
  transition: opacity 1.1s ease 0.2s;
}
.gc[data-ready] .gc-atmosphere {
  opacity: 1;
}
.gc-head {
  z-index: 4;
}
.gc-heading {
  font-family: 'CardCalligraphy', 'Caveat', cursive;
  letter-spacing: 0.04em;
}
.gc-hint {
  z-index: 4;
  padding: 6px 14px;
  border-radius: 14px;
  font-size: 12px;
  line-height: 1.45;
  background: rgba(12, 16, 18, 0.45);
  border: 1px solid rgba(244, 214, 152, 0.22);
  -webkit-backdrop-filter: blur(10px);
  backdrop-filter: blur(10px);
  letter-spacing: 0.02em;
  animation: gcHintPulse 3.2s ease-in-out infinite;
}
@keyframes gcHintPulse {
  0%, 100% { opacity: 0.78; }
  50% { opacity: 1; }
}
.gc-dock {
  z-index: 4;
}
.gc-envelope {
  position: fixed;
  inset: 0;
  z-index: 40;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: radial-gradient(circle at 50% 42%, rgba(28, 38, 34, 0.94), rgba(8, 12, 11, 0.98));
  -webkit-backdrop-filter: blur(16px);
  backdrop-filter: blur(16px);
  transition: opacity 0.75s cubic-bezier(0.22, 1, 0.36, 1), transform 0.75s cubic-bezier(0.22, 1, 0.36, 1);
}
.gc-envelope[data-opening] {
  opacity: 0;
  transform: scale(1.06);
  pointer-events: none;
}
.gc-env-card {
  position: relative;
  width: min(340px, 86vw);
  aspect-ratio: 4 / 3;
  border-radius: 14px;
  background: linear-gradient(145deg, #1b3028 0%, #101f19 55%, #0c1713 100%);
  border: 1px solid rgba(232, 194, 114, 0.38);
  box-shadow: 0 28px 65px rgba(0, 0, 0, 0.65), inset 0 0 0 6px rgba(232, 194, 114, 0.07);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  overflow: hidden;
  transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.35s ease;
}
.gc-env-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 34px 72px rgba(0, 0, 0, 0.72), 0 0 28px rgba(232, 194, 114, 0.16);
}
.gc-env-flap {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 54%;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.06), rgba(0, 0, 0, 0.14));
  clip-path: polygon(0 0, 100% 0, 50% 100%);
  border-bottom: 1px solid rgba(232, 194, 114, 0.25);
  transform-origin: top center;
  transition: transform 0.6s cubic-bezier(0.22, 1, 0.36, 1);
}
.gc-envelope[data-opening] .gc-env-flap {
  transform: rotateX(160deg);
}
.gc-env-eyebrow {
  position: relative;
  z-index: 2;
  font-family: var(--serif-lux);
  font-size: 10px;
  letter-spacing: 0.32em;
  text-transform: uppercase;
  color: rgba(242, 212, 148, 0.78);
  margin-bottom: 6px;
}
.gc-env-title {
  position: relative;
  z-index: 2;
  font-family: 'CardCalligraphy', 'Caveat', cursive;
  font-size: clamp(22px, 5.2vw, 28px);
  color: #f8e5bd;
  text-shadow: 0 2px 12px rgba(0, 0, 0, 0.45);
  margin: 0 0 18px;
  padding: 0 18px;
  text-align: center;
}
.gc-wax-seal {
  position: relative;
  z-index: 3;
  width: 62px;
  height: 62px;
  border-radius: 50%;
  border: 2px solid rgba(248, 212, 138, 0.52);
  background: radial-gradient(circle at 32% 30%, #c9383c 0%, #8f1d22 65%, #5c1014 100%);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.55), inset 0 2px 6px rgba(255, 190, 180, 0.28);
  display: grid;
  place-items: center;
  color: #fae1a6;
  cursor: pointer;
  animation: gcSealGlow 2.4s ease-in-out infinite;
}
@keyframes gcSealGlow {
  0%, 100% { box-shadow: 0 8px 20px rgba(0, 0, 0, 0.55), 0 0 0 0 rgba(232, 194, 114, 0.35); }
  50% { box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6), 0 0 0 10px rgba(232, 194, 114, 0); }
}
.gc-env-tip {
  margin-top: 22px;
  font-size: 13px;
  letter-spacing: 0.14em;
  color: rgba(244, 224, 182, 0.8);
}
"""


INSIDE_DECORATOR_JS = r"""
<script>
(() => {
  const SERIF = "'Didot', 'Bodoni MT', 'Baskerville', 'Songti SC', Georgia, serif";
  const CALLIGRAPHY = "'CardCalligraphy', 'Caveat', cursive";

  function drawStar(ctx, cx, cy, rOut, rIn) {
    ctx.beginPath();
    for (let i = 0; i < 8; i++) {
      const a = i * Math.PI / 4;
      const r = i % 2 === 0 ? rOut : rIn;
      const x = cx + Math.cos(a) * r;
      const y = cy + Math.sin(a) * r;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.closePath();
    ctx.fill();
  }

  function drawCorner(ctx, x, y, sx, sy, len) {
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + sx * len, y);
    ctx.moveTo(x, y);
    ctx.lineTo(x, y + sy * len);
    ctx.stroke();
    drawStar(ctx, x + sx * (len * 0.18), y + sy * (len * 0.18), len * 0.13, len * 0.04);
  }

  function addPaperGrain(ctx, w, h) {
    ctx.save();
    const grad = ctx.createRadialGradient(w * 0.5, h * 0.45, w * 0.08, w * 0.5, h * 0.5, w * 0.82);
    grad.addColorStop(0, 'rgba(255, 253, 248, 0.35)');
    grad.addColorStop(1, 'rgba(218, 204, 180, 0.22)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // Subtle cotton fiber specks
    let seed = 20261225;
    const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
    ctx.fillStyle = 'rgba(130, 112, 92, 0.04)';
    for (let i = 0; i < 900; i++) {
      ctx.fillRect(rand() * w, rand() * h, 1.5, 1.5);
    }
    ctx.restore();
  }

  function drawFoilFrames(pg, mg, w, h, foilRgb, isHolo) {
    const padO = w * 0.048;
    const padI = w * 0.064;
    const cornerLen = w * 0.075;
    const drawOn = (ctx, color, lineW) => {
      ctx.save();
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.lineWidth = lineW;
      ctx.strokeRect(padO, padO, w - padO * 2, h - padO * 2);
      ctx.lineWidth = Math.max(1, lineW * 0.55);
      ctx.strokeRect(padI, padI, w - padI * 2, h - padI * 2);
      drawCorner(ctx, padO + lineW * 3, padO + lineW * 3, 1, 1, cornerLen);
      drawCorner(ctx, w - padO - lineW * 3, padO + lineW * 3, -1, 1, cornerLen);
      drawCorner(ctx, padO + lineW * 3, h - padO - lineW * 3, 1, -1, cornerLen);
      drawCorner(ctx, w - padO - lineW * 3, h - padO - lineW * 3, -1, -1, cornerLen);
      ctx.restore();
    };
    drawOn(pg, foilRgb, Math.max(1.5, w * 0.0028));
    if (mg) drawOn(mg, `rgb(245, ${isHolo ? 210 : 0}, 125)`, Math.max(2, w * 0.0036));
  }

  function drawTopHeaderAndStamp(pg, mg, w, h, foilRgb, isHolo) {
    const topY = h * 0.115;
    const drawTextAndRule = (ctx, color) => {
      ctx.save();
      ctx.fillStyle = color;
      ctx.strokeStyle = color;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = `600 ${w * 0.022}px ${SERIF}`;
      try { ctx.letterSpacing = `${w * 0.006}px`; } catch {}
      ctx.fillText('SEASON\u2019S GREETINGS \u00B7 2026', w * 0.5, topY);
      try { ctx.letterSpacing = '0px'; } catch {}
      ctx.lineWidth = Math.max(1, w * 0.0018);
      const ry = topY + w * 0.032;
      ctx.beginPath();
      ctx.moveTo(w * 0.24, ry);
      ctx.lineTo(w * 0.45, ry);
      ctx.moveTo(w * 0.55, ry);
      ctx.lineTo(w * 0.76, ry);
      ctx.stroke();
      drawStar(ctx, w * 0.5, ry, w * 0.011, w * 0.0035);
      ctx.restore();
    };
    drawTextAndRule(pg, foilRgb);
    if (mg) drawTextAndRule(mg, `rgb(255, ${isHolo ? 210 : 0}, 130)`);

    // Vintage postage stamp in top-right corner
    const sw = w * 0.11;
    const sh = sw * 1.22;
    const sx = w * 0.80;
    const sy = h * 0.088;
    pg.save();
    pg.translate(sx + sw / 2, sy + sh / 2);
    pg.rotate(0.05);
    pg.fillStyle = '#f5ebd8';
    pg.strokeStyle = 'rgba(154, 42, 46, 0.72)';
    pg.lineWidth = Math.max(1.2, w * 0.002);
    pg.fillRect(-sw / 2, -sh / 2, sw, sh);
    pg.setLineDash([w * 0.006, w * 0.005]);
    pg.strokeRect(-sw / 2, -sh / 2, sw, sh);
    pg.setLineDash([]);
    pg.fillStyle = 'rgba(154, 42, 46, 0.85)';
    pg.fillRect(-sw * 0.36, -sh * 0.34, sw * 0.72, sh * 0.48);
    pg.fillStyle = '#f7e5b7';
    drawStar(pg, 0, -sh * 0.10, sw * 0.16, sw * 0.05);
    pg.fillStyle = 'rgba(128, 32, 36, 0.85)';
    pg.font = `600 ${w * 0.013}px ${SERIF}`;
    pg.textAlign = 'center';
    pg.textBaseline = 'middle';
    pg.fillText('DEC 25', 0, sh * 0.31);
    pg.restore();
  }

  function drawWaxSeal(pg, mg, w, h, isHolo) {
    const cx = w * 0.5;
    const cy = h * 0.865;
    const r = w * 0.044;
    pg.save();
    pg.shadowColor = 'rgba(30, 12, 10, 0.32)';
    pg.shadowBlur = r * 0.35;
    pg.shadowOffsetY = r * 0.14;
    const grad = pg.createRadialGradient(cx - r * 0.3, cy - r * 0.3, r * 0.1, cx, cy, r);
    grad.addColorStop(0, '#cf3d42');
    grad.addColorStop(0.7, '#941f24');
    grad.addColorStop(1, '#631115');
    pg.fillStyle = grad;
    pg.beginPath();
    pg.arc(cx, cy, r, 0, Math.PI * 2);
    pg.fill();
    pg.shadowColor = 'transparent';
    pg.strokeStyle = 'rgba(246, 214, 144, 0.65)';
    pg.lineWidth = Math.max(1, r * 0.08);
    pg.beginPath();
    pg.arc(cx, cy, r * 0.76, 0, Math.PI * 2);
    pg.stroke();
    pg.fillStyle = '#f6d88e';
    drawStar(pg, cx, cy, r * 0.42, r * 0.13);
    pg.restore();

    if (mg) {
      mg.save();
      mg.strokeStyle = `rgb(255, ${isHolo ? 210 : 0}, 120)`;
      mg.fillStyle = `rgb(255, ${isHolo ? 210 : 0}, 120)`;
      mg.lineWidth = Math.max(1.5, r * 0.1);
      mg.beginPath();
      mg.arc(cx, cy, r * 0.76, 0, Math.PI * 2);
      mg.stroke();
      drawStar(mg, cx, cy, r * 0.42, r * 0.13);
      mg.restore();
    }
  }

  function drawWatermarkPattern(ctx, w, h) {
    ctx.save();
    ctx.fillStyle = 'rgba(168, 146, 112, 0.045)';
    const stepX = w * 0.16;
    const stepY = w * 0.16;
    for (let row = 0, y = h * 0.14; y < h * 0.88; y += stepY, row++) {
      const offsetX = (row % 2) * (stepX * 0.5);
      for (let x = w * 0.12 + offsetX; x < w * 0.90; x += stepX) {
        drawStar(ctx, x, y, w * 0.014, w * 0.0032);
      }
    }
    ctx.restore();
  }

  function drawSpineGutterShadow(ctx, w, h, side) {
    ctx.save();
    const span = w * 0.11;
    const grad = side === 'left'
      ? ctx.createLinearGradient(w - span, 0, w, 0)
      : ctx.createLinearGradient(0, 0, span, 0);
    if (side === 'left') {
      grad.addColorStop(0, 'rgba(32, 24, 18, 0)');
      grad.addColorStop(0.7, 'rgba(32, 24, 18, 0.07)');
      grad.addColorStop(1, 'rgba(24, 18, 14, 0.22)');
      ctx.fillStyle = grad;
      ctx.fillRect(w - span, 0, span, h);
    } else {
      grad.addColorStop(0, 'rgba(24, 18, 14, 0.22)');
      grad.addColorStop(0.3, 'rgba(32, 24, 18, 0.07)');
      grad.addColorStop(1, 'rgba(32, 24, 18, 0)');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, span, h);
    }
    ctx.restore();
  }

  window.__gcDecorateInside = function(leftPage, rightPage, insertPage, backPage, cardMeta) {
    const isSilver = cardMeta && cardMeta.tint === 'silver';
    const isHolo = cardMeta && cardMeta.tint === 'holo';
    const foilRgb = isSilver ? 'rgb(168, 178, 194)' : 'rgb(188, 142, 58)';

    // Decorate insert letter paper
    if (insertPage && insertPage.pg) {
      addPaperGrain(insertPage.pg, insertPage.w, insertPage.h);
      drawWatermarkPattern(insertPage.pg, insertPage.w, insertPage.h);
      drawFoilFrames(insertPage.pg, insertPage.mg, insertPage.w, insertPage.h, foilRgb, isHolo);
      drawTopHeaderAndStamp(insertPage.pg, insertPage.mg, insertPage.w, insertPage.h, foilRgb, isHolo);
      drawWaxSeal(insertPage.pg, insertPage.mg, insertPage.w, insertPage.h, isHolo);
    }

    // Decorate left inner page if it doesn't already have lifted motifs
    const hasLeftMotifs = cardMeta && cardMeta.motifs && Array.isArray(cardMeta.motifs.left) && cardMeta.motifs.left.length > 0;
    if (leftPage && leftPage.pg && !hasLeftMotifs) {
      drawFoilFrames(leftPage.pg, leftPage.mg, leftPage.w, leftPage.h, foilRgb, isHolo);
      const drawQuote = (ctx, color) => {
        ctx.save();
        ctx.fillStyle = color;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        drawStar(ctx, leftPage.w * 0.5, leftPage.h * 0.41, leftPage.w * 0.032, leftPage.w * 0.01);
        ctx.font = `500 ${leftPage.w * 0.044}px ${CALLIGRAPHY}`;
        ctx.fillText('Merry Christmas', leftPage.w * 0.5, leftPage.h * 0.49);
        ctx.font = `500 ${leftPage.w * 0.019}px ${SERIF}`;
        try { ctx.letterSpacing = `${leftPage.w * 0.005}px`; } catch {}
        ctx.fillText('WARMEST WISHES FOR THE SEASON', leftPage.w * 0.5, leftPage.h * 0.555);
        try { ctx.letterSpacing = '0px'; } catch {}
        ctx.restore();
      };
      drawQuote(leftPage.pg, foilRgb);
      if (leftPage.mg) drawQuote(leftPage.mg, `rgb(255, ${isHolo ? 210 : 0}, 130)`);
    }

    // Physical spine crease shadows on both inner pages
    if (leftPage && leftPage.pg) drawSpineGutterShadow(leftPage.pg, leftPage.w, leftPage.h, 'left');
    if (rightPage && rightPage.pg) drawSpineGutterShadow(rightPage.pg, rightPage.w, rightPage.h, 'right');

    // Decorate back cover with matching 3D foil frame & editorial colophon
    if (backPage && backPage.pg) {
      addPaperGrain(backPage.pg, backPage.w, backPage.h);
      drawFoilFrames(backPage.pg, backPage.mg, backPage.w, backPage.h, foilRgb, isHolo);
      const drawColophon = (ctx, color) => {
        ctx.save();
        ctx.fillStyle = color;
        ctx.strokeStyle = color;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        drawStar(ctx, backPage.w * 0.5, backPage.h * 0.36, backPage.w * 0.026, backPage.w * 0.008);
        ctx.font = `600 ${backPage.w * 0.017}px ${SERIF}`;
        try { ctx.letterSpacing = `${backPage.w * 0.005}px`; } catch {}
        ctx.fillText('HANDCRAFTED EDITION \u00B7 2026', backPage.w * 0.5, backPage.h * 0.43);
        try { ctx.letterSpacing = '0px'; } catch {}
        ctx.lineWidth = Math.max(1, backPage.w * 0.0016);
        ctx.beginPath();
        ctx.moveTo(backPage.w * 0.34, backPage.h * 0.47);
        ctx.lineTo(backPage.w * 0.66, backPage.h * 0.47);
        ctx.stroke();
        ctx.restore();
      };
      drawColophon(backPage.pg, foilRgb);
      if (backPage.mg) drawColophon(backPage.mg, `rgb(255, ${isHolo ? 210 : 0}, 130)`);
    }
  };
})();
</script>
"""


ATMOSPHERE_JS = r"""
<script>
(() => {
  const root = document.querySelector('.gc');
  if (!root) return;
  const canvas = document.createElement('canvas');
  canvas.className = 'gc-atmosphere';
  canvas.setAttribute('aria-hidden', 'true');
  root.appendChild(canvas);

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  let w = 0, h = 0, dpr = 1;
  const flakes = [];
  const bokehs = [];
  const stars = [];
  const bursts = [];

  window.__gcBurstGoldDust = function(cx, cy, count = 48) {
    const originX = cx ?? w * 0.5;
    const originY = cy ?? h * 0.45;
    const colors = ['255, 224, 144', '255, 242, 198', '242, 186, 86', '255, 198, 160'];
    for (let i = 0; i < count; i++) {
      const ang = Math.random() * Math.PI * 2;
      const spd = 1.6 + Math.random() * 5.2;
      bursts.push({
        x: originX + (Math.random() - 0.5) * 32,
        y: originY + (Math.random() - 0.5) * 32,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd - 1.4,
        r: 1.4 + Math.random() * 2.8,
        life: 1.0,
        decay: 0.012 + Math.random() * 0.015,
        color: colors[i % colors.length],
        star: i % 3 === 0,
      });
    }
  };

  // Trigger gold dust burst when the card opens
  const openBtn = document.querySelector('[data-act="open"]');
  if (openBtn) {
    const obs = new MutationObserver(() => {
      if (openBtn.hasAttribute('data-on')) {
        window.__gcBurstGoldDust(w * 0.5, h * 0.44, 44);
      }
    });
    obs.observe(openBtn, { attributes: true, attributeFilter: ['data-on'] });
  }

  // Subtle mobile gyroscope tilt so 3D metallic foil shimmers as you tilt your phone
  const glCanvas = document.querySelector('.gc-canvas');
  let isDragging = false;
  if (glCanvas) {
    glCanvas.addEventListener('pointerdown', () => { isDragging = true; });
    window.addEventListener('pointerup', () => { isDragging = false; });
    window.addEventListener('pointercancel', () => { isDragging = false; });
    let lastGyro = 0;
    window.addEventListener('deviceorientation', (ev) => {
      if (isDragging || ev.gamma == null || ev.beta == null) return;
      const now = performance.now();
      if (now - lastGyro < 33) return;
      lastGyro = now;
      const gx = Math.max(-28, Math.min(28, ev.gamma)) / 28;
      const gy = Math.max(-25, Math.min(25, ev.beta - 45)) / 25;
      const cx = w * (0.5 + gx * 0.38);
      const cy = h * (0.5 + gy * 0.34);
      try {
        glCanvas.dispatchEvent(new PointerEvent('pointermove', {
          clientX: cx,
          clientY: cy,
          pointerType: 'mouse',
          bubbles: false,
        }));
      } catch {}
    });
  }

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = window.innerWidth;
    h = window.innerHeight;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function initParticles() {
    flakes.length = 0;
    bokehs.length = 0;
    stars.length = 0;
    const flakeCount = w < 640 ? 34 : 52;
    for (let i = 0; i < flakeCount; i++) {
      flakes.push({
        x: Math.random() * w,
        y: Math.random() * h,
        r: 1.0 + Math.random() * 2.4,
        vy: 0.35 + Math.random() * 0.85,
        vx: (Math.random() - 0.5) * 0.35,
        phase: Math.random() * Math.PI * 2,
        alpha: 0.22 + Math.random() * 0.45,
      });
    }
    const bokehPalette = [
      '255, 214, 132',
      '255, 184, 108',
      '236, 120, 108',
      '255, 240, 198',
    ];
    for (let i = 0; i < 16; i++) {
      // Keep bokeh primarily along outer frame so center card stays crisp
      const edgeX = i % 2 === 0 ? Math.random() * 0.24 : 0.76 + Math.random() * 0.24;
      bokehs.push({
        x: edgeX * w,
        y: Math.random() * h,
        r: 22 + Math.random() * 54,
        color: bokehPalette[i % bokehPalette.length],
        phase: Math.random() * Math.PI * 2,
        speed: 0.008 + Math.random() * 0.012,
        drift: 0.15 + Math.random() * 0.25,
      });
    }
    for (let i = 0; i < 18; i++) {
      stars.push({
        x: Math.random() * w,
        y: Math.random() * h,
        r: 2.5 + Math.random() * 3.5,
        phase: Math.random() * Math.PI * 2,
        speed: 0.02 + Math.random() * 0.03,
      });
    }
  }

  resize();
  initParticles();
  window.addEventListener('resize', () => { resize(); initParticles(); });

  let t = 0;
  function frame() {
    t += 1;
    ctx.clearRect(0, 0, w, h);

    // Warm out-of-focus bokeh lights
    for (const b of bokehs) {
      b.phase += b.speed;
      const a = 0.06 + 0.08 * (0.5 + 0.5 * Math.sin(b.phase));
      const bx = b.x + Math.sin(b.phase * 0.7) * 8;
      const by = b.y + Math.cos(b.phase * 0.5) * 6;
      const g = ctx.createRadialGradient(bx, by, 0, bx, by, b.r);
      g.addColorStop(0, `rgba(${b.color}, ${a})`);
      g.addColorStop(0.55, `rgba(${b.color}, ${a * 0.45})`);
      g.addColorStop(1, `rgba(${b.color}, 0)`);
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(bx, by, b.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // Gentle snow
    for (const f of flakes) {
      f.phase += 0.02;
      f.y += f.vy;
      f.x += f.vx + Math.sin(f.phase) * 0.25;
      if (f.y > h + 8) { f.y = -8; f.x = Math.random() * w; }
      if (f.x > w + 8) f.x = -8;
      if (f.x < -8) f.x = w + 8;
      ctx.fillStyle = `rgba(255, 250, 240, ${f.alpha})`;
      ctx.beginPath();
      ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // Subtle 4-point twinkling star dust
    for (const s of stars) {
      s.phase += s.speed;
      const pulse = Math.max(0, Math.sin(s.phase));
      if (pulse < 0.2) continue;
      ctx.save();
      ctx.translate(s.x, s.y);
      ctx.fillStyle = `rgba(255, 232, 178, ${pulse * 0.42})`;
      ctx.beginPath();
      for (let i = 0; i < 8; i++) {
        const ang = i * Math.PI / 4;
        const rad = i % 2 === 0 ? s.r * pulse : s.r * 0.22 * pulse;
        const px = Math.cos(ang) * rad;
        const py = Math.sin(ang) * rad;
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    // Gold dust burst particles
    for (let i = bursts.length - 1; i >= 0; i--) {
      const b = bursts[i];
      b.x += b.vx;
      b.y += b.vy;
      b.vx *= 0.965;
      b.vy = b.vy * 0.965 + 0.055;
      b.life -= b.decay;
      if (b.life <= 0) { bursts.splice(i, 1); continue; }
      ctx.save();
      ctx.fillStyle = `rgba(${b.color}, ${b.life * 0.92})`;
      if (b.star) {
        ctx.translate(b.x, b.y);
        ctx.beginPath();
        for (let k = 0; k < 8; k++) {
          const ang = k * Math.PI / 4;
          const rad = k % 2 === 0 ? b.r * 2.1 : b.r * 0.45;
          const px = Math.cos(ang) * rad;
          const py = Math.sin(ang) * rad;
          if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.closePath();
        ctx.fill();
      } else {
        ctx.beginPath();
        ctx.arc(b.x, b.y, b.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
</script>
"""


ENVELOPE_HTML_TEMPLATE = """
<div class="gc-envelope" id="gcEnvelope" role="dialog" aria-label="拆开圣诞信封">
  <div class="gc-env-card" id="gcEnvCard" tabindex="0" role="button" aria-label="点击火漆印章拆开贺卡">
    <div class="gc-env-flap"></div>
    <span class="gc-env-eyebrow">SEASON'S GREETINGS · 2026</span>
    <h2 class="gc-env-title">__ENV_TITLE__</h2>
    <div class="gc-wax-seal" aria-hidden="true">
      <svg viewBox="0 0 24 24" width="24" height="24" fill="currentColor">
        <path d="M12 2l2.1 6.4L20.5 10l-6.4 2.1L12 18.5l-2.1-6.4L3.5 10l6.4-2.1z"/>
      </svg>
    </div>
  </div>
  <p class="gc-env-tip">轻触火漆印章 · 拆开 3D 圣诞贺卡</p>
</div>
<script>
(() => {
  const env = document.getElementById('gcEnvelope');
  const cardBtn = document.getElementById('gcEnvCard');
  if (!env || !cardBtn) return;

  function openEnvelope() {
    if (env.hasAttribute('data-opening')) return;
    env.setAttribute('data-opening', '');
    if (window.__gcSfx) window.__gcSfx.playSealBreak();
    if (window.__gcBurstGoldDust) {
      window.__gcBurstGoldDust(window.innerWidth * 0.5, window.innerHeight * 0.46, 56);
    }
    if (typeof DeviceOrientationEvent !== 'undefined' && typeof DeviceOrientationEvent.requestPermission === 'function') {
      DeviceOrientationEvent.requestPermission().catch(() => {});
    }
    // Trigger any BGM button if not yet playing so first tap unlocks mobile audio
    const bgmBtn = document.querySelector('.gc-bgm');
    if (bgmBtn && !bgmBtn.hasAttribute('data-on')) {
      try { bgmBtn.click(); } catch {}
    }
    setTimeout(() => { env.remove(); }, 780);
  }

  cardBtn.addEventListener('click', openEnvelope);
  cardBtn.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      openEnvelope();
    }
  });
})();
</script>
"""


SFX_AND_PERSONALIZE_JS = r"""
<script>
(() => {
  // 1. URL query personalization (?to=...&from=...&msg=...) without rebuilding
  const params = new URLSearchParams(location.search);
  const toName = (params.get('to') || '').trim().slice(0, 24);
  const fromName = (params.get('from') || '').trim().slice(0, 24);
  const customMsg = (params.get('msg') || '').trim().slice(0, 400);

  if (toName || fromName || customMsg) {
    const dataEl = document.getElementById('card-data');
    if (dataEl) {
      try {
        const data = JSON.parse(dataEl.textContent);
        const card = Array.isArray(data.cards) ? data.cards[0] : null;
        if (card) {
          if (customMsg) {
            card.message = customMsg;
          } else {
            let msg = String(card.message || '');
            if (toName) {
              if (/^(亲爱的|Dear\s|To\s)/i.test(msg)) {
                msg = msg.replace(/^[^\n]+/, `亲爱的 ${toName}：`);
              } else {
                msg = `亲爱的 ${toName}：\n\n${msg}`;
              }
            }
            if (fromName) {
              if (/^--[ \t]*.+$/m.test(msg)) {
                msg = msg.replace(/^--[ \t]*.+$/m, `-- ${fromName}`);
              } else {
                msg = `${msg}\n-- ${fromName}`;
              }
              if (Array.isArray(card.signature) && card.signature.length >= 2) {
                card.signature[1] = fromName;
              }
            }
            card.message = msg;
          }
          dataEl.textContent = JSON.stringify(data);
        }
      } catch {}
    }
    if (toName) {
      const envTitle = document.querySelector('.gc-env-title');
      if (envTitle) envTitle.textContent = `To ${toName}`;
    }
  }

  // 2. Zero-dependency Web Audio Foley SFX (seal break, paper flip, wind chime)
  let sfxCtx = null;
  function getSfxCtx() {
    if (!sfxCtx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) sfxCtx = new AC();
    }
    if (sfxCtx && sfxCtx.state === 'suspended') {
      sfxCtx.resume().catch(() => {});
    }
    return sfxCtx;
  }

  function playNoiseBurst(dur, freqStart, freqEnd, gainPeak) {
    const c = getSfxCtx();
    if (!c) return;
    const len = Math.floor(c.sampleRate * dur);
    const buf = c.createBuffer(1, len, c.sampleRate);
    const ch = buf.getChannelData(0);
    for (let i = 0; i < len; i++) {
      ch[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 1.6);
    }
    const src = c.createBufferSource();
    src.buffer = buf;
    const filter = c.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.setValueAtTime(freqStart, c.currentTime);
    filter.frequency.exponentialRampToValueAtTime(freqEnd, c.currentTime + dur);
    filter.Q.value = 1.4;
    const gain = c.createGain();
    gain.gain.setValueAtTime(0.001, c.currentTime);
    gain.gain.linearRampToValueAtTime(gainPeak, c.currentTime + 0.025);
    gain.gain.exponentialRampToValueAtTime(0.0005, c.currentTime + dur);
    src.connect(filter).connect(gain).connect(c.destination);
    src.start();
  }

  function playTone(freq, delay, dur, peak) {
    const c = getSfxCtx();
    if (!c) return;
    const t0 = c.currentTime + delay;
    const osc = c.createOscillator();
    const g = c.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(freq, t0);
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.linearRampToValueAtTime(peak, t0 + 0.015);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    osc.connect(g).connect(c.destination);
    osc.start(t0);
    osc.stop(t0 + dur + 0.02);
  }

  window.__gcSfx = {
    playSealBreak() {
      playNoiseBurst(0.28, 900, 2600, 0.09);
      playTone(1046.5, 0.05, 0.55, 0.045);
      playTone(1318.5, 0.12, 0.65, 0.045);
      playTone(1567.98, 0.20, 0.85, 0.04);
    },
    playPageFlip() {
      playNoiseBurst(0.32, 650, 1900, 0.075);
    },
    playSparkle() {
      playTone(1567.98, 0.0, 0.35, 0.028);
      playTone(2093.0, 0.06, 0.42, 0.024);
    },
  };

  document.querySelector('[data-act="open"]')?.addEventListener('click', () => window.__gcSfx.playPageFlip());
  document.querySelector('[data-act="turn"]')?.addEventListener('click', () => window.__gcSfx.playPageFlip());
  document.querySelector('.gc-canvas')?.addEventListener('pointerup', (e) => {
    if (e.isPrimary) window.__gcSfx.playSparkle();
  });
})();
</script>
"""
