"""Replay the fixed long-log cases on a single local Linux executable."""

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import signal
from statistics import median
import subprocess
import tempfile

import compare_builds as paired
from stable_evidence import digest, fingerprint, read_json, record, require


# Reviewed full paired_cases.cases(True) descriptors, including the arguments,
# input and answer fingerprints, record counts, grouping policies and order.
INVENTORY = "7feb2714452686af30804571851118bfb290311fdf708f22efd1c0dffa46a900"
# Bounded 30,000-key control in repeated-counts/final/samples.jsonl.
MAX_SPILL = 865202
MAX_REWRITE = 505200


class CaseError(ValueError):
    """A named failure with a focused local replay command."""


def stamp(path):
    info = path.stat()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def identity(program, sha):
    require(digest(sha) and program.is_file(), "expected a regular file and a SHA-256 digest")
    before = stamp(program)
    require(paired.file_sha(program) == sha and stamp(program) == before, "executable digest mismatch")
    return before


def projection(name):
    return name.startswith(("csv-", "tsv-")) and not name.endswith(("-value", "-full"))


def controls(name):
    if projection(name) and "-2097152-" in name:
        return [name.replace("-2097152-", "-65536-"), name]
    return [name]


def inventory(case, root=None):
    if case is not None and root is not None:
        # Check the complete schedule in memory first. Stop writing fixtures
        # as soon as the selected case and its smaller control are ready.
        selected = inventory(case)
        generated = paired.cases(True, root)
        for expected in selected:
            actual = next((c for c in generated if c.name == expected.name), None)
            require(actual == expected, "focused fixture changed")
        return selected
    cases = list(paired.cases(True, root))
    require(fingerprint([asdict(c) for c in cases]) == INVENTORY, "long-log inventory changed")
    if case is None:
        return cases
    by_name = {c.name: c for c in cases}
    require(case in by_name, "unknown long-log case")
    return [by_name[key] for key in controls(case)]


def repetitions(case):
    return 3 if projection(case.name) else 1


def validate_sample(case, sample, turn):
    fields = {"turn", "exit", "output", "diagnostic", "peak_kib", "wall_ns", "blocks_in", "blocks_out"}
    require(type(sample) is dict and set(sample) == fields, "sample fields")
    paired.same(sample["turn"], turn, "wrong sample order")
    # A historical build may spill on two keys. The checked build must not.
    counters = paired.result(case, sample["exit"], sample["output"], sample["diagnostic"],
                             case.name == "many-deny")
    if case.groups == 2:
        require(counters["spill_bytes"] == 0, "two keys spilled")
    if case.name == "many-allow":
        require(0 < counters["spill_bytes"] <= MAX_SPILL and counters["merge_passes"] <= 3
                and sample["diagnostic"]["merge_write_bytes"] <= MAX_REWRITE, "high-cardinality spill budget")
    require(paired.number(sample["wall_ns"], 1, paired.WALL * 10**9)
            and all(paired.number(sample[k], 0, 2**63 - 1) for k in ("blocks_in", "blocks_out")),
            "invalid time or block count")
    # Only the full and selected-value controls must retain a large result.
    # Reserve the baseline plus space for four buffers at up to double capacity.
    ceiling = 8192
    if case.name.endswith(("-value", "-full")):
        ceiling += 8 * ((case.source["bytes"] + 1023) // 1024)
    require(paired.number(sample["peak_kib"], 1, ceiling - 1), f"expected peak RSS below {ceiling} KiB")


def validate(report, sha, case=None):
    require(type(report) is dict and set(report) == {"schema", "sha256", "case", "rows"}
            and report["schema"] == "long-logs-1" and digest(sha) and report["sha256"] == sha
            and report["case"] == case and type(report["rows"]) is list, "wrong long-log header or scope")
    ordered = inventory(case)
    medians = {}
    for index, expected in enumerate(ordered):
        try:
            require(index < len(report["rows"]), "missing case")
            row = report["rows"][index]
            require(type(row) is dict and type(row.get("samples")) is list, "invalid row")
            samples = row["samples"]
            require(len(samples) == repetitions(expected), "missing or duplicate sample")
            paired.same(row["spec"], asdict(expected), "changed workload")
            for turn, sample in enumerate(samples):
                validate_sample(expected, sample, turn)
            paired.same(row, record(dict(sha256=sha, spec=asdict(expected)), samples), "changed sample record")
            peak = median(s["peak_kib"] for s in samples)
            medians[expected.name] = peak
            baseline = medians[controls(expected.name)[0]]
            require(peak - baseline <= 1024, f"median RSS grew from {baseline} to {peak} KiB")
        except (KeyError, ValueError, TypeError) as error:
            raise CaseError(f"{expected.name}: {error}\n{replay(sha, expected.name)}") from None
    require(len(report["rows"]) == len(ordered), "extra long-log case")


def replay(sha, name=None):
    command = f"python3 scripts/long_logs.py run bazel-bin/rjaq --sha256 {sha} --output NEW_FILE"
    return command if name is None else f"{command} --case {name}"


def run(program, sha, case):
    program = program.absolute()
    original = identity(program, sha)
    rows = []
    with tempfile.TemporaryDirectory(prefix="rjaq-long-") as tmp:
        root = Path(tmp)
        for expected in inventory(case, root):
            samples = []
            try:
                source = root / expected.source["key"]
                initial = stamp(source)
                for turn in range(repetitions(expected)):
                    require(stamp(program) == original, "CLI changed before sampling")
                    sample = paired.measure(program, root, expected, expected.name == "many-deny")
                    require(stamp(program) == original, "CLI changed during sampling")
                    require(stamp(source) == initial, "input changed during sampling")
                    sample = dict(turn=turn, **sample)
                    validate_sample(expected, sample, turn)
                    samples.append(sample)
                require(paired.file_sha(source) == expected.source["sha256"], "input changed")
            except (KeyboardInterrupt, InterruptedError):
                raise InterruptedError(f"{expected.name}: interrupted\n{replay(sha, expected.name)}") from None
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                raise CaseError(f"{expected.name}: {error}\n{replay(sha, expected.name)}") from None
            rows.append(record(dict(sha256=sha, spec=asdict(expected)), samples))
    require(identity(program, sha) == original, "CLI changed during replay")
    return dict(schema="long-logs-1", sha256=sha, case=case, rows=rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    collect = commands.add_parser("run")
    collect.add_argument("program", type=Path)
    collect.add_argument("--output", type=Path, required=True)
    inspect = commands.add_parser("read")
    inspect.add_argument("file", type=Path)
    for command in (collect, inspect):
        command.add_argument("--sha256", required=True)
        command.add_argument("--case")
    args = parser.parse_args(argv)
    try:
        if args.action == "run":
            require(not os.path.lexists(args.output), "choose a new report path")
            report = run(args.program, args.sha256, args.case)
            validate(report, args.sha256, args.case)
            with tempfile.NamedTemporaryFile(dir=args.output.parent) as f:
                f.write((json.dumps(report, allow_nan=False, separators=(",", ":")) + "\n").encode())
                f.flush()
                os.link(f.name, args.output)
        else:
            report = read_json(args.file.read_bytes())
            validate(report, args.sha256, args.case)
    except (ValueError, OSError, TypeError) as exc:
        parser.error(str(exc))
    print("Checked", len(report["rows"]), "long-log cases on", args.sha256)


if __name__ == "__main__":
    def interrupted(signum, frame):
        raise InterruptedError("interrupted long-log replay")

    signal.signal(signal.SIGTERM, interrupted)
    main()
