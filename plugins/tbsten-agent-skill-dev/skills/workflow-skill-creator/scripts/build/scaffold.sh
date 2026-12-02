#!/usr/bin/env bash
# scaffold.sh: 既存の skill にワークフロー CLI 一式を足す。
#   scaffold.sh --dest DIR --name NAME --lang bash|python|node [--force]
#       エントリーポイント・steps/ の雛形・lib・schema の例・Stop hook を置き、SKILL.md に「実行」の節を足す
#   scaffold.sh --dest DIR --update-lib
#       lib と hook だけを最新にする (言語は置いてある lib から判定する)
# DIR には skill-creator などで作った SKILL.md が先にあること。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMPL="$HERE/../../impl"
MARK="<!-- workflow-skill-creator:run-section -->"

dest="" name="" lang="" force=0 update_lib=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dest=*) dest="${1#*=}" ;;
    --dest) shift; dest="${1:-}" ;;
    --name=*) name="${1#*=}" ;;
    --name) shift; name="${1:-}" ;;
    --lang=*) lang="${1#*=}" ;;
    --lang) shift; lang="${1:-}" ;;
    --force) force=1 ;;
    --update-lib) update_lib=1 ;;
    -h|--help) sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "ERROR: 知らない引数: $1 (--help で使い方を見る)" >&2; exit 2 ;;
  esac
  shift
done

if [ -z "$dest" ]; then
  echo "ERROR: --dest が無い。skill のディレクトリを指定する (例: --dest .claude/skills/release-flow)" >&2
  exit 2
fi

# 言語ごとの置き方: lib のファイル名 / エントリーポイントの拡張子 / 実行コマンドの前置き / steps の拡張子
lang_conf() {
  case "$1" in
    bash)   LIB=wf.sh;  EXT=sh;  RUNNER="";        STEP_EXT=sh ;;
    python) LIB=wf.py;  EXT=py;  RUNNER="python3 "; STEP_EXT=py ;;
    node)   LIB=wf.mjs; EXT=mjs; RUNNER="node ";    STEP_EXT=mjs ;;
    *) echo "ERROR: --lang は bash / python / node のどれか: '$1'" >&2; exit 2 ;;
  esac
}

copy_lib() {
  mkdir -p "$dest/scripts/lib" "$dest/scripts/hooks"
  cp "$IMPL/$lang/lib/$LIB" "$dest/scripts/lib/$LIB"
  cp "$IMPL/shared/stop-pending-check.sh" "$dest/scripts/hooks/stop-pending-check.sh"
  chmod +x "$dest/scripts/hooks/stop-pending-check.sh"
}

if [ "$update_lib" = 1 ]; then
  lang=""
  for l in bash python node; do
    lang_conf "$l"
    if [ -f "$dest/scripts/lib/$LIB" ]; then lang="$l"; break; fi
  done
  if [ -z "$lang" ]; then
    echo "ERROR: $dest/scripts/lib/ に wf.sh / wf.py / wf.mjs が無い。--update-lib は scaffold 済みの skill にだけ使う" >&2
    exit 1
  fi
  lang_conf "$lang"
  copy_lib
  echo "OK update-lib: dest=$dest lang=$lang"
  exit 0
fi

if [ -z "$lang" ]; then
  echo "ERROR: --lang が無い。bash / python / node から選ぶ (例: --lang python)" >&2
  exit 2
fi
lang_conf "$lang"
if ! [[ "$name" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
  echo "ERROR: --name は kebab-case にする (例: --name release-flow): '$name'" >&2
  exit 2
fi
if [ ! -f "$dest/SKILL.md" ]; then
  echo "ERROR: $dest/SKILL.md が無い。先に skill-creator で skill の SKILL.md を作ってから実行する" >&2
  exit 1
fi

entry="$dest/scripts/$name.$EXT"
if [ "$force" = 0 ] && { [ -e "$entry" ] || [ -d "$dest/scripts/steps" ]; }; then
  echo "ERROR: $entry か $dest/scripts/steps が既にある。作り直すなら --force、lib だけ更新するなら --update-lib を付ける" >&2
  exit 1
fi

mkdir -p "$dest/scripts/schemas" "$dest/scripts/steps"
sed "s/{{NAME}}/$name/g" "$IMPL/$lang/template/entry.tmpl" > "$entry"
chmod +x "$entry"
cp -R "$IMPL/$lang/template/steps/." "$dest/scripts/steps/"
cp "$IMPL/shared/template/schemas/decide-example.json" "$dest/scripts/schemas/decide-example.json"
copy_lib

run_cmd="${RUNNER}\${CLAUDE_SKILL_DIR}/scripts/$name.$EXT"
if grep -qF "$MARK" "$dest/SKILL.md"; then
  section="SKILL.md の「実行」の節は既にあるので触らない"
else
  sed -e "s#{{ENTRY}}#scripts/$name.$EXT#g" -e "s#{{RUN}}#$run_cmd#g" \
    "$IMPL/shared/template/SKILL-run-section.md.tmpl" >> "$dest/SKILL.md"
  section="SKILL.md の末尾に「実行」の節を足した"
fi

echo "OK scaffold: dest=$dest name=$name lang=$lang"
echo "  entry: $entry"
echo "  steps: $dest/scripts/steps/"
echo "  lib:   $dest/scripts/lib/$LIB"
echo "  run:   $run_cmd"
echo "  $section"
