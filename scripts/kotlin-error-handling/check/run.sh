#!/usr/bin/env bash
# kotlin-error-handling skill の script を、実際のビルドで確かめる。
# このディレクトリを作業用ディレクトリに写し、setup.py で common / domain / data / ui / testing の 5 モジュールに基盤を置いてから、
# feature モジュール (fix-abnormal-cases の書き方の例とテスト) をビルド・テストする。
# setup.py の dry-run・冪等性・上書きの確認 (終了 2)・既存定義の検出 (終了 3)・rule の生成、
# check.py の検出結果 (fixtures/Violations.expected と一致)、error_codes.py の次のコードも見る。
#
# usage: scripts/kotlin-error-handling/check/run.sh [--keep]
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
skill="$repo/skills/kotlin-error-handling"
setup="$skill/scripts/setup.py"
check="$skill/scripts/check.py"
codes="$skill/scripts/error_codes.py"

work="$(mktemp -d)"
if [ "${1:-}" = "--keep" ]; then
  echo "work dir: $work"
else
  trap 'rm -rf "$work"' EXIT
fi
tar -C "$here" --exclude=build --exclude=.gradle --exclude=.kotlin -cf - . | tar -C "$work" -xf -
# skill をプロジェクトに入れた状態にする (.claude/skills の中の同梱 .kt を既存の定義と誤認しないか見る)
mkdir -p "$work/.claude/skills"
cp -R "$skill" "$work/.claude/skills/"

fail() { echo "ERROR check: $*" >&2; exit 1; }
expect_exit() {
  local want="$1"; shift
  set +e
  "$@" > /dev/null 2>&1
  local got=$?
  set -e
  [ "$got" = "$want" ] || fail "終了 $want のはずが $got — $*"
}

args=(--project "$work"
  --layer common=common/src/main/kotlin:com.example.common.coroutines
  --layer domain=domain/src/main/kotlin:com.example.domain.error
  --layer data=data/src/main/kotlin:com.example.data.error
  --layer ui=ui/src/main/kotlin:com.example.ui.error
  --layer test=testing/src/main/kotlin:com.example.testing.error)

# dry-run は何も書かない
python3 "$setup" "${args[@]}" --dry-run > /dev/null
[ ! -e "$work/domain/src" ] && [ ! -e "$work/.claude/rules" ] || fail "--dry-run なのにファイルを書いた"

# 本実行と冪等性
python3 "$setup" "${args[@]}" > /dev/null
second="$(python3 "$setup" "${args[@]}")"
echo "$second" | grep -q '^CREATE\|^OVERWRITE' && fail "2 回目の setup.py が何かを書き換えた"
echo "$second" | tail -1 | grep -q '"status": "OK"' || fail "2 回目の setup.py が OK にならない"

# 層の間の import と header の除去
grep -q '^import com.example.domain.error.AppError$' "$work/data/src/main/kotlin/com/example/data/error/ToAppError.kt" || fail "ToAppError.kt に AppError の import が無い"
grep -q '^import com.example.domain.error.HandleError$' "$work/ui/src/main/kotlin/com/example/ui/error/HandleErrorDefault.kt" || fail "HandleErrorDefault.kt に HandleError の import が無い"
grep -q '^import com.example.common.coroutines.runSuspendCatching$' "$work/domain/src/main/kotlin/com/example/domain/error/HandleError.kt" || fail "HandleError.kt に runSuspendCatching の import が無い"
grep -rq '配置先:' "$work/domain/src" && fail "配置先の header が残っている"

# rule
rule="$work/.claude/rules/kotlin-error-handling.md"
[ -f "$rule" ] || fail "rule が書かれていない"
grep -q '^  - "domain/src/main/kotlin/com/example/domain/error/\*\*/\*.kt"$' "$rule" || fail "rule の paths に置き場所が無い"
grep -q '^  - "\*\*/\*ViewModel.kt"$' "$rule" || fail "rule の paths に既定の glob が無い"
grep -q '^| `ToAppError.kt` | data | `data/src/main/kotlin/com/example/data/error/ToAppError.kt` |$' "$rule" || fail "rule に配置先の表が無い"

# 内容の違うファイルがあれば終了 2、--force で通る
echo "// edited" >> "$work/domain/src/main/kotlin/com/example/domain/error/AppError.kt"
expect_exit 2 python3 "$setup" "${args[@]}"
python3 "$setup" "${args[@]}" --force > /dev/null

# 置き場所の外に基盤の型があれば終了 3
mkdir -p "$work/legacy"
printf 'package legacy\n\ninterface HandleError\n' > "$work/legacy/HandleError.kt"
expect_exit 3 python3 "$setup" "${args[@]}"
rm -rf "$work/legacy"

# ビルドとテスト
"$here/gradlew" -p "$work" --no-daemon -q build

# check.py: fixture の検出結果が期待どおり、置いた基盤と feature は違反なし
expect_exit 1 python3 "$check" "$work/fixtures"
actual="$(cd "$work" && python3 "$check" fixtures | grep -v 'kotlin-error-handling-check:' | cut -d' ' -f1-3 || true)"
[ "$actual" = "$(cat "$work/fixtures/Violations.expected")" ] || { echo "$actual" >&2; fail "check.py の検出結果が fixtures/Violations.expected と違う"; }
rm -rf "$work/fixtures"
(cd "$work" && python3 "$check" .) | tail -1 | grep -q '^OK .* findings=0' || fail "置いた基盤か feature に違反が出た (.claude/skills は見ない)"

# error_codes.py
[ "$(python3 "$codes" "$work/domain/src/main/kotlin/com/example/domain/error/AppError.kt" --category 3)" = "NEXT 3003" ] || fail "error_codes.py の次のコードが 3003 でない"

echo "OK kotlin-error-handling-check"
