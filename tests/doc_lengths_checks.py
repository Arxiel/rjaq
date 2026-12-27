"""Exercise the same offline command CI uses, with no checkout history or build tools."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPORT = "docs/ai-benchmarks.md"


class Lengths(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        (self.root / "scripts").mkdir()
        for script in ("doc_lengths.py", "doc_pairs.py"):
            shutil.copy(ROOT / "scripts" / script, self.root / "scripts")
        self.register = self.root / "scripts/doc-pages.json"
        policy = json.loads((ROOT / "scripts/doc-pages.json").read_text(encoding="utf-8"))
        self.rules = dict(required=["README.md", "docs/guide.md", "docs/roadmap.md"],
                          pending={REPORT: 342}, proposed_lines=policy["proposed_lines"])
        self.save()
        # Recreate the initial seven counts from #334, independently of current prose.
        self.pair("README.md", 68, 66)
        self.pair("docs/roadmap.md", 204, 165)
        self.pair("docs/guide.md", 1207, 991)
        (self.root / REPORT).write_bytes(b"x\n" * 1805)

    def save(self):
        self.register.write_text(json.dumps(self.rules), encoding="utf-8")

    def pair(self, name, english, chinese):
        page = self.root / name
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_bytes(b"x\n" * english)
        page.with_suffix(".zh-CN.md").write_bytes("例\n".encode() * chinese)

    def command(self, error=None):
        run = subprocess.run([sys.executable, "-B", "scripts/doc_lengths.py"], cwd=self.root,
                             env=dict(os.environ, PATH=""), capture_output=True, encoding="utf-8")
        if error is not None:
            self.assertEqual(run.returncode, 1, run)
            self.assertIn(error, run.stderr)
            self.assertNotIn("Traceback", run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, "")
        self.assertIn("advisory only", run.stdout)
        return [" ".join(line.split()) for line in run.stdout.split("\n")[2:] if line]

    def test_baseline_and_pending(self):
        rows = self.command()
        self.assertEqual(rows, self.command())
        self.assertEqual(rows[:6], [
            "en 68 68 100 32 left README.md",
            "zh-CN 66 66 100 34 left README.zh-CN.md",
            "en 204 204 90 114 over docs/roadmap.md",
            "zh-CN 165 165 90 75 over docs/roadmap.zh-CN.md",
            "en 1207 1207 850 357 over docs/guide.md",
            "zh-CN 991 991 850 141 over docs/guide.zh-CN.md",
        ])
        self.assertIn("en 1805 1805 350 1455 over docs/ai-benchmarks.md (shared", rows[6])
        self.assertEqual(rows[7], "zh-CN - - 350 pending #342 docs/ai-benchmarks.zh-CN.md")
        self.assertEqual(len(rows), 8)
        self.rules["pending"].clear()
        self.rules["required"].append(REPORT)
        self.pair(REPORT, 351, 350)
        self.save()
        self.assertEqual(self.command()[6:], ["en 351 351 350 1 over docs/ai-benchmarks.md",
                                            "zh-CN 350 350 350 0 left docs/ai-benchmarks.zh-CN.md"])

    def test_physical_lines_and_nonspace_characters(self):
        page = self.root / "README.md"
        text = "# 例\n \t\n```sh\nx\u2028 y\u0085\rz\n```\n|列|\n|---|\n|雪|\n \u3000\n尾"
        for ending in ("\n", "\r\n"):
            for final in ("", ending):
                page.write_bytes((text.replace("\n", ending) + final).encode())
                self.assertEqual(self.command()[0], "en 8 25 100 92 left README.md")
        for text, n in [("abc def", 1), ("abc\ndef", 2)]:
            page.write_bytes(text.encode())
            self.assertEqual(self.command()[0], f"en {n} 6 100 {100-n} left README.md")

    def test_excess_in_one_locale_is_advisory(self):
        self.pair("README.md", 101, 100)
        self.assertEqual(self.command()[:2], ["en 101 101 100 1 over README.md",
                                            "zh-CN 100 100 100 0 left README.zh-CN.md"])
        self.rules["proposed_lines"]["README.md"] = 99
        self.pair("README.md", 98, 101)
        self.save()
        self.assertEqual(self.command()[:2], ["en 98 98 99 1 left README.md",
                                            "zh-CN 101 101 99 2 over README.zh-CN.md"])

    def test_registered_additions_and_generated_pages(self):
        names = ["docs/archive/old.md", "docs/new guide.md", "docs/stable-comparison.md",
                 "CHANGELOG.md", "THIRD_PARTY_NOTICES.md"]
        for name in names:
            self.pair(name, 4000, 3900)
        self.rules["required"].extend(names)
        self.save()
        (self.root / "docs/raw.jsonl").write_bytes(b"not Markdown\n")
        rows = self.command()[8:]
        self.assertEqual(len(rows), 2 * len(names))
        self.assertTrue(all("uncapped" in row for row in rows))
        self.assertIn("en 4000 4000 - uncapped docs/archive/old.md", rows)
        self.assertIn("zh-CN 3900 3900 - uncapped docs/new guide.zh-CN.md", rows)
        self.assertIn("en 4000 4000 - uncapped docs/stable-comparison.md (generated comparison)", rows)

    def test_malformed_policy(self):
        limits = self.rules["proposed_lines"]
        for bad in (True, False, 0, -1, 100.0, "100", None, [], {}):
            limits["README.md"] = bad
            self.save()
            self.command("README.md needs a positive integer")
        del limits["README.md"]
        self.save()
        self.command("expected proposed_lines")
        limits["CHANGELOG.md"] = 1
        self.save()
        self.command("expected proposed_lines")
        self.register.write_text('{"required": [], "required": []}')
        self.command("duplicate key required")
        self.register.write_text("{")
        self.command("Documentation length report")

    def test_missing_required_files(self):
        for name in ("README.md", "docs/guide.zh-CN.md", REPORT):
            page = self.root / name
            data = page.read_bytes()
            page.unlink()
            self.command(name)
            page.write_bytes(data)
        self.rules["required"].remove("README.md")
        self.save()
        self.command("unregistered reader page README.md")


if __name__ == "__main__":
    unittest.main()
