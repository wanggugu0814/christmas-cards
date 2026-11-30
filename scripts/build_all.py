#!/usr/bin/env python3
"""Build all Christmas showcase cards and the gallery index page into dist/."""

import base64
import io
import os
from PIL import Image

from build_card import build_enhanced

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')

CARDS = [
    {
        'slug': 'lantern-star',
        'title': '冬夜灯笼与星',
        'tag': '经典油画 · 爆款引流',
        'desc': '厚涂油画笔触 + 局部金箔 · 点灯笼爆火星、点金星放星芒、摇树落雪，配《平安夜》八音盒。',
        'config': 'cards/lantern-star/card.json',
        'cover': 'cards/lantern-star/cover.jpg',
    },
    {
        'slug': 'christmas-cat',
        'title': '红围巾小白猫',
        'tag': '宠物高定 · 摸头冒爱心',
        'desc': '把毛孩子画进圣诞夜 · 摸小猫摇尾巴抖耳朵飘爱心、点灯笼亮火、摇松枝落雪，配《平安夜》八音盒。',
        'config': 'cards/christmas-cat/card.json',
        'cover': 'cards/christmas-cat/cover.jpg',
    },
    {
        'slug': 'couple-silver',
        'title': '冬日圣诞市集',
        'tag': '情侣合照 · 银箔花体',
        'desc': '照片一键升级酒红丝绒展台 + 银箔 Merry Christmas 花体字与双线框，点热可可飘爱心，配圣诞八音盒。',
        'config': 'cards/couple-silver/card.json',
        'cover': 'cards/couple-silver/cover.jpg',
    },
    {
        'slug': 'corgi-demo',
        'title': '雪地圣诞柯基',
        'tag': '萌宠写真 · 金箔互动',
        'desc': '普通照片秒变松林丝绒展台 + 真金箔花体字 · 摸柯基抖耳朵摇圣诞帽冒爱心，配《铃儿响叮当》八音盒。',
        'config': 'cards/corgi-demo/card.json',
        'cover': 'cards/corgi-demo/cover.jpg',
    },
]


def make_thumb_data_url(image_path, width=520):
    im = Image.open(image_path).convert('RGB')
    w, h = im.size
    nh = round(h * (width / w))
    im = im.resize((width, nh), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=84, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def build_index():
    items_html = []
    for c in CARDS:
        thumb = make_thumb_data_url(os.path.join(ROOT, c['cover']))
        items_html.append(
            f"""
            <a class="card" href="{c['slug']}.html">
              <div class="thumb-wrap">
                <img src="{thumb}" alt="{c['title']}" loading="lazy">
                <span class="badge">{c['tag']}</span>
              </div>
              <div class="meta">
                <h2>{c['title']}</h2>
                <p>{c['desc']}</p>
                <span class="cta">打开 3D 互动贺卡 →</span>
              </div>
            </a>
            """
        )

    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>2026 圣诞 3D 互动贺卡 · 样板间</title>
<meta name="description" content="会发光、会下雪、能翻开读手写祝福的 3D 圣诞电子贺卡样板间，微信点开即看。">
<style>
:root {{
  --bg: #0b1411;
  --surface: rgba(18, 30, 25, 0.78);
  --ink: #f6efe2;
  --muted: rgba(242, 232, 212, 0.68);
  --accent: #f0c978;
  --gold: #e4b962;
  --line: rgba(232, 194, 114, 0.24);
}}
* {{ box-sizing: border-box; }}
html, body {{
  margin: 0;
  min-height: 100%;
  background: radial-gradient(ellipse at 50% 0%, #193127 0%, #0b1411 65%, #070d0b 100%);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  -webkit-font-smoothing: antialiased;
}}
#gallery-snow {{
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 0;
}}
.wrap {{
  position: relative;
  z-index: 1;
  max-width: 1020px;
  margin: 0 auto;
  padding: max(42px, env(safe-area-inset-top)) 20px max(52px, env(safe-area-inset-bottom));
}}
header {{
  text-align: center;
  margin-bottom: 38px;
}}
.eyebrow {{
  display: inline-block;
  font-family: 'Didot', 'Bodoni MT', Georgia, serif;
  font-size: 11px;
  letter-spacing: 0.24em;
  text-transform: uppercase;
  color: var(--gold);
  border: 1px solid rgba(232, 194, 114, 0.36);
  border-radius: 999px;
  padding: 6px 16px;
  margin-bottom: 14px;
  background: rgba(16, 26, 22, 0.65);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
}}
h1 {{
  margin: 0 0 12px;
  font-family: 'Songti SC', 'Noto Serif SC', 'Didot', Georgia, serif;
  font-size: clamp(26px, 5vw, 38px);
  font-weight: 600;
  letter-spacing: 0.04em;
  background: linear-gradient(135deg, #fff3cc 0%, #f1c974 45%, #d69f42 75%, #fae3a2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  filter: drop-shadow(0 2px 14px rgba(0, 0, 0, 0.45));
}}
.lead {{
  margin: 0 auto;
  max-width: 580px;
  font-size: 14px;
  line-height: 1.75;
  color: var(--muted);
}}
.grid {{
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 26px;
}}
.card {{
  display: flex;
  flex-direction: column;
  text-decoration: none;
  color: inherit;
  background: var(--surface);
  border-radius: 18px;
  overflow: hidden;
  border: 1px solid var(--line);
  box-shadow: 0 18px 44px -18px rgba(0, 0, 0, 0.72), inset 0 1px 0 rgba(255, 236, 188, 0.12);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  transition: transform 0.38s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.38s ease, border-color 0.38s ease;
}}
.card:hover {{
  transform: translateY(-6px);
  border-color: rgba(242, 206, 128, 0.55);
  box-shadow: 0 26px 56px -18px rgba(0, 0, 0, 0.85), 0 0 32px rgba(232, 194, 114, 0.14);
}}
.thumb-wrap {{
  position: relative;
  aspect-ratio: 5 / 7;
  background: #0d1613;
  overflow: hidden;
}}
.thumb-wrap img {{
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.65s cubic-bezier(0.22, 1, 0.36, 1);
}}
.card:hover .thumb-wrap img {{ transform: scale(1.035); }}
.badge {{
  position: absolute;
  left: 12px;
  top: 12px;
  font-size: 11px;
  font-weight: 500;
  color: #f9e6ba;
  background: rgba(14, 22, 18, 0.76);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  padding: 5px 11px;
  border-radius: 999px;
  border: 1px solid rgba(232, 194, 114, 0.34);
}}
.meta {{
  padding: 18px 20px 22px;
  display: flex;
  flex-direction: column;
  flex: 1;
}}
.meta h2 {{
  margin: 0 0 8px;
  font-size: 18px;
  font-weight: 600;
  color: #faecd0;
}}
.meta p {{
  margin: 0 0 16px;
  font-size: 13px;
  line-height: 1.65;
  color: var(--muted);
  flex: 1;
}}
.cta {{
  font-size: 13px;
  font-weight: 600;
  color: var(--accent);
  letter-spacing: 0.03em;
}}
footer {{
  margin-top: 42px;
  text-align: center;
  font-size: 12px;
  color: rgba(242, 232, 212, 0.5);
  line-height: 1.75;
}}
@media (max-width: 820px) {{
  .grid {{ grid-template-columns: 1fr; max-width: 420px; margin: 0 auto; }}
}}
</style>
</head>
<body>
<canvas id="gallery-snow" aria-hidden="true"></canvas>
<div class="wrap">
  <header>
    <span class="eyebrow">Christmas 2026 · Interactive 3D Atelier</span>
    <h1>2026 圣诞 3D 烫金互动贺卡</h1>
    <p class="lead">支持手机微信点开即看 · 火漆信封拆封仪式 + 真 3D 金属烫金 + 中文书法手写信纸 · 点击封面触发隐藏彩蛋。</p>
  </header>
  <main class="grid">
    {''.join(items_html)}
  </main>
  <footer>
    轻触火漆印章拆开信封并唤醒圣诞八音盒，点击画面空白处翻开读信，左右拖拽查看背面烫金署名。
  </footer>
</div>
<script>
(() => {{
  const c = document.getElementById('gallery-snow');
  const ctx = c && c.getContext('2d');
  if (!ctx) return;
  let w = 0, h = 0;
  const flakes = Array.from({{length: 48}}, () => ({{
    x: Math.random(), y: Math.random(), r: 1 + Math.random() * 2.2,
    vy: 0.35 + Math.random() * 0.75, ph: Math.random() * 6.28, a: 0.2 + Math.random() * 0.45
  }}));
  function resize() {{
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = window.innerWidth; h = window.innerHeight;
    c.width = w * dpr; c.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }}
  resize();
  window.addEventListener('resize', resize);
  function loop() {{
    ctx.clearRect(0, 0, w, h);
    for (const f of flakes) {{
      f.ph += 0.018;
      f.y += f.vy / Math.max(h, 400);
      f.x += Math.sin(f.ph) * 0.00035;
      if (f.y > 1.02) {{ f.y = -0.02; f.x = Math.random(); }}
      ctx.fillStyle = `rgba(255, 246, 224, ${{f.a}})`;
      ctx.beginPath();
      ctx.arc(f.x * w, f.y * h, f.r, 0, Math.PI * 2);
      ctx.fill();
    }}
    requestAnimationFrame(loop);
  }}
  requestAnimationFrame(loop);
}})();
</script>
</body>
</html>
"""
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, 'index.html')
    with open(out, 'w', encoding='utf-8') as f:
        f.write(page)
    print(f'wrote {out} ({os.path.getsize(out) / 1024:.0f} KB)')


def main():
    os.makedirs(DIST, exist_ok=True)
    for c in CARDS:
        cfg = os.path.join(ROOT, c['config'])
        out = os.path.join(DIST, f"{c['slug']}.html")
        build_enhanced(cfg, out)
    build_index()


if __name__ == '__main__':
    main()
