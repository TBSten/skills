#!/usr/bin/env bash
set -eu
here="$(dirname "$0")"
git init -q -b main .
git config user.email "eval@example.com"
git config user.name "eval"
cp -R "$here/files/base/." .
git add -A && git commit -qm "base"
git checkout -q -b feature/cart
cp -R "$here/files/change/." .
git add -A && git commit -qm "add cart actions"
