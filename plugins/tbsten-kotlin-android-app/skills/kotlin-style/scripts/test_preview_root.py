#!/usr/bin/env python3
"""Tests for preview_root.py. Run: python3 -m unittest scripts/test_preview_root.py"""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import preview_root  # noqa: E402

BUTTON = """package com.example.ui.button

import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.tooling.preview.Preview

enum class ButtonSize { Small, Large }

@Composable
fun MyButton(
    text: String,
    enabled: Boolean,
    size: ButtonSize,
    badge: String?,
    onClick: () -> Unit,
    onPick: (Int) -> Unit,
    onMove: (from: Int, to: Int) -> Unit,
    onResize: (Int, Int, Boolean) -> Unit,
    onLongClick: (Int) -> Boolean,
    modifier: Modifier = Modifier,
    items: List<String> = emptyList(),
    state: UiState = UiState.Idle,
) {
    Text(text = text)
}

@Preview
@Composable
private fun MyButtonPreview(count: Int = 1) {
}

fun notComposable(value: Long) = value
"""

THEME = """package com.example.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable

@Composable
fun ExampleTheme(
    darkTheme: Boolean = false,
    content: @Composable () -> Unit,
) {
    MaterialTheme(content = content)
}
"""

CARD = """package com.example.ui.card

import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.Dp

@Composable
fun MyCard(
    elevation: Dp,
    tint: Color,
    alignment: Alignment.Horizontal,
    icon: @Composable () -> Unit,
    trailing: (@Composable () -> Unit)? = null,
) {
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
        code = preview_root.main(argv)
    return code, out.getvalue(), err.getvalue()


class ProjectCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        self.src = os.path.join(self.root, "app", "src", "main", "kotlin")
        write(self.root, "settings.gradle.kts", "")
        write(self.root, "app/build.gradle.kts", 'plugins {\n    id("com.android.application")\n}\n')
        write(self.src, "com/example/ui/button/MyButton.kt", BUTTON)
        write(self.src, "com/example/ui/theme/Theme.kt", THEME)
        self.dest = os.path.join(self.src, "com", "example", "ui", "preview")

    def tearDown(self):
        self._tmp.cleanup()

    def install(self, *extra: str) -> tuple[int, str, str]:
        return run(["install", "--dest", self.dest, *extra])


class ScanTest(ProjectCase):
    def summary(self) -> dict:
        return preview_root.summarize(preview_root.scan([self.root]), preview_root.load_manifest())

    def types(self, summary: dict) -> dict:
        return {entry["type"]: entry for tier in summary["tiers"] for entry in tier["types"]}

    def test_counts_composable_parameters_but_not_previews(self):
        summary = self.summary()
        types = self.types(summary)
        self.assertEqual(summary["composables"], 2)  # MyButton and ExampleTheme; the preview is skipped
        self.assertEqual(types["String"]["count"], 2)
        self.assertEqual(types["String"]["nullable"], 1)
        self.assertEqual(types["Boolean"]["count"], 2)
        self.assertEqual(types["enum"]["kind"], "enumParameter")
        self.assertEqual(types["() -> Unit"]["kind"], "event")
        self.assertEqual(types["(T) -> Unit"]["kind"], "valueEvent")
        self.assertEqual(types["(A, B) -> Unit"]["kind"], "valueEvent2")
        self.assertEqual(types["(A, B, C) -> Unit"]["kind"], "valueEvent3")
        self.assertEqual(types["callback"]["kind"], "logEvent")
        self.assertEqual(types["List"]["kind"], "listParameter")
        self.assertNotIn("Int", types)
        self.assertNotIn("Long", types)
        self.assertEqual(summary["uncovered"], [{"type": "UiState", "count": 1}])
        self.assertEqual(summary["enums"], ["ButtonSize"])

    def test_modifier_alone_does_not_raise_the_tier(self):
        write(self.src, "com/example/ui/theme/Theme.kt", THEME.replace("content: @Composable () -> Unit,", ""))
        summary = self.summary()
        self.assertIn("Modifier", self.types(summary))
        self.assertEqual(summary["recommended_tier"], 1)

    def test_recommends_the_highest_tier_in_use(self):
        self.assertEqual(self.summary()["recommended_tier"], 2)  # the content slot of the theme
        write(self.src, "com/example/ui/card/MyCard.kt", CARD)
        summary = self.summary()
        types = self.types(summary)
        self.assertEqual(summary["recommended_tier"], 3)
        self.assertEqual(types["Alignment.Horizontal"]["kind"], "horizontalAlignmentParameter")
        self.assertEqual(types["@Composable () -> Unit"]["count"], 3)
        self.assertEqual(types["@Composable () -> Unit"]["nullable"], 1)
        self.assertEqual(types["Dp"]["kind"], "dpParameter")

    def test_material_version(self):
        self.assertEqual(self.summary()["material"], "3")
        for relative in ("com/example/ui/button/MyButton.kt", "com/example/ui/theme/Theme.kt"):
            path = os.path.join(self.src, relative)
            write(self.src, relative, preview_root.read(path).replace("material3", "material"))
        write(self.src, "com/example/ui/Icons.kt", "import androidx.compose.material.icons.Icons\n")
        summary = self.summary()
        self.assertEqual(summary["material"], "2")
        self.assertEqual(summary["material2_imports"], 2)

    def test_reports_an_installation_and_skips_its_files(self):
        before = self.summary()
        self.assertEqual(before["installed"], [])
        self.assertEqual(self.install("--tier", "2")[0], 0)
        after = self.summary()
        self.assertEqual(after["installed"], [{"dir": self.dest, "tier": 2}])
        self.assertEqual(after["parameters"], before["parameters"])

    def test_scan_command(self):
        code, out, _ = run(["scan", self.root])
        self.assertEqual(code, 0)
        self.assertIn("recommended tier: 2", out)
        self.assertRegex(out, r"OK preview-root-scan: files=2 composables=2 recommended_tier=2 material=3 uncovered=1 dest=\S+")
        self.assertIn(f"recommended dest: {self.dest} (beside the theme com.example.ui.theme.ExampleTheme)", out)
        code, out, _ = run(["scan", self.root, "--json"])
        self.assertEqual(json.loads(out[: out.rindex("OK ")])["recommended_tier"], 2)
        code, _, err = run(["scan", os.path.join(self.root, "missing")])
        self.assertEqual(code, 2)
        self.assertIn("No such path", err)


class InstallTest(ProjectCase):
    def test_without_dest_installs_beside_the_theme_then_where_it_is(self):
        code, out, err = run(["install", "--project", self.root])
        self.assertEqual(code, 0, err)
        self.assertIn(f"dest={self.dest} package=com.example.ui.preview ", out)
        self.assertTrue(os.path.isfile(os.path.join(self.dest, "PreviewRoot.kt")))
        os.rename(os.path.join(self.src, "com/example/ui/theme"), os.path.join(self.src, "com/example/theme2"))
        code, out, err = run(["install", "--project", self.root, "--tier", "3"])
        self.assertEqual(code, 0, err)
        self.assertIn(f"dest={self.dest} ", out)

    def test_without_dest_and_two_themes_asks_for_dest(self):
        write(self.src, "com/example/ui/theme/Other.kt", THEME.replace("ExampleTheme", "OtherTheme"))
        code, _, err = run(["install", "--project", self.root])
        self.assertEqual(code, 2)
        self.assertIn("--dest", err)
        code, _, err = run(["install"])
        self.assertEqual(code, 2)
        self.assertIn("--project", err)

    def test_installs_the_recommended_tier_with_package_and_theme(self):
        code, out, err = self.install()
        self.assertEqual(code, 0, err)
        self.assertRegex(
            out,
            r"OK preview-root-install: dest=\S+ package=com\.example\.ui\.preview "
            r"theme=com\.example\.ui\.theme\.ExampleTheme material=3 platform=android tier=2 added=\d+ same=0 kept=0",
        )
        root = preview_root.read(os.path.join(self.dest, "PreviewRoot.kt"))
        self.assertTrue(root.startswith("package com.example.ui.preview\n\nimport "))
        self.assertIn("import com.example.ui.theme.ExampleTheme\n", root)
        self.assertIn("        ExampleTheme {\n", root)
        self.assertNotIn("AppTheme", root.split("*/")[-1])
        imports = re.findall(r"^import .+$", root, re.M)
        self.assertEqual(imports, sorted(imports))
        names = set(os.listdir(self.dest))
        self.assertIn("StringParameter.kt", names)
        self.assertIn("DpParameter.kt", names)
        self.assertNotIn("AlignmentParameter.kt", names)
        self.assertIn("DarkThemeEnvironment.kt", names)
        self.assertIn("androidx.compose.material3", preview_root.read(os.path.join(self.dest, "PreviewPanelComponents.kt")))
        for name in names:
            self.assertTrue(preview_root.read(os.path.join(self.dest, name)).startswith("package com.example.ui.preview\n"))

    def test_rerun_is_idempotent_and_a_higher_tier_adds_kinds(self):
        self.install("--tier", "1")
        code, out, _ = self.install("--tier", "1")
        self.assertEqual(code, 0)
        self.assertRegex(out, r"added=0 same=\d+ kept=0 overwritten=0")
        self.assertNotIn("ADD ", out)
        code, out, _ = self.install("--tier", "3")
        self.assertIn("AlignmentParameter.kt", out)
        self.assertRegex(out, r"tier=3 added=\d+ same=\d+ kept=0")
        self.assertNotRegex(out, r"added=0 ")

    def test_keeps_a_file_the_project_edited_unless_forced(self):
        self.install("--tier", "1")
        edited = os.path.join(self.dest, "ProjectPreviewEnvironments.kt")
        with open(edited, "a", encoding="utf-8") as f:
            f.write("// edited\n")
        code, out, _ = self.install("--tier", "1")
        self.assertEqual(code, 0)
        self.assertIn(f"KEEP {edited}", out)
        self.assertRegex(out, r"kept=1 overwritten=0")
        self.assertIn("// edited", preview_root.read(edited))
        code, out, _ = self.install("--tier", "1", "--force")
        self.assertIn(f"OVERWRITE {edited}", out)
        self.assertNotIn("// edited", preview_root.read(edited))

    def test_dry_run_writes_nothing(self):
        code, out, _ = self.install("--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("ADD ", out)
        self.assertIn("dry-run", out)
        self.assertFalse(os.path.exists(self.dest))

    def test_material2_and_other_platform(self):
        write(self.root, "app/build.gradle.kts", 'plugins {\n    kotlin("jvm")\n}\n')
        code, out, err = self.install("--material", "2")
        self.assertEqual(code, 0, err)
        self.assertIn("material=2 platform=other", out)
        names = set(os.listdir(self.dest))
        self.assertIn("ContentAlphaEnvironment.kt", names)
        self.assertNotIn("DarkThemeEnvironment.kt", names)
        self.assertIn("emptyList()", preview_root.read(os.path.join(self.dest, "ThemePreviewEnvironments.kt")))

    def test_common_source_set_of_an_android_module_is_not_android(self):
        dest = os.path.join(self.root, "app", "src", "commonMain", "kotlin", "com", "example", "preview")
        code, out, err = run(["install", "--dest", dest])
        self.assertEqual(code, 0, err)
        self.assertIn("package=com.example.preview", out)
        self.assertIn("platform=other", out)

    def test_theme_in_the_same_package_needs_no_import(self):
        code, out, err = self.install("--theme", "com.example.ui.preview.LocalTheme")
        self.assertEqual(code, 0, err)
        root = preview_root.read(os.path.join(self.dest, "PreviewRoot.kt"))
        self.assertIn("        LocalTheme {\n", root)
        self.assertNotIn("import com.example.ui.preview.LocalTheme", root)

    def test_package_follows_existing_sources(self):
        write(self.src, "com/example/ui/preview/Existing.kt", "package jp.example.preview\n")
        code, out, _ = self.install()
        self.assertIn("package=jp.example.preview", out)
        code, out, _ = self.install("--package", "a.b")
        self.assertIn("package=a.b", out)

    def test_usage_errors_say_what_to_pass(self):
        write(self.src, "com/example/ui/theme/Other.kt", THEME.replace("ExampleTheme", "OtherTheme"))
        code, _, err = self.install()
        self.assertEqual(code, 2)
        self.assertIn("com.example.ui.theme.ExampleTheme, com.example.ui.theme.OtherTheme", err)
        self.assertIn("--theme", err)
        os.remove(os.path.join(self.src, "com/example/ui/theme/Other.kt"))
        os.remove(os.path.join(self.src, "com/example/ui/theme/Theme.kt"))
        code, _, err = self.install()
        self.assertEqual(code, 2)
        self.assertIn("--theme", err)
        write(self.src, "com/example/ui/button/MyButton.kt", "package com.example.ui.button\n")
        code, _, err = self.install("--theme", "a.B")
        self.assertEqual(code, 2)
        self.assertIn("--material", err)
        code, _, err = run(["install", "--dest", os.path.join(self.root, "elsewhere"), "--theme", "a.B", "--material", "3"])
        self.assertEqual(code, 2)
        self.assertIn("--package", err)


class ManifestTest(unittest.TestCase):
    def test_every_kind_of_the_kit_is_in_the_manifest_with_its_tier(self):
        declared = re.compile(r"^(?:inline\s+)?(?:val|fun)\s+(?:<.+>\s+)?PreviewRootScope\.(\w+)")
        in_kit = {}
        for tier, directory in ((0, "core"), (1, "tier1"), (2, "tier2"), (3, "tier3")):
            root = os.path.join(preview_root.KOTLIN_DIR, directory)
            for name in os.listdir(root):
                for line in preview_root.sanitize(preview_root.read(os.path.join(root, name))):
                    m = declared.match(line)
                    if m and re.search(r"(Parameter|ParameterState|event|Event\d?)$", m.group(1)):
                        in_kit[m.group(1)] = tier
        manifest = {kind["name"]: kind["tier"] for kind in preview_root.load_manifest()["kinds"]}
        del manifest["logEvent"]  # a member of PreviewRootScope, not an extension
        self.assertEqual(in_kit, manifest)

    def test_material_variants_have_the_same_files(self):
        material3 = set(os.listdir(os.path.join(preview_root.KOTLIN_DIR, "material3")))
        material2 = set(os.listdir(os.path.join(preview_root.KOTLIN_DIR, "material2")))
        self.assertEqual(material2 - material3, {"ContentAlphaEnvironment.kt"})
        self.assertEqual(material3 - material2, set())

    def test_file_names_are_unique_across_the_directories_installed_together(self):
        for material in ("2", "3"):
            for platform in ("android", "other"):
                names = [os.path.basename(path) for path in preview_root.kit_files(3, material, platform)]
                self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main(verbosity=1)
