"""Independent negative controls for the silent multi-file replay driver.

This module deliberately mutates an observed snapshot after the real CLI
invocation. It must reject each mutation through silent_edits.check_case while
leaving the explicit expected map untouched.
"""

import argparse
from pathlib import Path
import subprocess
import tempfile

import silent_edits


ORIGINAL = {"a.json": b"1\\n", "b.json": b"2\\n", "c.json": b"3\\n"}
MUTATION_CASES = (
    "normal-0/in-place/plain",
    "halt-1/both/json",
    "halt-4/output/json",
)


def snapshot(root):
    files = {}
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        if path.is_symlink() or not path.is_file():
            raise AssertionError(f"unexpected non-file entry: {name}")
        files[name] = path.read_bytes()
    return files


def invoke(program, case):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, data in (*ORIGINAL.items(), ("keep.json", silent_edits.KEEP)):
            (root / name).write_bytes(data)
        result = subprocess.run([program, *case.args], cwd=root, input=b"",
                                capture_output=True, timeout=10)
        files = snapshot(root)
        return result, files


def reject(case, side, status, stdout, stderr, files, label, mutate):
    expected = dict(silent_edits.CASES[case].files)
    observed = dict(files)
    mutate(observed)
    try:
        silent_edits.check_case(case, side, status, stdout, stderr, observed)
    except AssertionError as error:
        if dict(silent_edits.CASES[case].files) != expected:
            raise AssertionError(f"{case} ({side}) {label}: expected map was mutated") from error
        return
    raise AssertionError(f"{case} ({side}) accepted mutation: {label}")


def mutations(case):
    return [
        ("rollback first edit", lambda files: files.__setitem__("a.json", b"1\\n")),
        ("leaked halted output", lambda files: files.__setitem__("b.json", b"22\\n")),
        ("changed third file", lambda files: files.__setitem__("c.json", b"changed\\n")),
        ("wrong destination", lambda files: files.__setitem__("keep.json", b"wrong\\n")),
        ("extra staging file", lambda files: files.__setitem__("rjaq.stage", b"unexpected\\n")),
        ("missing third file", lambda files: files.pop("c.json", None)),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path, nargs="?")
    args = parser.parse_args()
    programs = [("before", args.before.resolve())]
    if args.after:
        programs.append(("after", args.after.resolve()))
    count = 0
    for side, program in programs:
        for case, spec in silent_edits.CASES.items():
            result, files = invoke(program, spec)
            silent_edits.check_case(case, side, result.returncode,
                                    result.stdout, result.stderr, files)
            if case in MUTATION_CASES:
                for label, mutate in mutations(case):
                    reject(case, side, result.returncode, result.stdout,
                           result.stderr, files, label, mutate)
                    count += 1
    print(f"Passed {len(silent_edits.CASES)} positive cases and {count} negative controls.")


if __name__ == "__main__":
    main()
