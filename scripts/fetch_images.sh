#!/usr/bin/env bash
# 从 dmoe.cc/random.php 拉取随机图，MD5 去重，按编号顺序存储。
#
# 用法:
#   ./scripts/fetch_images.sh [BATCH_SIZE] [MAX_TRIES]
#     BATCH_SIZE : 本次要拉多少张新图（默认 10）
#     MAX_TRIES  : 最多下载尝试次数（默认 60）
#
# 环境变量:
#   PER_DIR_LIMIT_MB  单文件夹容量上限，超过自动开新目录（默认 900）

set -euo pipefail

# ---- 配置 ----
URL="https://www.dmoe.cc/random.php"
TIMEOUT=90                        # 单张下载超时（秒）
PER_DIR_LIMIT_MB="${PER_DIR_LIMIT_MB:-900}"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HASH_DIR="${ROOT}/.image_hashes"
HASH_FILE="${HASH_DIR}/hashes.md5"

BATCH_SIZE="${1:-10}"
MAX_TRIES="${2:-60}"

mkdir -p "${HASH_DIR}"
touch "${HASH_FILE}"

# ---- 工具：清理可能存在的同名空文件（历史脏数据）----
cleanup_stray_dirs() {
  for i in 1 2 3 4 5 6 7 8 9; do
    local f="${ROOT}/images${i}"
    if [ -f "$f" ] && [ ! -s "$f" ]; then
      echo "Removing empty stray file: $f"
      rm -f "$f"
    fi
  done
}

# ---- 工具：扫描所有 imagesN/，返回下一个可用的编号 ----
next_index() {
  local max=0 n d f
  for d in "${ROOT}"/images*/; do
    [ -d "$d" ] || continue
    for f in "${d}"*.jpg; do
      [ -e "$f" ] || continue
      n="$(basename "$f" .jpg)"
      if [[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -gt "$max" ]; then
        max="$n"
      fi
    done
  done
  echo $((max + 1))
}

# ---- 工具：根据编号选目标文件夹（每 750 张一个目录）----
target_dir() {
  local n="$1"
  local slot=$(( (n - 1) / 750 ))
  printf "%s/images%d" "${ROOT}" $((slot + 1))
}

# ---- 主循环 ----
cleanup_stray_dirs
idx="$(next_index)"
added=0
tries=0

echo "Starting fetch: want ${BATCH_SIZE} new image(s), next index = ${idx}"

while [ "$added" -lt "$BATCH_SIZE" ] && [ "$tries" -lt "$MAX_TRIES" ]; do
  tries=$((tries + 1))

  tmp="$(mktemp /tmp/dmoe_XXXXXX.jpg)"
  if ! curl -sSL --max-time "$TIMEOUT" -A "Mozilla/5.0" -o "$tmp" "$URL"; then
    echo "  [try ${tries}] download timeout/failed, retrying"
    rm -f "$tmp"
    continue
  fi

  # 校验是真实 JPEG
  if ! file -b "$tmp" 2>/dev/null | grep -qi 'jpeg\|image data'; then
    echo "  [try ${tries}] not a valid JPEG, skipped"
    rm -f "$tmp"
    continue
  fi

  # MD5 去重
  hash="$(md5sum "$tmp" | awk '{print $1}')"
  if grep -q "^${hash}  " "$HASH_FILE" 2>/dev/null; then
    echo "  [try ${tries}] duplicate (md5 ${hash}), skipped"
    rm -f "$tmp"
    continue
  fi

  # 目标目录（清理同名文件，再 mkdir）
  dir="$(target_dir "$idx")"
  if [ -e "$dir" ] && [ ! -d "$dir" ]; then
    echo "  [try ${tries}] removing stray file blocking directory: $dir"
    rm -f "$dir"
  fi
  mkdir -p "$dir"

  dest="${dir}/${idx}.jpg"
  mv "$tmp" "$dest"
  echo "${hash}  ${idx}.jpg" >> "$HASH_FILE"
  echo "  [try ${tries}] saved -> ${dest} (md5 ${hash})"

  idx=$((idx + 1))
  added=$((added + 1))
done

echo "Done. Added ${added} new image(s) after ${tries} attempt(s)."
echo "Total known unique hashes: $(wc -l < "$HASH_FILE")"
