#!/usr/bin/env bash
# dev-kotlin-android-app skill の script を確かめる。
#   1. assets/catalog.json が各 skill / rule の frontmatter から再生成した結果と一致するか (generate.py --check)
#   2. generate.py の追加漏れ・改名漏れの検出 (repo の写しで、frontmatter を消す・ID を消す)
#   3. dev_app.py のネットワークを使わない分 (test_dev_app.py)
#   4. --online を付けたとき: gh skill install / update で実際に TBSten/skills (main) から skill と rule を入れ、
#      verify が更新を見つけ、update で消えるところまで (gh 2.90 以降が要る)
#   5. --build を付けたとき: library-build/ (Compose Multiplatform の jvm だけのプロジェクト) に assets/libraries.json の
#      library と assets/code.json の code を全部 install し、Gradle のビルドと、それぞれを使うテストと detekt が通るか
#      (Maven Central と JDK 17 以降が要る)。katachi を断った場合の :konsist-test で、AppJsonUsageTest が
#      konsist-cases/ の NG と書いた行だけを見つけるかも見る
#   6. --katachi を付けたとき: 本物の katachi コマンドで :architecture-test を作り (JUnit 5 と kotest)、
#      待っていた AppJsonUsageTest がそこに置かれて通るか (katachi コマンドが要る)
#
# usage: scripts/dev-kotlin-android-app/check/run.sh [--online] [--build] [--katachi]
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
gen="$repo/scripts/dev-kotlin-android-app/generate.py"
app="$repo/skills/dev-kotlin-android-app/scripts/dev_app.py"

fail() { echo "ERROR check: $*" >&2; exit 1; }
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

echo "== 1. catalog.json が最新か"
python3 "$gen" --check

echo "== 2. generate.py が漏れを弾くか"
mkdir -p "$work/repo/scripts"
cp -R "$repo/skills" "$repo/rules" "$work/repo/"
cp -R "$repo/scripts/dev-kotlin-android-app" "$work/repo/scripts/"
wgen="$work/repo/scripts/dev-kotlin-android-app/generate.py"
# group「Kotlin / Android アプリ開発」の skill に値が無い
sed -i.bak '/^  dev-kotlin-android-app: /d' "$work/repo/skills/kotlin-tuple/SKILL.md"
if python3 "$wgen" --check 2>"$work/err"; then fail "値の無い skill を通した"; fi
grep -q "kotlin-tuple/SKILL.md に dev-kotlin-android-app が無い" "$work/err" || fail "値の無い skill のエラーが違う: $(cat "$work/err")"
# none にして ID が消えたのに removed / renames に無い
sed 's/^  dev-kotlin-android-app: .*/  dev-kotlin-android-app: none/' "$work/repo/skills/kotlin-tuple/SKILL.md.bak" >"$work/repo/skills/kotlin-tuple/SKILL.md"
if python3 "$wgen" 2>"$work/err"; then fail "消えた ID を記録なしで通した"; fi
grep -q "kotlin-tuple が無くなった" "$work/err" || fail "消えた ID のエラーが違う: $(cat "$work/err")"
# removed に足せば通る
python3 - "$work/repo/skills/dev-kotlin-android-app/assets/base.json" <<'EOF'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["removed"].append("kotlin-tuple"); json.dump(d, open(p, "w"))
EOF
python3 "$wgen" >/dev/null || fail "removed に足しても通らない"
# 他のグループの skill は書いたものだけが載る (pr-fix-loop は Git / GitHub)
grep -q '"id": "pr-fix-loop"' "$work/repo/skills/dev-kotlin-android-app/assets/catalog.json" || fail "他グループの skill が載らない"
grep -q '"id": "visual-explanation"' "$work/repo/skills/dev-kotlin-android-app/assets/catalog.json" && fail "値の無い他グループの skill が載った"
echo "OK generate.py"

echo "== 3. dev_app.py (offline)"
python3 "$here/test_dev_app.py" 2>&1 | tail -3

online=false build=false katachi=false
for a in "$@"; do
  case "$a" in
    --online) online=true ;;
    --build) build=true ;;
    --katachi) katachi=true ;;
    *) fail "知らない引数 $a (使えるのは --online と --build と --katachi)" ;;
  esac
done

gradlew="$repo/scripts/kotlin-style/preview-root-check/gradlew"

# テストの結果の XML が「<件数> 件実行・失敗なし」か
passed() { # <module のディレクトリ> <タスク> <クラス名 (package 付き)> <件数>
  local result="$1/build/test-results/$2/TEST-$3.xml"
  [ -f "$result" ] || fail "$3 が実行されなかった ($result が無い)"
  grep -q "tests=\"$4\"" "$result" && grep -q 'failures="0"' "$result" && grep -q 'errors="0"' "$result" ||
    fail "$3 の結果が「$4 件実行・失敗なし」でない — $result を見る"
}

if $build; then
  echo "== 5. library と code を全部入れて Gradle でビルドする (--build)"
  lb="$work/library-build"
  cp -R "$here/library-build" "$lb"
  git -C "$lb" init -q
  python3 "$app" decline katachi --project "$lb" >/dev/null
  ids="$(python3 -c '
import json, sys
libraries, codes = (json.load(open(p)) for p in sys.argv[1:])
print(" ".join(e["id"] for e in [*libraries["libraries"], *codes["codes"]]))' \
    "$repo/skills/dev-kotlin-android-app/assets/libraries.json" "$repo/skills/dev-kotlin-android-app/assets/code.json")"
  # shellcheck disable=SC2086
  python3 "$app" install $ids --package com.example.app --project "$lb" >"$work/lib-install"
  # shellcheck disable=SC2086
  python3 "$app" install $ids --project "$lb" | grep '"result"' | grep -v '"already-installed"' && fail "2 回目の install で入れ直した"
  # detekt は KMP の source set ごとのタスクも、置いた設定 (Composable の名前など) で指摘なしに通るか
  "$gradlew" -p "$lb" --console=plain jvmTest detekt :konsist-test:test
  [ -f "$lb/shared/build/reports/detekt/commonMainSourceSet.sarif" ] || fail "detekt が commonMain を見ていない (KMP の source set のタスクが回っていない)"
  passed "$lb/shared" jvmTest LibrariesTest 8
  passed "$lb/shared" jvmTest AppJsonTest 8
  passed "$lb/konsist-test" test com.example.app.architecture.AppJsonUsageTest 1
  # 標準の Json を使っている所を足すと、その行だけを挙げて落ちるか
  cp "$here/konsist-cases/JsonCases.kt" "$lb/shared/src/commonMain/kotlin/"
  if "$gradlew" -p "$lb" --console=plain :konsist-test:test >"$work/konsist" 2>&1; then fail "標準の Json を使っていても AppJsonUsageTest が通った"; fi
  python3 - "$here/konsist-cases/JsonCases.kt" "$work/konsist" <<'EOF'
import re, sys
cases, log = (open(p, encoding="utf-8").read() for p in sys.argv[1:])
want = {i for i, line in enumerate(cases.splitlines(), 1) if re.search(r"// NG$", line)}
got = {int(n) for n in re.findall(r"JsonCases\.kt:(\d+)", log)}
others = sorted(set(re.findall(r"file://\S+\.kt:\d+", log)) - set(re.findall(r"file://\S+/JsonCases\.kt:\d+", log)))
if not want or want != got or others:
    sys.exit(f"ERROR check: AppJsonUsageTest が挙げた行が違う\n  見逃した行: {sorted(want - got)}\n  余計な行: {sorted(got - want)} {others}")
print(f"OK AppJsonUsageTest: {len(want)} lines")
EOF
  echo "OK library build ($ids)"
fi

if $katachi; then
  echo "== 6. katachi が作る module に Konsist のテストを置く (--katachi)"
  command -v katachi >/dev/null || fail "katachi コマンドが無い (brew install tbsten/tap/katachi)"
  for framework in junit5 kotest; do
    kp="$work/katachi-$framework"
    cp -R "$here/library-build" "$kp"
    rm -r "$kp/shared/src" # AppJson だけを入れたプロジェクトにする (library を使うコードはここでは要らない)
    git -C "$kp" init -q
    python3 "$app" install konsist-app-json --package com.example.app --project "$kp" >"$work/katachi-wait"
    [ "$(grep -c '"result": "waiting"' "$work/katachi-wait")" = 2 ] || fail "katachi の module が無いのに Konsist のテストを待っていない"
    (cd "$kp" && katachi scaffold --package com.example.app --test-framework "$framework" >"$work/scaffold" 2>&1) || fail "katachi scaffold が失敗した: $(tail -5 "$work/scaffold")"
    python3 "$app" install konsist konsist-app-json --project "$kp" >/dev/null
    # ProjectArchitectureTest は、katachi skill の setup で定義を書くまで落ちる。ここで見るのは置いたテストだけ
    "$gradlew" -p "$kp" --console=plain --continue :architecture-test:test >"$work/katachi-test" 2>&1 || true
    grep -qE '^AppJsonUsageTest > the project uses AppJson instead of the library Json(\(\))? PASSED' "$work/katachi-test" ||
      fail "$framework: AppJsonUsageTest が通っていない: $(tail -40 "$work/katachi-test")"
    echo "OK katachi ($framework)"
  done
fi

if ! $online; then
  echo "OK dev-kotlin-android-app check (offline)"
  exit 0
fi

echo "== 4. gh skill で実際に入れる (online)"
gh skill --help >/dev/null 2>&1 || fail "gh に skill コマンドが無い。gh 2.90 以降にする"
proj="$work/proj"
cp -R "$here/fixtures/kmp-full" "$proj"
git -C "$proj" init -q
py() { python3 "$app" "$@" --project "$proj"; }

py platforms android,ios,desktop,web >/dev/null
py install kotlin-tuple kmp-layered-architecture >"$work/out"
[ -f "$proj/.claude/skills/kotlin-tuple/SKILL.md" ] || fail "kotlin-tuple が .claude/skills に入っていない"
[ -f "$proj/.claude/rules/kmp-layered-architecture.md" ] || fail "kmp-layered-architecture が .claude/rules に入っていない"
py install kotlin-tuple | grep -q already-installed || fail "2 回目の install が飛ばされない"
# TBSten/skills 以外の repo の skill (katachi) も入り、更新を調べられる形で記録される
py install katachi >"$work/katachi-install"
[ -f "$proj/.claude/skills/katachi/SKILL.md" ] || fail "katachi skill が .claude/skills に入っていない"

py verify >"$work/v1"
python3 - "$work/v1" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["online"], d
assert d["updates"] == [] and d["rulesChanged"] == [] and d["skillsUnchecked"] == [], d
EOF
# 古い版が入っている状態を作る
sed -i.bak 's/github-tree-sha: .*/github-tree-sha: 0000000000000000000000000000000000000000/' "$proj/.claude/skills/kotlin-tuple/SKILL.md" "$proj/.claude/skills/katachi/SKILL.md"
echo "# local edit" >>"$proj/.claude/rules/kmp-layered-architecture.md"
py verify >"$work/v2"
python3 - "$work/v2" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert sorted(d["updates"]) == ["katachi", "kotlin-tuple"], d
assert d["rulesChanged"] == ["kmp-layered-architecture"], d
EOF
py update kotlin-tuple katachi kmp-layered-architecture >/dev/null
py verify >"$work/v3"
python3 - "$work/v3" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["updates"] == [] and d["rulesChanged"] == [], d
EOF
echo "OK dev-kotlin-android-app check (online)"
