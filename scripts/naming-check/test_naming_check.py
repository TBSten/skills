#!/usr/bin/env python3
"""naming_check.py のテスト。

usage: python3 scripts/naming-check/test_naming_check.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import naming_check  # noqa: E402

WORDS = [
    {"canonical": "setup", "meaning": "始める", "synonyms": ["bootstrap", "starter"], "skill_name": "avoid", "hint": "dev-<対象> にする"},
    {"canonical": "verify", "meaning": "検証", "synonyms": ["verification"], "skill_name": "prefix", "hint": "verify-<対象> にする"},
    {"canonical": "dev", "meaning": "開発", "synonyms": ["development"], "skill_name": "prefix", "hint": "dev-<対象> にする"},
]


class CheckNameTest(unittest.TestCase):
    def ng(self, name, *, skill=True):
        return naming_check.check_name(name, is_skill_name=skill, words=WORDS)

    def test_synonym_is_rejected_everywhere(self):
        self.assertTrue(self.ng("react-starter"))
        self.assertTrue(self.ng("bootstrap.md", skill=False))

    def test_setup_is_avoided_only_in_skill_names(self):
        self.assertTrue(self.ng("setup-react"))
        self.assertTrue(self.ng("ksp-plugin-setup"))
        self.assertFalse(self.ng("setup", skill=False))
        self.assertFalse(self.ng("dev-react"))

    def test_verify_is_allowed_only_as_prefix_in_skill_names(self):
        self.assertFalse(self.ng("verify-react"))
        self.assertTrue(self.ng("react-verify"))
        self.assertFalse(self.ng("verify", skill=False))

    def test_dev_is_allowed_only_as_prefix_in_skill_names(self):
        self.assertFalse(self.ng("dev-intellij-plugin"))
        self.assertTrue(self.ng("intellij-plugin-dev"))
        self.assertTrue(self.ng("react-development"))
        self.assertFalse(self.ng("dev", skill=False))

    def test_tokens_are_whole_words(self):
        # setups / verifying などは別の単語として扱う (部分一致で誤検出しない)
        self.assertFalse(self.ng("multi-setups"))
        self.assertFalse(self.ng("starters-guide"))


class ViolationsTest(unittest.TestCase):
    def test_skips_project_copies_and_checks_inner_paths(self):
        paths = [
            "skills/dev-react/SKILL.md",
            "skills/dev-react/setup/bootstrap.md",
            "skills/dev-react/example/bootstrap/App.kt",
            "skills/dev-react/assets/starter.json",
            "prompts/react-setup/PROMPT.md",
            "rules/foo/starter/x.md",
        ]
        got = naming_check.violations(paths, WORDS)
        self.assertEqual(list(got), ["skills/dev-react/setup/bootstrap.md"])

    def test_vocabulary_file_loads(self):
        words = naming_check.load_vocabulary()
        self.assertTrue(any(w["canonical"] == "setup" for w in words))


if __name__ == "__main__":
    unittest.main()
