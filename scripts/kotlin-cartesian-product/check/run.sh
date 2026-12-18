#!/usr/bin/env bash
# kotlin-cartesian-product skill の setup script と Gradle script plugin を、実際のビルドで確かめる。
# このディレクトリを作業用ディレクトリに写し、3 つのモジュールに setup.py をかけてから test を回す。
#   jvm   : Kotlin/JVM、Tuple なし (Pair / Triple まで)。既定の手動生成 (タスクで src に書く)
#   kmp   : Kotlin Multiplatform (jvm target)、--auto-generate (compile のたびに build/generated へ)
#   tuple : kotlin-tuple skill の setup.py + generateTuple で Tuple を置いたモジュール。Tuple を返す overload まで出る。手動生成
# configuration cache を有効にして回し、setup.py の 2 回目が何も変えない (冪等) ことも見る。
#
# usage: scripts/kotlin-cartesian-product/check/run.sh [--keep]
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
setup="$repo/skills/kotlin-cartesian-product/scripts/setup.py"
tuple_setup="$repo/skills/kotlin-tuple/scripts/setup.py"

work="$(mktemp -d)"
if [ "${1:-}" = "--keep" ]; then
  echo "work dir: $work"
else
  trap 'rm -rf "$work"' EXIT
fi
tar -C "$here" --exclude=build --exclude=.gradle --exclude=.kotlin -cf - . | tar -C "$work" -xf -

python3 "$tuple_setup" --module-dir "$work/tuple" --package com.example.tuple --max 8 --parts tuple,factory > /dev/null
"$here/gradlew" -p "$work" --no-daemon -q :tuple:generateTuple

python3 "$setup" --module-dir "$work/jvm" --package com.example.util > /dev/null
python3 "$setup" --module-dir "$work/kmp" --package com.example.shared --max 3 --auto-generate > /dev/null
out="$(python3 "$setup" --module-dir "$work/tuple" --package com.example.util --max 8)"
echo "$out" | grep -q '"tuplePackage": "com.example.tuple"' ||
  { echo "ERROR check: tuple モジュールで kotlin-tuple の Tuple を見つけられなかった — $out" >&2; exit 1; }

# Tuple の最大 (8) より大きい max は ACTION_REQUIRED (終了 3) になる
set +e
python3 "$setup" --module-dir "$work/tuple" --package com.example.util --max 9 > /dev/null
code=$?
set -e
[ "$code" = 3 ] || { echo "ERROR check: --max 9 (Tuple は 8 まで) で終了 3 にならなかった (終了 $code)" >&2; exit 1; }

before="$(cat "$work"/*/build.gradle.kts "$work/gradle/cartesian-product.gradle.kts" | sha256sum)"
python3 "$setup" --module-dir "$work/jvm" --package com.example.util | grep -q '"state": "unchanged"' ||
  { echo "ERROR check: 2 回目の setup.py が jvm/build.gradle.kts を変えた (冪等でない)" >&2; exit 1; }
python3 "$setup" --module-dir "$work/kmp" --package com.example.shared --max 3 --auto-generate > /dev/null
python3 "$setup" --module-dir "$work/tuple" --package com.example.util --max 8 > /dev/null
after="$(cat "$work"/*/build.gradle.kts "$work/gradle/cartesian-product.gradle.kts" | sha256sum)"
[ "$before" = "$after" ] || { echo "ERROR check: 2 回目の setup.py でファイルが変わった (冪等でない)" >&2; exit 1; }

# 手動生成のモジュールは、タスクを叩くまで src に何も無い
jvm_src="$work/jvm/src/main/kotlin/com/example/util/CartesianProduct.kt"
[ ! -e "$jvm_src" ] || { echo "ERROR check: タスクを叩く前に $jvm_src がある" >&2; exit 1; }
"$here/gradlew" -p "$work" --no-daemon :jvm:generateCartesianProduct :tuple:generateCartesianProduct
[ -f "$jvm_src" ] || { echo "ERROR check: generateCartesianProduct が $jvm_src を書かなかった" >&2; exit 1; }
# 生成したファイルを「既存の手書き cartesianProduct」と見なさない
python3 "$setup" --module-dir "$work/jvm" --package com.example.util | grep -q '"existingFunctions": \[\]' ||
  { echo "ERROR check: 生成したファイルが existingFunctions に入った" >&2; exit 1; }

"$here/gradlew" -p "$work" --no-daemon :jvm:test :kmp:jvmTest :tuple:test
# 自動生成の kmp だけが compile で generateCartesianProduct を呼ぶ
"$here/gradlew" -p "$work" --no-daemon :jvm:test :kmp:jvmTest --dry-run > "$work/dry.log"
grep -q ":kmp:generateCartesianProduct" "$work/dry.log" ||
  { echo "ERROR check: 自動生成の kmp で compile が generateCartesianProduct を呼ばない" >&2; exit 1; }
! grep -q ":jvm:generateCartesianProduct" "$work/dry.log" ||
  { echo "ERROR check: 手動生成の jvm で test が generateCartesianProduct を呼んだ" >&2; exit 1; }
# configuration cache の再利用でも通ること
"$here/gradlew" -p "$work" --no-daemon :jvm:test :kmp:jvmTest :tuple:test --rerun-tasks 2>&1 | tee "$work/second.log" | tail -n 5
grep -q "Reusing configuration cache" "$work/second.log" ||
  { echo "ERROR check: 2 回目のビルドで configuration cache が再利用されなかった — $work/second.log を見る" >&2; exit 1; }

ran() {
  local file="$work/$1/build/test-results/$2/TEST-CartesianProductTest.xml"
  [ -f "$file" ] || { echo "ERROR check: $1 のテストが実行されなかった ($file が無い)" >&2; exit 1; }
  grep -q "tests=\"$3\"" "$file" && grep -q 'failures="0"' "$file" && grep -q 'errors="0"' "$file" ||
    { echo "ERROR check: $1 の結果が「$3 件実行・失敗なし」でない — $file を見る" >&2; exit 1; }
}
ran jvm test 6
ran kmp jvmTest 2
ran tuple test 2

# Tuple を使わないモジュールには Tuple を返す overload が出ない
! grep -q "Tuple" "$jvm_src" || { echo "ERROR check: Tuple の無い jvm モジュールに Tuple を使うコードが生成された — $jvm_src" >&2; exit 1; }
[ -f "$work/kmp/build/generated/cartesianProduct/kotlin/com/example/shared/CartesianProduct.kt" ] ||
  { echo "ERROR check: 自動生成の kmp で build/generated に生成されていない" >&2; exit 1; }
echo "OK cartesian-product-check: jvm=6 kmp=2 tuple=2"
