"""Read-only applicability checks. No formal timings or public prompt data."""
from lengths import FIELDS, PROBES, commands, digest, expected, line, shape
from datetime import datetime, timezone
from pathlib import Path
import argparse
import json
import os
import sys
import tempfile


def read(path):
    return json.loads(path.read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "runner", "paths", "out"):
        parser.add_argument("--"+name, type=Path, required=True)
    opts = parser.parse_args()
    root = opts.root.resolve()
    archive = opts.runner.resolve()
    sys.path.insert(0, str(archive))
    from measure import hashfile, isolate, run
    from plan import policy
    sys.path.insert(0, str(root/"scripts"))
    from stable_trials import prefix, polars_root, check_version
    from stable_evidence import check_inventory, check_programs, CLI
    from release_bench import wait_bounded
    ids = read(archive/"survey/identities.json")
    now = datetime.now(timezone.utc).date().isoformat()
    registry = root/"docs/benchmarks/stable-tools.json"
    assert hashfile(registry) == ids["stable_inventory"]
    stable = ids["rjaq"]["rjaq"]
    tools = dict(read(registry), rjaq=stable)
    check_inventory(root, dict(ids["rjaq"], date=now, formula_sha256=ids["formula_sha256"]), tools)
    paths = {k: {n: Path(p).resolve(strict=True) for n,p in v.items()} for k,v in read(opts.paths).items()}
    for name in ("duckdb-single", "duckdb-eight", "tq-raised"):
        paths[name] = paths[name.split("-")[0]]
    check_programs(tools, paths)
    opts.out.mkdir(exist_ok=False)
    cpus = sorted(os.sched_getaffinity(0))
    settings = policy(len(cpus), False, read(archive/"survey/templates.json"))
    plans = {field: [{"name": name, "tool": tool, "args": args, "transport": mode, "policy": reason}
                     for name,tool,args,mode,reason in commands(tools, CLI, field)] for field in FIELDS}
    data = {field: {key: shape(field, key) for key in PROBES} for field in FIELDS}
    inputs = {field: {key: {"sha256":digest(raw),"bytes":len(raw),"count":n,"valid":valid}
                       for key,(raw,n,valid) in rows.items()} for field,rows in data.items()}
    manifest = dict(checked_utc=now, stable_inventory=ids["stable_inventory"],
                    rjaq=ids["rjaq"], cpus=cpus, environment=settings["env"],
                    plans=plans, inputs=inputs,
                    files={k:hashfile(Path(__file__).parent/k) for k in ("probe.py", "lengths.py")})
    (opts.out/"manifest.json").write_bytes(line(manifest))
    isolate()
    with tempfile.TemporaryDirectory() as tmp, (opts.out/"probes.jsonl").open('xb') as log:
        folder = Path(tmp)
        check_version(paths["rjaq"]["program"], stable["version"], folder)
        prefixes = {k:prefix(k, v, paths[k], folder) for k,v in tools.items()}
        wheels = polars_root(paths["polars"], folder)
        for field, jobs in plans.items():
            for job in jobs:
                name,tool = job["name"],job["tool"]
                argv = [*prefixes[tool],*(arg.replace("{input}","status.jsonl")
                        .replace("{polars_root}",str(wheels)) for arg in job["args"])]
                for key, (raw, n, valid) in data[field].items():
                    case = dict(job, input_sha256=digest(raw), budget=False)
                    with tempfile.TemporaryDirectory(dir=tmp) as path:
                        result = run(case, argv, raw, Path(path), dict(settings["env"]), False, wait_bounded)
                    e = None if not valid or key=="boolean" else digest(expected(tool,n))
                    ok = (not result["limit"] and (result["exit"] == 0 and result["stdout"] == e and
                          result["stderr_bytes"] == 0 if e else result["exit"] > 0 and
                          not result["stdout_bytes"] and result["stderr_bytes"]>0))
                    entry = dict(field=field, name=name, case=key, expected=e, match=ok,
                                 **{k:v for k,v in result.items() if k not in ("event","wall_ns","rss_kib")})
                    log.write(line(entry))
                print(field,name,flush=True)
                log.flush()
        check_programs(tools, paths)


if __name__ == "__main__":
    main()
