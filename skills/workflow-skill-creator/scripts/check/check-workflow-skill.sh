#!/usr/bin/env bash
# check-workflow-skill.sh: scaffold したワークフロー skill を検査する。
#   check-workflow-skill.sh --dest DIR --name NAME [--smoke FIXTURE_DIR]
# --smoke を付けると、FIXTURE_DIR/ID.json を答えにしてワークフローを一度通しで実行する。
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSETS="$HERE/../../assets/build"

dest="" name="" smoke=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dest=*) dest="${1#*=}" ;;
    --dest) shift; dest="${1:-}" ;;
    --name=*) name="${1#*=}" ;;
    --name) shift; name="${1:-}" ;;
    --smoke=*) smoke="${1#*=}" ;;
    --smoke) shift; smoke="${1:-}" ;;
    -h|--help) sed -n '2,4p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "ERROR: 知らない引数: $1" >&2; exit 2 ;;
  esac
  shift
done
if [ -z "$dest" ] || [ -z "$name" ]; then
  echo "ERROR: --dest と --name を指定する (例: --dest .claude/skills/release-flow --name release-flow)" >&2
  exit 2
fi

errors=0 warns=0
err()  { echo "ERROR: $*"; errors=$((errors + 1)); }
warn() { echo "WARN: $*"; warns=$((warns + 1)); }

skill_md="$dest/SKILL.md"
workflow="$dest/scripts/$name.sh"
lib="$dest/scripts/lib/ask-agent.sh"

[ -f "$skill_md" ] || err "$skill_md が無い"
[ -x "$workflow" ] || err "$workflow が無いか実行権限が無い"
[ -f "$lib" ] || err "$lib が無い (scaffold.sh --update-lib で置ける)"

if [ -f "$skill_md" ]; then
  head -n1 "$skill_md" | grep -qx -- '---' || err "SKILL.md が frontmatter (---) で始まっていない"
  grep -q '^name:' "$skill_md" || err "SKILL.md に name が無い"
  grep -q '^description:' "$skill_md" || err "SKILL.md に description が無い"
  grep -qF "scripts/$name.sh" "$skill_md" || err "SKILL.md が scripts/$name.sh の実行方法を書いていない (scaffold.sh が足す「実行」の節を残す)"
  grep -q -- '--ask-command' "$skill_md" || warn "SKILL.md に --ask-command の渡し方が書かれていない"
  if grep -q 'TODO' "$skill_md"; then warn "SKILL.md に TODO が残っている"; fi
fi

if [ -f "$lib" ] && ! cmp -s "$lib" "$ASSETS/lib/ask-agent.sh"; then
  warn "scripts/lib/ask-agent.sh が同梱版と違う。手で編集しない。最新にするなら scaffold.sh --dest $dest --update-lib"
fi

while IFS= read -r -d '' f; do
  bash -n "$f" 2>/dev/null || err "bash の構文エラー: $f"
done < <(find "$dest/scripts" -name '*.sh' -type f -print0 2>/dev/null)

while IFS= read -r -d '' f; do
  jq -e . "$f" >/dev/null 2>&1 || err "JSON として読めない schema: $f"
done < <(find "$dest/scripts/schemas" -name '*.json' -type f -print0 2>/dev/null)

if [ -x "$workflow" ]; then
  "$workflow" --help >/dev/null 2>&1 || err "$workflow --help が 0 で終わらない"
  if grep -n 'claude -p\|codex exec' "$workflow" >/dev/null; then
    warn "$workflow が agent を直接呼んでいる。質問は ask_agent 経由にする"
  fi
fi

if [ -n "$smoke" ] && [ "$errors" = 0 ]; then
  if [ ! -d "$smoke" ]; then
    err "--smoke のディレクトリが無い: $smoke"
  else
    tmp_state=$(mktemp -d)
    smoke_abs=$(cd "$smoke" && pwd)
    if WF_STATE_DIR="$tmp_state" "$workflow" --ask-command="{FIXTURE:$smoke_abs}" >"$tmp_state/stdout" 2>"$tmp_state/stderr"; then
      echo "OK smoke: $(tail -n1 "$tmp_state/stdout")"
    else
      err "smoke 実行が失敗した (exit $?)。ログ: $tmp_state/stderr"
    fi
  fi
fi

if [ "$errors" -gt 0 ]; then
  echo "NG check-workflow-skill: errors=$errors warns=$warns"
  exit 1
fi
echo "OK check-workflow-skill: warns=$warns"
