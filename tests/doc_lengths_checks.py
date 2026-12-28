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
                          pending={REPORT: 342}, line_limits=policy["line_limits"])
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

    def run_report(self, status, actions=False):
        env = dict(os.environ, PATH="", GITHUB_ACTIONS="true" if actions else "false")
        run = subprocess.run([sys.executable, "-B", "scripts/doc_lengths.py"], cwd=self.root,
                             env=env, capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, status, run)
        self.assertNotIn("Traceback", run.stderr)
        return run

    def command(self, error=None, *, warnings=0):
        run = self.run_report(1 if error else 0)
        if error:
            self.assertIn(error, run.stderr)
        else:
            self.assertEqual(len(run.stderr.splitlines()), warnings, run.stderr)
            self.assertEqual(run.stderr.count("warning: "), warnings)
            self.assertIn("Documentation length by locale", run.stdout)
        return [" ".join(line.split()) for line in run.stdout.split("\n")[2:] if line]

    def within_limits(self):
        self.pair("docs/roadmap.md", 69, 58)
        self.pair("docs/guide.md", 700, 700)

    def test_baseline_and_pending(self):
        # Historic counts still print in full even with four errors.
        problem = "docs/roadmap.md (en) has 204 nonblank lines (limit 90, 114 over)"
        rows = self.command(problem)
        self.assertEqual(rows, self.command(problem))
        errors = self.run_report(1).stderr
        self.assertEqual(errors.count("error: "), 4)
        self.assertNotIn(REPORT, errors)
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
        self.within_limits()
        self.rules["pending"].clear()
        self.rules["required"].append(REPORT)
        self.pair(REPORT, 351, 350)
        self.save()
        self.assertEqual(self.command("docs/ai-benchmarks.md (en)")[6:], ["en 351 351 350 1 over docs/ai-benchmarks.md",
                                            "zh-CN 350 350 350 0 left docs/ai-benchmarks.zh-CN.md"])

    def test_physical_lines_and_nonspace_characters(self):
        self.within_limits()
        page = self.root / "README.md"
        text = "# 例\n \t\n```sh\nx\u2028 y\u0085\rz\n```\n|列|\n|---|\n|雪|\n \u3000\n尾"
        for ending in ("\n", "\r\n"):
            for final in ("", ending):
                page.write_bytes((text.replace("\n", ending) + final).encode())
                self.assertEqual(self.command()[0], "en 8 25 100 92 left README.md")
        for text, n in [("abc def", 1), ("abc\ndef", 2)]:
            page.write_bytes(text.encode())
            self.assertEqual(self.command()[0], f"en {n} 6 100 {100-n} left README.md")

    def test_every_threshold_by_language(self):
        self.within_limits()
        self.rules["pending"].clear()
        self.rules["required"].append(REPORT)
        self.save()
        self.pair(REPORT, 1, 1)
        for page, limit, threshold, advice in [
                ("README.md", 100, 90, "user guide"),
                ("docs/roadmap.md", 90, 81, "tracking issues"),
                ("docs/guide.md", 850, 765, "release guide"),
                (REPORT, 350, 315, "history pages")]:
            self.assertEqual(self.rules["line_limits"][page], limit)
            translated = str(Path(page).with_suffix(".zh-CN.md"))
            with self.subTest(page=page):
                self.pair(page, threshold - 1, threshold)
                self.command(warnings=1)
                warning = self.run_report(0).stderr
                self.assertIn(f"warning: {translated} (zh-CN) has {threshold} nonblank lines", warning)
                self.pair(page, threshold, threshold - 1)
                self.assertIn(f"warning: {page} (en)", self.run_report(0).stderr)
                self.pair(page, limit, limit)
                self.command(warnings=2)
                self.assertEqual(self.run_report(0).stderr.count("0 left"), 2)
                for en, zh in [(1, 0), (0, 1), (1, 1)]:
                    self.pair(page, limit + en, limit + zh)
                    log = self.run_report(1, actions=True).stderr
                    self.assertEqual(log.count("::error file="), en + zh)
                    self.assertEqual(log.count("::warning file="), 2 - en - zh)
                    self.assertEqual(log.count(advice), 2)
                    for name, lang, excess in [(page, "en", en), (translated, "zh-CN", zh)]:
                        level, margin = ("error", "1 over") if excess else ("warning", "0 left")
                        self.assertIn(f"::{level} file={name}::{name} ({lang}) has "
                                      f"{limit + excess} nonblank lines (limit {limit}, {margin})", log)
            self.pair(page, 1, 1)

    def test_pending_history_does_not_suppress_an_active_limit(self):
        self.within_limits()
        self.pair("README.md", 101, 100)
        self.assertEqual(self.command("README.md (en)")[:2],
                         ["en 101 101 100 1 over README.md", "zh-CN 100 100 100 0 left README.zh-CN.md"])
        self.rules["line_limits"]["README.md"] = 99
        self.pair("README.md", 98, 101)
        self.save()
        self.assertEqual(self.command("limit 99, 2 over")[:2],
                         ["en 98 98 99 1 left README.md", "zh-CN 101 101 99 2 over README.zh-CN.md"])
        self.pair("README.md", 89, 90)
        self.command(warnings=1)

    def test_registered_additions_and_generated_pages(self):
        self.within_limits()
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
        limits = self.rules["line_limits"]
        for bad in (True, False, 0, -1, 100.0, "100", None, [], {}):
            limits["README.md"] = bad
            self.save()
            self.command("README.md needs a positive integer")
        del limits["README.md"]
        self.save()
        self.command("expected line_limits")
        limits["CHANGELOG.md"] = 1
        self.save()
        self.command("expected line_limits")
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
