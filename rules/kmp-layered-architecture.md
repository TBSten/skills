---
status: Experimental
group: Kotlin / Android アプリ開発
dev-kotlin-android-app: recommended
dev-kotlin-android-app-requires: kmp
---

# kmp-layered-architecture Rule

[日本語](./kmp-layered-architecture.ja.md) | [DeepWiki](https://deepwiki.com/TBSten/skills)

A [Claude Code](https://docs.anthropic.com/en/docs/claude-code) rule that makes Claude Code follow a 4-layer architecture (App / UI / Domain / Data) in Kotlin Multiplatform + Compose projects.

## Install

```bash
curl -fsSL https://rules.tbsten.me/i | \
  bash -s -- kmp-layered-architecture
```

After installing, edit the documents in [`docs/architecture/`](./kmp-layered-architecture/docs/architecture/) to match your project's policies, naming conventions and DI framework.

## Usage

No special request is needed. When modifying `.kt` files under `app/` `ui/` `domain/` `data/`, Claude Code reads that layer's document before working (a path-triggered rule).

| Path pattern | Document read |
|---|---|
| `app/**/*.kt` | [`docs/architecture/app.md`](./kmp-layered-architecture/docs/architecture/app.md) — entry points, DI, flavor handling |
| `ui/**/*.kt` | [`docs/architecture/ui.md`](./kmp-layered-architecture/docs/architecture/ui.md) — screens, ViewModels, navigation |
| `domain/**/*.kt` | [`docs/architecture/domain.md`](./kmp-layered-architecture/docs/architecture/domain.md) — UseCases, Repository interfaces |
| `data/**/*.kt` | [`docs/architecture/data.md`](./kmp-layered-architecture/docs/architecture/data.md) — Repository implementations, API clients |

The dependency diagram between layers is in [`docs/architecture/README.md`](./kmp-layered-architecture/docs/architecture/README.md).

To create a new feature, the bundled script generates a `ui/feature/<name>/` (Screen / ViewModel / Navigation) scaffold.

```bash
bash tools/kmp-layered-architecture/new-feature.sh Home com.example.app.ui.feature.home
```

## Automated Convention Checks

[`docs/architecture/templates/ArchitectureConventionTest.kt`](./kmp-layered-architecture/docs/architecture/templates/ArchitectureConventionTest.kt) is a convention test template written with [Konsist](https://docs.konsist.lemonappdev.com/).
Place it in jvmTest and edit the TODO constants at the top. It checks the following.

- Dependencies between layers follow the dependency diagram
- The `Providers` suffix is used (`Module` and the singular `Provider` are forbidden)
- `Impl` / `Fake` naming conventions are followed

## Limitations

- The scaffold script does not append to existing files (`settings.gradle.kts`, the ui/navigation files, DI Providers). It prints the snippets to add on stdout, and the AI or a human applies them
- Reinstalling overwrites the installed files. Local changes under [`docs/architecture/`](./kmp-layered-architecture/docs/architecture/) or [`tools/kmp-layered-architecture/`](./kmp-layered-architecture/tools/kmp-layered-architecture/) are lost
