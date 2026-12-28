"""Exercise explicit refreshes in the isolated checkout of tests/ci_checks.py."""

from contextlib import contextmanager
import json
import os
import subprocess
import sys


PAIR = ("README.md", "README.zh-CN.md")
REFRESH = [sys.executable, "scripts/check-readmes.py", "--refresh"]


def refresh_fixture(work, pair=PAIR):
    # Call this only after deliberate edits in a disposable, positive fixture.
    subprocess.run([*REFRESH, *pair], cwd=work, check=True, stdout=subprocess.DEVNULL)


def check_readme_reviews(work, check):
    import readme_demo

    en, zh = (work / name for name in PAIR)
    record = work / "README.i18n.json"

    @contextmanager
    def restore(*paths):
        saved = {p: p.read_bytes() if p.exists() else None for p in paths}
        try:
            yield
        finally:
            for p, text in saved.items():
                if text is None:
                    p.unlink(missing_ok=True)
                else:
                    p.write_bytes(text)

    def reject_refresh(*paths):
        before = record.read_bytes()
        result = subprocess.run([*REFRESH, *paths], cwd=work, capture_output=True)
        assert result.returncode and record.read_bytes() == before, result

    def change(page, old, new):
        text = page.read_text()
        assert old in text, old
        page.write_text(text.replace(old, new, 1))

    def snapshot():
        return record.read_bytes(), record.stat().st_mtime_ns

    original = snapshot()
    check(0, "Benchmark charts are up to date")
    assert snapshot() == original
    for args in [(), PAIR[:1], PAIR[::-1], ("docs/guide.md", "docs/scripting.zh-CN.md"),
                 ("docs/unregistered.md", "docs/unregistered.zh-CN.md"),
                 (*PAIR, "--refresh", *PAIR)]:
        reject_refresh(*args)

    with restore(record):
        record.unlink()
        check(1, "missing review file")
        assert not record.exists()

    with restore(record):
        record.unlink()
        os.mkfifo(record)
        before = record.stat().st_ino
        try:
            result = subprocess.run([*REFRESH, *PAIR], cwd=work, capture_output=True, timeout=30)
            assert result.returncode == 1 and b"expected a regular file" in result.stderr, result
            assert record.is_fifo() and record.stat().st_ino == before
        finally:
            record.unlink(missing_ok=True)

    rows = json.loads(record.read_bytes())
    with restore(record):
        for text, error in [
            ("{", "README.i18n.json"),
            ('[{"en":"a","en":"b"}]', "duplicate field"),
            (json.dumps([dict(rows[0], en=False)] + rows[1:]), "invalid en digest"),
            (json.dumps(rows[1:]), "missing review for section 0 (preamble)"),
            (json.dumps(rows + rows[:1]), "duplicate review"),
            (json.dumps(rows + [dict(rows[0], path=["Extra [1]"])]), "surplus review"),
            (json.dumps([rows[1], rows[0], *rows[2:]]), "order"),
        ]:
            record.write_text(text)
            check(1, error)
            assert record.read_text() == text

    for page, old, new, diagnostic in [
        (en, "<summary>", "<summary>New ", "changed en"),
        (zh, '<img src="docs/rjaq-demo.svg"', '<img title="说明" src="docs/rjaq-demo.svg"', "changed zh-CN"),
        (zh, 'alt="', 'alt="新说明 ', "changed zh-CN"),
    ]:
        with restore(page):
            change(page, old, new)
            check(1, diagnostic)

    with restore(en, zh):
        for page in (en, zh):
            page.write_text("Unreviewed\n" + page.read_text())
        check(1, "section 0 (preamble) changed en, zh-CN")

    # Neither a lookalike attribute nor a print-only source serves narrow screens.
    for old, new in [(' srcset="docs/rjaq-demo-narrow.svg"', ' data-srcset="docs/rjaq-demo-narrow.svg"'),
                     ('media="(max-width: 640px)"', 'media="print and (max-width: 640px)"')]:
        with restore(zh):
            change(zh, old, new)
            reject_refresh(*PAIR)
            check(1, "Missing terminal demo in README.zh-CN.md")

    # The terminal illustration can agree with an incorrect answer in both translations.
    with restore(en, zh, *(work / image for image in readme_demo.IMAGES)):
        _, answer = readme_demo.example(en)
        wrong = "null" if answer != "null" else "false"
        for page in (en, zh):
            change(page, "\n# " + answer, "\n# " + wrong)
        reject_refresh(*PAIR)
        command, output = readme_demo.example(en)
        for image, size in readme_demo.IMAGES.items():
            (work / image).write_text(readme_demo.render(command, output, *size))
        check(1, "changed en, zh-CN")

    # Matching illustrations cannot restore a lost continuation or an actual pipe.
    broken = [("\\\n", ending + "\n") for ending in ("", "\\ ", "\\\\")]
    broken.extend([(" |\n", " '|'\n"), (" |\n", " \\|\n")])
    for old, new in broken:
        with restore(en, zh, *(work / image for image in readme_demo.IMAGES)):
            for page in (en, zh):
                change(page, old, new)
            command, output = readme_demo.example(en)
            for image, size in readme_demo.IMAGES.items():
                (work / image).write_text(readme_demo.render(command, output, *size))
            reject_refresh(*PAIR)
            check(1, "Expected printf followed by a compact rjaq query")

    for old, new, error in [
        ("docs/guide.md)", "docs/missing.md)", "README.md -> docs/missing.md"),
        ("# true", "# false", "commands and examples"),
        ("# true", "# 正确", "commands and examples"),
        ("rjaq --version", "rjaq --help", "commands and examples"),
    ]:
        with restore(en):
            change(en, old, new)
            reject_refresh(*PAIR)
            check(1, error)

    chart = work / "docs/public-benchmarks.zh-CN.svg"
    with restore(chart):
        chart.write_text("out of date")
        reject_refresh(*PAIR)
        check(1, "Regenerate docs/public-benchmarks.zh-CN.svg")

    # Both pairs may need review at once. Check the real CLI and inventory.
    other = ("CONTRIBUTING.md", "CONTRIBUTING.zh-CN.md")
    page, sibling = work / other[1], work / "CONTRIBUTING.i18n.json"

    def trial(pair=None, error=None):
        args = [sys.executable, "scripts/check-readmes.py"]
        if pair:
            args.extend(["--refresh", *pair])
        result = subprocess.run(args, cwd=work, capture_output=True, text=True)
        assert result.returncode == int(error is not None) and (not error or error in result.stderr), result

    with restore(en, page, record, sibling):
        trial(other)
        previous = sibling.read_bytes(), sibling.stat().st_mtime_ns
        en.write_text(en.read_text() + "\nReview this qualification.\n")
        trial(error="README.i18n.json")
        page.write_text(page.read_text() + "\n请复核这一限制。\n")
        with restore(page):
            page.write_text(page.read_text() + "[坏链接](missing.md)\n")
            trial(PAIR, "CONTRIBUTING.zh-CN.md -> missing.md")
            assert record.read_bytes() == original[0]
        trial(PAIR)
        assert (sibling.read_bytes(), sibling.stat().st_mtime_ns) == previous
        updated = snapshot()
        trial(error="CONTRIBUTING.i18n.json")
        trial(other)
        trial()
        assert snapshot() == updated

    with restore(en, zh, record):
        # Reordering the same two sections on both sides preserves structural parity.
        pages = [(en, "## First\n\nRead.\n", "## Second\n\nWrite.\n"),
                 (zh, "## 甲\n\n读取。\n", "## 乙\n\n写入。\n")]
        block = "\n```sh\n# Keep a copy\nprintf ok\n```\n"
        for page, first, second in pages:
            page.write_text(page.read_text() + "\n" + first + second + block)
        refresh_fixture(work)
        with restore(en, zh):
            for page, first, _ in pages:
                change(page, first, "")
            check(1, "surplus review")
        with restore(en):
            change(en, "## First\n", "## Begin\n")
            check(1, "Begin [1]) changed en, English heading path")
        with restore(zh):
            change(zh, "## 甲\n", "## 开始\n")
            check(1, "First [1]) changed zh-CN")
        with restore(zh):
            change(zh, "# Keep a copy", "# 保留副本")
            reject_refresh(*PAIR)
            check(1, "commands and examples")
        for page, first, second in pages:
            change(page, first + second + block, second + block + first)
        check(1, "Second [1]) changed en, zh-CN, order")

    with restore(en, zh, record):
        # These prose controls must survive legitimate changes to the homepage.
        en.write_text(en.read_text() + "\n## One\n\nKeep a copy. It must be local.\n\n"
                      "## One\n\nWrite to the copy.\n\n### Child\n\nCheck the result.\n")
        zh.write_text(zh.read_text() + "\n## 一\n\n保留副本。副本必须保存在本地。\n\n"
                      "## 一\n\n写入副本。\n\n### 子项\n\n检查结果。\n")
        refresh_fixture(work)
        baseline = json.loads(record.read_bytes())
        assert baseline[-3]["path"][-1] == "One [1]"
        assert baseline[-2]["path"][-1] == "One [2]"
        assert baseline[-1]["path"] == baseline[-2]["path"] + ["Child [1]"]
        with restore(zh):
            change(zh, "副本必须保存在本地", "副本不必保存在本地")
            check(1, "One [1]) changed zh-CN")
        change(en, " It must be local.", "")
        change(zh, "检查结果。", "不用检查结果。")
        check(1, "One [1]) changed en")
        check(1, "Child [1]) changed zh-CN")
        refresh_fixture(work)
        once = snapshot()
        after = json.loads(once[0])
        assert [i for i, (a, b) in enumerate(zip(baseline, after)) if a != b] == [len(rows), len(rows) + 2]
        assert baseline[-3]["zh-CN"] == after[-3]["zh-CN"] and baseline[-1]["en"] == after[-1]["en"]
        refresh_fixture(work)
        assert snapshot() == once
        check(0, "Benchmark charts are up to date")
    check(0, "Benchmark charts are up to date")
