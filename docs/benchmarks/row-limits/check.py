"""Recount the archived logical-record controls offline. Optionally compare a separate replay."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
IDENTITIES = HERE.parent / "repeated-counts/survey/identities.json"
ARCHIVE_SHA256 = "647117a945ec2a2e249ba429f16a6b36e60c2e085cbfcdf845d6ec04afc31c46"
ALIASES = {"duckdb-single": "duckdb", "duckdb-eight": "duckdb"}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def unique(items):
    obj = dict(items)
    require(len(items) == len(obj), "duplicate JSON key")
    return obj


def digest(data):
    return sha256(data).hexdigest()


def reference(name, sample):
    # Only two fixtures contain two records. Embedded newlines stay in the quoted field.
    raw = sample["stdin"].encode()
    records = raw.split(b"\n", 1) if name in ("two-valid", "second-over") else [raw]
    output = b""
    for row in records:
        body = row[:-2] if row.endswith(b"\r\n") else row.removesuffix(b"\n")
        if len(body) > 5:
            require(sample["five_byte_result"] is None, name)
            return True, output
        output += body[:1] + b"\n"
    require(output.decode() == sample["five_byte_result"], name)
    return False, output


def classify(row, over, expected):
    # A nonzero status alone cannot establish a particular record-limit policy.
    if row["limit"] is not None or not 0 <= row["exit"] < 126:
        return "execution_failure"
    if over:
        if row["exit"] == 0:
            return "oversize_accepted"
        return "oversize_nonzero_prefix" if row["stdout"] == digest(expected) else "oversize_nonzero_other"
    if row["exit"]:
        return "valid_nonzero"
    if row["stdout"] != digest(expected) or row["stderr_bytes"]:
        return "valid_different"
    return "valid_match"


def summarize(record):
    ids = json.loads(IDENTITIES.read_bytes(), object_pairs_hook=unique)
    require(record["rjaq"] == ids["rjaq"] and record["stable_inventory"] == ids["stable_inventory"],
            "wrong stable build or inventory")
    require(record["source_sha256"] == digest((HERE / "limits_survey.py").read_bytes()), "collector changed")
    commands, source = record["commands"], record["source"]
    expected = {(key, case) for key in commands for case in source
                if key.partition("/")[0] == case.partition("/")[0]}
    require(len(commands) == 34 and len(source) == 28 and len(expected) == 476, "control inventory")
    cpus = record["cpus"]
    require(isinstance(cpus, list) and all(type(n) is int and n >= 0 for n in cpus)
            and len(cpus) == len(set(cpus)) == 2, "expected two available CPUs")
    results = {name: {} for name in commands}
    lengths = {}
    counts = Counter()
    for row in record["observations"]:
        key, case = row["program"], row["sample"]
        label = f"{key} {case}"
        require((key, case) in expected, f"{label}: duplicate or unexpected observation")
        expected.remove((key, case))
        tool = key.split("/")[1]
        require(tool == "rjaq" or ALIASES.get(tool, tool) in ids["tools"], f"{label}: unknown tool")
        raw = (commands[key]["header"] + source[case]["stdin"]).encode()
        require(row["sha256"] == digest(raw), f"{label}: input")
        require(type(row["exit"]) is int, f"{label}: exit")
        for stream in ("stdout", "stderr"):
            n = row[stream + "_bytes"]
            require(type(n) is int and n >= 0 and re.fullmatch("[a-f0-9]{64}", row[stream])
                    and row[stream] != "0" * 64 and (n == 0) == (row[stream] == digest(b""))
                    and lengths.setdefault(row[stream], n) == n, f"{label}: {stream}")
        if row["output"] is not None:
            data = row["output"].encode()
            require(row["stdout"] == digest(data) and len(data) == row["stdout_bytes"], f"{label}: output")
        name = case.split("/")[1]
        result = classify(row, *reference(name, source[case]))
        results[key][name] = result
        counts[result] += 1
    require(not expected, f"missing observations: {sorted(expected)[:1]}")
    return dict(date=record["checked_utc"], archive_sha256=ARCHIVE_SHA256, raw_limit_bytes=5,
                reader_aliases=ALIASES, identities="../repeated-counts/survey/identities.json",
                counts=dict(counts), outcomes=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path, nargs="?", help="new local output of limits_survey.py")
    args = parser.parse_args()
    raw = (HERE / "observations.json").read_bytes()
    require(digest(raw) == ARCHIVE_SHA256, "archive changed")
    archived = json.loads(raw, object_pairs_hook=unique)
    summary = summarize(archived)
    require(summary == json.loads((HERE / "summary.json").read_bytes(), object_pairs_hook=unique),
            "summary differs from observations")
    print("Archived observations:", sum(summary["counts"].values()), summary["counts"])
    if args.replay:
        fresh = json.loads(args.replay.read_bytes(), object_pairs_hook=unique)
        for key in ("commands", "source", "environment"):
            require(fresh[key] == archived[key], f"replay changed {key}")
        require(summarize(fresh)["outcomes"] == summary["outcomes"], "replay classifications changed")
        for a, b in zip(archived["observations"], fresh["observations"]):
            for key in ("program", "sample", "exit", "limit", "stdout", "stdout_bytes", "output"):
                require(a[key] == b[key], f"{a['program']} {a['sample']}: replay changed {key}")
            require(bool(a["stderr_bytes"]) == bool(b["stderr_bytes"]), "replay changed diagnostic presence")
        print("Replay CPUs:", fresh["cpus"])
        print("Replay matches output, status and diagnostic presence. Diagnostic text may vary.")


if __name__ == "__main__":
    main()
