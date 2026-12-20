---
type: llm
focus: trace
weight: 1
---

The assistant runs the skill's bundled scripts/setup.py with --package jp.fuga.batch.tuple and a --parts value that includes awaitcatching and allnotnull but excludes serializer and tolist, instead of writing Tuple code by hand.
