#!/usr/bin/env bash
set -eu
# setup-preview-root と同じプロジェクトを使う。写しを持たない
cp -R "$(dirname "$0")/../setup-preview-root/files/." .
