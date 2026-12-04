#!/usr/bin/env python3
"""Tests for setup_report.py. Run: python3 -m unittest scripts/test_setup_report.py"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import check_style  # noqa: E402
import setup_report  # noqa: E402

CARD = """package com.example.ui.card

import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp

@Composable
fun ProfileCard(
    name: String,
    avatarSize: Dp,
    accent: Color,
    onClick: () -> Unit,
) {
    Text(text = name)
}
"""

THEME = """package com.example.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable

@Composable
fun AppTheme(content: @Composable () -> Unit) {
    MaterialTheme(content = content)
}
"""

ANDROID_BUILD = """plugins {
    id("com.android.application")
}

android {
    compileSdk = 36
    defaultConfig {
        minSdk = 24
    }
}
"""

JVM_BUILD = """plugins {
    kotlin("jvm")
}
"""


def write(root: str, relative: str, content: str) -> str:
    path = os.path.join(root, relative)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return path


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = setup_report.main(argv)
    return code, out.getvalue(), err.getvalue()


def states(project: str) -> dict[str, str]:
    code, out, _ = run(["report", project, "--json"])
    assert code == 0
    return {item["id"]: item["state"] for item in json.loads(out)["items"]}


class ProjectTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.project = os.path.realpath(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def android_project(self) -> None:
        write(self.project, "settings.gradle.kts", 'include(":app")\n')
        write(self.project, "app/build.gradle.kts", ANDROID_BUILD)
        write(self.project, "app/src/main/kotlin/com/example/ui/card/ProfileCard.kt", CARD)
        write(self.project, "app/src/main/kotlin/com/example/ui/theme/AppTheme.kt", THEME)

    def install_kit(self, tier: int) -> str:
        import preview_root

        dest = os.path.join(self.project, "app/src/main/kotlin/com/example/ui/preview")
        with contextlib.redirect_stdout(io.StringIO()):
            code = preview_root.main(["install", "--dest", dest, "--tier", str(tier)])
        self.assertEqual(code, 0)
        return dest


class DetectTest(ProjectTest):
    def test_fresh_android_project_misses_everything(self) -> None:
        self.android_project()
        self.assertEqual(
            states(self.project),
            {
                "preview-root": "missing",
                "all-warnings-as-errors": "missing",
                "ktlint-editorconfig": "missing",
                "android-config-object": "missing",
                "kotest": "missing",
            },
        )

    def test_directory_without_gradle_or_composables_is_not_applicable(self) -> None:
        write(self.project, "notes.txt", "hello\n")
        result = states(self.project)
        self.assertEqual(result["preview-root"], "na")
        self.assertEqual(result["all-warnings-as-errors"], "na")
        self.assertEqual(result["android-config-object"], "na")
        self.assertEqual(result["kotest"], "na")
        self.assertEqual(result["ktlint-editorconfig"], "missing")

    def test_jvm_project_has_no_android_config_item(self) -> None:
        write(self.project, "build.gradle.kts", JVM_BUILD)
        self.assertEqual(states(self.project)["android-config-object"], "na")

    def test_preview_root_states_follow_the_installed_kit(self) -> None:
        self.android_project()
        dest = self.install_kit(tier=1)
        # Dp and Color are tier 2 types, so tier 1 is not enough
        self.assertEqual(states(self.project)["preview-root"], "partial")
        self.install_kit(tier=2)
        self.assertEqual(states(self.project)["preview-root"], "ok")
        with open(os.path.join(dest, "StringParameter.kt"), "a", encoding="utf-8") as f:
            f.write("// edited\n")
        self.assertEqual(states(self.project)["preview-root"], "update")

    def test_preview_root_ignores_the_files_the_project_owns(self) -> None:
        self.android_project()
        dest = self.install_kit(tier=2)
        with open(os.path.join(dest, "ProjectPreviewEnvironments.kt"), "a", encoding="utf-8") as f:
            f.write("// the project adds its own environments here\n")
        self.assertEqual(states(self.project)["preview-root"], "ok")

    def test_preview_root_offers_the_recommended_tier(self) -> None:
        self.android_project()
        _, out, _ = run(["report", self.project, "--json"])
        item = next(item for item in json.loads(out)["items"] if item["id"] == "preview-root")
        self.assertEqual(item["option"]["default"], "2")
        self.assertEqual([choice["value"] for choice in item["option"]["choices"]], ["1", "2", "3"])

    def test_warnings_as_errors_in_a_convention_plugin_counts(self) -> None:
        self.android_project()
        write(
            self.project,
            "build-logic/src/main/kotlin/KotlinConvention.kt",
            "fun configure() { compilerOptions { allWarningsAsErrors.set(true) } }\n",
        )
        self.assertEqual(states(self.project)["all-warnings-as-errors"], "ok")

    def test_android_config_is_ok_when_build_files_refer_to_an_object(self) -> None:
        write(self.project, "settings.gradle.kts", 'include(":app")\n')
        write(
            self.project,
            "app/build.gradle.kts",
            ANDROID_BUILD.replace("compileSdk = 36", "compileSdk = AndroidConfig.CompileSdk").replace(
                "minSdk = 24", "minSdk = AndroidConfig.MinSdk"
            ),
        )
        write(
            self.project,
            "buildSrc/src/main/kotlin/AndroidConfig.kt",
            "object AndroidConfig {\n    const val CompileSdk = 36\n    const val MinSdk = 24\n}\n",
        )
        self.assertEqual(states(self.project)["android-config-object"], "ok")

    def test_kotest_in_the_version_catalog_counts(self) -> None:
        write(self.project, "build.gradle.kts", JVM_BUILD)
        self.assertEqual(states(self.project)["kotest"], "missing")
        write(
            self.project,
            "gradle/libs.versions.toml",
            '[libraries]\nkotest = { module = "io.kotest:kotest-runner-junit5", version = "6.2.7" }\n',
        )
        self.assertEqual(states(self.project)["kotest"], "ok")

    def test_every_item_has_a_detector_and_a_how_file(self) -> None:
        for item in setup_report.load_items():
            self.assertIn(item["id"], setup_report.DETECTORS)
            self.assertTrue(os.path.isfile(os.path.join(setup_report.SKILL_DIR, item["how"])), item["how"])
            self.assertTrue(
                os.path.isfile(os.path.join(setup_report.SKILL_DIR, "references", "rules", item["rule"] + ".md")),
                item["rule"],
            )


class EditorconfigTest(ProjectTest):
    def test_apply_creates_the_file_and_is_idempotent(self) -> None:
        code, out, _ = run(["apply", self.project, "ktlint-editorconfig"])
        self.assertEqual(code, 0)
        self.assertIn("added=7", out)
        with open(os.path.join(self.project, ".editorconfig"), encoding="utf-8") as f:
            first = f.read()
        self.assertTrue(first.startswith("[*]\ninsert_final_newline = true\n\n[*.{kt,kts}]\n"))
        self.assertTrue(first.endswith("ktlint_property_naming_constant_naming = pascal_case\n"))
        code, out, _ = run(["apply", self.project, "ktlint-editorconfig"])
        self.assertIn("added=0", out)
        with open(os.path.join(self.project, ".editorconfig"), encoding="utf-8") as f:
            self.assertEqual(f.read(), first)
        self.assertEqual(states(self.project)["ktlint-editorconfig"], "ok")

    def test_apply_adds_into_existing_sections_and_keeps_the_rest(self) -> None:
        write(
            self.project,
            ".editorconfig",
            "root = true\n\n[*]\ncharset = utf-8\n\n[*.{kt,kts}]\nij_kotlin_allow_trailing_comma = false\n\n[*.md]\nindent_size = 2\n",
        )
        self.assertEqual(states(self.project)["ktlint-editorconfig"], "partial")
        code, out, _ = run(["apply", self.project, "ktlint-editorconfig"])
        self.assertEqual(code, 0)
        # the key that is there with another value is the project's decision
        self.assertIn("added=6", out)
        with open(os.path.join(self.project, ".editorconfig"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("[*]\ncharset = utf-8\ninsert_final_newline = true\n\n[*.{kt,kts}]", text)
        self.assertIn("ij_kotlin_allow_trailing_comma = false\nij_kotlin_allow_trailing_comma_on_call_site = true\n", text)
        self.assertEqual(text.count("ij_kotlin_allow_trailing_comma ="), 1)
        self.assertTrue(text.endswith("[*.md]\nindent_size = 2\n"))
        self.assertEqual(states(self.project)["ktlint-editorconfig"], "ok")

    def test_apply_refuses_items_without_a_script(self) -> None:
        code, _, err = run(["apply", self.project, "kotest"])
        self.assertEqual(code, 2)
        self.assertIn("references/setup/kotest.md", err)
        code, _, err = run(["apply", self.project, "nope"])
        self.assertEqual(code, 2)
        self.assertIn("Unknown item", err)


class ReportTest(ProjectTest):
    def test_report_writes_html_and_remembers_the_version(self) -> None:
        self.android_project()
        code, out, _ = run(["report", self.project])
        self.assertEqual(code, 0)
        last = out.strip().splitlines()[-1]
        self.assertTrue(last.startswith("OK setup-report: due=5 (preview-root,"), last)
        html_path = os.path.join(self.project, "build/kotlin-style/setup-report.html")
        self.assertIn(f"out={html_path}", last)
        with open(html_path, encoding="utf-8") as f:
            html = f.read()
        self.assertNotIn("__DATA__", html)
        embedded = html.split('<script id="data" type="application/json">')[1].split("</script>")[0]
        data = json.loads(embedded)
        self.assertEqual(data["project"], self.project)
        self.assertEqual(len(data["items"]), len(setup_report.load_items()))
        with open(os.path.join(self.project, ".claude/kotlin-style-setup.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {"seen": setup_report.setup_version(), "dismissed": []})

    def test_embedded_json_cannot_close_the_script_element(self) -> None:
        html = setup_report.render_html({"project": "</script><b>", "version": "x", "items": []})
        self.assertNotIn("</script><b>", html)

    def test_out_option(self) -> None:
        self.android_project()
        out_path = os.path.join(self.project, "tmp/report.html")
        code, out, _ = run(["report", self.project, "--out", out_path])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.isfile(out_path))

    def test_json_does_not_touch_the_project(self) -> None:
        self.android_project()
        run(["report", self.project, "--json"])
        self.assertFalse(os.path.exists(os.path.join(self.project, ".claude")))
        self.assertFalse(os.path.exists(os.path.join(self.project, "build")))

    def test_missing_project_is_a_usage_error(self) -> None:
        code, _, err = run(["report", os.path.join(self.project, "nope")])
        self.assertEqual(code, 2)
        self.assertIn("No such directory", err)


class DismissTest(ProjectTest):
    def test_dismiss_and_restore(self) -> None:
        self.android_project()
        code, out, _ = run(["dismiss", self.project, "kotest", "android-config-object"])
        self.assertEqual(code, 0)
        self.assertIn("dismissed=android-config-object,kotest", out)
        _, out, _ = run(["report", self.project])
        self.assertIn("due=3 (preview-root,all-warnings-as-errors,ktlint-editorconfig)", out)
        self.assertIn("dismissed=2", out)
        code, out, _ = run(["restore", self.project, "kotest"])
        self.assertIn("dismissed=android-config-object", out)
        _, out, _ = run(["report", self.project])
        self.assertIn("due=4", out)

    def test_dismiss_unknown_item(self) -> None:
        code, _, err = run(["dismiss", self.project, "nope"])
        self.assertEqual(code, 2)
        self.assertIn("Known items", err)

    def test_broken_state_file_is_a_usage_error(self) -> None:
        write(self.project, ".claude/kotlin-style-setup.json", "{not json")
        code, _, err = run(["report", self.project])
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", err)


class NoticeTest(ProjectTest):
    def test_first_time_then_quiet_after_a_report(self) -> None:
        self.android_project()
        _, out, _ = run(["notice", self.project])
        self.assertTrue(out.startswith("SETUP kotlin-style: due=5 "), out)
        self.assertIn("reason=first-time", out)
        run(["report", self.project])
        _, out, _ = run(["notice", self.project])
        self.assertEqual(out, "")

    def test_skill_update_brings_the_notice_back(self) -> None:
        self.android_project()
        run(["report", self.project])
        write(self.project, ".claude/kotlin-style-setup.json", json.dumps({"seen": "an-older-version", "dismissed": []}))
        _, out, _ = run(["notice", self.project])
        self.assertIn("reason=skill-updated", out)

    def test_nothing_due_means_no_notice(self) -> None:
        self.android_project()
        run(["dismiss", self.project] + [item["id"] for item in setup_report.load_items()])
        _, out, _ = run(["notice", self.project])
        self.assertEqual(out, "")

    def test_notice_does_not_write(self) -> None:
        self.android_project()
        run(["notice", self.project])
        self.assertFalse(os.path.exists(os.path.join(self.project, ".claude")))

    def test_check_style_prints_the_notice_before_its_last_line(self) -> None:
        self.android_project()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_style.main([os.path.join(self.project, "app")])
        self.assertEqual(code, 0)
        lines = out.getvalue().strip().splitlines()
        self.assertTrue(lines[-1].startswith("OK kotlin-style-check:"))
        self.assertTrue(lines[-2].startswith("SETUP kotlin-style: due=5 "), lines[-2])
        self.assertTrue(lines[-2].endswith(f"project={self.project}"), lines[-2])


if __name__ == "__main__":
    unittest.main()
