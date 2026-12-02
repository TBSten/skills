"""Tests for check_style.py. Run: python3 -m unittest test_check_style.py"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import check_style  # noqa: E402


def rules(source: str, profile: str = "library") -> list[tuple[str, int]]:
    with tempfile.NamedTemporaryFile("w", suffix=".kt", delete=False) as f:
        f.write(source)
    try:
        return [(x.rule, x.line) for x in check_style.check_file(f.name, f.name, profile)]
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

    def test_precondition_only_in_library_profile(self):
        src = "fun f() { check(a)\n require(b) { \"m\" }\n error(\"x\") }\nfun g() = foo.check(a)\n"
        self.assertEqual([r for r, _ in rules(src)], ["no-std-precondition"] * 3)
        self.assertEqual(rules(src, "app"), [])

    def test_newline_concat(self):
        self.assertEqual(rules('val u = "a\\n" + "b"\n'), [("no-newline-concat", 1)])
        self.assertEqual(rules('val u = s + "\\n"\nval v = "a\\nb"\n'), [])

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

    def test_usage_error(self):
        proc = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "check_style.py")],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("ERROR", proc.stderr)


if __name__ == "__main__":
    unittest.main()
