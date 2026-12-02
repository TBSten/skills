#!/usr/bin/env bash
# Agent Plugins 1.0 (https://agent-plugins.org/specification) 形式の配布物を組み立てる。
# Claude Code marketplace (.claude-plugin/marketplace.json) と同じ plugin 分けで、plugin ごとに
#   plugins/<plugin>/plugin.json      ルートの manifest (Agent Plugins 1.0)
#   plugins/<plugin>/skills/<skill>/  skill の実体 (コピー。evals/ は除く)
# を作る。仕様では skill は plugin ルート直下の skills/ からしか見つからず、ルートの外を指す symlink も
# 拒否されるため、main の skills/ をそのまま共有できない。そこで main には生成物をコミットせず、
# CI (.github/workflows/agent-plugins-publish.yml) が組み立てて agent-plugins ブランチに置く。
# あわせて Codex / Copilot CLI が読む .claude-plugin/marketplace.json (marketplace 名 tbsten-agent-plugins) も作る。
#
# 入力 (SSoT): .claude-plugin/marketplace.json (scripts/marketplace/generate.sh の生成物) と skills/<name>/
# version は plugin ごとに 1.0.<その plugin の skill 群に触れたコミット数> (要 full clone)。中身が変わった plugin だけ上がる。
#
# usage: build.sh <out-dir>
#   <out-dir> : 出力先。空ディレクトリか存在しないパスを渡す
# stdout: 成功時 "OK agent-plugins: plugins=N skills=M out=<out-dir>"
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MARKETPLACE="$ROOT/.claude-plugin/marketplace.json"
SCHEMA="https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
DIST_MARKETPLACE="tbsten-agent-plugins"
REPO_URL="https://github.com/TBSten/skills"

die() {
  {
    echo "ERROR: $1"
    [ -n "${2:-}" ] && echo "  why: $2"
    [ -n "${3:-}" ] && echo "  fix: $3"
  } >&2
  exit 1
}

case "${1:-}" in
  -h | --help) sed -n '2,17p' "$0"; exit 0 ;;
  "") die "出力先 <out-dir> が無い" "" "build.sh <out-dir> の形で呼ぶ" ;;
esac
OUT="$1"

command -v jq >/dev/null 2>&1 ||
  die "command 'jq' が見つからない" "marketplace.json の読み込みと plugin.json の生成に使う" "jq をインストールする (例: brew install jq / apt-get install jq)"
command -v git >/dev/null 2>&1 || die "command 'git' が見つからない" "version をコミット数から決める" "git をインストールする"
[ "$(git -C "$ROOT" rev-parse --is-shallow-repository)" = "false" ] ||
  die "shallow clone では version が決まらない" "version は skill 群に触れたコミット数" "git fetch --unshallow する (CI なら actions/checkout に fetch-depth: 0)"

# 元の marketplace.json が SKILL.md と食い違っていたら、古い plugin 分けで配ってしまう
"$ROOT/scripts/marketplace/generate.sh" --check >/dev/null ||
  die ".claude-plugin/marketplace.json が最新ではない" "Agent Plugins の plugin 分けはこのファイルに従う" "scripts/marketplace/generate.sh を実行してコミットする"

if [ -e "$OUT" ] && [ -n "$(ls -A "$OUT")" ]; then
  die "$OUT が空ではない" "古い生成物が混ざらないよう、空の場所にだけ書く" "存在しないパスか空ディレクトリを渡す"
fi
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"

# Agent Plugins 1.0 §5.5 の plugin name 制約
name_ok() { [[ "$1" =~ ^[a-z0-9]([a-z0-9.-]{0,62}[a-z0-9])?$ ]] && [[ "$1" != *--* ]] && [[ "$1" != *..* ]]; }

# SKILL.md frontmatter の name (1 行スカラー) を出す
fm_name() {
  awk 'NR == 1 { if ($0 != "---") exit; next } $0 == "---" { exit }
       /^name:/ { v = substr($0, 6); sub(/^[ \t]+/, "", v); sub(/[ \t]+$/, "", v); gsub(/^["\x27]|["\x27]$/, "", v); print v; exit }' "$1"
}

plugins_dist="[]"
n_plugins=0
n_skills=0
while IFS= read -r p; do
  name="$(jq -r .name <<<"$p")"
  name_ok "$name" || die "plugin name '$name' が Agent Plugins の制約に合わない" "小文字英数字・ハイフン・ピリオドのみ、64 文字以内、先頭末尾は英数字 (仕様 §5.5)" "scripts/marketplace/plugins.json の name を直す"
  dest="$OUT/plugins/$name"
  mkdir -p "$dest/skills"

  paths=()
  while IFS= read -r rel; do
    skill="$(basename "$rel")"
    src="$ROOT/${rel#./}"
    [ -f "$src/SKILL.md" ] || die "$rel/SKILL.md が無い" "marketplace.json が指す skill の実体が無い" "scripts/marketplace/generate.sh を実行し直す"
    [ "$(fm_name "$src/SKILL.md")" = "$skill" ] ||
      die "$rel/SKILL.md の name がディレクトリ名と違う" "Agent Skills 仕様では name は親ディレクトリ名と一致させる" "frontmatter の name を '$skill' にする"
    outside="$(find "$src" -type l -exec sh -c 'case "$(cd "$(dirname "$1")" && realpath -m "$(readlink "$1")")" in "$2"/*) ;; *) echo "$1" ;; esac' _ {} "$src" \;)"
    [ -z "$outside" ] ||
      die "$rel の外を指す symlink がある: ${outside#"$ROOT"/}" "Agent Plugins では plugin ルートの外に解決されるパスは拒否される (仕様 §4.1)" "symlink をやめて実ファイルにする"
    # evals/ は skill-eval 用で実行時には使わないので配らない
    (cd "$ROOT/skills" && tar -cf - --exclude="$skill/evals" "$skill") | (cd "$dest/skills" && tar -xf -)
    paths+=("${rel#./}")
    n_skills=$((n_skills + 1))
  done < <(jq -r '.skills[]' <<<"$p")

  count="$(git -C "$ROOT" rev-list --count HEAD -- "${paths[@]}" .claude-plugin/marketplace.json scripts/agent-plugins)"
  version="1.0.$count"

  jq -n --arg schema "$SCHEMA" --arg v "$version" --arg repo "$REPO_URL" --argjson p "$p" '{
    "$schema": $schema,
    name: $p.name,
    version: $v,
    description: $p.description,
    author: { name: $p.author.name, url: "https://github.com/TBSten" },
    homepage: $repo,
    repository: $repo,
    keywords: (["tbsten", $p.category] | map(select(. != null)))
  }' >"$dest/plugin.json"

  # 仕様 §5.2 の閉じたスキーマ: 許されるトップレベルキーだけか
  extra="$(jq -r 'keys - ["$schema","name","version","description","author","homepage","repository","license","keywords","extensions"] | .[]' "$dest/plugin.json")"
  [ -z "$extra" ] || die "plugin.json に仕様外のキーがある: $extra" "Agent Plugins 1.0 の manifest は閉じたスキーマ" "build.sh の plugin.json 生成部を直す"

  plugins_dist="$(jq -c --argjson p "$p" --arg v "$version" '. + [{
    name: $p.name,
    displayName: $p.displayName,
    description: $p.description,
    version: $v,
    source: ("./plugins/" + $p.name),
    category: $p.category,
    author: $p.author,
    homepage: $p.homepage
  }]' <<<"$plugins_dist")"
  n_plugins=$((n_plugins + 1))
done < <(jq -c '.plugins[]' "$MARKETPLACE")

# Agent Plugins に marketplace の標準は無い。Codex / Copilot CLI は .claude-plugin/marketplace.json を読むのでそれを置く
mkdir -p "$OUT/.claude-plugin"
jq -n --argjson src "$(jq -c . "$MARKETPLACE")" --arg n "$DIST_MARKETPLACE" --argjson ps "$plugins_dist" '{
  name: $n,
  owner: $src.owner,
  metadata: { description: "TBSten skills packaged as Agent Plugins 1.0, one plugin per group. Built from the main branch; do not edit." },
  plugins: $ps
}' >"$OUT/.claude-plugin/marketplace.json"

commit="$(git -C "$ROOT" rev-parse HEAD)"
{
  echo "# TBSten skills (Agent Plugins)"
  echo
  echo "Generated from [TBSten/skills@${commit:0:7}]($REPO_URL/tree/$commit) by \`scripts/agent-plugins/build.sh\`. Do not edit this branch."
  echo
  echo "Each \`plugins/<plugin>/\` directory is an [Agent Plugins 1.0](https://agent-plugins.org/specification) plugin."
  echo "See the [README]($REPO_URL#readme) for how to install."
} >"$OUT/README.md"

echo "OK agent-plugins: plugins=$n_plugins skills=$n_skills out=$OUT"
