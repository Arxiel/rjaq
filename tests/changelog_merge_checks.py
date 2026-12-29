"""Run python3 tests/changelog_merge_checks.py from the trusted repository root."""

from contextlib import chdir
import json
from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import changelog_merge
import doc_pairs
import doc_reviews


EN, ZH, RECORD = "CHANGELOG.md", "CHANGELOG.zh-CN.md", "CHANGELOG.i18n.json"
HEADERS = ("# Notes\n\n[简体中文](CHANGELOG.zh-CN.md)\n\n## Unreleased\n\n",
           "# 记录\n\n[English](CHANGELOG.md)\n\n## 尚未发布\n\n")
OLD = ("- Keep `old`.\n  More detail.\n", "- 保留 `old`。\n  详细说明。\n")
FIRST = ("- First `flag`.\n  Wrap here.\n", "- 第一项 `flag`。\n")
SECOND = ("- Next 12 cases.\n", "- 再补 12 个用例。\n  包含折行。\n")
THIRD = ("- Last item.\n", "- 最后一项。\n")
HISTORY = ("\n## 2025-04-15\n\n- Archived.\n", "\n## 2025-04-15\n\n- 含有历史记录。\n")


def snapshot(*entries, old=OLD, history=HISTORY, newline="\n"):
    files = {}
    parts = []
    for i, name in enumerate((EN, ZH)):
        text = HEADERS[i] + "".join(item[i] for item in entries) + old[i] + history[i]
        files[name] = ("100644", text.replace("\n", newline).encode())
        parts.append(doc_pairs.parse_sections(name, text))
    records = doc_reviews.records(zip(*parts, strict=True))
    # Non-default spacing and key order must survive composition byte for byte.
    data = json.dumps(records, ensure_ascii=False, sort_keys=True, indent=1)
    files[RECORD] = ("100644", ("\n" + data + "\n\n").encode())
    return files


def edit(files, name, before, after):
    mode, original = files[name]
    assert before in original
    return {**files, name: (mode, original.replace(before, after, 1))}


class ChangelogMerge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Link checks see only synthetic pages, even if run outside the checkout.
        directory = cls.enterClassContext(TemporaryDirectory())
        cls.enterClassContext(chdir(directory))
        for name, (_, data) in snapshot().items():
            Path(name).write_bytes(data)
        Path("docs").mkdir()
        Path("docs/guide.md").write_text("# Guide\n")
        Path("docs/guide.zh-CN.md").write_text("# 指南\n")

    def setUp(self):
        self.base, self.left, self.right = snapshot(), snapshot(FIRST), snapshot(SECOND)

    def refuse(self, member, reason):
        with self.assertRaisesRegex(ValueError, reason):
            changelog_merge.propose([self.base], self.left, member)

    def test_both_orders_and_repeated_composition(self):
        for order in ((FIRST, SECOND), (SECOND, FIRST)):
            left, right = map(snapshot, order)
            result, diff = changelog_merge.propose([self.base], left, right)
            self.assertEqual(result, snapshot(*reversed(order)))
            for i, name in enumerate((EN, ZH)):
                self.assertIn(f"--- a/{name}\n+++ b/{name}\n", diff)
                self.assertLess(diff.index("+" + order[1][i].splitlines()[0]),
                                diff.index("+" + order[0][i].splitlines()[0]))
            again, _ = changelog_merge.propose([self.base], result, snapshot(THIRD))
            self.assertEqual(again, snapshot(THIRD, *reversed(order)))
            self.assertEqual((self.base, left, right), (snapshot(), snapshot(order[0]), snapshot(order[1])))

    def test_localized_links_and_read_only_result(self):
        links = ("- [Guide](docs/guide.md#guide)\n", "- [指南](docs/guide.zh-CN.md#指南)\n")
        result, _ = changelog_merge.propose([self.base], self.left, snapshot(links))
        self.assertEqual(result, snapshot(links, FIRST))
        self.refuse(snapshot((links[0], links[1].replace("#指南", "#错误"))), "broken section link")
        for name, (_, original) in self.base.items():
            self.assertEqual(Path(name).read_bytes(), original)

    def test_multiple_entries_empty_section_and_exact_newlines(self):
        def fixture(*entries):
            return snapshot(*entries, newline="\r\n", old=("", ""))
        result, _ = changelog_merge.propose([fixture()], fixture(FIRST), fixture(SECOND, THIRD))
        self.assertEqual(result, fixture(SECOND, THIRD, FIRST))
        self.refuse(edit(self.right, EN, b"Archived.\n", b"Archived.\r\n"), "only prepend")

    def test_unique_base_exact_paths_and_regular_files(self):
        for bases in ([], [self.base, self.base]):
            with self.assertRaisesRegex(ValueError, "one merge base"):
                changelog_merge.propose(bases, self.left, self.right)
        self.refuse({**self.right, "scripts/doc_pairs.py": ("100644", b"raise AssertionError")}, "exactly")
        self.refuse({**self.right, "./" + EN: self.right[EN]}, "exactly")
        for name in self.base:
            self.refuse({k: v for k, v in self.right.items() if k != name}, "exactly")
            for mode in ("120000", "160000", "040000", "000000"):
                self.refuse({**self.right, name: (mode, self.right[name][1])}, "regular Git file")
            self.refuse({**self.right, name: ("100755", self.right[name][1])}, "changed file mode")

    def test_original_records_checked_before_combining(self):
        # A one-byte prose edit preserves the paired facts. Recomputing the
        # pending digest first would silently turn it into a reviewed change.
        for i, label in enumerate(("base", "accumulated", "member")):
            group = [self.base, self.left, self.right]
            group[i] = edit(group[i], EN, b"Keep", b"Peep")
            with self.assertRaisesRegex(ValueError, label + ": stale review"):
                changelog_merge.propose([group[0]], group[1], group[2])
        self.refuse(edit(self.right, EN, b"Next", b"Text"), "member: stale review")
        self.refuse(edit(self.right, ZH, "再补".encode(), "新增".encode()), "member: stale review")
        self.refuse(edit(self.right, RECORD, b'"en":', b'"en":"bad","en":'), "duplicate field")
        rows = json.loads(self.right[RECORD][1])
        for records, error in ((rows + rows[:1], "duplicate review"), (rows[1:], "missing review"),
                               (rows[::-1], "order")):
            self.refuse({**self.right, RECORD: ("100644", json.dumps(records).encode())}, error)
        self.refuse(edit(self.right, RECORD, b"\n[", b" ["), "outside the two pending digests")

    def test_new_digests_cannot_authorize_other_changes(self):
        self.refuse(self.base, "only prepend")
        self.refuse(snapshot(SECOND, old=(OLD[0].replace("Keep", "Drop"), OLD[1])), "only prepend")
        self.refuse(snapshot(SECOND, history=(HISTORY[0].replace("Archived", "Changed"), HISTORY[1])),
                    "outside the two pending digests")
        changed = tuple(s.replace("2025-04-15", "2025-04-16") for s in HISTORY)
        self.refuse(snapshot(SECOND, history=changed), "outside the two pending digests")
        self.refuse(snapshot(OLD, SECOND, old=("", "")), "only prepend")
        self.refuse(snapshot(SECOND, history=("\n## Unreleased\n", "\n## 尚未发布\n")), "exactly one")
        self.refuse(edit(self.right, EN, b"## Unreleased", b"## Pending"), "exactly one")

    def test_pairing_duplicates_and_ambiguous_syntax(self):
        self.refuse(snapshot((SECOND[0], "")), "lists")
        self.refuse(snapshot((SECOND[0], SECOND[1] + THIRD[1])), "lists")
        self.refuse(snapshot((SECOND[0], SECOND[1].replace("12", "13"))), "numbers")
        self.refuse(snapshot((THIRD[0], SECOND[1]), (SECOND[0], THIRD[1])), "mismatched bilingual")
        for duplicate in (snapshot(FIRST), snapshot(OLD), snapshot(SECOND, SECOND),
                          snapshot(("- First `flag`. Wrap here.\n", "- 新翻译 `flag`。\n"))):
            self.refuse(duplicate, "duplicate bullet")
        for addition in ("- missing newline", "  wrap before first\n", "- \n", "- x\n  - nested\n",
                         "- x\n  1. nested\n", "- x\n  > quote\n", "plain prose\n", "* another list\n",
                         "- x\n  <!-- comment -->\n", "- x\n\n  indented\n", "- x\n  ---\n",
                         "- x\u2028- hidden\n"):
            with self.subTest(addition=addition):
                self.refuse(snapshot((addition, addition)), "bullet|wrapped prose|lists")


if __name__ == "__main__":
    unittest.main()
