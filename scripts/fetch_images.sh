#!/usr/bin/env bash
# Fetch random images from https://www.dmoe.cc/random.php with MD5-based dedup.
# New images are named sequentially (N.jpg) and stored in images1/images2/images3...
# Usage: ./scripts/fetch_images.sh [BATCH_SIZE] [MAX_TRIES]
#   BATCH_SIZE : how many *new* images to add this run (default 10)
#   MAX_TRIES  : max download attempts to reach BATCH_SIZE (default 60)

set -euo pipefail

URL="https://www.dmoe.cc/random.php"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HASH_DIR="${ROOT}/.image_hashes"
HASH_FILE="${HASH_DIR}/hashes.md5"

# Tolerate existing empty files named images3/images4 (leftover from earlier
# accidental file creation). If the path is a file but size is 0, replace
# it with a real directory.
for f in "${ROOT}"/images1 "${ROOT}"/images2 "${ROOT}"/images3 "${ROOT}"/images4 "${ROOT}"/images5 "${ROOT}"/images6 "${ROOT}"/images7 "${ROOT}"/images8 "${ROOT}"/images9; do
  if [ -f "$f" ] && [ ! -s "$f" ]; then
    echo "Removing empty stray file: $f"
    rm -f "$f"
  fi
done

BATCH_SIZE="${1:-1000}"
MAX_TRIES="${2:-6000}"

mkdir -p "${HASH_DIR}"
touch "${HASH_FILE}"

# Pick the next sequential image number by scanning all images* folders.
next_index() {
  local max=0
  local n
  for d in "${ROOT}"/images*/; do
    [ -d "${d}" ] || continue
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

# Choose which folder to put an image with index N into.
# images1 holds 1..750, images2 holds 751..1500, images3 1501..2250, ...
target_dir() {
  local n="$1"
  local slot=$(( (n - 1) / 750 ))   # 0 -> images1, 1 -> images2, ...
  printf "%s/images%d" "${ROOT}" $((slot + 1))
}

idx="$(next_index)"
added=0
tries=0

echo "Starting fetch: want ${BATCH_SIZE} new image(s), current next index = ${idx}"

while [ "$added" -lt "$BATCH_SIZE" ] && [ "$tries" -lt "$MAX_TRIES" ]; do
  tries=$((tries + 1))

  tmp="$(mktemp /tmp/dmoe_XXXXXX.jpg)"
  if ! curl -sSL --max-time 90 -A "Mozilla/5.0" -o "$tmp" "$URL"; then
    echo "  [try ${tries}] download failed, retrying"
    rm -f "$tmp"
    continue
  fi

  # Must be a real JPEG
  if ! file -b "$tmp" 2>/dev/null | grep -qi 'jpeg\|image data'; then
    echo "  [try ${tries}] not a valid image, skipping"
    rm -f "$tmp"
    continue
  fi

  hash="$(md5sum "$tmp" | awk '{print $1}')"

  if grep -q "^${hash}  " "$HASH_FILE" 2>/dev/null; then
    echo "  [try ${tries}] duplicate (md5 ${hash}), skipped"
    rm -f "$tmp"
    continue
  fi

  dir="$(target_dir "$idx")"
  if [ -e "$dir" ] && [ ! -d "$dir" ]; then
    echo "  [try ${tries}] removing stray file blocking directory: $dir"
    rm -f "$dir"
  fi
  mkdir -p "$dir"
  dest="${dir}/${idx}.jpg"
  mv "$tmp" "$dest"
  echo "${hash}  ${idx}.jpg" >> "$HASH_FILE"
  echo "  [try ${tries}] saved new image -> ${dest} (md5 ${hash})"

  idx=$((idx + 1))
  added=$((added + 1))
done

echo "Done. Added ${added} new image(s) after ${tries} attempt(s)."
echo "Total known unique hashes: $(wc -l < "$HASH_FILE")"
