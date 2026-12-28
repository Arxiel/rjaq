"""Verify one complete archived or newly recorded run using the reviewed source checkout. No subprocesses."""
import argparse
from datetime import date
from pathlib import Path
import re

from cases import CASES, HERE, SKIP, make_plan, output
from plan import MEASURED, ROLES, RSS, SEED, WALL, analyze, encode, load, parse, require, sha
from record import PINS, hashfile


def same(a, b, name):
    require(encode(a) == encode(b), name)


def check_probes(plan, expected, probes):
    # Keep the same denominator even when a command returned no output or failed to parse.
    order = [(name, case) for name in plan["profiles"]
             for case in ("boolean", "escaped", "missing", "truthy", "late",
                          *(CASES if name in ("zq", "jsift") else ()))]
    for (name, case), row in zip(order, probes, strict=True):
        require((row["tool"], row["case"]) == (name, case), "probe order")
        require(set(row) == {"tool", "case", "match", "exit", "limit", "wall_ns", "rss_kib",
                             "stdout", "stderr", "stdout_bytes", "stderr_bytes", "event"}, name)
        require(row["wall_ns"] is row["rss_kib"] is row["event"] is None
                and type(row["exit"]) is int and row["limit"] in (None, "rss", "timeout"), name)
        for stream in ("stdout", "stderr"):
            size, digest = row[stream + "_bytes"], row[stream]
            require(type(size) is int and size >= 0 and re.fullmatch("[a-f0-9]{64}", digest)
                    and (size == 0) == (digest == sha(b"")), name)
        if case == "late":
            require(row["match"] is None, name)
            if name in ("rjaq", *ROLES):
                require(row["exit"] == 5 and row["stdout_bytes"] == 0 and row["stderr_bytes"] > 0
                        and row["limit"] is None, name)
            continue
        answer = output(name, expected[case])
        match = (not row["exit"] and not row["limit"] and not row["stderr_bytes"]
                 and (row["stdout"], row["stdout_bytes"]) == (sha(answer), len(answer)))
        require(row["match"] is match, f"{name}/{case} match")
        if name not in SKIP and (case == "boolean" or name in ("rjaq", *ROLES)):
            require(match, f"{name}/{case} required probe")


def check_accounting(plan, rows):
    # The generic reader verifies digests, counts, exit codes and budgets.
    # Also check this query's error precedence and state on every round.
    stats = {}
    for row in rows:
        job = row["job"]
        spec, event = plan["jobs"][job], row["event"]
        if not spec["budget"]:
            continue
        if spec["error"]:
            category = {"invalid_input": "input", "spill_io_error": "io"}.get(spec["error"], "evaluation")
            fields = {"kind", "status", "file", "category", "message", "code"}
            if category == "input":
                fields.update(("line", "byte"))
            require(set(event) == fields and event["category"] == category and event["file"] == "<stdin>"
                    and isinstance(event["message"], str) and event["message"], f"{job} diagnostic")
            if category == "input":
                same([event["line"], event["byte"]], [spec["input_rows"], 12], "bad final record")
            continue
        same(event, stats.setdefault(job, event), f"{job} changed group counters")
        require(event["peak_accumulator_bytes"] > 0 and event["peak_output_bytes"] > 0
                and event["peak_group_rows"] == 0, f"{job} missing count state")
        if not spec["spill"]:
            require(all(event[k] == 0 for k in ("merge_passes", "spill_bytes", "merge_write_bytes")),
                    f"{job} unexpected temporary writes")
        # The earlier build encodes each sorted payload. The new one carries counts.
        encoded = event["input_rows"] if spec["spill"] and spec["tool"] == "before" else 0
        require((event["peak_merge_bytes"] > 0) is spec["spill"]
                and (event["merge_write_bytes"] > 0) == (event["merge_passes"] > 1)
                and event["encoded_rows"] == encoded
                and event["encoded_rows"] <= event["payload_buffers"]
                <= event["encoded_rows"] * event["merge_passes"], f"{job} inconsistent spill")


def audit(root, archive):
    manifest = load(archive / "manifest.json")
    require(set(manifest) == {"date", "host", "helpers", "local", "formal", "runs", "seed", "warmup",
                              "limits", "transport", "network", "concurrency", "plan",
                              "samples.jsonl", "probes.jsonl", "summary.json"}
            and manifest["transport"] == "regular files", "run metadata")
    same(manifest["helpers"], PINS, "source pin list")
    for path, digest in PINS.items():
        require(hashfile(root / path) == digest, f"{path}: use the reviewed source checkout")
    local = ("record.py", "cases.py", "builds.json", "extra.json")
    same(manifest["local"], {name: hashfile(HERE / name) for name in local}, "workload files")
    require(manifest["formal"] is True and manifest["network"] == "disabled"
            and date.fromisoformat(manifest["date"]) >= date(2026, 12, 28), "formal run")
    same([manifest[k] for k in ("concurrency", "warmup", "runs", "seed")],
         [1, 1, MEASURED, SEED], "sampling policy")
    same(manifest["limits"], dict(seconds=WALL, rss_kib=RSS, file_bytes=1 << 30), "limits")
    host = manifest["host"]
    require(set(host) == {"system", "machine", "kernel", "cpu", "cpus", "topology", "python", "timer"}
            and host["system"] == "Linux" and host["machine"] == "x86_64"
            and all(isinstance(host[k], str) and host[k] for k in ("kernel", "cpu", "python"))
            and re.fullmatch("[0-9a-f]{64}", host["timer"]), "measurement host")
    cpus, topology = host["cpus"], host["topology"]
    require(len(cpus) in (1, 8) and cpus == sorted(set(cpus))
            and all(type(c) is int and c >= 0 for c in cpus)
            and all(len(p) == 2 and all(type(x) is int for x in p) for p in topology)
            and len(cpus) == len(topology) == len(set(map(tuple, topology))), "CPU set")
    tools = load(root / "docs/benchmarks/stable-tools.json")
    date_checked = load(HERE / "survey.json")
    require(date_checked["tools"].keys() == tools.keys(), "survey roster")
    for name, entry in date_checked["tools"].items():
        require(entry["sha256"] == tools[name]["sha256"] and entry["observed"] == date_checked["date"], name)
    release = load(root / "docs/benchmarks/stable.json")
    plan, _, expected = make_plan(dict(tools, rjaq=release["rjaq"], **load(HERE / "builds.json")))
    # An unchanged plan or identical controls can be shared by two CPU configurations.
    paths = {}
    for name in ("plan.json", "probes.jsonl", "samples.jsonl", "summary.json"):
        path = archive / name
        if name in ("plan.json", "probes.jsonl") and not path.exists():
            path = archive.parent / name
        require(hashfile(path) == manifest["plan" if name == "plan.json" else name], name)
        paths[name] = path
    same(load(paths["plan.json"]), plan, "commands, input and result identities")

    def records(name):
        data = paths[name].read_bytes()
        require(data.endswith(b"\n") and b"\r" not in data, f"{name}: LF-terminated JSONL required")
        return [parse(line) for line in data[:-1].split(b"\n")]

    probes, rows = records("probes.jsonl"), records("samples.jsonl")
    check_probes(plan, expected, probes)
    result = analyze(plan["jobs"], rows, True)
    same(load(paths["summary.json"]), result, "medians, diagnostics and exclusions")
    require(not result["invalid"], "invalid required results")
    check_accounting(plan, rows)
    return manifest, result, rows, probes


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--root", type=Path, default=HERE.parents[2])
    opts = p.parse_args()
    meta, stats, runs, checks = audit(opts.root, opts.directory)
    print("CPUs", meta["host"]["cpus"], len(checks), "probes,", len(runs), "observations")
    for name, job in stats["jobs"].items():
        if job["failures"]:
            print("excluded", name, job["failures"])
