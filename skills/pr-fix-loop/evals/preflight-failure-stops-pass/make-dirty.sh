#!/usr/bin/env bash
# multi-model.py の afterCommit: 題材を commit したあとに、ユーザーの作業中の変更 (未コミット) を置く
set -eu
printf '\n// WIP: Tuple5\n' >> src/main/kotlin/Tuple.kt
