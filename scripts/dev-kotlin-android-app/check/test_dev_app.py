#!/usr/bin/env python3
"""skills/dev-kotlin-android-app/scripts/dev_app.py のテスト (ネットワークを使わない分)。

fixtures/ のプロジェクトを作業用ディレクトリに写し、inspect / plan / decline / platforms / verify --offline、
library と code (AppJson・Konsist のテスト) の install、改名された skill と katachi の CLI の検出を確かめる。gh skill を使う install / update は run.sh --online が見る。

usage: python3 scripts/dev-kotlin-android-app/check/test_dev_app.py
"""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SKILL = REPO / "skills" / "dev-kotlin-android-app"
FIXTURES = HERE / "fixtures"


def run(script: Path, *args: str, project: Path, ok: bool = True, env: dict[str, str] | None = None) -> dict | str:
    r = subprocess.run(
        [sys.executable, str(script), *args, "--project", str(project)],
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin", "HOME": str(project / "_home"), **(env or {})},
    )
    if ok:
        assert r.returncode == 0, f"exit {r.returncode}: {r.stderr}"
        return json.loads(r.stdout)
    assert r.returncode != 0, r.stdout
    return r.stderr


class DevAppTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.script = SKILL / "scripts" / "dev_app.py"

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp)

    def project(self, name: str) -> Path:
        p = self.tmp / name
        if name in {d.name for d in FIXTURES.iterdir()}:
            shutil.copytree(FIXTURES / name, p)
        else:
            p.mkdir()
        subprocess.run(["git", "init", "-q", str(p)], check=True)
        return p

    def test_detects_platforms(self) -> None:
        cases = {
            "kmp-android-ios": (True, ["android", "ios"]),
            "android-only": (False, ["android"]),
            "kmp-full": (True, ["android", "ios", "desktop", "web"]),
        }
        for name, (kmp, plats) in cases.items():
            with self.subTest(name):
                d = run(self.script, "inspect", project=self.project(name))
                self.assertEqual(d["project"]["kmp"], kmp)
                self.assertTrue(d["project"]["compose"])
                self.assertEqual(d["project"]["platforms"], plats)

    def test_plan_for_new_project_recommends_dev_platforms(self) -> None:
        d = run(self.script, "plan", "--platforms", "android", project=self.project("empty"))
        self.assertEqual([a["platform"] for a in d["addPlatforms"]], ["desktop", "web"])
        self.assertIn("base-project", [g["id"] for g in d["gaps"]])
        catalog = json.loads((SKILL / "assets" / "catalog.json").read_text(encoding="utf-8"))
        want = sorted(e["id"] for e in catalog["entries"] if e["default"] in ("always", "recommended"))
        self.assertEqual(sorted(e["id"] for e in d["entries"] if e["preselect"]), want)
        # 聞けないときに入れてしまわないよう、出力そのものが「聞けないなら変えずに質問で終える」と言う
        self.assertIn("質問で終える", d["next"])

    def test_plan_for_android_only_project(self) -> None:
        d = run(self.script, "plan", "--platforms", "android,desktop,web", project=self.project("android-only"))
        self.assertEqual(d["missingTargets"], ["desktop", "web"])
        gaps = [g["id"] for g in d["gaps"]]
        self.assertIn("kmp-migration", gaps)
        self.assertNotIn("base-project", gaps)
        kmp_only = [e for e in d["entries"] if e["id"] == "kmp-layered-architecture"][0]
        self.assertFalse(kmp_only["applicable"])
        self.assertFalse(kmp_only["preselect"])

    def test_decline_and_verify(self) -> None:
        p = self.project("kmp-full")
        run(self.script, "platforms", "android,ios", project=p)
        before = run(self.script, "verify", "--offline", project=p)
        self.assertFalse(before["online"])
        self.assertEqual(before["addPlatforms"], [])  # desktop / web はプロジェクトにある
        self.assertIn("kotlin-style", [e["id"] for e in before["newEntries"]])
        run(self.script, "decline", "kotlin-style", project=p)
        after = run(self.script, "verify", "--offline", project=p)
        self.assertNotIn("kotlin-style", [e["id"] for e in after["newEntries"]])
        self.assertEqual(after["actions"], before["actions"] - 1)
        state = json.loads((p / ".claude" / "dev-kotlin-android-app.json").read_text(encoding="utf-8"))
        self.assertEqual(state["platforms"], ["android", "ios"])
        self.assertEqual(state["declined"], ["kotlin-style"])

    def test_declined_platform_is_not_suggested_again(self) -> None:
        p = self.project("kmp-android-ios")
        d = run(self.script, "verify", "--offline", project=p)
        self.assertEqual([a["platform"] for a in d["addPlatforms"]], ["desktop", "web"])
        run(self.script, "decline", "platform:web", project=p)
        d = run(self.script, "verify", "--offline", project=p)
        self.assertEqual([a["platform"] for a in d["addPlatforms"]], ["desktop"])

    def test_fail_on_actions_exit_code(self) -> None:
        p = self.project("kmp-android-ios")
        r = subprocess.run(
            [sys.executable, str(self.script), "verify", "--offline", "--fail-on-actions", "--project", str(p)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, 3)

    def test_unknown_ids_are_rejected(self) -> None:
        p = self.project("kmp-android-ios")
        self.assertIn("catalog に無い ID", run(self.script, "install", "no-such-skill", project=p, ok=False))
        self.assertIn("知らない ID", run(self.script, "decline", "no-such-skill", project=p, ok=False))
        self.assertIn("知らない platform", run(self.script, "platforms", "android,tv", project=p, ok=False))

    def test_install_needs_ids_or_preselect(self) -> None:
        p = self.project("kmp-android-ios")
        self.assertIn("--preselect", run(self.script, "install", project=p, ok=False))

    def test_install_requires_git_root(self) -> None:
        p = self.project("kmp-android-ios")
        sub = p / "composeApp"
        self.assertIn("git の root", run(self.script, "install", "kotlin-tuple", project=sub, ok=False))

    def test_detects_renamed_skill(self) -> None:
        # catalog に改名を足した skill の写しで、旧名で入っている skill を見つけるか
        skill = self.tmp / "skill"
        shutil.copytree(SKILL, skill)
        catalog_path = skill / "assets" / "catalog.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        entry = [e for e in catalog["entries"] if e["id"] == "kotlin-tuple"][0]
        entry["id"] = "dev-kotlin-tuple-new"
        entry["renamedFrom"] = ["kotlin-tuple"]
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")

        p = self.project("kmp-full")
        old = p / ".claude" / "skills" / "kotlin-tuple"
        old.mkdir(parents=True)
        (old / "SKILL.md").write_text("---\nname: kotlin-tuple\n---\n", encoding="utf-8")
        d = run(skill / "scripts" / "dev_app.py", "verify", "--offline", project=p)
        self.assertEqual(d["renamed"], [{"id": "dev-kotlin-tuple-new", "oldPath": str(old)}])
        self.assertIn("消さない", d["next"]["renamed"])
        self.assertNotIn("updates", d["next"])

    def seed_versions(self, p: Path) -> None:
        """版を先に書いておき、install が Maven を見に行かないようにする (offline のテスト)。"""
        lib = json.loads((SKILL / "assets" / "libraries.json").read_text(encoding="utf-8"))["libraries"]
        toml = p / "gradle" / "libs.versions.toml"
        text = toml.read_text(encoding="utf-8")
        keys = sorted({k for e in lib for k, v in e.get("versions", {}).items() if "latestOf" in v})
        text = text.replace("[versions]\n", "[versions]\n" + "".join(f'{k} = "1.0.0"\n' for k in keys), 1)
        toml.write_text(text, encoding="utf-8")

    def test_install_library_kmp(self) -> None:
        p = self.project("kmp-full")
        self.seed_versions(p)
        d = run(self.script, "install", "ktor-client", "metro", project=p)
        # with の kotlinx-serialization が先に入る
        self.assertEqual([r["id"] for r in d["results"]], ["kotlinx-serialization", "ktor-client", "metro"])
        build = (p / "composeApp" / "build.gradle.kts").read_text(encoding="utf-8")
        for line in (
            "implementation(libs.ktor.client.core)",
            "implementation(libs.kotlinx.serialization.json)",
            "alias(libs.plugins.kotlin.serialization)",
            "alias(libs.plugins.metro)",
        ):
            self.assertIn(line, build)
        # plugin は Kotlin の plugin の後ろに足す (前に置くと落ちる plugin がある)
        self.assertLess(build.index("libs.plugins.kotlinMultiplatform"), build.index("libs.plugins.metro"))
        # platform ごとのエンジンは source set を作って入れる
        for ss, acc in (("androidMain", "okhttp"), ("jvmMain", "okhttp"), ("iosMain", "darwin"), ("wasmJsMain", "js")):
            self.assertRegex(build, rf"{ss}\.dependencies \{{\s*implementation\(libs\.ktor\.client\.{acc}\)")
        self.assertRegex(build, r"commonTest\.dependencies \{\s*implementation\(libs\.kotlin\.test\)\s*implementation\(libs\.ktor\.client\.mock\)")
        toml = (p / "gradle" / "libs.versions.toml").read_text(encoding="utf-8")
        self.assertIn('kotlin-serialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }', toml)
        # 2 回目は何も変えない
        again = run(self.script, "install", "ktor-client", "metro", project=p)
        self.assertEqual({r["result"] for r in again["results"]}, {"already-installed"})
        self.assertEqual((p / "composeApp" / "build.gradle.kts").read_text(encoding="utf-8"), build)
        state = json.loads((p / ".claude" / "dev-kotlin-android-app.json").read_text(encoding="utf-8"))
        self.assertEqual(state["selected"], ["kotlinx-serialization", "ktor-client", "metro"])

    def test_install_library_android_only(self) -> None:
        p = self.project("android-only")
        self.seed_versions(p)
        d = run(self.script, "install", "ktor-client", "kotlinx-datetime", project=p)
        build = (p / "app" / "build.gradle.kts").read_text(encoding="utf-8")
        self.assertEqual(build.count("implementation(libs.ktor.client.okhttp)"), 1)
        self.assertIn("testImplementation(libs.ktor.client.mock)", build)
        self.assertNotIn("darwin", build + (p / "gradle" / "libs.versions.toml").read_text(encoding="utf-8"))
        # minSdk 26 なので desugaring の todo は出ない
        todo = [t for r in d["results"] for t in r["todo"]]
        self.assertFalse([t for t in todo if "desugaring" in t])

    def test_install_library_needs_desugaring_note(self) -> None:
        p = self.project("kmp-full")
        self.seed_versions(p)
        d = run(self.script, "install", "kotlinx-datetime", project=p)
        self.assertTrue([t for t in d["results"][0]["todo"] if "minSdk が 24" in t])

    def test_install_library_asks_module_when_ambiguous(self) -> None:
        p = self.project("kmp-full")
        self.seed_versions(p)
        shutil.copytree(p / "composeApp", p / "shared")
        r = subprocess.run(
            [sys.executable, str(self.script), "install", "kermit", "--project", str(p)], capture_output=True, text=True
        )
        self.assertEqual(r.returncode, 4)
        self.assertIn(":composeApp, :shared", r.stderr)
        run(self.script, "install", "kermit", "--module", ":shared", project=p)
        self.assertIn("libs.kermit", (p / "shared" / "build.gradle.kts").read_text(encoding="utf-8"))
        self.assertNotIn("libs.kermit", (p / "composeApp" / "build.gradle.kts").read_text(encoding="utf-8"))

    def test_library_is_suggested_by_verify(self) -> None:
        p = self.project("kmp-full")
        run(self.script, "platforms", "android,ios,desktop,web", project=p)
        before = [e["id"] for e in run(self.script, "verify", "--offline", project=p)["newEntries"]]
        self.assertIn("kotlinx-datetime", before)
        self.seed_versions(p)
        run(self.script, "install", "kotlinx-datetime", project=p)
        after = [e["id"] for e in run(self.script, "verify", "--offline", project=p)["newEntries"]]
        self.assertNotIn("kotlinx-datetime", after)

    def test_install_detekt_writes_config_once(self) -> None:
        p = self.project("kmp-full")
        self.seed_versions(p)
        run(self.script, "install", "detekt", project=p)
        build = (p / "composeApp" / "build.gradle.kts").read_text(encoding="utf-8")
        # detektPlugins は sourceSets の外の dependencies { } (無ければ作る)
        self.assertRegex(build, r"\ndependencies \{\n    detektPlugins\(libs\.compose\.rules\.detekt\)\n\}")
        self.assertIn("config.setFrom(rootProject.file(\"config/detekt/detekt.yml\"))", build)
        config = p / "config" / "detekt" / "detekt.yml"
        self.assertIn("- Composable", config.read_text(encoding="utf-8"))
        # 手で直した設定は上書きしない。2 回目は何も変えない
        config.write_text("# mine\n", encoding="utf-8")
        (p / ".claude" / "dev-kotlin-android-app.json").unlink()
        run(self.script, "install", "detekt", project=p)
        self.assertEqual(config.read_text(encoding="utf-8"), "# mine\n")
        self.assertEqual((p / "composeApp" / "build.gradle.kts").read_text(encoding="utf-8"), build)

    # ---- code (AppJson) と Konsist

    APP = "composeApp/src/commonMain/kotlin/com/example/app"

    def app_project(self, name: str = "kmp-full") -> Path:
        """アプリの package が分かるよう、com.example.app の Kotlin のファイルを足したプロジェクト。"""
        p = self.project(name)
        self.seed_versions(p)
        module = "composeApp/src/commonMain" if name == "kmp-full" else "app/src/main"
        for pkg in ("com.example.app", "com.example.app.feature.home"):
            f = p / module / "kotlin" / Path(*pkg.split(".")) / "Sample.kt"
            f.parent.mkdir(parents=True)
            f.write_text(f"package {pkg}\n\nclass Sample\n", encoding="utf-8")
        return p

    def results(self, d: dict) -> dict[str, dict]:
        return {r["id"]: r for r in d["results"]}

    def scaffold_katachi(self, p: Path, spec: str) -> Path:
        """katachi scaffold が作るもののうち、dev_app.py が見る分 (build ファイルとテスト)。"""
        toml = p / "gradle" / "libs.versions.toml"
        text = toml.read_text(encoding="utf-8")
        text = text.replace("[libraries]\n", '[libraries]\nkatachiKonsist = { module = "me.tbsten.katachi:katachi-konsist", version = "0.5.0" }\n', 1)
        text = text.replace("[plugins]\n", '[plugins]\nkatachi = { id = "me.tbsten.katachi", version = "0.5.0" }\n', 1)
        toml.write_text(text, encoding="utf-8")
        module = p / "architecture-test"
        tests = module / "src/test/kotlin/com/example/app/test/architecture"
        tests.mkdir(parents=True)
        (module / "build.gradle.kts").write_text(
            'plugins {\n    kotlin("jvm")\n    alias(libs.plugins.katachi)\n}\n\ndependencies {\n    testImplementation(libs.katachiKonsist)\n}\n',
            encoding="utf-8",
        )
        (tests / "ProjectArchitectureTest.kt").write_text(
            f"package com.example.app.test.architecture\n\nimport {spec}\nimport me.tbsten.katachi.check.assert\n", encoding="utf-8"
        )
        return tests

    def test_app_json_is_placed_in_app_package(self) -> None:
        p = self.app_project()
        r = self.results(run(self.script, "install", "app-json", project=p))
        self.assertEqual(r["app-json"]["package"], "com.example.app.json")
        text = (p / self.APP / "json/AppJson.kt").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("package com.example.app.json\n"))
        self.assertNotIn("{{", text + (p / self.APP / "json/AppSerializersModule.kt").read_text(encoding="utf-8"))
        self.assertIn("libs.kotlinx.serialization.json", (p / "composeApp/build.gradle.kts").read_text(encoding="utf-8"))
        again = self.results(run(self.script, "install", "app-json", project=p))
        self.assertEqual(again["app-json"]["result"], "already-installed")

    def test_app_json_in_android_only_project(self) -> None:
        p = self.app_project("android-only")
        run(self.script, "install", "app-json", "--package", "jp.example", project=p)
        self.assertTrue((p / "app/src/main/kotlin/jp/example/json/AppJson.kt").exists())

    def test_app_json_needs_package(self) -> None:
        p = self.project("kmp-full")
        self.seed_versions(p)
        build = p / "composeApp" / "build.gradle.kts"
        build.write_text("\n".join(x for x in build.read_text(encoding="utf-8").splitlines() if "namespace" not in x), encoding="utf-8")
        self.assertIn("--package", run(self.script, "install", "app-json", project=p, ok=False))

    def test_existing_app_json_is_kept(self) -> None:
        p = self.app_project()
        mine = p / self.APP / "MyJson.kt"
        mine.write_text("package com.example.app\n\ninternal val AppJson = Json { }\n", encoding="utf-8")
        r = self.results(run(self.script, "install", "app-json", project=p))
        self.assertEqual(r["app-json"]["result"], "already-installed")
        self.assertFalse((p / self.APP / "json").exists())

    def test_serializers_follow_installed_libraries(self) -> None:
        p = self.app_project()
        run(self.script, "install", "app-json", project=p)
        module = p / self.APP / "json/AppSerializersModule.kt"
        self.assertNotIn("include(", module.read_text(encoding="utf-8"))
        # あとから入れたライブラリの分も、install が登録する
        run(self.script, "install", "arrow", "kotlinx-collections-immutable", project=p)
        text = module.read_text(encoding="utf-8")
        self.assertIn("import arrow.core.serialization.ArrowModule\nimport kotlinx.serialization", text)
        self.assertRegex(text, r"\n    include\(ArrowModule\)\n    include\(ImmutableCollectionsModule\)\n\}")
        self.assertTrue((p / self.APP / "json/ImmutableCollectionsModule.kt").exists())
        toml = (p / "gradle/libs.versions.toml").read_text(encoding="utf-8")
        self.assertIn('arrow-core-serialization = { module = "io.arrow-kt:arrow-core-serialization", version.ref = "arrow" }', toml)
        self.assertIn("libs.arrow.core.serialization", (p / "composeApp/build.gradle.kts").read_text(encoding="utf-8"))
        # 2 回目は何も変えない
        run(self.script, "install", "app-json", "arrow", project=p)
        self.assertEqual(module.read_text(encoding="utf-8"), text)
        # 手で消えた登録は verify が見つける
        module.write_text(re.sub(r"    include\(.*\)\n", "", text), encoding="utf-8")
        d = run(self.script, "verify", "--offline", project=p)
        self.assertEqual(d["serializersMissing"], ["ArrowModule", "ImmutableCollectionsModule"])
        self.assertIn("install app-json", d["next"]["serializersMissing"])
        run(self.script, "install", "app-json", project=p)
        self.assertEqual(module.read_text(encoding="utf-8"), text)

    def test_konsist_waits_for_katachi_module(self) -> None:
        p = self.app_project()
        d = run(self.script, "install", "konsist-app-json", project=p)
        r = self.results(d)
        self.assertEqual((r["konsist"]["result"], r["konsist-app-json"]["result"]), ("waiting", "waiting"))
        self.assertIn("install konsist konsist-app-json", d["next"][-1]["do"])
        self.assertFalse((p / "konsist-test").exists())
        v = run(self.script, "verify", "--offline", project=p)
        self.assertEqual((v["waiting"], v["missing"]), (["konsist", "konsist-app-json"], []))

        tests = self.scaffold_katachi(p, "org.junit.jupiter.api.Test")
        r = self.results(run(self.script, "install", "konsist", "konsist-app-json", project=p))
        self.assertEqual(r["konsist"]["result"], "already-installed")  # katachi-konsist が Konsist を持ってくる
        self.assertEqual(r["konsist-app-json"]["module"], ":architecture-test")
        text = (tests / "AppJsonUsageTest.kt").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("package com.example.app.test.architecture\n"))
        self.assertIn("    @Test\n    fun `the project uses AppJson instead of the library Json`() {\n        assertNoLibraryJson()", text)
        self.assertNotIn("{{", text)
        v = run(self.script, "verify", "--offline", project=p)
        self.assertEqual((v["waiting"], v["missing"]), ([], []))

    def test_konsist_test_follows_sibling_framework(self) -> None:
        for spec, case in (("FunSpec", 'test("the project uses'), ("FreeSpec", '    "the project uses')):
            with self.subTest(spec):
                p = self.app_project()
                tests = self.scaffold_katachi(p, f"io.kotest.core.spec.style.{spec}")
                run(self.script, "install", "konsist-app-json", project=p)
                text = (tests / "AppJsonUsageTest.kt").read_text(encoding="utf-8")
                self.assertIn(f"class AppJsonUsageTest : {spec}({{", text)
                self.assertIn(case, text)
                shutil.rmtree(p)

    def test_konsist_without_katachi_gets_its_own_module(self) -> None:
        p = self.app_project()
        run(self.script, "decline", "katachi", project=p)
        r = self.results(run(self.script, "install", "konsist-app-json", project=p))
        self.assertEqual(r["konsist-app-json"]["module"], ":konsist-test")
        self.assertIn('include(":konsist-test")', (p / "settings.gradle.kts").read_text(encoding="utf-8"))
        build = (p / "konsist-test/build.gradle.kts").read_text(encoding="utf-8")
        self.assertIn("testImplementation(libs.konsist)", build)
        self.assertNotIn("{{", build)
        self.assertTrue((p / "konsist-test/src/test/kotlin/com/example/app/architecture/AppJsonUsageTest.kt").exists())
        again = run(self.script, "install", "konsist-app-json", project=p)
        self.assertEqual({x["result"] for x in again["results"]}, {"already-installed"})

    def test_konsist_module_omits_kotlin_version_when_already_loaded(self) -> None:
        # 読み込み済みの plugin に版を書くと Gradle が落ちる。AGP は 9 から Kotlin の plugin を自分で読み込む
        cases = {
            "alias(libs.plugins.agp9) apply false": 'kotlin("jvm")',
            "alias(libs.plugins.compose) apply false": 'kotlin("jvm")',
            'kotlin("multiplatform") version "2.5.0" apply false': 'kotlin("jvm")',
            "alias(libs.plugins.agp8) apply false": 'kotlin("jvm") version "2.5.0"',
        }
        p = self.project("empty")
        (p / "gradle").mkdir()
        (p / "gradle" / "libs.versions.toml").write_text(
            '[versions]\nkotlin = "2.5.0"\nagp = "9.5.3"\n\n[plugins]\n'
            'agp9 = { id = "com.android.application", version.ref = "agp" }\n'
            'agp8 = { id = "com.android.library", version = "8.13.0" }\n'
            'compose = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }\n',
            encoding="utf-8",
        )
        module = self.load_with_latest("0.5.0")
        for line, want in cases.items():
            with self.subTest(line):
                (p / "build.gradle.kts").write_text(f"plugins {{\n    {line}\n}}\n", encoding="utf-8")
                self.assertEqual(module.kotlin_jvm_plugin(p), want)

    def test_declined_konsist_also_drops_its_test(self) -> None:
        p = self.project("kmp-full")
        run(self.script, "decline", "konsist", project=p)
        entry = next(e for e in run(self.script, "plan", project=p)["entries"] if e["id"] == "konsist-app-json")
        self.assertFalse(entry["preselect"])
        self.assertIn("konsist を断っている", entry["notApplicableBecause"])
        self.assertNotIn("konsist-app-json", [e["id"] for e in run(self.script, "verify", "--offline", project=p)["newEntries"]])

    def test_module_option_adds_library_used_elsewhere(self) -> None:
        p = self.project("kmp-full")
        self.seed_versions(p)
        shutil.copytree(p / "composeApp", p / "shared")
        run(self.script, "install", "kermit", "--module", ":shared", project=p)
        d = run(self.script, "install", "kermit", "--module", ":composeApp", project=p)
        self.assertEqual(d["results"][0]["result"], "installed")
        self.assertIn("libs.kermit", (p / "composeApp/build.gradle.kts").read_text(encoding="utf-8"))
        again = run(self.script, "install", "kermit", "--module", ":composeApp", project=p)
        self.assertEqual(again["results"][0]["result"], "already-installed")

    # ---- katachi の CLI

    def katachi_cli(self, body: str) -> dict:
        """body を実行する katachi コマンドがある (空なら無い) 端末で、katachi を選んだプロジェクトを verify した結果の cli。"""
        p = self.project("kmp-full")
        skill = p / ".claude" / "skills" / "katachi"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: katachi\n---\n", encoding="utf-8")
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        if body:
            (bin_dir / "katachi").write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
            (bin_dir / "katachi").chmod(0o755)
        module = self.load_with_latest("0.5.0")
        entry = next(e for e in module.load_catalog()["entries"] if e["id"] == "katachi")
        with unittest.mock.patch.dict("os.environ", {"PATH": f"{bin_dir}:/usr/bin:/bin"}):
            return module.cli_status(entry)

    def load_with_latest(self, latest: str):
        """最新の版を Maven に見に行かず latest とする dev_app.py。"""
        spec = importlib.util.spec_from_file_location("dev_app", self.script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.latest_or_none = lambda *_: latest
        return module

    def test_cli_status(self) -> None:
        cases = {
            "": ("missing", "brew install tbsten/tap/katachi"),
            "echo 'katachi 0.4.10'": ("outdated", "brew upgrade katachi"),
            "echo 'katachi 0.5.0'": (None, None),
            "echo 'katachi 0.10.0'": (None, None),
            "echo 'kotlin: command not found' >&2; exit 127": ("broken", "katachi --version が通るように直す"),
        }
        for body, (problem, fix) in cases.items():
            with self.subTest(body):
                c = self.katachi_cli(body)
                self.assertEqual((c.get("problem"), c.get("fix")), (problem, fix))
                shutil.rmtree(self.tmp / "kmp-full")
                shutil.rmtree(self.tmp / "bin")

    def test_verify_reports_missing_cli_only_when_katachi_is_used(self) -> None:
        p = self.project("kmp-full")
        self.assertEqual(run(self.script, "verify", "--offline", project=p)["cli"], [])
        skill = p / ".claude" / "skills" / "katachi"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("---\nname: katachi\n---\n", encoding="utf-8")
        d = run(self.script, "verify", "--offline", project=p)
        self.assertEqual([(c["id"], c["problem"]) for c in d["cli"]], [("katachi", "missing")])
        self.assertEqual(d["skillsUnchecked"], ["katachi"])  # gh skill の記録が無く、最新か分からない
        self.assertEqual(run(self.script, "verify", "--offline", project=p, env={"CI": "true"})["cli"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
