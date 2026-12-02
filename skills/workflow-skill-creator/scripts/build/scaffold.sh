#!/usr/bin/env bash
# scaffold.sh: 既存の skill にワークフロー CLI 一式を足す。
#   scaffold.sh --dest DIR --name NAME [--force]   workflow script・lib・hook・schema 例を置き、SKILL.md に「実行」の節を足す
#   scaffold.sh --dest DIR --update-lib            lib と hook だけを最新にする
# DIR には skill-creator などで作った SKILL.md が先にあること。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSETS="$HERE/../../assets/build"
MARK="<!-- workflow-skill-creator:run-section -->"

dest="" name="" force=0 update_lib=0
while [ $# -gt 0 ]; do
  case "$1" in
    --dest=*) dest="${1#*=}" ;;
    --dest) shift; dest="${1:-}" ;;
    --name=*) name="${1#*=}" ;;
    --name) shift; name="${1:-}" ;;
    --force) force=1 ;;
    --update-lib) update_lib=1 ;;
    -h|--help) sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "ERROR: 知らない引数: $1 (--help で使い方を見る)" >&2; exit 2 ;;
  esac
  shift
done

if [ -z "$dest" ]; then
  echo "ERROR: --dest が無い。skill のディレクトリを指定する (例: --dest .claude/skills/release-flow)" >&2
  exit 2
fi

copy_lib() {
  mkdir -p "$dest/scripts/lib" "$dest/scripts/hooks"
  cp "$ASSETS/lib/ask-agent.sh" "$dest/scripts/lib/ask-agent.sh"
  cp "$ASSETS/lib/stop-pending-check.sh" "$dest/scripts/hooks/stop-pending-check.sh"
  chmod +x "$dest/scripts/hooks/stop-pending-check.sh"
}

if [ "$update_lib" = 1 ]; then
  if [ ! -f "$dest/scripts/lib/ask-agent.sh" ]; then
    echo "ERROR: $dest/scripts/lib/ask-agent.sh が無い。--update-lib は scaffold 済みの skill にだけ使う" >&2
    exit 1
  fi
  copy_lib
  echo "OK update-lib: dest=$dest"
  exit 0
fi

if ! [[ "$name" =~ ^[a-z0-9][a-z0-9-]*$ ]]; then
  echo "ERROR: --name は kebab-case にする (例: --name release-flow): '$name'" >&2
  exit 2
fi
if [ ! -f "$dest/SKILL.md" ]; then
  echo "ERROR: $dest/SKILL.md が無い。先に skill-creator で skill の SKILL.md を作ってから実行する" >&2
  exit 1
fi

workflow="$dest/scripts/$name.sh"
if [ "$force" = 0 ] && [ -e "$workflow" ]; then
  echo "ERROR: $workflow が既にある。作り直すなら --force、lib だけ更新するなら --update-lib を付ける" >&2
  exit 1
fi

mkdir -p "$dest/scripts/schemas"
sed "s/{{NAME}}/$name/g" "$ASSETS/template/workflow.sh.tmpl" > "$workflow"
chmod +x "$workflow"
cp "$ASSETS/template/schemas/decide-example.json" "$dest/scripts/schemas/decide-example.json"
copy_lib

if grep -qF "$MARK" "$dest/SKILL.md"; then
  section="SKILL.md の「実行」の節は既にあるので触らない"
else
  sed "s/{{NAME}}/$name/g" "$ASSETS/template/SKILL-run-section.md.tmpl" >> "$dest/SKILL.md"
  section="SKILL.md の末尾に「実行」の節を足した"
fi

echo "OK scaffold: dest=$dest name=$name"
echo "  $workflow"
echo "  $dest/scripts/schemas/decide-example.json"
echo "  $dest/scripts/lib/ask-agent.sh"
echo "  $dest/scripts/hooks/stop-pending-check.sh"
echo "  $section"
