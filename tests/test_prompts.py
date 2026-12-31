"""Checks for prompt parity and a self-contained Agent Skill."""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "integrations/prompts"
SKILL = ROOT / "skills/loopmaster"


class PromptTests(unittest.TestCase):
    def test_generated_prompts_are_current(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "tools/generate_prompts.py"), "--check"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_both_prompts_preserve_original_rule_order(self):
        for language in ("en", "ko"):
            with self.subTest(language=language):
                text = (PROMPTS / f"system-prompt.{language}.md").read_text(encoding="utf-8")
                numbered = re.findall(r"^\d\. .*$", text, re.MULTILINE)
                self.assertEqual(len(numbered), 4)
                for line, label in zip(numbered, ("never_loop", "plan_once", "(loop)", "plan_once")):
                    self.assertIn(label, line)
                self.assertIn("needs_review: true", numbered[-1])
                ordered_rules = {
                    "en": ("Iteration cap", "Budget caps", "No-progress detection", "Goal signal",
                           "Repeated errors", "Human gate", "Separate result verification"),
                    "ko": ("횟수 상한", "예산 상한", "진행 없음 감지", "목표 신호",
                           "오류 반복", "사람 게이트", "결과 검증(별도)"),
                }
                positions = [text.index(f"- {rule}:") for rule in ordered_rules[language]]
                self.assertEqual(positions, sorted(positions))
                self.assertIn("explicit human approval" if language == "en" else "명시적인 사람 승인", text)

    def test_skill_frontmatter_and_references_after_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp) / SKILL.name
            shutil.copytree(SKILL, folder)
            text = (folder / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"))
            frontmatter = text.split("---\n", 2)[1]
            # This file intentionally uses only plain single-line YAML fields.
            values = dict(line.split(": ", 1) for line in frontmatter.splitlines())
            self.assertEqual(values["name"], folder.name)
            self.assertTrue(0 < len(values["description"]) <= 1024)
            self.assertEqual(values["license"], "Apache-2.0")
            links = re.findall(r"\]\((references/[^)]+)\)", text)
            self.assertTrue(links)
            for link in links:
                self.assertTrue((folder / link).is_file(), link)
            self.assertIn("apply the policy below manually", text)
            self.assertIn("--json", text)
