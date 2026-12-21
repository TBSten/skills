#!/usr/bin/env bash
# kotlin-domain-model skill の script と KSP processor を、実際のビルドで確かめる。
# このディレクトリを作業用ディレクトリに 2 つ写し、次を見る。
#   ksp    : setup.py --ksp で Samples / ArbFactory / GenerateArb と processor を置き、scaffold_samples.py の出力が expected/ksp と一致、
#            手で埋める Samples (fixtures/ksp) を重ねて全体をビルドし、feature/item のテスト (Samples・arb・生成された Arb) を流す。
#            check.py の検出 (違反なし → 違反を足すと検出)、inventory.py の候補、move_model.py で feature の型を :domain:model に移してもビルドが通ること
#   manual : setup.py を --ksp なしで使い、scaffold_samples.py の arbitrary { } の形が expected/manual と一致してコンパイルできること
#
# usage: scripts/kotlin-domain-model/check/run.sh [--keep] [--update-expected]
set -euo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8 # テスト名が日本語なので、テストレポートのファイル名に要る

here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
scripts="$repo/skills/kotlin-domain-model/scripts"
keep=false
update=false
for arg in "$@"; do
  case "$arg" in
    --keep) keep=true ;;
    --update-expected) update=true ;;
    *) echo "ERROR check: 未知の引数 $arg (使えるのは --keep / --update-expected)" >&2; exit 1 ;;
  esac
done

fail() { echo "ERROR check: $*" >&2; exit 1; }
expect_exit() {
  local want="$1"; shift
  set +e
  "$@" > /dev/null 2>&1
  local got=$?
  set -e
  [ "$got" = "$want" ] || fail "終了 $want のはずが $got — $*"
}

work_root="$(mktemp -d)"
if $keep; then echo "work dir: $work_root"; else trap 'rm -rf "$work_root"' EXIT; fi

copy() {
  mkdir -p "$1"
  tar -C "$here" --exclude=build --exclude=.gradle --exclude=.kotlin --exclude=expected --exclude=fixtures --exclude=variants -cf - . | tar -C "$1" -xf -
}

model=domain/model/src/main/kotlin
testing_dir=domain/model/testing/src/main/kotlin
testing="$testing_dir:com.example.domain.model.testing"
pkg_dir="$testing_dir/com/example/domain/model/testing"

# scaffold の出力を expected/<variant> と比べる (--update-expected なら書き換える)
compare_scaffold() {
  local variant="$1" work="$2"
  local out="$here/expected/$variant"
  if $update; then
    rm -rf "$out"; mkdir -p "$out"
    for f in "$work/$pkg_dir"/?*Samples.kt; do cp "$f" "$out/"; done
    echo "UPDATED expected/$variant"
    return
  fi
  local actual expected
  actual="$(cd "$work/$pkg_dir" && ls -- ?*Samples.kt | sort)"
  expected="$(cd "$out" && ls -- ?*Samples.kt | sort)"
  [ "$actual" = "$expected" ] || fail "scaffold_samples.py ($variant) の出力ファイルが expected と違う: $actual"
  for f in $expected; do
    diff -u "$out/$f" "$work/$pkg_dir/$f" >&2 || fail "scaffold_samples.py ($variant) の $f が expected/$variant と違う"
  done
}

# ---- ksp ----
work="$work_root/ksp"
copy "$work"
setup_args=(--project "$work" --model "$model" --testing "$testing" --ksp "domain/model/testing/processor:com.example.domain.model.testing.processor")

python3 "$scripts/setup.py" "${setup_args[@]}" --dry-run > /dev/null
[ ! -e "$work/$pkg_dir" ] && [ ! -e "$work/.claude/rules" ] || fail "--dry-run なのにファイルを書いた"
result="$(python3 "$scripts/setup.py" "${setup_args[@]}" | tail -1)"
echo "$result" | grep -q '"kotlinDomainModel.generateArb": "com.example.domain.model.testing.GenerateArb"' || fail "setup.py の ksp_arg が出ない"
second="$(python3 "$scripts/setup.py" "${setup_args[@]}")"
echo "$second" | grep -q '^CREATE\|^OVERWRITE' && fail "2 回目の setup.py が何かを書き換えた"
grep -q '^  - "domain/model/src/main/kotlin/\*\*/\*.kt"$' "$work/.claude/rules/kotlin-domain-model.md" || fail "rule の paths に :domain:model が無い"
grep -q '^Arb の生成: KSP' "$work/.claude/rules/kotlin-domain-model.md" || fail "rule に KSP を使うことが書かれていない"
echo "// edited" >> "$work/$pkg_dir/Samples.kt"
expect_exit 2 python3 "$scripts/setup.py" "${setup_args[@]}"
python3 "$scripts/setup.py" "${setup_args[@]}" --force > /dev/null
mkdir -p "$work/legacy" && printf 'package legacy\n\nabstract class Samples<T>\n' > "$work/legacy/Samples.kt"
expect_exit 3 python3 "$scripts/setup.py" "${setup_args[@]}"
rm -rf "$work/legacy"

scaffold="$(python3 "$scripts/scaffold_samples.py" --project "$work" --model "$model" --testing "$testing" | tail -1)"
echo "$scaffold" | grep -q '"ksp": true' || fail "GenerateArb.kt があるのに scaffold_samples.py が KSP の形にしない"
echo "$scaffold" | grep -q '"type": "ItemStatus", "kind": "sealed interface"' || fail "sealed の ItemStatus が manual に出ない"
compare_scaffold ksp "$work"
python3 "$scripts/scaffold_samples.py" --project "$work" --model "$model" --testing "$testing" | tail -1 | grep -q '"written": \[\]' \
  || fail "2 回目の scaffold_samples.py が既にある Samples を書いた"

cp "$here/fixtures/ksp/"*.kt "$work/$pkg_dir/"
"$here/gradlew" -p "$work" --no-daemon -q build
tests="$(grep -ho 'tests="[0-9]*"' "$work/feature/item/build/test-results/test/"*.xml | grep -o '[0-9]*' | awk '{ s += $1 } END { print s + 0 }')"
[ "$tests" -ge 14 ] || fail "feature/item のテストが $tests 件しか流れていない (14 件のはず)"

# check.py: 違反なし → 違反を足すと出る
python3 "$scripts/check.py" --project "$work" --model "$model" --testing "$testing" | tail -1 | grep -q 'findings=0 errors=0' \
  || { python3 "$scripts/check.py" --project "$work" --model "$model" --testing "$testing" >&2 || true; fail "置いた一式に check.py の指摘が出た"; }
mv "$work/$pkg_dir/PriceSamples.kt" "$work/PriceSamples.kt.bak"
cp "$work/$model/com/example/domain/model/item/Category.kt" "$work/Category.kt.bak"
cp "$work/domain/model/build.gradle.kts" "$work/model-build.bak"
printf 'package com.example.domain.model.item\n\nimport androidx.compose.runtime.Immutable\n' >> "$work/$model/com/example/domain/model/item/Category.kt"
printf '\ndependencies {\n    implementation(project(":feature:item"))\n}\n' >> "$work/domain/model/build.gradle.kts"
found="$(python3 "$scripts/check.py" --project "$work" --model "$model" --testing "$testing" || true)"
for id in missing-samples forbidden-import model-project-dependency; do
  echo "$found" | grep -q "^error $id " || { echo "$found" >&2; fail "check.py が $id を出さない"; }
done
expect_exit 1 python3 "$scripts/check.py" --project "$work" --model "$model" --testing "$testing"
mv "$work/PriceSamples.kt.bak" "$work/$pkg_dir/PriceSamples.kt"
mv "$work/Category.kt.bak" "$work/$model/com/example/domain/model/item/Category.kt"
mv "$work/model-build.bak" "$work/domain/model/build.gradle.kts"

# inventory.py: feature の中の model 候補
inventory="$(python3 "$scripts/inventory.py" --project "$work" --model "$model")"
echo "$inventory" | grep -q '^shared Shop :feature:item .* used_by=:feature:home$' || { echo "$inventory" >&2; fail "inventory.py が Shop を shared として出さない"; }
echo "$inventory" | grep -q '^layer ItemListUiState :feature:item ' || { echo "$inventory" >&2; fail "inventory.py が ItemListUiState を layer として出さない"; }
echo "$inventory" | grep -q ' Item \| Folder ' && fail "inventory.py が :domain:model の型を候補に出した"

# move_model.py: Shop を :domain:model に移し、参照を直してビルドが通る
move_args=(--project "$work" --file feature/item/src/main/kotlin/com/example/feature/item/Shop.kt --model "$model" --package com.example.domain.model.shop)
python3 "$scripts/move_model.py" "${move_args[@]}" --dry-run > /dev/null
[ -f "$work/feature/item/src/main/kotlin/com/example/feature/item/Shop.kt" ] || fail "move_model.py --dry-run なのにファイルを動かした"
moved="$(python3 "$scripts/move_model.py" "${move_args[@]}" | tail -1)"
echo "$moved" | grep -q '"modules_without_model_dependency": \[":feature:home"\]' || { echo "$moved" >&2; fail "move_model.py が :feature:home の依存不足を出さない"; }
grep -q '^import com.example.domain.model.shop.Shop$' "$work/feature/item/src/test/kotlin/com/example/feature/item/ShopTest.kt" || fail "同じ package のテストに import が足されていない"
grep -q '^import com.example.domain.model.shop.Shop$' "$work/feature/home/src/main/kotlin/com/example/feature/home/HomeTitle.kt" || fail "他モジュールの import が書き換わっていない"
printf '\ndependencies {\n    implementation(project(":domain:model"))\n}\n' >> "$work/feature/home/build.gradle.kts"
expect_exit 1 python3 "$scripts/check.py" --project "$work" --model "$model" --testing "$testing"
python3 "$scripts/scaffold_samples.py" --project "$work" --model "$model" --testing "$testing" --type Shop | tail -1 | grep -q 'ShopSamples.kt' || fail "scaffold_samples.py --type Shop が ShopSamples を書かない"
python3 "$scripts/check.py" --project "$work" --model "$model" --testing "$testing" | tail -1 | grep -q 'errors=0' || fail "Shop を移して Samples を足したあとに check.py の error が残る"
"$here/gradlew" -p "$work" --no-daemon -q build
tests="$(grep -ho 'tests="[0-9]*"' "$work/feature/item/build/test-results/test/"*.xml | grep -o '[0-9]*' | awk '{ s += $1 } END { print s + 0 }')"
[ "$tests" -ge 14 ] || fail "移したあとの feature/item のテストが $tests 件しか流れていない (14 件のはず)"

echo "OK ksp"

# ---- manual ----
work="$work_root/manual"
copy "$work"
cp "$here/variants/manual-testing.build.gradle.kts" "$work/domain/model/testing/build.gradle.kts"
sed -i.bak '/testing:processor/d' "$work/settings.gradle.kts" && rm "$work/settings.gradle.kts.bak"
python3 "$scripts/setup.py" --project "$work" --model "$model" --testing "$testing" > /dev/null
[ ! -e "$work/$pkg_dir/GenerateArb.kt" ] || fail "--ksp なしなのに GenerateArb.kt を置いた"
python3 "$scripts/scaffold_samples.py" --project "$work" --model "$model" --testing "$testing" | tail -1 | grep -q '"ksp": false' \
  || fail "GenerateArb.kt が無いのに scaffold_samples.py が KSP の形にした"
compare_scaffold manual "$work"
cp "$here/fixtures/manual/"*.kt "$work/$pkg_dir/"
"$here/gradlew" -p "$work" --no-daemon -q :domain:model:testing:build
found="$(python3 "$scripts/check.py" --project "$work" --model "$model" --testing "$testing" || true)"
echo "$found" | tail -1 | grep -q 'errors=0' || { echo "$found" >&2; fail "manual で check.py の error が出た"; }
echo "OK manual"

echo "OK kotlin-domain-model-check"
