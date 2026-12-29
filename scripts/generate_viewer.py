#!/usr/bin/env python3
"""
Regenerate simple_image_viewer.html from scratch every time new images are added.
Replaces the patch-based update_references.sh to avoid stale hard-coded values.
"""
import os
import re
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, 'simple_image_viewer.html')

# ---- 1. Scan imagesN folders ----
windows = []
for name in sorted(os.listdir(ROOT)):
    d = os.path.join(ROOT, name)
    if not (name.startswith('images') and os.path.isdir(d)):
        continue
    idxs = []
    for f in os.listdir(d):
        m = re.match(r'^(\d+)\.jpg$', f)
        if m:
            idxs.append(int(m.group(1)))
    if idxs:
        windows.append((min(idxs), max(idxs), name))
windows.sort()
if not windows:
    print('No images found.')
    sys.exit(0)

total = max(w[1] for w in windows)
last_folder = windows[-1][2]
folder_disp = '、'.join(w[2] for w in windows)
counts_text = '（' + '，'.join(f"{folder}: {max_i - min_i + 1} 张"
                              for min_i, max_i, folder in windows) + '）'

print(f'Total: {total}')
for w in windows:
    print(f'  {w[2]}: {w[0]}..{w[1]}')

# ---- 2. Build the folder-mapping JS ----
mapping_lines = ['        function getImageFolder(imageIndex) {']
for _min, max_i, folder in windows:
    mapping_lines.append(f"            if (imageIndex <= {max_i}) return '{folder}';")
mapping_lines.append(f"            return '{last_folder}';")
mapping_lines.append('        }')
mapping_js = '\n'.join(mapping_lines)

# ---- 3. Full HTML template ----
html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>影集 · Gallery</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600;9..144,800&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}

        :root {{
            --paper: #f4efe6;
            --paper-2: #ece5d6;
            --ink: #1f2a24;
            --ink-soft: #4a5a52;
            --sage: #2f5d4f;
            --sage-deep: #1d3f35;
            --coral: #e0572a;
            --gold: #c9a961;
            --line: rgba(31, 42, 36, 0.14);
            --shadow: 0 30px 60px -30px rgba(31, 42, 36, 0.35);
            --serif: 'Fraunces', 'Songti SC', Georgia, serif;
            --mono: 'IBM Plex Mono', 'SF Mono', monospace;
        }}

        html, body {{ height: 100%; }}

        body {{
            font-family: var(--serif);
            color: var(--ink);
            background:
                radial-gradient(1200px 600px at 100% -10%, rgba(201, 169, 97, 0.18), transparent 60%),
                radial-gradient(900px 500px at -10% 110%, rgba(47, 93, 79, 0.15), transparent 60%),
                var(--paper);
            min-height: 100vh;
            display: flex;
            flex-direction: column;
            line-height: 1.55;
            -webkit-font-smoothing: antialiased;
        }}

        body::before {{
            content: '';
            position: fixed;
            inset: 0;
            pointer-events: none;
            background-image: radial-gradient(rgba(31,42,36,0.06) 1px, transparent 1px);
            background-size: 3px 3px;
            mix-blend-mode: multiply;
            opacity: 0.35;
            z-index: 0;
        }}

        header {{
            position: relative;
            padding: 4.5rem 1.5rem 3rem;
            text-align: left;
            max-width: 1100px;
            width: 100%;
            margin: 0 auto;
            z-index: 1;
        }}

        header .kicker {{
            font-family: var(--mono);
            font-size: 0.75rem;
            letter-spacing: 0.32em;
            text-transform: uppercase;
            color: var(--coral);
            margin-bottom: 1.25rem;
            display: inline-flex;
            align-items: center;
            gap: 0.75rem;
        }}
        header .kicker::before {{
            content: '';
            width: 36px; height: 1px;
            background: var(--coral);
        }}

        header h1 {{
            font-family: var(--serif);
            font-weight: 800;
            font-size: clamp(2.6rem, 6.5vw, 4.8rem);
            line-height: 1.02;
            letter-spacing: -0.02em;
            color: var(--ink);
        }}
        header h1 em {{
            font-style: italic;
            font-weight: 400;
            color: var(--sage);
        }}
        header p.sub {{
            margin-top: 1.25rem;
            font-family: var(--mono);
            font-size: 0.9rem;
            color: var(--ink-soft);
            max-width: 520px;
        }}

        main {{
            flex: 1;
            display: flex;
            justify-content: center;
            padding: 0 1.5rem 4rem;
            position: relative;
            z-index: 1;
        }}

        .container {{
            width: 100%;
            max-width: 960px;
            display: grid;
            grid-template-columns: 280px 1fr;
            gap: 2.5rem;
            align-items: start;
        }}

        .info {{
            background: var(--paper-2);
            border: 1px solid var(--line);
            border-radius: 2px;
            padding: 1.5rem;
            font-family: var(--mono);
            font-size: 0.8rem;
            color: var(--ink-soft);
        }}
        .info h3 {{
            font-family: var(--serif);
            font-style: italic;
            font-weight: 600;
            font-size: 1.15rem;
            color: var(--sage-deep);
            margin-bottom: 1rem;
            padding-bottom: 0.75rem;
            border-bottom: 1px solid var(--line);
        }}
        .info p {{ margin: 0.55rem 0; line-height: 1.5; }}
        .info strong {{ color: var(--ink); font-weight: 500; }}

        .image-box {{
            background: #fff;
            border-radius: 2px;
            border: 1px solid var(--line);
            box-shadow: var(--shadow);
            min-height: 480px;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 1.25rem;
            position: relative;
        }}
        .image-box::before {{
            content: '';
            position: absolute;
            inset: 0.5rem;
            border: 1px dashed var(--line);
            border-radius: 2px;
            pointer-events: none;
        }}

        #image-container {{ text-align: center; padding: 1rem; }}
        #image-container p {{ font-family: var(--mono); color: var(--ink-soft); font-size: 0.85rem; }}
        #image-container small {{
            color: var(--gold);
            font-family: var(--mono);
            letter-spacing: 0.2em;
            text-transform: uppercase;
            font-size: 0.7rem;
        }}

        #image {{
            max-width: 100%;
            max-height: 460px;
            border-radius: 2px;
            box-shadow: 0 12px 30px -12px rgba(31,42,36,0.4);
            transition: transform 0.5s cubic-bezier(.2,.7,.2,1), opacity 0.4s ease;
        }}
        #image:hover {{ transform: scale(1.015) rotate(-0.3deg); }}
        #image.lazy-loading {{ opacity: 0; }}
        #image.loaded {{ opacity: 1; }}

        .buttons {{
            display: flex;
            gap: 0.75rem;
            margin-top: 1.5rem;
            flex-wrap: wrap;
        }}
        .btn {{
            padding: 0.85rem 1.5rem;
            border: 1px solid var(--ink);
            background: transparent;
            color: var(--ink);
            font-family: var(--mono);
            font-size: 0.8rem;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            cursor: pointer;
            border-radius: 999px;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            transition: all 0.25s ease;
        }}
        .btn:hover {{ background: var(--ink); color: var(--paper); transform: translateY(-2px); }}
        .btn-primary {{ background: var(--sage); border-color: var(--sage); color: var(--paper); }}
        .btn-primary:hover {{ background: var(--sage-deep); border-color: var(--sage-deep); color: #fff; }}
        .btn-accent {{ background: var(--coral); border-color: var(--coral); color: #fff; }}
        .btn-accent:hover {{ background: #b84319; border-color: #b84319; color: #fff; }}

        .search-box {{
            margin-top: 2rem;
            background: var(--paper-2);
            border: 1px solid var(--line);
            padding: 1.5rem;
            border-radius: 2px;
        }}
        .search-box h3 {{
            font-family: var(--serif);
            font-style: italic;
            font-size: 1.1rem;
            color: var(--sage-deep);
            margin-bottom: 1rem;
        }}
        .search-box input[type="number"] {{
            padding: 0.7rem 1rem;
            border: 1px solid var(--line);
            background: #fff;
            font-family: var(--mono);
            font-size: 0.9rem;
            border-radius: 2px;
            outline: none;
            width: 100%;
            max-width: 240px;
        }}
        .search-box input:focus {{ border-color: var(--coral); }}

        footer {{
            padding: 2rem 1.5rem;
            text-align: center;
            font-family: var(--mono);
            font-size: 0.75rem;
            color: var(--ink-soft);
            letter-spacing: 0.1em;
            border-top: 1px solid var(--line);
            z-index: 1;
            position: relative;
        }}
        footer a {{ color: var(--coral); text-decoration: none; }}
        footer a:hover {{ text-decoration: underline; }}

        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(14px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        .fade-in {{ animation: fadeIn 0.5s ease-out; }}

        @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
        .loading {{
            display: inline-block;
            width: 32px; height: 32px;
            border: 2px solid rgba(47, 93, 79, 0.2);
            border-top-color: var(--sage);
            border-radius: 50%;
            animation: spin 0.9s linear infinite;
        }}

        @media (max-width: 800px) {{
            .container {{ grid-template-columns: 1fr; gap: 1.5rem; }}
            .image-box {{ min-height: 340px; }}
            header {{ padding: 3rem 1.25rem 2rem; }}
        }}
    </style>
</head>
<body>
    <header>
        <div class="kicker">Archive · Vol. 01</div>
        <h1>影像<em>随机</em>画廊</h1>
        <p class="sub">来自 dmoe.cc 的每日随机图 · 自动收录 · 自动去重</p>
    </header>

    <main>
        <div class="container">
            <aside class="info">
                <h3>Index</h3>
                <p>• 文件夹：<strong>{folder_disp}</strong></p>
                <p>• 图片数量：<strong>{total}</strong> 张{counts_text}</p>
                <p>• 文件格式：<strong>JPG</strong></p>
                <p>• 命名格式：<strong>1.jpg - {total}.jpg</strong></p>
            </aside>

            <section>
                <div class="image-box">
                    <div id="image-container">
                        <p>Press <strong>随机一张</strong> to begin</p>
                        <small>Every click, a new frame</small>
                    </div>
                </div>

                <div class="buttons">
                    <div id="view-btn" class="btn btn-primary">
                        <span>◐</span>
                        <span>随机一张</span>
                    </div>
                    <div id="folder-btn" class="btn">
                        <span>▦</span>
                        <span>浏览全部</span>
                    </div>
                </div>

                <div class="search-box">
                    <h3>检索编号</h3>
                    <div style="display: flex; gap: 0.75rem; flex-wrap: wrap; align-items: center;">
                        <input type="number" id="image-number" min="1" max="{total}" placeholder="输入图片编号 (1-{total})">
                        <div id="search-btn" class="btn btn-accent">
                            <span>→</span>
                            <span>检索</span>
                        </div>
                    </div>
                </div>
            </section>
        </div>
    </main>

    <footer>
        <p>© 2026 影像随机画廊 · <a href="https://github.com/Ruthlessa/1/tree/main" target="_blank">View archive</a></p>
    </footer>

    <script>
        const totalImages = {total};
        const viewedImages = new Set();
        const imageCache = new Map();
        let preloadedImage = null;

        function initCache() {{
            try {{
                const cached = localStorage.getItem('imageCache');
                if (cached) JSON.parse(cached).forEach(([k,v]) => imageCache.set(k, v));
                const viewed = localStorage.getItem('viewedImages');
                if (viewed) JSON.parse(viewed).forEach(i => viewedImages.add(i));
            }} catch (e) {{ console.log('cache init fail:', e); }}
        }}
        function saveCache() {{
            try {{
                localStorage.setItem('imageCache', JSON.stringify(Array.from(imageCache.entries())));
                localStorage.setItem('viewedImages', JSON.stringify(Array.from(viewedImages)));
            }} catch (e) {{}}
        }}

        function getRandomImageIndex() {{
            let r;
            do {{ r = Math.floor(Math.random() * totalImages) + 1; }}
            while (viewedImages.size < totalImages && viewedImages.has(r));
            return r;
        }}

{mapping_js}

        function getImageUrl(imageIndex, mirror = false) {{
            const folder = getImageFolder(imageIndex);
            if (mirror) {{
                return 'https://cdn.jsdelivr.net/gh/Ruthlessa/1@main/' + folder + '/' + imageIndex + '.jpg';
            }}
            return 'https://raw.githubusercontent.com/Ruthlessa/1/main/' + folder + '/' + imageIndex + '.jpg';
        }}

        function preloadImage() {{
            const idx = getRandomImageIndex();
            const img = new Image();
            img.src = getImageUrl(idx);
            img.onload = () => {{ preloadedImage = {{ index: idx, url: getImageUrl(idx) }}; }};
        }}

        function loadImage(imageIndex, container, isSearch = false) {{
            let attempts = 0, useMirror = false, loaded = false;
            const MAX_SWITCH = 4, MAX_RETRY = 4, TIMEOUT = 20000;

            function tryLoad(idx) {{
                if (loaded) return;
                const url = useMirror ? getImageUrl(idx, true) : getImageUrl(idx);
                const img = new Image();
                img.id = 'image';
                img.referrerPolicy = 'no-referrer';
                img.onload = () => {{
                    if (loaded) return;
                    loaded = true;
                    viewedImages.add(idx);
                    imageCache.set(idx, url);
                    saveCache();
                    container.innerHTML = `
                        <div class="fade-in">
                            <img id="image" src="${{url}}" alt="${{isSearch ? '图片 ' + idx : '随机图片'}}" class="loaded">
                            <p style="margin-top: 1rem; font-size: 1rem; color: #666; font-weight: 500;">
                                图片 ${{idx}}.jpg <span style="opacity: 0.7;">(共 ${{totalImages}} 张)</span>
                            </p>
                            <p style="margin-top: 0.5rem; font-size: 0.9rem; color: var(--sage);">
                                已探索 ${{viewedImages.size}} 张不同图片
                            </p>
                        </div>`;
                    preloadImage();
                }};
                img.onerror = () => {{ if (!loaded) failStep(idx); }};
                img.src = url;
                setTimeout(() => {{
                    if (loaded) return;
                    if (img.naturalWidth > 0) img.onload();
                    else failStep(idx);
                }}, TIMEOUT);
            }}

            function failStep(failedIdx) {{
                attempts++;
                if (!useMirror) {{
                    useMirror = true;
                    setTimeout(() => tryLoad(failedIdx), 300);
                    return;
                }}
                useMirror = false;
                const limit = isSearch ? MAX_RETRY * 2 : MAX_SWITCH * 2;
                if (attempts <= limit) {{
                    const next = isSearch ? failedIdx : getRandomImageIndex();
                    setTimeout(() => tryLoad(next), 600 * attempts);
                }} else {{
                    showError(failedIdx);
                }}
            }}

            function showError(failedIdx) {{
                const rawUrl = getImageUrl(failedIdx);
                const mirrorUrl = getImageUrl(failedIdx, true);
                container.innerHTML = `
                    <div class="fade-in" style="max-width: 420px; margin: 0 auto; text-align: center;">
                        <div style="font-family: var(--mono); font-size: 0.7rem; letter-spacing: 0.3em; color: var(--coral); margin-bottom: 0.75rem;">ERROR · CDN UNREACHABLE</div>
                        <h3 style="font-family: var(--serif); font-style: italic; font-size: 1.6rem; color: var(--ink); margin-bottom: 0.5rem;">Frame ${{failedIdx}}.jpg unavailable</h3>
                        <p style="color: var(--ink-soft); font-family: var(--mono); font-size: 0.8rem; margin-bottom: 1.5rem;">Tried raw + jsDelivr mirror</p>
                        <div style="display: flex; gap: 0.75rem; justify-content: center; flex-wrap: wrap;">
                            <a href="${{rawUrl}}" target="_blank" style="display:inline-block; padding:0.7rem 1.4rem; background:var(--coral); color:#fff; border-radius:999px; text-decoration:none; font-family:var(--mono); font-size:0.75rem; letter-spacing:0.12em; text-transform:uppercase;">Raw ↗</a>
                            <a href="${{mirrorUrl}}" target="_blank" style="display:inline-block; padding:0.7rem 1.4rem; background:var(--sage); color:#fff; border-radius:999px; text-decoration:none; font-family:var(--mono); font-size:0.75rem; letter-spacing:0.12em; text-transform:uppercase;">jsDelivr ↗</a>
                        </div>
                        <div id="retry-btn" class="btn" style="cursor:pointer; margin-top: 1rem;"><span>↻</span><span>Retry</span></div>
                    </div>`;
                document.getElementById('retry-btn').onclick = () => {{
                    attempts = 0; loaded = false; tryLoad(failedIdx);
                }};
            }}

            tryLoad(imageIndex);
        }}

        // 随机一张
        document.getElementById('view-btn').addEventListener('click', () => {{
            const container = document.getElementById('image-container');
            container.innerHTML = '<div class="loading"></div><p style="margin-top:1rem;font-family:var(--mono);font-size:0.8rem;color:var(--ink-soft);">Loading…</p>';
            let idx;
            if (preloadedImage) {{ idx = preloadedImage.index; preloadedImage = null; preloadImage(); }}
            else {{ idx = getRandomImageIndex(); preloadImage(); }}
            loadImage(idx, container, false);
        }});

        // 浏览全部
        document.getElementById('folder-btn').addEventListener('click', () => {{
            window.open('https://github.com/Ruthlessa/1/tree/main', '_blank');
        }});

        // 检索
        function searchImage() {{
            const input = document.getElementById('image-number');
            const n = parseInt(input.value);
            if (isNaN(n) || n < 1 || n > totalImages) {{
                alert('请输入有效的图片编号 (1-' + totalImages + ')');
                input.focus();
                return;
            }}
            const container = document.getElementById('image-container');
            container.innerHTML = '<div class="loading"></div><p style="margin-top:1rem;font-family:var(--mono);font-size:0.8rem;color:var(--ink-soft);">Loading…</p>';
            loadImage(n, container, true);
        }}
        document.getElementById('search-btn').addEventListener('click', searchImage);
        document.getElementById('image-number').addEventListener('keypress', e => {{
            if (e.key === 'Enter') searchImage();
        }});

        // 快捷键
        document.addEventListener('keydown', e => {{
            if (e.code === 'Space') {{ e.preventDefault(); document.getElementById('view-btn').click(); }}
            if (e.code === 'KeyF') document.getElementById('folder-btn').click();
        }});

        initCache();
        preloadImage();
    </script>
</body>
</html>
"""

with open(HTML, 'w', encoding='utf-8') as f:
    f.write(html)
print(f'Wrote {HTML}')
