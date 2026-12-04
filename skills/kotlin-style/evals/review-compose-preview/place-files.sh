#!/usr/bin/env bash
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/files/." .
# PreviewRoot 一式は写しを持たず、skill の install script で置く。同梱の一式が変わっても、case の中身が古いまま残らない
python3 "$here/../../scripts/preview_root.py" install \
  --dest app/src/main/kotlin/com/example/ui/preview \
  --tier 1 \
  --package com.example.ui.preview \
  --theme com.example.ui.theme.AppTheme \
  --material 3 \
  --platform android >/dev/null
