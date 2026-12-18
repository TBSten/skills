#!/usr/bin/env bash
# kotlin-tuple skill の setup script と Gradle script plugin を、実際のビルドで確かめる。
# このディレクトリを作業用ディレクトリに写し、2 つのモジュールに setup.py をかけてから test を回す。
#   jvm : Kotlin/JVM。package com.example.tuple・N = 20・全部入りを手動生成し、skill の example/ と 1 バイトも違わないことを見る
#   kmp : Kotlin Multiplatform (jvm target)。N = 8・一部の部品だけを --auto-generate (compile のたびに build/generated へ)
# configuration cache を有効にして回し、setup.py の冪等性と preflight (既存 Tuple・上書き) も見る。
#
# usage: scripts/kotlin-tuple/check/run.sh [--keep]
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
setup="$repo/skills/kotlin-tuple/scripts/setup.py"
example="$repo/skills/kotlin-tuple/example/src/commonMain/kotlin/com/example/tuple"

work="$(mktemp -d)"
if [ "${1:-}" = "--keep" ]; then
  echo "work dir: $work"
else
  trap 'rm -rf "$work"' EXIT
fi
tar -C "$here" --exclude=build --exclude=.gradle --exclude=.kotlin -cf - . | tar -C "$work" -xf -

expect_exit() {
  local want="$1"; shift
  set +e
  "$@" > /dev/null 2>&1
  local got=$?
  set -e
  [ "$got" = "$want" ] || { echo "ERROR check: 終了 $want のはずが $got — $*" >&2; exit 1; }
}

# preflight: 生成先の外に Tuple があれば終了 3、生成先に既にファイルがあれば終了 2 (--force で通る)
mkdir -p "$work/scratch/src/main/kotlin/legacy" "$work/scratch/src/main/kotlin/com/example/tuple"
printf 'plugins {\n    kotlin("jvm")\n}\n' > "$work/scratch/build.gradle.kts"
printf 'package legacy\n\ndata class Tuple4<A, B, C, D>(val a: A, val b: B, val c: C, val d: D)\n' > "$work/scratch/src/main/kotlin/legacy/Tuples.kt"
expect_exit 3 python3 "$setup" --module-dir "$work/scratch" --package com.example.tuple
rm -rf "$work/scratch/src/main/kotlin/legacy"
echo "package com.example.tuple" > "$work/scratch/src/main/kotlin/com/example/tuple/Tuple.kt"
expect_exit 2 python3 "$setup" --module-dir "$work/scratch" --package com.example.tuple
expect_exit 0 python3 "$setup" --module-dir "$work/scratch" --package com.example.tuple --force
rm -rf "$work/scratch"

python3 "$setup" --module-dir "$work/jvm" --package com.example.tuple > /dev/null
python3 "$setup" --module-dir "$work/kmp" --package com.acme.tuple --max 8 --parts tuple,factory,allnotnull,result --auto-generate > /dev/null

before="$(cat "$work"/*/build.gradle.kts "$work/gradle/kotlin-tuple.gradle.kts" | sha256sum)"
python3 "$setup" --module-dir "$work/jvm" --package com.example.tuple | grep -q '"state": "unchanged"' ||
  { echo "ERROR check: 2 回目の setup.py が jvm/build.gradle.kts を変えた (冪等でない)" >&2; exit 1; }
python3 "$setup" --module-dir "$work/kmp" --package com.acme.tuple --max 8 --parts tuple,factory,allnotnull,result --auto-generate > /dev/null
after="$(cat "$work"/*/build.gradle.kts "$work/gradle/kotlin-tuple.gradle.kts" | sha256sum)"
[ "$before" = "$after" ] || { echo "ERROR check: 2 回目の setup.py でファイルが変わった (冪等でない)" >&2; exit 1; }

# 手動生成: タスクを叩くまで src に何も無く、叩くと example/ と同じものができる
jvm_out="$work/jvm/src/main/kotlin/com/example/tuple"
[ ! -e "$jvm_out" ] || { echo "ERROR check: タスクを叩く前に $jvm_out がある" >&2; exit 1; }
"$here/gradlew" -p "$work" --no-daemon :jvm:generateTuple
diff -r "$example" "$jvm_out" > "$work/golden.diff" ||
  { echo "ERROR check: 生成物が skill の example/ と違う — $work/golden.diff を見る (直すのは assets/kotlin-tuple.gradle.kts)" >&2; exit 1; }
# 生成後の setup.py の再実行は、生成先の Tuple を「既存」として止めない
expect_exit 0 python3 "$setup" --module-dir "$work/jvm" --package com.example.tuple

"$here/gradlew" -p "$work" --no-daemon :jvm:test :kmp:jvmTest
# 自動生成の kmp だけが compile で generateTuple を呼ぶ
"$here/gradlew" -p "$work" --no-daemon :jvm:test :kmp:jvmTest --dry-run > "$work/dry.log"
grep -q ":kmp:generateTuple" "$work/dry.log" ||
  { echo "ERROR check: 自動生成の kmp で compile が generateTuple を呼ばない" >&2; exit 1; }
! grep -q ":jvm:generateTuple" "$work/dry.log" ||
  { echo "ERROR check: 手動生成の jvm で test が generateTuple を呼んだ" >&2; exit 1; }
kmp_out="$work/kmp/build/generated/kotlinTuple/kotlin/com/acme/tuple"
[ "$(ls "$kmp_out" | sort | tr '\n' ' ')" = "AllNotNullOrNull.kt Tuple.kt TupleFactory.kt TupleResult.kt " ] ||
  { echo "ERROR check: kmp の生成物が選んだ部品と合わない: $(ls "$kmp_out")" >&2; exit 1; }

# configuration cache の再利用でも通ること
"$here/gradlew" -p "$work" --no-daemon :jvm:test :kmp:jvmTest --rerun-tasks 2>&1 | tee "$work/second.log" | tail -n 5
grep -q "Reusing configuration cache" "$work/second.log" ||
  { echo "ERROR check: 2 回目のビルドで configuration cache が再利用されなかった — $work/second.log を見る" >&2; exit 1; }

ran() {
  local file="$work/$1/build/test-results/$2/TEST-TupleTest.xml"
  [ -f "$file" ] || { echo "ERROR check: $1 のテストが実行されなかった ($file が無い)" >&2; exit 1; }
  grep -q "tests=\"$3\"" "$file" && grep -q 'failures="0"' "$file" && grep -q 'errors="0"' "$file" ||
    { echo "ERROR check: $1 の結果が「$3 件実行・失敗なし」でない — $file を見る" >&2; exit 1; }
}
ran jvm test 5
ran kmp jvmTest 2
echo "OK kotlin-tuple-check: golden=example jvm=5 kmp=2"
