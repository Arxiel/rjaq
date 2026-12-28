"""Replay all three readers on the same wide fields, plus quoted and escaped rows."""
import argparse
from datetime import date, datetime, timezone
from pathlib import Path
import sys
import tempfile

from paired import (REPEATS, SEED, analyze, digest, encode, identity, load, order, require,
                    rows, verdict)
from rows import FORMATS, QUERIES, SIZES, output, rjaq, separator, synthetic


def escaped(fmt, side, size):
    text = "x" * size
    if fmt == "csv":
        value = b'"' + text.encode() + b',""y\r\nz"'
        decoded = text + ',"y\r\nz'
    else:
        value = text.encode() + b"\\ty\\nz"
        decoded = text + "\ty\nz"
    raw = separator(fmt).encode().join((value, b"7") if side else (b"7", value))
    row = [decoded, 7] if side else [7, decoded]
    return raw + b"\r\n", [output([row], q) for q in QUERIES]


def plan(original):
    inputs, jobs, bank = {}, {}, {}
    for variant in ("plain", "escaped"):
        for fmt in FORMATS:
            for side in (0, 1):
                for size in SIZES if variant == "plain" else SIZES[:2]:
                    raw, answers = (synthetic if variant == "plain" else escaped)(fmt, side, size)
                    key = f"{fmt}/{side}/{size}"
                    if variant == "escaped":
                        key = "escaped/" + key
                    bank[key] = raw
                    inputs[key] = dict(file="data." + fmt, size=len(raw), sha256=digest(raw))
                    for query, expected in zip(QUERIES, answers, strict=True):
                        route = "columns" if query == "length" else "full" if query == "." else (
                            "id" if query == QUERIES[side+1] else "large")
                        for tool in ("before", "first", "after"):
                            name = f"{key}/{route}/{tool}"
                            spec = dict(case=key, transport="stdin-file", tool=tool, args=rjaq(fmt, query),
                                        expected=digest(expected), bytes=len(expected), skip=None)
                            jobs[name] = spec
                            if variant == "plain" and tool != "first":
                                require(original["jobs"][name] == spec, name)
    require(all(inputs[k] == v for k, v in original["inputs"].items()), "changed row inputs")
    return inputs, jobs, bank


def acquire(opts, observed, data):
    from measure import hashfile, isolate, run, source_check, topology
    from plan import policy
    for line in (opts.runner / "REPO.sha256").read_text().splitlines():
        sha, rel = line.split("  ")
        require(hashfile(opts.root / rel) == sha, rel)
    sys.path.insert(0, str(opts.root.resolve() / "scripts"))
    from release_bench import wait_bounded
    paths = {k:{n:Path(v).resolve(strict=True) for n, v in spec.items()}
             for k, spec in load(opts.sources).items()}
    require(set(paths) == set(observed["builds"]), "sources")
    source_check(opts.git, paths, observed["builds"])
    require(topology(True) == observed["machine"], "CPU or timer")
    env = policy(8, True, load(opts.runner / "survey/templates.json"))["env"]
    require(env == observed["environment"], "environment")
    opts.out.mkdir(exist_ok=False)
    isolate()
    with (opts.out / "samples.jsonl").open("xb") as sink:
        specs = observed["jobs"]
        for index in range(-1, REPEATS + 1):
            for key in order(specs, index):
                j = specs[key]
                command = [str(paths[j["tool"]]["program"]), *j["args"]]
                task = dict(transport="stdin-file", input_sha256=observed["inputs"][j["case"]]["sha256"],
                            budget=False)
                with tempfile.TemporaryDirectory() as wd:
                    result = run(task, command, data[j["case"]], Path(wd), env.copy(), index >= 0, wait_bounded)
                del result["event"]
                sink.write(encode(dict(key=key, round=index, **result)))
                sink.flush()
                require(verdict(j, result, index >= 0) == "match", key)
            print(index, len(specs), "matched", flush=True)
    source_check(opts.git, paths, observed["builds"])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("runner", "main", "build", "out", "root", "sources", "git"):
        p.add_argument("--" + name, type=Path, required=name in ("runner", "main", "build", "out"))
    p.add_argument("--acquire", action="store_true")
    opts = p.parse_args()
    opts.tiny = False
    sys.path.insert(0, str(opts.runner.resolve()))
    from plan import validate_builds
    base = load(opts.main / "manifest.json")
    builds = dict(before=base["builds"]["before"], first=base["builds"]["after"], after=load(opts.build))
    for role in ("first", "before"):
        validate_builds(dict(before=builds[role], after=builds["after"]), True)
    require(base["mode"] == "formal" and identity(opts) == base["helpers"], "measurement helpers")
    for path in ("paired.py", "rows.py", "layout.py"):
        require(digest(Path(__file__).with_name(path).read_bytes()) == base["scripts"][path], path)
    inputs, specs, bank = plan(base)
    fixed = dict(workload="delimited-spans", builds=builds, inputs=inputs, jobs=specs, seed=SEED,
                 warmup=1, repeats=REPEATS, source_manifest=digest((opts.main / "manifest.json").read_bytes()),
                 script=digest(Path(__file__).read_bytes()), environment=base["environment"], machine=base["machine"])
    if opts.acquire:
        acquire(opts, fixed, bank)
    summary = analyze(opts, specs, rows(opts.out / "samples.jsonl"))
    require(set(summary["stats"]) == set(specs) and not summary["failures"], "missing result or RSS failure")
    fixed["samples.jsonl"] = digest((opts.out / "samples.jsonl").read_bytes())
    fixed["summary.json"] = digest(encode(summary))
    if opts.acquire:
        (opts.out / "summary.json").write_bytes(encode(summary))
        (opts.out / "manifest.json").write_bytes(encode(dict(checked_utc=datetime.now(timezone.utc).date().isoformat(),
                                                         **fixed)))
    stored = load(opts.out / "manifest.json")
    date.fromisoformat(stored.pop("checked_utc"))
    require(encode(stored) == encode(fixed) and
            (opts.out / "summary.json").read_bytes() == encode(summary), "readback")
    print("matched", len(specs), "commands,", len(inputs), "inputs, 3 source builds")


if __name__ == "__main__":
    main()
