#!/usr/bin/env python3
"""skills/dev-kotlin-android-app/scripts/dev_app.py のテスト (ネットワークを使わない分)。

fixtures/ のプロジェクトを作業用ディレクトリに写し、inspect / plan / decline / platforms / verify --offline と、
改名された skill の検出を確かめる。gh skill を使う install / update は run.sh --online が見る。

usage: python3 scripts/dev-kotlin-android-app/check/test_dev_app.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SKILL = REPO / "skills" / "dev-kotlin-android-app"
FIXTURES = HERE / "fixtures"


def run(script: Path, *args: str, project: Path, ok: bool = True) -> dict | str:
    r = subprocess.run(
        [sys.executable, str(script), *args, "--project", str(project)],
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin", "HOME": str(project / "_home")},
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
