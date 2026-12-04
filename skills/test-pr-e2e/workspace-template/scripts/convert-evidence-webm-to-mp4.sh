#!/usr/bin/env bash
set -euo pipefail

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg not found. Install it first: brew install ffmpeg" >&2
  exit 1
fi

root="${1:-$(dirname "$0")/../evidence}"
if [[ ! -d "$root" ]]; then
  echo "No evidence folder at $root. Run the tests first." >&2
  exit 1
fi

count=0
while IFS= read -r -d '' webm; do
  mp4="${webm%.*}.mp4"
  [[ -f "$mp4" ]] && continue
  ffmpeg -nostdin -loglevel error -y -i "$webm" -c:v libx264 -pix_fmt yuv420p -movflags +faststart -f mp4 "$mp4.tmp" </dev/null
  mv "$mp4.tmp" "$mp4"
  echo "$mp4"
  count=$((count + 1))
done < <(find "$root" -type f \( -name '*.webm' -o -name '*.mov' \) -print0)

echo "Converted $count file(s)."
