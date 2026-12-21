#!/usr/bin/env bash
# dev-kotlin-android-app skill の script を確かめる。
#   1. assets/catalog.json が各 skill / rule の frontmatter から再生成した結果と一致するか (generate.py --check)
#   2. generate.py の追加漏れ・改名漏れの検出 (repo の写しで、frontmatter を消す・ID を消す)
#   3. dev_app.py のネットワークを使わない分 (test_dev_app.py)
#   4. --online を付けたとき: gh skill install / update で実際に TBSten/skills (main) から skill と rule を入れ、
#      verify が更新を見つけ、update で消えるところまで (gh 2.90 以降が要る)
#   5. --build を付けたとき: library-build/ (Compose Multiplatform の jvm だけのプロジェクト) に assets/libraries.json の
#      library を全部 install し、Gradle のビルドと、それぞれを使うテストと detekt が通るか (Maven Central と JDK 17 以降が要る)
#
# usage: scripts/dev-kotlin-android-app/check/run.sh [--online] [--build]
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

online=false build=false
for a in "$@"; do
  case "$a" in
    --online) online=true ;;
    --build) build=true ;;
    *) fail "知らない引数 $a (使えるのは --online と --build)" ;;
  esac
done

if $build; then
  echo "== 5. library を全部入れて Gradle でビルドする (--build)"
  lb="$work/library-build"
  cp -R "$here/library-build" "$lb"
  git -C "$lb" init -q
  ids="$(python3 -c 'import json,sys; print(" ".join(l["id"] for l in json.load(open(sys.argv[1]))["libraries"]))' "$repo/skills/dev-kotlin-android-app/assets/libraries.json")"
  # shellcheck disable=SC2086
  python3 "$app" install $ids --project "$lb" >"$work/lib-install"
  python3 "$app" install $ids --project "$lb" | grep -q '"result": "installed"' && fail "2 回目の install で library を入れ直した"
  # detekt は KMP の source set ごとのタスクも、置いた設定 (Composable の名前など) で指摘なしに通るか
  "$repo/scripts/kotlin-style/preview-root-check/gradlew" -p "$lb" --console=plain jvmTest detekt
  [ -f "$lb/shared/build/reports/detekt/commonMainSourceSet.sarif" ] || fail "detekt が commonMain を見ていない (KMP の source set のタスクが回っていない)"
  result="$lb/shared/build/test-results/jvmTest/TEST-LibrariesTest.xml"
  [ -f "$result" ] || fail "LibrariesTest が実行されなかった ($result が無い)"
  grep -q 'tests="8"' "$result" && grep -q 'failures="0"' "$result" && grep -q 'errors="0"' "$result" ||
    fail "LibrariesTest の結果が「8 件実行・失敗なし」でない — $result を見る"
  echo "OK library build ($ids)"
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

py verify >"$work/v1"
python3 - "$work/v1" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["online"], d
assert d["updates"] == [] and d["rulesChanged"] == [], d
EOF
# 古い版が入っている状態を作る
sed -i.bak 's/github-tree-sha: .*/github-tree-sha: 0000000000000000000000000000000000000000/' "$proj/.claude/skills/kotlin-tuple/SKILL.md"
echo "# local edit" >>"$proj/.claude/rules/kmp-layered-architecture.md"
py verify >"$work/v2"
python3 - "$work/v2" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["updates"] == ["kotlin-tuple"], d
assert d["rulesChanged"] == ["kmp-layered-architecture"], d
EOF
py update kotlin-tuple kmp-layered-architecture >/dev/null
py verify >"$work/v3"
python3 - "$work/v3" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert d["updates"] == [] and d["rulesChanged"] == [], d
EOF
echo "OK dev-kotlin-android-app check (online)"
