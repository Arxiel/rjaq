"""Offline measurement and readback for matched workloads. See each report for the pinned inputs."""
import argparse
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import re
from statistics import median
import sys
import tempfile
from layout import KEY, jobs, limits

HERE = Path(__file__).resolve().parent
PAIRS = ("before", "after")
SEED, REPEATS = 617, 5
MAX_NS, MAX_KIB = 120 * 10**9, 4 << 20


def require(test, label):
    if not test:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode() + b"\n"


def unique(fields):
    d = dict(fields)
    require(len(fields) == len(d), "duplicate JSON key")
    return d


def read(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda n: require(False, n))


def load(path):
    return read(path.read_bytes())


def rows(path):
    raw = path.read_bytes()
    require(raw.endswith(b"\n"), f"truncated {path.name}")
    for item in raw[:-1].split(b"\n"):
        yield read(item)


def probes(path):
    m = load(path/"manifest.json")
    for name, sha in m.get("scripts", m.get("files")).items():
        require(digest((HERE/name).read_bytes()) == sha, name)
    bank = {}
    for row in rows(path/"probes.jsonl"):
        key = (row["field"], row["name"], row["case"]) if "field" in row else (row["program"],row["sample"])
        require(key not in bank, str(key))
        bank[key] = row
    return m, bank


def catalog(options):
    bank, inputs, specs = {}, {}, {}
    def add(key, name, tool, args, expected, *, raw=None, public=None, fmt="jsonl", skip=None):
        record = public or dict(file="data."+fmt, size=len(raw), sha256=digest(raw))
        if raw is not None:
            bank[key] = raw
        require(inputs.setdefault(key, record) == record and key+"/"+name not in specs, key)
        mode = "file" if any("{input}" in v for v in args) else "stdin-file"
        specs[key+"/"+name] = dict(case=key, transport=mode, tool=tool, args=args, expected=digest(expected),
                                    bytes=len(expected), skip=skip)
    jobs(*probes(options.probes), options.tiny, add)
    return inputs, specs, bank


def order(keys, round_):
    result = sorted(keys)
    random.Random(SEED + round_).shuffle(result)
    return result


def verdict(job, r, timed):
    require(type(r["exit"]) is int and r["limit"] in (None,"rss","timeout"), "exit or limit")
    for stream in ("stdout","stderr"):
        n = r[stream+"_bytes"]
        require(type(n) is int and 0 <= n <= (1 << 30) and re.fullmatch("[a-f0-9]{64}", r[stream])
                and (n == 0) == (r[stream] == digest(b"")), stream)
    ns, peak = r["wall_ns"], r["rss_kib"]
    if timed:
        require(type(ns) is int and ns > 0, "wall time")
        require((type(peak) is int and peak > 0) or (peak is None and r["limit"]), "peak RSS")
        require(ns <= MAX_NS or r["limit"] == "timeout", "wall ceiling")
        require(not peak or peak <= MAX_KIB or r["limit"] == "rss", "RSS ceiling")
    else:
        require(ns is None and peak is None, "untimed")
    if r["limit"]:
        return r["limit"]
    if r["exit"]:
        return "nonzero"
    if r["stderr_bytes"]:
        return "diagnostic"
    if r["stdout"] != job["expected"] or r["stdout_bytes"] != job["bytes"]:
        return "answer"
    return "match"


def analyze(opts, specs, observations):
    raw = iter(observations)
    dropped = {k:j["skip"] for k,j in specs.items() if j["skip"]}
    active = set(specs) - set(dropped)
    samples, errors = {}, []
    for index in range(-1, 0 if opts.tiny else REPEATS+1):
        for k in order(active, index):
            row = next(raw, None)
            require(row and row["key"] == k and type(row["round"]) is int and row["round"] == index,
                    f"missing or misplaced {index} {k}")
            status = verdict(specs[k], row, index >= 0)
            if status != "match":
                dropped.setdefault(k, status)
                if specs[k]["tool"] in PAIRS or specs[k]["tool"] == "rjaq":
                    errors.append(k)
            if index >= 0:
                samples.setdefault(k, []).append(row)
        if index == -1:
            active -= set(dropped)
    require(next(raw, None) is None, "extra observations")
    stats = {}
    for k, values in samples.items():
        if k in dropped:
            continue
        measured = values[1:]
        require(len(measured) == REPEATS, k)
        stats[k] = dict(median_ns=median(r["wall_ns"] for r in measured),
                        median_rss_kib=median(r["rss_kib"] for r in measured),
                        max_rss_kib=max(r["rss_kib"] for r in values))
    if not opts.tiny:
        limits(stats, errors)
    return dict(stats=stats, excluded=dropped, failures=sorted(set(errors)))


def identity(opts):
    return {str(p): digest((opts.runner/p).read_bytes()) for p in
            ("measure.py", "plan.py", "REPO.sha256", "survey/templates.json", "survey/identities.json")}


def setup(opts, descriptions, specs):
    return dict(workload=KEY, builds=load(HERE/"builds.json"), inputs=descriptions, jobs=specs,
                mode="smoke" if opts.tiny else "formal", seed=SEED, warmup=int(not opts.tiny),
                repeats=0 if opts.tiny else REPEATS, wall_ns=MAX_NS, rss_kib=MAX_KIB, network="disabled",
                scripts={p.name:digest(p.read_bytes()) for p in sorted(HERE.glob("*.py"))},
                helpers=identity(opts), applicability={n:digest((opts.probes/n).read_bytes())
                                                       for n in ("manifest.json","probes.jsonl")})


def verify(opts, fixed, specs):
    m = load(opts.out/"manifest.json")
    for key, value in fixed.items():
        require(encode(m.get(key)) == encode(value), key)
    date.fromisoformat(m["checked_utc"])
    details = m["machine"]
    ids, cpus = details["topology"], details["cpus"]
    require(cpus == sorted(set(cpus)) and len(cpus) == len(set(map(tuple, ids))) == len(ids)
            and (1 <= len(cpus) <= 8 if opts.tiny else len(cpus) == 8), "topology")
    expected = load(opts.probes/"manifest.json")
    for key in ("stable_inventory", "rjaq"):
        require(m[key] == expected[key], key)
    for file in ("samples.jsonl","summary.json"):
        require(m[file] == digest((opts.out/file).read_bytes()), file)
    result = analyze(opts, specs, rows(opts.out/"samples.jsonl"))
    require(encode(result) == (opts.out/"summary.json").read_bytes(), "summary")
    require(not result["failures"], str(result["failures"]))
    print(m["mode"], len(specs), "jobs,", len(result["stats"]), "measured,",
          len(result["excluded"]), "excluded, both source builds passed")


def acquire(opts, fixed, specs, bank):
    if not __debug__:
        raise RuntimeError("use Python without optimization")
    from tools import Locked
    sys.path.insert(0, str(opts.runner.resolve()))
    from measure import hashfile, source_check, topology
    from plan import validate_builds
    for l in (opts.runner/"REPO.sha256").read_text().splitlines():
        sha, rel = l.split("  ")
        require(hashfile(opts.root/rel) == sha, "unexpected helper " + rel)
    machine = topology(not opts.tiny)
    builds = fixed["builds"]
    paths = {role:{k:Path(v).resolve(strict=True) for k,v in vals.items()}
             for role,vals in load(opts.sources).items()}
    validate_builds(builds, True)
    source_check(opts.git, paths, builds)
    for key,desc in fixed["inputs"].items():
        if key not in bank:
            raw = (opts.public/desc["file"]).read_bytes()
            require(len(raw) == desc["size"] and digest(raw) == desc["sha256"]
                    and raw.count(b"\n") + int(not raw.endswith(b"\n")) == desc["records"], key)
            bank[key] = raw
    opts.out.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory() as work, (opts.out/"samples.jsonl").open("xb") as sink:
        runner = Locked(opts.root.resolve(),opts.runner.resolve(),opts.paths,Path(work))
        runner.prefix.update({key:[str(v["program"])] for key,v in paths.items()})
        m = dict(**fixed, **runner.meta, machine=machine)
        active = {k for k,j in specs.items() if not j["skip"]}
        for index in range(-1, 0 if opts.tiny else REPEATS+1):
            dropped = []
            for k in order(active, index):
                j = specs[k]
                desc = fixed["inputs"][j["case"]]
                args = [s.replace("{input}",desc["file"]).replace("{polars_root}",str(runner.wheels)) for s in j["args"]]
                with tempfile.TemporaryDirectory(dir=work) as wd:
                    folder = Path(wd)
                    (folder/desc["file"]).symlink_to("status.jsonl")
                    task = dict(input_sha256=desc["sha256"],transport=j["transport"],budget=False)
                    r = runner.run(task,runner.prefix[j["tool"]]+args,bank[j["case"]],folder,
                                   runner.env.copy(),index >= 0,runner.wait)
                del r["event"]
                sink.write(encode(dict(key=k,round=index,**r)))
                sink.flush()
                if verdict(j, r, index >= 0) != "match":
                    dropped.append(k)
            if index == -1:
                active -= set(dropped)
            print(index, len(active), "active,", len(dropped), "mismatches", flush=True)
        runner.verify()
    source_check(opts.git, paths, builds)
    result = analyze(opts, specs, rows(opts.out/"samples.jsonl"))
    (opts.out/"summary.json").write_bytes(encode(result))
    for key in ("samples.jsonl", "summary.json"):
        m[key] = hashfile(opts.out/key)
    (opts.out/"manifest.json").write_bytes(encode(m))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("runner","probes","out","root","git","paths","sources","public"):
        parser.add_argument("--"+key, type=Path, required=key in ("runner","probes","out"))
    parser.add_argument("--tiny", action="store_true", help="untimed smoke test")
    parser.add_argument("--acquire", action="store_true", help="run the reviewed tools and both source binaries")
    opts = parser.parse_args()
    inputs, specs, bank = catalog(opts)
    fixed = setup(opts, inputs, specs)
    if opts.acquire:
        acquire(opts, fixed, specs, bank)
    verify(opts, fixed, specs)


if __name__ == "__main__":
    main()
