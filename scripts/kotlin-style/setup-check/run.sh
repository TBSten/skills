#!/usr/bin/env bash
# references/setup/*.md に載せた設定 (buildSrc の object・allWarningsAsErrors・kotest と JUnit 4 の同居) と references/rules/invoke-on-completion-callbacks.md の拡張を、実際のビルドで確かめる。
# kotest のテストと JUnit 4 のテストが 1 件ずつ実行されたことまで見る (0 件のまま成功するのを見逃さない)。
#
# usage: scripts/kotlin-style/setup-check/run.sh
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
"$here/../preview-root-check/gradlew" -p "$here" clean test

ran() {
  local file="$here/build/test-results/test/TEST-$1.xml" count="${2:-1}"
  [ -f "$file" ] || { echo "ERROR setup-check: $1 は実行されなかった ($file が無い) — JUnit Platform の設定か engine の依存を確かめる" >&2; exit 1; }
  grep -q "tests=\"$count\"" "$file" && grep -q 'failures="0"' "$file" && grep -q 'errors="0"' "$file" ||
    { echo "ERROR setup-check: $1 の結果が「$count 件実行・失敗なし」でない — $file を見る" >&2; exit 1; }
}
ran CalcTest
ran LegacyTest
ran JobExtTest 3
echo "OK setup-check: kotest=1 junit4=1 job-ext=3"
