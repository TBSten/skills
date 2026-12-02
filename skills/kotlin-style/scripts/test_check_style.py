"""Tests for check_style.py. Run: python3 -m unittest test_check_style.py"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import check_style  # noqa: E402


def rules(source: str) -> list[tuple[str, int]]:
    with tempfile.NamedTemporaryFile("w", suffix=".kt", delete=False) as f:
        f.write(source)
    try:
        return [(x.rule, x.line) for x in check_style.check_file(f.name, f.name)]
    finally:
        os.unlink(f.name)


class CheckStyleTest(unittest.TestCase):
    def test_comments_and_strings_are_ignored(self):
        src = '// a!! as B\n/* x as Y\n !! */\nval s = "a!! as B \\"q\\""\nval r = """as Foo !!"""\n'
        self.assertEqual(rules(src), [])

    def test_template_expression_is_code(self):
        self.assertEqual(rules('val s = "${x!!}"\n'), [("no-not-null-assertion", 1)])

    def test_safe_cast_and_import_alias_are_allowed(self):
        self.assertEqual(rules("import a.B as C\nval t = x as? String ?: return\n"), [])

    def test_unsafe_cast(self):
        self.assertEqual(rules("val t = x as String\nval u = (y as Foo).bar\n"),
                         [("no-unsafe-cast", 1), ("no-unsafe-cast", 2)])

    def test_std_precondition(self):
        src = "fun f() { check(a)\n require(b) { \"m\" }\n error(\"x\") }\nfun g() = scope.require(a)\nfun require(c: Boolean) {}\n"
        self.assertEqual([r for r, _ in rules(src)], ["no-std-precondition"] * 3)

    def test_else_in_when_with_subject(self):
        src = (
            "fun f(x: S) = when (x) {\n"
            "    is S.A -> 1\n"
            "    else -> when { a -> 2\n else -> 3 }\n"
            "}\n"
            "fun g() = when { a -> 1\n else -> 2 }\n"
            "fun h(x: S) = when (x) { is S.A -> if (b) 1 else 2\n is S.B -> 3 }\n"
        )
        self.assertEqual(rules(src), [("no-else-on-sealed-when", 3)])

    def test_launched_effect_without_suspend(self):
        src = (
            "LaunchedEffect(Unit) {\n    analytics.log(\"x\")\n}\n"
            "LaunchedEffect(key) { flow.collect { onEvent(it) } }\n"
            "LaunchedEffect(key) {\n    delay(100)\n}\n"
        )
        self.assertEqual(rules(src), [("launched-effect-without-suspend", 1)])

    def test_newline_concat(self):
        self.assertEqual(rules('val u = "a\\n" + "b"\n'), [("no-newline-concat", 1)])
        self.assertEqual(rules('val u = s + "\\n"\nval v = "a\\nb"\n'), [])

    def test_const_pascal_case(self):
        src = "const val MAX_RETRY = 3\nprivate const val TIMEOUT: Long = 1\nconst val MaxRetry = 3\nconst val X = 1\nval FOO_BAR = 1\n"
        self.assertEqual(rules(src), [("const-pascal-case", 1), ("const-pascal-case", 2)])

    def test_final_newline(self):
        self.assertEqual(rules("val a = 1\nval b = 2"), [("final-newline", 2)])
        self.assertEqual(rules("val a = 1\n"), [])

    def test_star_import(self):
        self.assertEqual(rules("import kotlin.math.*\n"), [("no-star-import", 1)])

    def test_file_length(self):
        self.assertEqual(rules("val a = 1\n" * 301), [("file-long", 1)])
        self.assertEqual(rules("val a = 1\n" * 501), [("file-too-long", 1)])

    def test_char_literal_quote(self):
        self.assertEqual(rules("val c = '\"'\nval t = x as String\n"), [("no-unsafe-cast", 2)])

    def test_diff_mode_reports_only_added_lines(self):
        with tempfile.TemporaryDirectory() as repo:
            def git(*a):
                subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True)
            git("init", "-q")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "t")
            path = os.path.join(repo, "A.kt")
            with open(path, "w") as f:
                f.write("val a = x!!\n")
            git("add", ".")
            git("commit", "-qm", "base")
            with open(path, "a") as f:
                f.write("val b = y!!\n")
            out = subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(__file__), "check_style.py"),
                 "--diff", "HEAD", "--repo", repo],
                capture_output=True, text=True, check=True,
            ).stdout
            self.assertIn("A.kt:2:", out)
            self.assertNotIn("A.kt:1:", out)

    def test_rules_have_valid_frontmatter_and_cover_script_ids(self):
        rules = check_style.load_rules()
        ids = {i for r in rules for i in (r["id"], *r["aliases"])}
        for r in rules:
            self.assertTrue(set(r["tags"]) <= {"general", "compose", "test", "library"}, r["path"])
            self.assertIn(r["detect"], {"script", "candidate", "review"}, r["path"])
            self.assertTrue(r["summary"], r["path"])
            self.assertEqual(os.path.basename(r["path"]), r["id"] + ".md")
        script_ids = {rule for rule, _, _ in check_style.RULES_ON_CODE} | {
            "no-std-precondition", "no-newline-concat", "file-long", "file-too-long", "final-newline",
            "no-else-on-sealed-when", "launched-effect-without-suspend",
        }
        self.assertEqual(script_ids - ids, set())

    def test_tags_and_rules_to_read(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "lib", "src", "test", "kotlin"))
            open(os.path.join(root, "settings.gradle.kts"), "w").close()
            with open(os.path.join(root, "lib", "build.gradle.kts"), "w") as f:
                f.write("kotlin { explicitApi() }\n")
            ui = os.path.join(root, "lib", "Ui.kt")
            with open(ui, "w") as f:
                f.write("import androidx.compose.runtime.Composable\nLaunchedEffect(Unit) {\n    log()\n}\n")
            test = os.path.join(root, "lib", "src", "test", "kotlin", "ASpec.kt")
            with open(test, "w") as f:
                f.write("class ASpec\n")
            self.assertEqual(check_style.detect_tags([ui], False), ["general", "compose", "library"])
            self.assertEqual(check_style.detect_tags([test], False), ["general", "test", "library"])

            findings = check_style.check_file(ui, ui)
            read = {os.path.basename(p) for p in check_style.rules_to_read(
                check_style.load_rules(), ["general", "compose"], findings)}
            self.assertIn("launched-effect-without-suspend.md", read)  # candidate that fired
            self.assertIn("named-arguments.md", read)  # review rule for general
            self.assertNotIn("no-else-on-sealed-when.md", read)  # candidate that did not fire
            self.assertNotIn("no-unsafe-cast.md", read)  # script rule: the message is enough
            self.assertNotIn("kotest-free-spec.md", read)  # test tag not present
            self.assertNotIn("kdoc-public.md", read)  # library tag not present

    def test_show_rules_prints_bodies_without_frontmatter(self):
        with tempfile.NamedTemporaryFile("w", suffix=".kt", delete=False) as f:
            f.write("val a = 1\n")
        try:
            out = subprocess.run(
                [sys.executable, os.path.join(os.path.dirname(__file__), "check_style.py"), "--show-rules", f.name],
                capture_output=True, text=True, check=True,
            ).stdout
        finally:
            os.unlink(f.name)
        self.assertIn("# named-arguments", out)
        self.assertNotIn("detect: review", out)
        self.assertNotIn("READ ", out)

    def test_usage_error(self):
        proc = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "check_style.py")],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("ERROR", proc.stderr)


if __name__ == "__main__":
    unittest.main()
