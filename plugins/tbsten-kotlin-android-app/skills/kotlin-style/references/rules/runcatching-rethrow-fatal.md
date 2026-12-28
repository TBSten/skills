---
id: runcatching-rethrow-fatal
tags: [general]
category: errors
detect: review
summary: runCatching は致命的な例外を投げ直す
---

# runcatching-rethrow-fatal

- `runCatching` は `Throwable` を全部飲む。握るなら致命的なもの (`VirtualMachineError`・`LinkageError`・`InterruptedException`・`CancellationException`) を投げ直す
