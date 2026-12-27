"""Exercise the historical section and link map in a checkout with no Git history."""

import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import benchmark_sections as history
from doc_pairs import REPOSITORY_BLOB


class Sections(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(temp.name)
        for directory in ("scripts", ".github/ISSUE_TEMPLATE", "docs/benchmarks"):
            Path(directory).mkdir(parents=True)
        pages = Path("scripts/doc-pages.json")
        pages.write_text(json.dumps({"required": [history.TEMPLATE, "docs/guide.md", "README.md"],
                                     "pending": {history.REPORT: 342}}))
        inventory = patch.object(history.docs, "INVENTORY", pages)
        inventory.start()
        self.addCleanup(inventory.stop)
        self.first = "docs/benchmarks/first.jsonl"
        self.second = "docs/benchmarks/second.json"
        self.gap = "docs/benchmarks/old.jsonl"
        self.raw = Path("scripts/benchmark-history.tsv")
        self.raw.write_text("path\tbytes\tsha256\n")
        for name in (self.first, self.second, self.gap):
            self.record(name)
        self.old = "v0.6.0/docs/ai-benchmarks.md#scale-with-the-number-of-groups"
        self.report = Path(history.REPORT)
        self.report.write_text(
            "# Report\n[Runs](benchmarks/first.jsonl)\n"
            "## Choosing comparison tools\n[Metadata](benchmarks/second.json)\n"
            "## Nested groups and output\n[Repeat](benchmarks/first.jsonl)\n"
            f"[Earlier]({REPOSITORY_BLOB}{self.old})\n"
        )
        self.mapping = {
            "report": {"en": history.REPORT, "zh-CN": None, "pending": 342},
            "archives": json.loads((ROOT / history.MAP).read_text())["archives"],
            "unlinked": [self.gap],
            "sections": {"report": [1, self.first], "choosing-comparison-tools": [2, self.second],
                         "nested-groups-and-output": [2, self.first, "@" + self.old]},
            "incoming": {
                history.TEMPLATE: ["#choosing-comparison-tools"],
                "docs/guide.md": ["#", "@v0.14.0/docs/guide.md"],
                "README.md": ["#nested-groups-and-output"],
            },
        }
        history.MAP.write_text(json.dumps(self.mapping))
        for suffix, title in (("", "Build"), (".zh-CN", "构建")):
            filename = f"docs/guide{suffix}.md"
            Path(filename).write_text(
                f"# {title}\n[Report](ai-benchmarks.md)\n[Old]({REPOSITORY_BLOB}v0.14.0/{filename})\n")
            Path(f"README{suffix}.md").write_text(
                f"[Guide]({filename}#{title.lower()}) [Data](docs/ai-benchmarks.md#nested-groups-and-output)\n")
            Path(f".github/PULL_REQUEST_TEMPLATE{suffix}.md").write_text(
                f"[Survey]({history.SURVEY})\n" + ("" if suffix else f"<!-- 调研 {history.SURVEY} -->\n"))
        Path(history.FORM).write_text(
            "body:\n  - type: textarea\n    id: comparisons\n    attributes:\n"
            f"      label: Compare\n      description: |\n        [Survey]({history.SURVEY})\n"
            f"        [调研]({history.SURVEY})\n")
        self.assertEqual(history.check_sections(), (3, 3, 2))

    def record(self, name):
        content = (json.dumps(name) + "\n").encode()
        Path(name).write_bytes(content)
        with self.raw.open("a") as stream:
            stream.write(f"{name}\t{len(content)}\t{hashlib.sha256(content).hexdigest()}\n")

    def reject(self, path, old, new, error):
        path = Path(path)
        text = path.read_text()
        self.assertIn(old, text)
        try:
            path.write_text(text.replace(old, new, 1))
            with self.assertRaisesRegex(ValueError, error):
                history.check_sections()
        finally:
            path.write_text(text)

    def test_sections_keep_each_origin_and_occurrence(self):
        self.reject(self.report, "Nested groups and output", "Retired", "nested-groups-and-output")
        self.reject(self.report, "## Choosing", "### Choosing", "choosing-comparison-tools")
        self.reject(self.report, "[Repeat]", "![Repeat]", "nested-groups-and-output")
        self.reject(self.report, "first.jsonl", "second.json", "first.jsonl")
        self.reject(self.report, "first.jsonl", "missing.jsonl", "missing.jsonl")
        self.reject(history.MAP, '"report": [1', '"report": [1], "report": [1', "duplicate entry report")
        self.reject(history.MAP, self.gap, self.second, "old.jsonl")
        self.reject(history.MAP, self.first, self.second, "first.jsonl")

    def test_registered_measurement_needs_a_destination(self):
        extra = "docs/benchmarks/new.jsonl"
        self.record(extra)
        with self.assertRaisesRegex(ValueError, "new.jsonl"):
            history.check_sections()
        self.report.write_text(self.report.read_text() + "## More\n[New](benchmarks/new.jsonl)\n")
        self.mapping["sections"]["more"] = [2, extra]
        history.MAP.write_text(json.dumps(self.mapping))
        self.assertEqual(history.check_sections(), (4, 4, 3))

    def test_archived_languages_and_destinations(self):
        self.reject(self.report, self.old, "v0.11.0/docs/ai-benchmarks.md", "nested-groups-and-output")
        self.reject(self.report, "scale-with-the-number-of-groups", "missing", "checked archive")
        self.reject(self.report, "ai-benchmarks.md", "ai-benchmarks.zh-CN.md", "checked archive")
        self.reject(history.MAP, "null,", '"docs/ai-benchmarks.zh-CN.md",', "report")
        self.reject(history.MAP, "null]", '"docs/ai-benchmarks.zh-CN.md"]', "historical locales")
        self.reject("docs/guide.zh-CN.md", "v0.14.0/docs/guide.zh-CN.md", "v0.14.0/docs/guide.md",
                    "must link to docs/guide.zh-CN.md")
        self.reject("README.zh-CN.md", "#构建", "#build", "broken section link")
        self.reject("README.zh-CN.md", "#nested-groups-and-output", "#report", "README.zh-CN.md")

    def test_balanced_deletions_still_fail(self):
        for suffix in ("", ".zh-CN"):
            page = Path(f"docs/guide{suffix}.md")
            page.write_text(page.read_text().replace("[Report](ai-benchmarks.md)", ""))
        with self.assertRaisesRegex(ValueError, "docs/guide.md"):
            history.check_sections()

    def test_generated_comparison_route(self):
        Path("docs/benchmarks/stable.json").touch()
        for suffix in ("", ".zh-CN"):
            path = Path(f"README{suffix}.md")
            path.write_text(path.read_text().partition(" [Data]")[0])
        with self.assertRaisesRegex(ValueError, "README.md"):
            history.check_sections()

    def test_forms_and_pr_editor(self):
        self.reject(history.FORM, "id: comparisons", "id: notes", "performance.yml")
        self.reject(history.FORM, "[调研]", "[Survey]", "performance.yml")
        self.reject(history.FORM, "[调研]", "![调研]", "performance.yml")
        self.reject(history.FORM, "[Survey]", "~~~md\n        [Survey]", "performance.yml")
        self.reject(history.FORM, history.SURVEY, history.SURVEY.split("#")[0], "performance.yml")
        self.reject(history.TEMPLATE, "<!-- 调研", "调研", "editor")
        self.reject(history.TEMPLATE, "[Survey]", "![Survey]", "PULL_REQUEST_TEMPLATE")
        self.reject(history.TEMPLATE, "[Survey]", "[]", "PULL_REQUEST_TEMPLATE")
        self.reject(history.TEMPLATE, history.SURVEY, "../docs/ai-benchmarks.md#choosing-comparison-tools",
                    "absolute main URL")


if __name__ == "__main__":
    unittest.main()
