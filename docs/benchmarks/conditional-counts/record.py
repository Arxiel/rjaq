"""Run #479 with reviewed programs only. No downloads, builds or release operations."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
import tempfile

from cases import ANSWER, CASES, HERE, PUBLIC, QUERY, SKIP, make_plan, output
from measure import hashfile, isolate, run, source_check, topology
from plan import MEASURED, ROLES, RSS, SEED, WALL, analyze, encode, load, outcome, parse, require, rounds, sha

PINS = {
    "docs/benchmarks/stable.json": "32e3e2a10f3ef2018daea1424911d658a931d4f4eeafd5d4d9ec1335ecaa608a",
    "docs/benchmarks/stable-tools.json": "489839584b5315c78ac089c1725896773e4104f76b0af24f0be8585e6eceb6b9",
    "scripts/stable_evidence.py": "3f8857f0fdf22dc97506b2cda31c4362c6206156891a2530cf118663baf33143",
    "scripts/stable_trials.py": "b12205ebdaeec3899ed5fa4671cd75205113cb97b0d065cacdc28a2dd689564d",
    "scripts/release_bench.py": "6010d125de90e802910cbd9843596bd1a4b58fa490c3001b0d0e25aee49fa406",
    "docs/benchmarks/repeated-counts/plan.py": "92724b9a1e4cc8d67a71eceab7e0ab008d37b1ff604d29990473a9d125e9f50a",
    "docs/benchmarks/repeated-counts/measure.py": "ec436aee95ed1bd34d22c74ce71d244823b8a3a4d92d979a6e804e1450802a55",
}


def prepare(root, paths, builds):
    for name, digest in PINS.items():
        require(hashfile(root / name) == digest, name)
    sys.path.insert(0, str(root / "scripts"))
    from stable_evidence import WORKLOADS, check_inventory, check_programs
    tools = load(root / "docs/benchmarks/stable-tools.json")
    header = load(root / "docs/benchmarks/stable.json")
    tools["rjaq"] = header["rjaq"]
    require(len(tools) == 31 and header["channel"] == "stable", "stable channel")
    check_inventory(root, header, tools)
    w = WORKLOADS["swe-outcomes"]
    require((w["sha256"], w["bytes"], w["records"]) == PUBLIC and w["output"] == ANSWER[0]
            and w["args"] == ["-c", "-s", QUERY], "public workload")
    for alias, tool in (("tq-raised", "tq"), ("duckdb-single", "duckdb"), ("duckdb-eight", "duckdb")):
        paths.setdefault(alias, paths[tool])
    check_programs(tools, {k: v for k, v in paths.items() if k not in ROLES})
    source_check(root, paths, builds)
    return dict(tools, **builds)


def sample(spec, cmd, source, wd, index):
    from stable_trials import trial
    record = trial(cmd, source, spec["transport"], wd, index)
    require(hashfile(source) == spec["input_sha256"], "modified input")
    limit = "timeout" if record["timeout"] else "rss" if record["memory_limit"] else None
    error = wd / "stderr"
    event = None
    if spec["budget"] and 0 < error.stat().st_size < 4096:
        text = error.read_bytes()
        try:
            obj = parse(text)
            if encode(obj) + b"\n" == text and str(wd).encode() not in text:
                event = obj
        except (ValueError, UnicodeError):
            pass
    return dict(exit=record["exit"], limit=limit, wall_ns=record["wall_ns"], rss_kib=record["peak_kib"],
                stdout=record["stdout"], stderr=record["stderr"], event=event,
                stdout_bytes=(wd / "stdout").stat().st_size, stderr_bytes=error.stat().st_size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="trusted checkout of the measured revision")
    parser.add_argument("--paths", type=Path, required=True, help="private map of executable and runtime files")
    parser.add_argument("--traces", type=Path, required=True, help="verified public traces.jsonl")
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    parser.add_argument("--formal", action="store_true", help="one warm-up plus five rounds, otherwise controls only")
    args = parser.parse_args()
    root, out = args.root.resolve(), args.out
    host = topology(False)
    require(not args.formal or len(host["cpus"]) in (1, 8), "one or eight distinct physical cores")
    isolate()
    paths = {k: {a: Path(b).resolve(strict=True) for a, b in f.items()} for k, f in load(args.paths).items()}
    builds = load(HERE / "builds.json")
    tools = prepare(root, paths, builds)
    from release_bench import wait_bounded
    from stable_trials import check_version, environment, polars_root, prefix
    plan, data, expected = make_plan(tools)
    require(hashfile(args.traces) == PUBLIC[0], "wrong public fixture")
    data["public"] = args.traces.read_bytes()
    jobs = plan["jobs"]
    out.mkdir(parents=True, exist_ok=False)
    (out / "plan.json").write_bytes(encode(plan) + b"\n")
    manifest = dict(date=datetime.now(timezone.utc).date().isoformat(), host=host, helpers=PINS,
                    local={k: hashfile(HERE / k) for k in ("record.py", "cases.py", "builds.json", "extra.json")},
                    formal=args.formal, runs=MEASURED if args.formal else 0, seed=SEED, warmup=int(args.formal),
                    limits=dict(seconds=WALL, rss_kib=RSS, file_bytes=1 << 30), transport="regular files",
                    network="disabled", concurrency=1, plan=hashfile(out / "plan.json"))
    (out / "manifest.json").write_bytes(encode(manifest) + b"\n")
    failed, rows = [], []
    with tempfile.TemporaryDirectory() as temp, (out / "probes.jsonl").open("xb") as probes, \
            (out / "samples.jsonl").open("xb") as raw:
        work = Path(temp)
        check_version(paths["rjaq"]["program"], tools["rjaq"]["version"], work)
        exe = {k: prefix(k, tools[k], p, work) for k, p in paths.items()}
        runtime = polars_root(paths["polars"], work)
        for case in CASES:
            (work / case).write_bytes(data[case])
            (work / case).chmod(0o400)

        def command(name, spec):
            return exe[name] + [v.replace("{input}", "status.jsonl").replace("{polars_root}", str(runtime))
                                for v in spec["args"]]

        # Non-Boolean data and malformed records characterize scope. They do not license general equivalence.
        for name, profile in plan["profiles"].items():
            checks = ["boolean", "escaped", "missing", "truthy", "late"]
            if name in ("zq", "jsift"):
                checks.extend(CASES)
            for case in checks:
                with tempfile.TemporaryDirectory(dir=work) as tempdir:
                    wd = Path(tempdir)
                    spec = dict(profile, budget=None, input_sha256=plan["inputs"][case][0])
                    result = run(spec, command(name, spec), data[case], wd, environment(wd), False, wait_bounded)
                    answer = output(name, expected[case])
                    match = (not result["exit"] and not result["limit"] and not result["stderr_bytes"]
                             and (result["stdout"], result["stdout_bytes"]) == (sha(answer), len(answer)))
                    if name not in SKIP and case == "boolean" and not match:
                        failed.append(name)
                    row = dict(tool=name, case=case, match=None if case == "late" else match, **result)
                    probes.write(encode(row) + b"\n")
                    probes.flush()

        for key, index, pos in rounds(jobs, args.formal):
            spec = jobs[key]
            if index >= 0:
                require(not failed, f"preflight failed at {failed}, partial records retained")
                if not args.formal:
                    break
            with tempfile.TemporaryDirectory(dir=work) as tempdir:
                wd = Path(tempdir)
                cmd = command(spec["tool"], spec)
                if index < 0:
                    result = run(spec, cmd, data[spec["case"]], wd, environment(wd), False, wait_bounded)
                else:
                    source = wd / "status.jsonl"
                    os.link(work / spec["case"], source)
                    result = sample(spec, cmd, source, wd, index)
            row = dict(job=key, round=index, position=pos, **result)
            rows.append(row)
            raw.write(encode(row) + b"\n")
            raw.flush()
            verdict = outcome(spec, row)
            if verdict != "ok":
                print(key, index, verdict, flush=True)
                if spec["control"]:
                    failed.append(key)
    prepare(root, paths, builds)
    if not args.formal:
        jobs = {k: s for k, s in jobs.items() if s["control"]}
    summary = analyze(jobs, rows, args.formal)
    (out / "summary.json").write_bytes(encode(summary) + b"\n")
    manifest.update({k: hashfile(out / k) for k in ("samples.jsonl", "probes.jsonl", "summary.json")})
    (out / "manifest.json").write_bytes(encode(manifest) + b"\n")
    require(not summary["invalid"], "source or release failure, all rows retained")
    print(len(jobs), "jobs,", len(rows), "observations")


if __name__ == "__main__":
    main()
