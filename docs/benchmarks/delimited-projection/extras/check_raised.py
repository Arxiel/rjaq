"""Check the separate field-size control against the default CSV and TSV commands."""
from argparse import ArgumentParser
from pathlib import Path

from jello import argv
from paired import digest, load, order, require, verdict
from rows import FORMATS, QUERIES, output, probes


def check(original, path):
    base, extra = load(original), load(path)
    require(extra["source_manifest"] == digest(original.read_bytes()), "main run")
    require(extra["script"] == digest(Path(__file__).with_name("jello.py").read_bytes()), "field-size script")
    for key in ("machine", "rjaq", "stable_inventory", "cpus", "environment"):
        require(extra[key] == base[key], key)
    samples = iter(extra["probes"])
    matches = 0
    for fmt in FORMATS:
        for side in range(2):
            for query in ("length", QUERIES[side+1]):
                for case, data, values in probes(fmt, side):
                    r = next(samples)
                    answer = output(values, query)
                    require((r["format"], r["side"], r["query"], r["case"]) == (fmt, side, query, case), case)
                    expected = dict(expected=digest(answer), bytes=len(answer))
                    require(r["input_sha256"] == digest(data) and r["expected"] == expected["expected"], case)
                    ok = verdict(expected, dict(r, wall_ns=None, rss_kib=None), False) == "match"
                    require(ok is r["match"] and (ok or case not in ("one", "two", "final")), case)
                    matches += ok
    require(next(samples, None) is None, "extra probe")
    jobs = {}
    for key, spec in base["jobs"].items():
        if key.endswith("/peer/jello"):
            fmt, side, _, route, _, _ = key.split("/")
            query = "length" if route == "columns" else QUERIES[int(side)+1]
            require(spec["args"] == argv(fmt, query, False) and not spec["skip"], key)
            jobs[key] = dict(spec, args=argv(fmt, query))
    require(extra["jobs"] == jobs and len(jobs) == 24, "field-size commands")
    samples = iter(extra["observations"])
    for index in range(-1, 6):
        for key in order(jobs, index):
            row = next(samples)
            require((row["key"], row["round"]) == (key, index), key)
            require(verdict(jobs[key], row, index >= 0) == "match", key)
    require(next(samples, None) is None, "extra sample")
    print(matches, "of", len(extra["probes"]), "probe matches,", len(jobs), "wide-field commands verified")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("extra", type=Path)
    args = parser.parse_args()
    check(args.manifest, args.extra)
