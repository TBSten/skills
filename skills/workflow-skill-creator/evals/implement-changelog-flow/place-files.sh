#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
git init -q -b main
git -c user.name=eval -c user.email=eval@example.com add -A
git -c user.name=eval -c user.email=eval@example.com commit -q -m "chore: initial"
git checkout -q -b feature/release
for m in "feat: add dark mode toggle" "fix: crash when cart is empty" "chore: bump gradle to 9.1"; do
  git -c user.name=eval -c user.email=eval@example.com commit -q --allow-empty -m "$m"
done
