#!/usr/bin/env bash
# Auto-update references (image total + folder mapping) after new images are added.
# Patches simple_image_viewer.html in-place.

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

# Patch totalImages
s, n_total = re.subn(r'const\s+totalImages\s*=\s*\d+\s*;',
                     f'const totalImages = {total};', s, count=1)
# Patch getImageUrl block (and replace any inline getImageFolder)
s, n_block = re.subn(
    r'        // 获取图片URL\n        function getImageUrl\(imageIndex\) \{\n.*?\n        \}',
    new_block, s, count=1, flags=re.DOTALL)

# Drop any pre-existing getImageFolder helper to avoid duplicate definition.
s, n_old = re.subn(
    r'\n        function getImageFolder\(imageIndex\) \{\n.*?\n        \}\n',
    '\n', s, count=1, flags=re.DOTALL)

# Patch header text
folder_disp = '、'.join(w[2] for w in windows)
s, n_folders = re.subn(
    r'<p>•\s*文件夹：<strong>.*?</strong>\s*(?:和\s*<strong>.*?</strong>)*</p>',
    f'<p>• 文件夹：<strong>{folder_disp}</strong></p>', s, count=1)
s, n_count = re.subn(
    r'<p>•\s*图片数量：<strong>\d+</strong>\s*张[^<]*</p>',
    f'<p>• 图片数量：<strong>{total}</strong> 张</p>', s, count=1)

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(s)

print(f'Patched: totalImages={n_total}, getImageUrl={n_block}, '
      f'old_helper_removed={n_old}, folders_text={n_folders}, count_text={n_count}')
PY
