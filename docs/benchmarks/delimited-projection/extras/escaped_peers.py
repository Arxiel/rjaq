"""Check the same quoted CSV and escaped TSV inputs with the retained numeric readers."""
import argparse
from pathlib import Path
import tempfile

from paired import digest, encode, load, order, require, verdict
from spans import escaped


def plan(base, span, raised):
    jobs, bank = {}, {}
    for name, job in base["jobs"].items():
        if "/peer/" not in name or job["skip"]:
            continue
        case = "escaped/" + job["case"]
        if case not in span["inputs"]:
            continue
        fmt, side, size = job["case"].split("/")
        if case not in bank:
            bank[case] = escaped(fmt, int(side), int(size))[0]
        require(digest(bank[case]) == span["inputs"][case]["sha256"], case)
        command = "escaped/" + name
        kind = name.split("/")[3]
        source = span["jobs"][case + "/" + kind + "/after"]
        require((job["expected"], job["bytes"]) == (source["expected"], source["bytes"]), name)
        jobs[command] = dict(job, case=case)
        if name in raised["jobs"]:
            jobs[command + "-raised"] = dict(raised["jobs"][name], case=case)
    return jobs, bank


def acquire(opts, base, jobs, bank):
    from tools import Locked
    import sys
    sys.path.insert(0, str(opts.runner.resolve()))
    from measure import topology
    require(topology(True) == base["machine"], "machine")
    measurements = []
    with tempfile.TemporaryDirectory() as work:
        runner = Locked(opts.root, opts.runner, opts.paths, Path(work))
        for key, value in runner.meta.items():
            if key != "checked_utc":
                require(base[key] == value, key)
        active = set(jobs)
        for index in range(-1, 6):
            for key in order(active, index):
                j = jobs[key]
                raw = bank[j["case"]]
                filename = "data." + j["case"].split("/")[1]
                args = [s.replace("{input}", filename).replace("{polars_root}", str(runner.wheels))
                        for s in j["args"]]
                task = dict(input_sha256=digest(raw), transport=j["transport"], budget=False)
                with tempfile.TemporaryDirectory(dir=work) as wd:
                    folder = Path(wd)
                    (folder / filename).symlink_to("status.jsonl")
                    r = runner.run(task, runner.prefix[j["tool"]] + args, raw, folder,
                                   runner.env.copy(), index >= 0, runner.wait)
                del r["event"]
                measurements.append(dict(key=key, round=index, **r))
                if index == -1 and verdict(j, r, False) != "match":
                    active.remove(key)
            print(index, len(active), "passed preflight,", len(measurements), "observations", flush=True)
        runner.verify()
    return dict(checked_utc=runner.meta["checked_utc"], observations=measurements)


def verify(jobs, samples):
    active = set(jobs)
    dropped = set()
    rows = iter(samples)
    for index in range(-1, 6):
        for key in order(active, index):
            row = next(rows)
            require((row["key"], row["round"]) == (key, index), key)
            if verdict(jobs[key], row, index >= 0) != "match":
                dropped.add(key)
                if index == -1:
                    active.remove(key)
    require(next(rows, None) is None, "extra observation")
    print(len(jobs) - len(dropped), "measured,", len(dropped), "excluded,", len(samples), "observations")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("main", "spans", "raised", "out", "root", "runner", "paths"):
        parser.add_argument("--" + key, type=Path, required=key in ("main", "spans", "raised", "out"))
    parser.add_argument("--acquire", action="store_true")
    opts = parser.parse_args()
    main_file, span_file = opts.main / "manifest.json", opts.spans / "manifest.json"
    files = (main_file, span_file, opts.raised, Path(__file__))
    base = load(main_file)
    jobs, bank = plan(base, load(span_file), load(opts.raised))
    fixed = dict(sha256=[digest(f.read_bytes()) for f in files], jobs=jobs, machine=base["machine"])
    if opts.acquire:
        result = acquire(opts, base, jobs, bank)
        with opts.out.open("xb") as output:
            output.write(encode(dict(**fixed, **result)))
    saved = load(opts.out)
    for key, value in fixed.items():
        require(saved[key] == value, key)
    verify(jobs, saved["observations"])


if __name__ == "__main__":
    main()
