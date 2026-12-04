#!/usr/bin/env bash
# kotlin-style に同梱している PreviewRoot 一式 (assets/preview-root) が、kotlin-style 自身の機械検査に通るかを確かめる。
# severity error が 1 件でもあれば失敗する。check (候補) は人が確かめるものなので、件数を出すだけにする。
#
# usage: scripts/kotlin-style/check-kit-style.sh
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
skill="$root/skills/kotlin-style"

output="$(python3 "$skill/scripts/check_style.py" "$skill/assets/preview-root/kotlin")"
errors="$(printf '%s\n' "$output" | grep -c -E ': error \[' || true)"
checks="$(printf '%s\n' "$output" | grep -c -E ': check \[' || true)"

if [ "$errors" != "0" ]; then
  printf '%s\n' "$output" | grep -A1 -E ': error \[' >&2
  echo "ERROR check-kit-style: errors=$errors — assets/preview-root の Kotlin を直すか、誤検出なら check_style.py を直す" >&2
  exit 1
fi
echo "OK check-kit-style: errors=0 checks=$checks"
