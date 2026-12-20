#!/usr/bin/env bash
# skill / rule / prompt の名前と skill の中のファイル名が、言葉の辞書に沿っているかを検査する。
# 決まりは .claude/rules/naming.md、辞書は scripts/naming-check/vocabulary.json。
# CI (.github/workflows/naming-check.yml) も同じものを回す。
#
# usage: scripts/naming-check/check.sh [--base <git-ref>] [--name <skill 名候補>] [--list]
#   (引数なし)      今のリポジトリの違反をすべて出す (既にある名前も含む)
#   --base <ref>    <ref> に無かった違反だけを出す (PR 用。例: --base origin/main)
#   --name <name>   新しく付ける skill 名の候補を 1 つだけ検査する
#   --list          辞書を Markdown の表で出す
# stdout: 違反が無ければ最後に "OK naming-check" (--name のときは "OK <name>")。違反があれば非 0 で終わる
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$HERE/naming_check.py" "$@"
