#!/usr/bin/env bash
# Auto-update references (image total + folder mapping + header text +
# input max) after new images are added. Patches simple_image_viewer.html.

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

python3 - "$ROOT" <<'PY'
import os, re, sys

root = sys.argv[1]
html_path = os.path.join(root, 'simple_image_viewer.html')

# 1) Scan imagesN folders -> (min_idx, max_idx, folder_name)
windows = []
for name in sorted(os.listdir(root)):
    d = os.path.join(root, name)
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

print(f'Total: {total}')
for w in windows:
    print(f'  {w[2]}: {w[0]}..{w[1]}')

# 2) Build JS helper
mapping_lines = ['        function getImageFolder(imageIndex) {']
for _min, max_i, folder in windows:
    mapping_lines.append(f"            if (imageIndex <= {max_i}) return '{folder}';")
mapping_lines.append(f"            return '{last_folder}';")
mapping_lines.append('        }')
mapping_js = '\n'.join(mapping_lines)

new_block = f"""{mapping_js}

        // 获取图片URL
        function getImageUrl(imageIndex) {{
            const folder = getImageFolder(imageIndex);
            return 'https://raw.githubusercontent.com/Ruthlessa/1/main/' + folder + '/' + imageIndex + '.jpg';
        }}"""

with open(html_path, 'r', encoding='utf-8') as f:
    s = f.read()

counts_text = '（' + '，'.join(f"{folder}: {max_i - min_i + 1} 张"
                              for min_i, max_i, folder in windows) + '）'
folder_disp = '、'.join(w[2] for w in windows)

# 3) Patch all hard-coded references
patches = [
    # totalImages const
    (r'const\s+totalImages\s*=\s*\d+\s*;',
     f'const totalImages = {total};'),
    # getImageUrl block
    (r'        // 获取图片URL\n        function getImageUrl\(imageIndex\) \{\n.*?\n        \}',
     new_block),
    # Header: folder line
    (r'<p>•\s*文件夹：<strong>.*?</strong>\s*(?:和\s*<strong>.*?</strong>)*</p>',
     f'<p>• 文件夹：<strong>{folder_disp}</strong></p>'),
    # Header: count line (with optional per-folder breakdown)
    (r'<p>•\s*图片数量：<strong>\d+</strong>\s*张[^<]*</p>',
     f'<p>• 图片数量：<strong>{total}</strong> 张{counts_text}</p>'),
    # Header: naming format line
    (r'<p>•\s*命名格式：<strong>[^<]*</strong></p>',
     f'<p>• 命名格式：<strong>1.jpg - {total}.jpg</strong></p>'),
    # Input max attribute
    (r'(<input type="number" id="image-number"[^>]*\bmax=")\d+(")',
     f'\\g<1>{total}\\g<2>'),
    # Input placeholder
    (r'(placeholder="输入图片编号 \()\d+-\d+(\)")',
     f'\\g<1>1-{total}\\g<2>'),
]

# Drop any pre-existing getImageFolder helper to avoid duplicate definition.
s, n_old = re.subn(
    r'\n        function getImageFolder\(imageIndex\) \{\n.*?\n        \}\n',
    '\n', s, count=1, flags=re.DOTALL)

results = []
for pat, repl in patches:
    s, n = re.subn(pat, repl, s, count=1, flags=re.DOTALL if 'function' in pat else 0)
    results.append(n)

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(s)

labels = ['totalImages', 'getImageUrl', 'folders_text', 'count_text',
          'naming_format', 'input_max', 'input_placeholder']
for label, n in zip(labels, results):
    print(f'  {label}: {n}')
print(f'  old_helper_removed: {n_old}')
PY
