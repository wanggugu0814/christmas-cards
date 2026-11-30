#!/usr/bin/env python3
"""Enhanced Christmas greeting card builder.

Wraps the interactive-greeting-card skill's make_card.py without modifying it, adding:
1. Reliable offline Chinese handwriting font embedding (LongCang / ZhiMangXing / Yozai / WenKai,
   all SIL OFL 1.1) with FontFace loading barrier so Canvas NEVER falls back to system sans-serif,
   plus balanced Chinese line height & typography.
2. Velvet Christmas stage themes ("_theme": "forest-gold" | "christmas-night" | "velvet-red" |
   "warm-cream" | "light") with subtle vignette glow so cards look luxurious rather than plain white.
3. One-click luxury gold-foil photo frame overlay ("_photoFrame") that turns any ordinary customer
   photo into a gold-foil-lettered Christmas card with real 3D metallic reflection.
4. Custom audio file/URL ("_bgmFile") and zero-dependency Web Audio Christmas music box ("_bgm").

Usage:
    python3 scripts/build_card.py cards/corgi-demo/card.json -o dist/corgi-demo.html
"""

import argparse
import base64
import html
import importlib.util
import io
import json
import os
import sys
import tempfile

from card_visuals import (
    ATMOSPHERE_JS,
    ENVELOPE_HTML_TEMPLATE,
    INSIDE_DECORATOR_JS,
    SFX_AND_PERSONALIZE_JS,
    STAGE_CSS,
    render_luxury_photo_frame,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_MAKE_CARD = os.path.join(
    ROOT, '.agents', 'skills', 'interactive-greeting-card', 'scripts', 'make_card.py'
)
FONTS_DIR = os.path.join(ROOT, 'assets', 'fonts')

FONT_PRESETS = {
    'longcang': os.path.join(FONTS_DIR, 'LongCang-Regular.ttf'),
    'zhimangxing': os.path.join(FONTS_DIR, 'ZhiMangXing-Regular.ttf'),
    'yozai': os.path.join(FONTS_DIR, 'Yozai-Regular.ttf'),
    'wenkai': os.path.join(FONTS_DIR, 'LXGWWenKaiLite-Regular.ttf'),
}
DEFAULT_FONT_KEY = 'longcang'

SCRIPT_TITLE_FONTS = [
    ('/System/Library/Fonts/Supplemental/SnellRoundhand.ttc', 1),
    ('/System/Library/Fonts/Supplemental/Apple Chancery.ttf', 0),
]

THEMES = {
    'light': {
        'hex': '#ffffff',
        'int': 0xFFFFFF,
        'dark': False,
        'vignette': 0.0,
    },
    'warm-cream': {
        'hex': '#f5eee2',
        'int': 0xF5EEE2,
        'dark': False,
        'vignette': 0.14,
    },
    'forest-gold': {
        'hex': '#0b1612',
        'int': 0x0B1612,
        'dark': True,
        'vignette': 0.38,
    },
    'christmas-night': {
        'hex': '#090f1d',
        'int': 0x090F1D,
        'dark': True,
        'vignette': 0.38,
    },
    'velvet-red': {
        'hex': '#1a080d',
        'int': 0x1A080D,
        'dark': True,
        'vignette': 0.38,
    },
}

EXTRA_PUNCT = '，。！？、；：“”‘’（）《》—·…圣诞快乐'

AUDIO_MIME = {
    '.mp3': 'audio/mpeg',
    '.m4a': 'audio/mp4',
    '.mp4': 'audio/mp4',
    '.ogg': 'audio/ogg',
    '.wav': 'audio/wav',
    '.aac': 'audio/aac',
    '.flac': 'audio/flac',
}


def load_skill_module():
    spec = importlib.util.spec_from_file_location('skill_make_card', SKILL_MAKE_CARD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def collect_non_ascii(obj, out):
    if isinstance(obj, str):
        for ch in obj:
            if ord(ch) > 127:
                out.add(ch)
    elif isinstance(obj, list):
        for item in obj:
            collect_non_ascii(item, out)
    elif isinstance(obj, dict):
        for val in obj.values():
            collect_non_ascii(val, out)


def format_unicode_ranges(codepoints):
    if not codepoints:
        return ''
    pts = sorted(set(codepoints))
    ranges = []
    start = prev = pts[0]
    for cp in pts[1:]:
        if cp == prev + 1:
            prev = cp
        else:
            ranges.append(f'U+{start:X}' if start == prev else f'U+{start:X}-{prev:X}')
            start = prev = cp
    ranges.append(f'U+{start:X}' if start == prev else f'U+{start:X}-{prev:X}')
    return ', '.join(ranges)


def resolve_font_path(config, cli_font=None):
    if cli_font:
        key = cli_font.lower()
        return FONT_PRESETS.get(key, cli_font)
    cfg_font = config.get('_font', DEFAULT_FONT_KEY)
    if isinstance(cfg_font, str):
        key = cfg_font.lower()
        if key in FONT_PRESETS and os.path.isfile(FONT_PRESETS[key]):
            return FONT_PRESETS[key]
        if os.path.isfile(cfg_font):
            return cfg_font
    for fallback in (DEFAULT_FONT_KEY, 'wenkai'):
        p = FONT_PRESETS.get(fallback)
        if p and os.path.isfile(p):
            return p
    return ''


def build_cjk_subset(chars, font_path, family='Caveat'):
    """Return (css, b64_woff2, unicode_range, warm_text) for inline CJK handwriting font."""
    if not chars or not font_path or not os.path.isfile(font_path):
        return '', '', '', ''
    from fontTools.subset import Options, Subsetter
    from fontTools.ttLib import TTFont

    text = ''.join(sorted(chars))
    font = TTFont(font_path)
    options = Options()
    options.flavor = 'woff2'
    options.desubroutinize = True
    options.layout_features = ['*']
    subsetter = Subsetter(options=options)
    subsetter.populate(text=text)
    subsetter.subset(font)

    buf = io.BytesIO()
    font.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode('ascii')

    cmap = font.getBestCmap() or {}
    covered = [ord(ch) for ch in text if ord(ch) in cmap]
    urange = format_unicode_ranges(covered)
    if not urange:
        return '', '', '', ''

    css = (
        "@font-face { font-family: '%s'; font-style: normal; font-weight: 400 700; "
        "font-display: block; src: url(data:font/woff2;base64,%s) format('woff2'); "
        "unicode-range: %s; }\n"
    ) % (family, b64, urange)
    warm_text = ''.join(chr(cp) for cp in covered)
    return css, b64, urange, warm_text


def apply_photo_frame(card, base_dir, skill_mod, tmp_dir):
    """Compose a luxury metallic-foil lettering & border overlay onto a photo card."""
    return render_luxury_photo_frame(card, base_dir, skill_mod, tmp_dir)


def resolve_bgm_source(config, base_dir):
    """Resolve custom audio (_bgmFile / _bgmUrl) to a data URL or external URL."""
    raw = config.get('_bgmFile') or config.get('_bgmUrl')
    if not raw:
        return None, None
    raw = str(raw).strip()
    if not raw:
        return None, None

    if raw.startswith(('http://', 'https://', 'data:')):
        return raw, 'url'

    embed = config.get('_bgmEmbed', True) is not False
    if not embed:
        return raw, 'relative'

    path = raw if os.path.isabs(raw) else os.path.join(base_dir, raw)
    if not os.path.isfile(path):
        raise FileNotFoundError(f'_bgmFile not found: {path}')

    ext = os.path.splitext(path)[1].lower()
    mime = AUDIO_MIME.get(ext)
    if not mime:
        supported = ', '.join(sorted(AUDIO_MIME))
        raise ValueError(f'unsupported audio format "{ext}" for _bgmFile (supported: {supported})')

    data = open(path, 'rb').read()
    size_mb = len(data) / (1024 * 1024)
    if size_mb > 1.5:
        print(
            f'warning: _bgmFile is {size_mb:.2f} MB; for faster WeChat loading, trim/compress to 64-96 kbps or use an HTTPS URL',
            file=sys.stderr,
        )
    b64 = base64.b64encode(data).decode('ascii')
    return f'data:{mime};base64,{b64}', f'file:{os.path.basename(path)}'


CUSTOM_AUDIO_SCRIPT_TEMPLATE = r"""
<script>
(() => {
  const SRC = __AUDIO_SRC__;
  const AUTO_START = __AUTO_START__;
  const TARGET_VOL = __VOLUME__;
  if (!SRC) return;

  const dock = document.querySelector('.gc-dock');
  if (!dock) return;

  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'gc-tool gc-bgm';
  btn.dataset.act = 'bgm';
  btn.setAttribute('aria-label', '背景音乐开关');
  btn.setAttribute('aria-pressed', 'false');
  btn.title = '背景音乐 (M)';
  btn.innerHTML =
    '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M9 18V6l11-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>' +
    '</svg>';
  dock.appendChild(btn);

  const audio = new Audio();
  audio.src = SRC;
  audio.loop = true;
  audio.preload = 'auto';
  audio.playsInline = true;
  audio.setAttribute('playsinline', '');
  audio.setAttribute('webkit-playsinline', '');

  let playing = false;
  let userMuted = false;
  let fadeTimer = null;

  function clearFade() {
    if (fadeTimer) { clearInterval(fadeTimer); fadeTimer = null; }
  }

  function fadeIn() {
    clearFade();
    const steps = 12;
    let step = 0;
    try { audio.volume = Math.min(0.02, TARGET_VOL); } catch {}
    fadeTimer = setInterval(() => {
      step += 1;
      const ratio = Math.min(1, step / steps);
      try { audio.volume = TARGET_VOL * ratio; } catch {}
      if (ratio >= 1) clearFade();
    }, 50);
  }

  function setUi(on) {
    playing = on;
    if (on) {
      btn.setAttribute('data-on', '');
      btn.setAttribute('aria-pressed', 'true');
    } else {
      btn.removeAttribute('data-on');
      btn.setAttribute('aria-pressed', 'false');
    }
  }

  function start() {
    if (playing) return;
    const p = audio.play();
    if (p && typeof p.then === 'function') {
      p.then(() => {
        setUi(true);
        fadeIn();
      }).catch(() => {
        setUi(false);
      });
    } else {
      setUi(true);
      fadeIn();
    }
  }

  function stop() {
    clearFade();
    try { audio.pause(); } catch {}
    setUi(false);
  }

  btn.addEventListener('click', (e) => {
    e.stopPropagation();
    if (playing) {
      userMuted = true;
      stop();
    } else {
      userMuted = false;
      start();
    }
  });

  window.addEventListener('keydown', (e) => {
    if (e.key === 'm' || e.key === 'M') {
      if (playing) { userMuted = true; stop(); }
      else { userMuted = false; start(); }
    }
  });

  if (AUTO_START) {
    const unlock = (e) => {
      if (e.target && e.target.closest && e.target.closest('.gc-bgm')) return;
      if (!userMuted && !playing) start();
      window.removeEventListener('pointerdown', unlock, true);
    };
    window.addEventListener('pointerdown', unlock, true);
    document.addEventListener('WeixinJSBridgeReady', () => {
      if (!userMuted && !playing) start();
    }, false);
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden && playing) stop();
  });
})();
</script>
"""


BGM_SCRIPT_TEMPLATE = r"""
<script>
(() => {
  const TRACK = __TRACK__;
  const AUTO_START = __AUTO_START__;
  if (!TRACK) return;

  const MELODIES = {
    'silent-night': {
      bpm: 88,
      notes: [
        [67, 1.5], [69, 0.5], [67, 1.0], [64, 3.0],
        [67, 1.5], [69, 0.5], [67, 1.0], [64, 3.0],
        [74, 2.0], [74, 1.0], [71, 3.0],
        [72, 2.0], [72, 1.0], [67, 3.0],
        [69, 2.0], [69, 1.0], [72, 1.5], [71, 0.5], [69, 1.0],
        [67, 1.5], [69, 0.5], [67, 1.0], [64, 3.0],
        [69, 2.0], [69, 1.0], [72, 1.5], [71, 0.5], [69, 1.0],
        [67, 1.5], [69, 0.5], [67, 1.0], [64, 3.0],
        [74, 2.0], [74, 1.0], [77, 1.5], [74, 0.5], [71, 1.0],
        [72, 3.0], [76, 3.0],
        [72, 1.0], [67, 1.0], [64, 1.0], [67, 1.5], [65, 0.5], [62, 1.0],
        [60, 4.5], [0, 1.5]
      ]
    },
    'merry-christmas': {
      bpm: 118,
      notes: [
        [67, 1.0],
        [72, 1.0], [72, 0.5], [74, 0.5], [72, 0.5], [71, 0.5],
        [69, 1.0], [69, 1.0], [69, 1.0],
        [74, 1.0], [74, 0.5], [76, 0.5], [74, 0.5], [72, 0.5],
        [71, 1.0], [67, 1.0], [67, 1.0],
        [76, 1.0], [76, 0.5], [77, 0.5], [76, 0.5], [74, 0.5],
        [72, 1.0], [69, 1.0], [67, 0.5], [67, 0.5],
        [69, 1.0], [74, 1.0], [71, 1.0],
        [72, 2.5], [0, 0.5],
        [67, 1.0],
        [72, 1.0], [72, 1.0], [72, 1.0],
        [71, 2.0], [71, 1.0],
        [72, 1.0], [71, 1.0], [69, 1.0],
        [67, 2.0], [74, 1.0],
        [76, 1.0], [74, 1.0], [72, 1.0],
        [79, 1.0], [67, 1.0], [67, 0.5], [67, 0.5],
        [69, 1.0], [74, 1.0], [71, 1.0],
        [72, 3.0], [0, 1.5]
      ]
    },
    'jingle-bells': {
      bpm: 132,
      notes: [
        [64, 1.0], [64, 1.0], [64, 2.0],
        [64, 1.0], [64, 1.0], [64, 2.0],
        [64, 1.0], [67, 1.0], [60, 1.5], [62, 0.5],
        [64, 4.0],
        [65, 1.0], [65, 1.0], [65, 1.5], [65, 0.5],
        [65, 1.0], [64, 1.0], [64, 1.0], [64, 0.5], [64, 0.5],
        [64, 1.0], [62, 1.0], [62, 1.0], [64, 1.0],
        [62, 2.0], [67, 2.0],
        [64, 1.0], [64, 1.0], [64, 2.0],
        [64, 1.0], [64, 1.0], [64, 2.0],
        [64, 1.0], [67, 1.0], [60, 1.5], [62, 0.5],
        [64, 4.0],
        [65, 1.0], [65, 1.0], [65, 1.5], [65, 0.5],
        [65, 1.0], [64, 1.0], [64, 1.0], [64, 0.5], [64, 0.5],
        [67, 1.0], [67, 1.0], [65, 1.0], [62, 1.0],
        [60, 3.5], [0, 1.5]
      ]
    }
  };

  const song = MELODIES[TRACK] || MELODIES['silent-night'];
  const dock = document.querySelector('.gc-dock');
  if (!dock) return;

  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'gc-tool gc-bgm';
  btn.dataset.act = 'bgm';
  btn.setAttribute('aria-label', '圣诞八音盒音乐');
  btn.setAttribute('aria-pressed', 'false');
  btn.title = '圣诞八音盒 (M)';
  btn.innerHTML =
    '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">' +
    '<path d="M9 18V6l11-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>' +
    '</svg>';
  dock.appendChild(btn);

  let ctx = null;
  let master = null;
  let playing = false;
  let userMuted = false;
  let timer = null;
  let idx = 0;

  const midiToHz = (m) => 440 * Math.pow(2, (m - 69) / 12);

  function ensureAudio() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return false;
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = 0.14;
      const lp = ctx.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.value = 3400;
      master.connect(lp);
      lp.connect(ctx.destination);
    }
    if (ctx.state === 'suspended') {
      ctx.resume().catch(() => {});
    }
    return true;
  }

  function pluckMusicBox(midi, startTime, durSec) {
    if (!midi || !ctx || !master) return;
    const freq = midiToHz(midi + 12);
    const body = ctx.createOscillator();
    const chime = ctx.createOscillator();
    const warm = ctx.createOscillator();
    const gBody = ctx.createGain();
    const gChime = ctx.createGain();
    const gWarm = ctx.createGain();

    body.type = 'sine';
    body.frequency.setValueAtTime(freq, startTime);
    chime.type = 'sine';
    chime.frequency.setValueAtTime(freq * 2.756, startTime);
    warm.type = 'triangle';
    warm.frequency.setValueAtTime(freq * 0.5, startTime);

    const decay = Math.min(2.1, Math.max(0.85, durSec * 1.45));
    gBody.gain.setValueAtTime(0.0001, startTime);
    gBody.gain.linearRampToValueAtTime(0.62, startTime + 0.009);
    gBody.gain.exponentialRampToValueAtTime(0.0008, startTime + decay);

    gChime.gain.setValueAtTime(0.0001, startTime);
    gChime.gain.linearRampToValueAtTime(0.14, startTime + 0.004);
    gChime.gain.exponentialRampToValueAtTime(0.0005, startTime + 0.22);

    gWarm.gain.setValueAtTime(0.0001, startTime);
    gWarm.gain.linearRampToValueAtTime(0.16, startTime + 0.015);
    gWarm.gain.exponentialRampToValueAtTime(0.0008, startTime + decay * 0.9);

    body.connect(gBody); gBody.connect(master);
    chime.connect(gChime); gChime.connect(master);
    warm.connect(gWarm); gWarm.connect(master);

    body.start(startTime); body.stop(startTime + decay + 0.05);
    chime.start(startTime); chime.stop(startTime + 0.28);
    warm.start(startTime); warm.stop(startTime + decay + 0.05);
  }

  function tick() {
    if (!playing) return;
    const [midi, beats] = song.notes[idx];
    const sec = (60 / song.bpm) * beats;
    if (midi) pluckMusicBox(midi, ctx.currentTime + 0.02, sec);
    idx = (idx + 1) % song.notes.length;
    timer = setTimeout(tick, Math.max(80, sec * 1000));
  }

  function start() {
    if (playing) return;
    if (!ensureAudio()) return;
    playing = true;
    btn.setAttribute('data-on', '');
    btn.setAttribute('aria-pressed', 'true');
    tick();
  }

  function stop() {
    playing = false;
    if (timer) { clearTimeout(timer); timer = null; }
    btn.removeAttribute('data-on');
    btn.setAttribute('aria-pressed', 'false');
  }

  btn.addEventListener('click', (e) => {
    e.stopPropagation();
    if (playing) { userMuted = true; stop(); }
    else { userMuted = false; start(); }
  });

  window.addEventListener('keydown', (e) => {
    if (e.key === 'm' || e.key === 'M') {
      if (playing) { userMuted = true; stop(); }
      else { userMuted = false; start(); }
    }
  });

  if (AUTO_START) {
    const unlock = (e) => {
      if (e.target && e.target.closest && e.target.closest('.gc-bgm')) return;
      if (!userMuted && !playing) start();
      window.removeEventListener('pointerdown', unlock, true);
    };
    window.addEventListener('pointerdown', unlock, true);
  }

  document.addEventListener('visibilitychange', () => {
    if (document.hidden && playing) stop();
  });
})();
</script>
"""


MOBILE_EXTRA_CSS = """
.gc {
  -webkit-touch-callout: none;
  touch-action: manipulation;
}
.gc-font-warm {
  position: fixed;
  left: -9999px;
  top: -9999px;
  font-family: 'Caveat', cursive;
  font-weight: 500;
  font-size: 24px;
  opacity: 0;
  pointer-events: none;
  user-select: none;
}
.gc-hint {
  line-height: 1.45;
  padding: 0 12px;
  word-break: keep-all;
}
.gc-bgm[data-on] svg {
  animation: gc-bgm-pulse 2.2s ease-in-out infinite;
}
@keyframes gc-bgm-pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.1); }
}
"""


def theme_css(theme):
    bg = theme['hex']
    if theme['dark']:
        return f"""
html, body, .gc {{
  background: {bg};
  color: #f6efe2;
}}
.gc-loading {{
  color: rgba(246, 239, 226, 0.58);
}}
.gc-heading {{
  color: #f7e6c4;
  text-shadow: 0 2px 18px rgba(0, 0, 0, 0.35);
}}
.gc-sub {{
  color: rgba(246, 239, 226, 0.65);
}}
.gc-hint {{
  color: rgba(247, 234, 206, 0.72);
  text-shadow: 0 1px 10px rgba(0, 0, 0, 0.45);
}}
.gc-dock {{
  background: rgba(22, 26, 28, 0.58);
  border: 1px solid rgba(244, 214, 152, 0.22);
  box-shadow: 0 14px 36px -12px rgba(0, 0, 0, 0.62);
}}
.gc-divider {{
  background: rgba(244, 214, 152, 0.2);
}}
.gc-tool {{
  color: #f4e2bc;
}}
.gc-tool:hover {{
  background: rgba(244, 214, 152, 0.12);
}}
.gc-tool[data-on] {{
  background: #d8ad5e;
  color: #161412;
}}
"""
    return f"""
html, body, .gc {{
  background: {bg};
}}
"""


def enhance_html(html_text, config, font_path, base_dir):
    chars = set(EXTRA_PUNCT)
    collect_non_ascii(config, chars)
    has_cjk = any(ord(c) >= 0x3000 for c in chars)

    cjk_css, b64_woff2, urange, warm_text = build_cjk_subset(chars, font_path, family='Caveat')
    calligraphy_path = FONT_PRESETS.get('zhimangxing') or font_path
    cal_css, _, _, _ = build_cjk_subset(
        chars | set('MerryChristmas圣诞快乐冬日暖意'), calligraphy_path, family='CardCalligraphy'
    )

    theme_key = str(config.get('_theme', 'christmas-night')).lower()
    theme = THEMES.get(theme_key, THEMES['christmas-night'])

    extra_css = cjk_css + cal_css + MOBILE_EXTRA_CSS + STAGE_CSS + theme_css(theme)
    html_text = html_text.replace('</style>', extra_css + '\n</style>', 1)
    html_text = html_text.replace(
        '<meta name="theme-color" content="#ffffff">',
        f'<meta name="theme-color" content="{theme["hex"]}">',
        1,
    )

    # Apply stage clear color & rich radial velvet spotlight + vignette in post-process shader
    if theme['int'] != 0xFFFFFF:
        html_text = html_text.replace(
            'M.setClearColor(16777215,1)',
            f'M.setClearColor({theme["int"]},1)',
            1,
        )
    if theme['vignette'] > 0:
        vig = f'{theme["vignette"]:.2f}'
        html_text = html_text.replace(
            'gl_FragColor = c;',
            f'float dv = distance(vUv, vec2(0.5, 0.46)); '
            f'float rim = exp(-dv * dv * 7.2); '
            f'c.rgb += vec3(0.032, 0.024, 0.012) * rim; '
            f'c.rgb *= 0.88 - smoothstep(0.28, 0.95, dv) * {vig}; '
            f'gl_FragColor = c;',
            1,
        )

    # Fix Canvas font race condition: block document.fonts.load until CJK FontFace finishes decoding
    if b64_woff2 and urange:
        warm_span = f'<span class="gc-font-warm" aria-hidden="true">{html.escape(warm_text)}</span>\n'
        html_text = html_text.replace('<body>\n', '<body>\n' + warm_span, 1)
        font_barrier_js = (
            '<script>\n'
            '(() => {\n'
            '  if (!window.FontFace || !document.fonts) return;\n'
            f'  const face = new FontFace("Caveat", "url(data:font/woff2;base64,{b64_woff2}) format(\'woff2\')", '
            f'{{ style: "normal", weight: "400 700", unicodeRange: {json.dumps(urange)} }});\n'
            '  const ready = face.load().then((loaded) => { document.fonts.add(loaded); return loaded; }).catch(() => null);\n'
            '  const origLoad = document.fonts.load.bind(document.fonts);\n'
            f'  const sample = {json.dumps(warm_text[:24], ensure_ascii=False)};\n'
            '  document.fonts.load = (font, text) => Promise.all([\n'
            '    ready,\n'
            '    origLoad(font, text),\n'
            '    origLoad(font, sample).catch(() => [])\n'
            '  ]).then((r) => r[1]);\n'
            '})();\n'
            '</script>\n'
        )
        html_text = html_text.replace('<script id="card-data"', font_barrier_js + '<script id="card-data"', 1)

    # Hook inside-card luxury stationery decorator (borders, stamp, wax seal, cotton paper grain, back cover)
    html_text = html_text.replace('<script id="card-data"', INSIDE_DECORATOR_JS + '\n<script id="card-data"', 1)
    html_text = html_text.replace(
        'r.signature||xx(x,r,r.back??[]);',
        'r.signature||xx(x,r,r.back??[]);window.__gcDecorateInside&&window.__gcDecorateInside(c,f,d,x,r);',
        1,
    )
    html_text = html_text.replace(
        '</script>\n<script>',
        '</script>\n' + SFX_AND_PERSONALIZE_JS + '\n<script>',
        1,
    )

    # Warm espresso ink & poised Chinese letter typography
    html_text = html_text.replace('lx="rgba(22, 20, 26, 0.92)"', 'lx="#2c221e"', 1)
    if has_cjk:
        html_text = (
            html_text
            .replace('let r=n*1.18,', 'let r=n*1.52,', 1)
            .replace('d.length*f*1.18<=a', 'd.length*f*1.52<=a', 1)
            .replace('Math.floor(a/(f*1.18))', 'Math.floor(a/(f*1.52))', 1)
            .replace('let f=n*.088,d;', 'let f=n*.062,d;', 1)
            .replace('*.12,a+c*r', '*.03,a+c*r', 1)
            .replace('*.018),o.fillText(l,0,0)', '*.004),o.fillText(l,0,0)', 1)
        )

    if str(config.get('lang', '')).lower().startswith('zh'):
        html_text = (
            html_text
            .replace('>Opening the envelope…<', '>正在拆开圣诞信封…<')
            .replace('aria-label="Open the card"', 'aria-label="翻开贺卡"')
            .replace('title="Open (O)"', 'title="翻开贺卡 (O)"')
            .replace('aria-label="Turn the card over"', 'aria-label="翻看背面"')
            .replace('title="Turn over (T)"', 'title="翻看背面 (T)"')
        )

    # Optional wax-seal envelope opening ritual (enabled by default unless _envelope: false)
    if config.get('_envelope', True):
        env_title = html.escape(str(config.get('name') or config.get('title') or 'Merry Christmas'))
        env_html = ENVELOPE_HTML_TEMPLATE.replace('__ENV_TITLE__', env_title)
        html_text = html_text.replace('<body>\n', '<body>\n' + env_html, 1)

    # Ambient bokeh + snowfall layer
    html_text = html_text.replace('</body>', ATMOSPHERE_JS + '\n</body>', 1)

    auto_start = 'true' if config.get('_bgmAuto', False) else 'false'
    audio_src, audio_label = resolve_bgm_source(config, base_dir)
    if audio_src:
        vol = config.get('_bgmVolume', 0.5)
        try:
            vol = max(0.0, min(1.0, float(vol)))
        except (TypeError, ValueError):
            raise ValueError(f'_bgmVolume must be a number between 0 and 1, got {vol!r}')
        bgm_js = (
            CUSTOM_AUDIO_SCRIPT_TEMPLATE
            .replace('__AUDIO_SRC__', json.dumps(audio_src))
            .replace('__AUTO_START__', auto_start)
            .replace('__VOLUME__', f'{vol:.3f}')
        )
        html_text = html_text.replace('</body>', bgm_js + '\n</body>', 1)
        bgm_summary = audio_label
    elif config.get('_bgm'):
        bgm_track = str(config['_bgm'])
        bgm_js = (
            BGM_SCRIPT_TEMPLATE
            .replace('__TRACK__', json.dumps(bgm_track))
            .replace('__AUTO_START__', auto_start)
        )
        html_text = html_text.replace('</body>', bgm_js + '\n</body>', 1)
        bgm_summary = bgm_track
    else:
        bgm_summary = 'off'

    return html_text, bgm_summary, theme_key


def build_enhanced(
    config_path,
    out_path,
    font_path=None,
    max_side=1800,
    check_only=False,
    bgm_file=None,
):
    mod = load_skill_module()
    base_dir = os.path.dirname(os.path.abspath(config_path))
    with open(config_path, encoding='utf-8') as f:
        config = json.load(f)

    if bgm_file is not None:
        config['_bgmFile'] = bgm_file
        if '_bgmAuto' not in config:
            config['_bgmAuto'] = True

    resolve_bgm_source(config, base_dir)
    resolved_font = resolve_font_path(config, font_path)

    with tempfile.TemporaryDirectory(prefix='xmas-card-') as tmp_dir:
        build_cfg = dict(config)
        if 'cards' in build_cfg and isinstance(build_cfg['cards'], list):
            build_cfg['cards'] = [apply_photo_frame(c, base_dir, mod, tmp_dir) for c in build_cfg['cards']]
        else:
            build_cfg = apply_photo_frame(build_cfg, base_dir, mod, tmp_dir)

        written, sizes, warnings = mod.build(
            build_cfg, base_dir, out_path, max_side=max_side, check_only=check_only
        )

    for w in warnings:
        print(f'warning: {w}', file=sys.stderr)
    for i, (w, h) in enumerate(sizes):
        print(f'card {i + 1}: {w} x {h} pixels')

    if check_only:
        return None

    with open(written, encoding='utf-8') as f:
        raw_html = f.read()

    # Generate lightweight social share thumbnail (og/<slug>.jpg) and inject og:image meta tag
    og_image = config.get('_ogImage')
    if not og_image:
        first_card = config['cards'][0] if isinstance(config.get('cards'), list) and config['cards'] else config
        img_rel = first_card.get('image')
        if img_rel:
            src_img = img_rel if os.path.isabs(img_rel) else os.path.join(base_dir, img_rel)
            if os.path.isfile(src_img):
                from PIL import Image
                slug = os.path.splitext(os.path.basename(written))[0]
                og_dir = os.path.join(os.path.dirname(os.path.abspath(written)), 'og')
                os.makedirs(og_dir, exist_ok=True)
                og_path = os.path.join(og_dir, f'{slug}.jpg')
                im = Image.open(src_img).convert('RGB')
                im.thumbnail((800, 800), Image.LANCZOS)
                im.save(og_path, 'JPEG', quality=85, optimize=True)
                og_image = f'og/{slug}.jpg'

    if og_image:
        og_tag = f'<meta property="og:image" content="{html.escape(str(og_image))}">\n<meta name="theme-color"'
        raw_html = raw_html.replace('<meta name="theme-color"', og_tag, 1)

    enhanced, bgm_summary, theme_key = enhance_html(raw_html, config, resolved_font, base_dir)
    with open(written, 'w', encoding='utf-8') as f:
        f.write(enhanced)

    kb = os.path.getsize(written) / 1024
    font_name = os.path.basename(resolved_font) if resolved_font else 'none'
    print(f'wrote {written} ({kb:.0f} KB, font={font_name}, theme={theme_key}, BGM={bgm_summary})')
    return written


def main():
    ap = argparse.ArgumentParser(description='Build enhanced Chinese + BGM interactive greeting card HTML.')
    ap.add_argument('config', help='Card JSON config file')
    ap.add_argument('-o', '--out', required=True, help='Output HTML path')
    ap.add_argument('--font', help='Font preset (longcang|zhimangxing|yozai|wenkai) or TTF path')
    ap.add_argument('--max-side', type=int, default=1800, help='Max image side in pixels')
    ap.add_argument('--bgm-file', help='Override BGM with a local audio file (.mp3/.m4a/.ogg/.wav) or HTTPS URL')
    ap.add_argument('--check', action='store_true', help='Validate config only')
    args = ap.parse_args()
    try:
        build_enhanced(
            args.config,
            args.out,
            font_path=args.font,
            max_side=args.max_side,
            check_only=args.check,
            bgm_file=args.bgm_file,
        )
    except (FileNotFoundError, ValueError) as err:
        print(f'error: {err}', file=sys.stderr)
        sys.exit(2)


if __name__ == '__main__':
    main()
