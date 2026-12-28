"""Build the #270 workload plan and verify raw evidence offline. No program execution."""
from collections import Counter
from datetime import date
from hashlib import sha256
from pathlib import Path
from statistics import median
import json
import random
import re
import sys

HERE = Path(__file__).resolve().parent
SURVEY = HERE / "survey"
LOCK = "f41093f9be395ccbf9629589e97f3336bc7c17e2fdc3dfedd70d40fad353b9e5"
SEED, MEASURED, WALL, RSS = 617, 5, 120, 4 << 20
ROLES = ("before", "after")
STATUS = "group_by(.status) | map(length)"
INTS = "group_by(.) | map(length)"
NESTED = "group_by(.status) | map(group_by(.part) | map(length))"


def require(ok, where):
    if not ok:
        raise ValueError(where)


def sha(data):
    return sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def signature(obj):
    return sha(json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode())


def unique(fields):
    out = dict(fields)
    require(len(out) == len(fields), "duplicate JSON key")
    return out


def parse(data):
    def invalid(value):
        raise ValueError(f"non-JSON number {value}")
    return json.loads(data.decode(), object_pairs_hook=unique, parse_constant=invalid)


def load(path):
    return parse(path.read_bytes())


def survey():
    index = (SURVEY / "SHA256SUMS").read_bytes()
    require(sha(index) == LOCK, "survey lock changed")
    for line in index.decode().splitlines():
        digest, name = line.split("  ")
        require(sha((SURVEY / name).read_bytes()) == digest, f"survey file changed: {name}")
    sys.path.insert(0, str(SURVEY))
    from inputs import fixtures
    from verify270 import main as check_probes
    check_probes()
    return fixtures(), load(SURVEY / "decisions.json"), load(SURVEY / "templates.json"), load(SURVEY / "identities.json")


def workload(inputs):
    """Keep the original 128x512 distribution at both limits; use 1024x64 to force real spill."""
    results = dict(inputs)
    for n in (128, 1024):
        reps = 65536 // n
        source = b"".join(f"{i}\n".encode() for i in range(n)) * reps
        results[f"keys-{n}"] = source, encode([reps] * n) + b"\n"
    results["one-kib"] = b"1 2 1\n" * 64, b"[128,64]\n"
    nested = [dict(status=("ok", "err", "ok")[i % 3], part=(i * 11) % 17) for i in range(30000)]
    counts = Counter((r["status"], r["part"]) for r in nested)
    answer = [[counts[name, j] for j in range(17)] for name in ("err", "ok")]
    results["nested"] = b"".join(encode(row) + b"\n" for row in nested), encode(answer) + b"\n"
    results["late-error"] = results["keys-1024"][0] + b'[1,]\n', None
    return results


def validate_builds(builds, formal):
    require(set(builds) == set(ROLES), "expected two source builds")
    for role, b in builds.items():
        require(set(b) == {"revision", "tree", "src", "sha256"}, f"{role} field set")
        for k, value in b.items():
            if k == "revision" and value is None and role == "after" and not formal:
                continue
            n = 64 if k == "sha256" else 40
            require(isinstance(value, str) and len(value) == n and re.fullmatch("[0-9a-f]+", value)
                    and value != "0"*n, f"missing {role} {k}")
    require(all(builds["before"][k] != builds["after"][k] for k in builds["before"]), "both builds must differ")


def policy(threads, formal, templates):
    env = templates["environment"].copy()
    for var in ("POLARS_MAX_THREADS", "RAYON_NUM_THREADS", "QSV_MAX_JOBS", "GOMAXPROCS"):
        env[var] = str(threads)
    return dict(seed=SEED, warmup=int(formal), runs=MEASURED if formal else 0,
                wall_seconds=WALL, rss_kib=RSS, as_bytes=16 << 30, file_bytes=1 << 30,
                concurrent_commands=1, network="disabled", env=env)


def make_plan(builds, survey_data, formal):
    inputs, decisions, templates, ids = survey_data
    from verify270 import expected
    files = workload(inputs)
    jobs = {}
    levels = {"ordinary": "same-cli", "same-cli": "same-cli", "native": "native",
              "native-stdin": "native-stdin", "native-framed": "records", "redundant-setting": "alternate"}
    exclusions = {k: v["note"] for k, v in decisions.items() if not v["eligible_for_string_inputs"]}

    def add(group, key, name, args, mode="stdin-file", *, tool=None, limit=None, groups=None,
            spill=None, error=None, syntax=False, check=False):
        tool = tool or name
        source, answer = files[key]
        target = b"" if error or syntax else expected(name, answer)
        ident = builds[tool] if tool in ROLES else ids["rjaq"] if tool == "rjaq" else ids["tools"][tool]
        label = f"{group}/{key}/{name}"
        require(label not in jobs, "duplicate job " + label)
        jobs[label] = dict(group=group, case=key, name=name, tool=tool, identity=signature(ident),
                           args=args, transport=mode, input_sha256=sha(source), input_bytes=len(source),
                           input_rows=len(source.split() if key == "one-kib" else source.splitlines()),
                           expected_sha256=sha(target), expected_bytes=len(target),
                           budget=limit, groups=groups, spill=spill, error=error, syntax=syntax, control=check)

    # Every timed command is gated by ordered counts, escapes, two malformed records and
    # the original signed-off eligibility corpus. No repeated case is substituted after failure.
    targets = ("ok-err-ok", "high", "err-ok-ok") if formal else ("different-counts",)
    for name, info in decisions.items():
        if name in exclusions:
            continue
        spec = templates["specs"][name]
        variants = [(levels[info["tier"]], name, spec["args"], spec["input"])]
        if name == "rjaq":
            variants.append(("native", "rjaq-file", [*spec["args"], "{input}"], "file"))
        for group, display, args, mode in variants:
            for key in ("different-counts", "escaped-keys", "short-final", "invalid-unused"):
                if not formal and key == "different-counts":
                    continue
                add("control-" + group, key, display, args, mode, tool=spec["tool"],
                    syntax=inputs[key][1] is None, check=True)
            for key in targets:
                add(group, key, display, args, mode, tool=spec["tool"])

    for role in ROLES:
        after = role == "after"

        def bounded(group, key, query, n, *, limit=65536, spills=None, flags=(), error=None, check=False):
            args = ["-cs", "--max-group-bytes", str(limit), "--group-stats", *flags, query]
            add(group, key, role, args, limit=limit, groups=n, spill=spills, error=error, check=check)

        for key in ("ok-err-ok", "err-ok-ok", "high"):
            high = key == "high"
            bounded("bounded", key, STATUS, 30000 if high else 2, spills=high or not after)
        bounded("bounded", "nested", NESTED, 2, spills=True)
        bounded("bounded", "one-kib", INTS, 2, limit=1024, spills=True)
        bounded("bounded", "keys-128", INTS, 128, spills=not after)
        bounded("bounded", "keys-1024", INTS, 1024, spills=True)
        bounded("memory", "keys-128", INTS, 128, limit=16777216, spills=False)
        for key, limit in (("keys-128", 65536), ("keys-128", 16777216), ("keys-1024", 65536)):
            add(f"stats-off-{limit}", key, role, ["-cs", "--max-group-bytes", str(limit), INTS])
        for key, n in (("mixed", 7), ("duplicate-fields", 2), ("different-counts", 4), ("escaped-keys", 4)):
            bounded("control-count", key, STATUS, n, spills=False, check=True)
        for key, flags, reason in (
            ("ok-err-ok", ["--no-spill"], "spill_disabled"),
            ("ok-err-ok", ["--spill-dir", "missing"], "spill_io_error"),
            ("one-kib", ["--no-spill"], "spill_disabled"),
            ("one-kib", ["--spill-dir", "missing"], "spill_io_error"),
            ("keys-1024", ["--no-spill"], "spill_disabled"),
            ("keys-1024", ["--spill-dir", "missing"], "spill_io_error"),
            ("late-error", ["--no-spill"], "invalid_input"),
            ("tiny", ["--max-groups", "1"], "group_limit_exceeded"),
        ):
            prior = key == "ok-err-ok" and after
            bounded("control-" + reason, key, STATUS if key in ("ok-err-ok", "tiny") else INTS, 2,
                    flags=["--json-errors", *flags], limit=1024 if key == "one-kib" else 65536,
                    spills=False, error=None if prior else reason, check=True)
    return jobs, files, exclusions


def rounds(jobs, formal):
    rng = random.Random(SEED)
    for k, spec in jobs.items():
        if spec["control"]:
            yield k, -1, 0
    groups = {}
    for k, spec in jobs.items():
        if not spec["control"]:
            groups.setdefault((spec["group"], spec["case"]), []).append(k)
    for keys in groups.values():
        for i in range(MEASURED + 1 if formal else 1):
            order = keys.copy()
            rng.shuffle(order)
            for j, k in enumerate(order):
                yield k, i, j


def count_event(job, e):
    counters = ("input_rows", "output_rows", "group_count", "limit_bytes", "peak_bytes", "spill_bytes",
                "merge_write_bytes", "encoded_rows", "payload_buffers", "peak_group_rows", "merge_passes",
                "peak_merge_bytes", "peak_accumulator_bytes", "peak_pipeline_bytes", "peak_output_bytes", "output_bytes")
    tag = {"kind": "group-stats"} if "--json-errors" in job["args"] else {}
    return (isinstance(e, dict) and set(e) == set(counters) | {"file", "plan", "materialized"} | set(tag)
            and all(type(e[k]) is int and e[k] >= 0 for k in counters)
            and all(e[k] == v for k, v in tag.items()) and not e["materialized"] and type(e["materialized"]) is bool
            and e["input_rows"] == job["input_rows"] and e["group_count"] == job["groups"]
            and e["output_rows"] == 1 and e["output_bytes"] == job["expected_bytes"]
            and e["file"] == "<stdin>" and e["plan"] == "aggregate"
            and 0 < e["peak_bytes"] <= e["limit_bytes"] == job["budget"]
            and all(e[k] <= e["peak_bytes"] for k in counters if k.startswith("peak_") and k.endswith("_bytes"))
            and e["merge_write_bytes"] <= e["spill_bytes"]
            and (e["spill_bytes"] > 0) is job["spill"] and (e["merge_passes"] > 0) is job["spill"])


def outcome(job, r):
    if r["limit"]:
        return r["limit"]
    if (r["stdout_bytes"], r["stdout"]) != (job["expected_bytes"], job["expected_sha256"]):
        return "stdout"
    if job["syntax"]:
        return "ok" if r["stderr_bytes"] > 0 and 0 < r["exit"] < 126 else "syntax"
    if job["error"]:
        e = r["event"]
        status = 2 if job["error"] == "spill_io_error" else 5
        return "ok" if (isinstance(e, dict) and r["exit"] == e.get("status") == status and type(e.get("status")) is int
                        and e.get("kind") == "diagnostic" and e.get("code") == job["error"]) else "diagnostic"
    if r["exit"]:
        return "exit"
    if job["budget"]:
        return "ok" if count_event(job, r["event"]) else "stats"
    return "ok" if (r["stderr_bytes"], r["stderr"]) == (0, sha(b"")) else "stderr"


def analyze(jobs, rows, formal):
    results = {k: [] for k in jobs}
    for (k, i, j), r in zip(rounds(jobs, formal), rows, strict=True):
        job = jobs[k]
        require(set(r) == {"job", "round", "position", "exit", "stdout", "stderr", "stdout_bytes",
                           "stderr_bytes", "event", "limit", "wall_ns", "rss_kib"}, f"{k} fields")
        require(r["job"] == k and type(r["round"]) is type(r["position"]) is type(r["exit"]) is int
                and (r["round"], r["position"]) == (i, j), f"{k} order")
        for stream in ("stdout", "stderr"):
            size, h = r[stream + "_bytes"], r[stream]
            require(type(size) is int and size >= 0 and re.fullmatch("[0-9a-f]{64}", h)
                    and (size == 0) == (h == sha(b"")), f"{k} {stream}")
        require(r["limit"] in (None, "rss", "timeout"), f"{k} limit")
        if r["event"] is not None:
            wire = encode(r["event"]) + b"\n"
            require(job["budget"] and sha(wire) == r["stderr"] and len(wire) == r["stderr_bytes"], f"{k} event")
        if formal and i >= 0:
            ns, rss = r["wall_ns"], r["rss_kib"]
            require(type(ns) is int and 0 < ns < 10**15, f"{k} duration")
            require((r["limit"] == "timeout" and (ns > WALL * 10**9 or r["exit"] != 0))
                    or (r["limit"] != "timeout" and ns <= WALL * 10**9), f"{k} timeout")
            require((not r["limit"] and type(rss) is int and 0 < rss <= RSS)
                    or (r["limit"] == "rss" and (type(rss) is int and rss > RSS
                                                   or rss is None and r["exit"] != 0))
                    or (r["limit"] == "timeout" and rss is None), f"{k} RSS")
        else:
            require(r["wall_ns"] is r["rss_kib"] is None, f"{k} unexpected timing")
        results[k].append(r)
    summaries = {}
    critical = []
    for k, samples in results.items():
        job = jobs[k]
        failed = [reason for r in samples if (reason := outcome(job, r)) != "ok"]
        if failed and (job["tool"] in (*ROLES, "rjaq") or job["control"]):
            critical.append(k)
        summary = dict(failures=failed, samples=len(samples), wall_ms=None, rss_mib=None)
        if not failed and formal and not job["control"]:
            summary.update(wall_ms=median(r["wall_ns"] for r in samples[1:]) / 1e6,
                           rss_mib=median(r["rss_kib"] for r in samples[1:]) / 1024)
        if not failed and job["budget"] and not job["error"]:
            stats = samples[1:] if formal and not job["control"] else samples
            summary["counters"] = {field: median(r["event"][field] for r in stats)
                                   for field in ("peak_bytes", "spill_bytes", "merge_passes")}
        summaries[k] = summary
    return dict(jobs=summaries, invalid=critical)


def verify(directory, data, formal, builds):
    """Always rebuild the inventory and expected output digests from the fixed generators."""
    meta = load(directory / "manifest.json")
    require(meta["mode"] == ("formal" if formal else "smoke") and type(meta["schema"]) is int
            and meta["schema"] == 1, "wrong run mode")
    require(date.fromisoformat(meta["date"]).isoformat() == meta["date"], "observation date")
    host = meta["host"]
    cpus, ids = host["cpus"], host["topology"]
    require(host["system"] == "Linux" and host["machine"] == "x86_64" and bool(host["cpu"])
            and all(type(n) is int and n >= 0 for n in cpus) and cpus == sorted(set(cpus))
            and all(len(p) == 2 and all(type(x) is int for x in p) for p in ids)
            and len(cpus) == len(set(map(tuple, ids))) == len(ids)
            and (len(cpus) == 8 if formal else 1 <= len(cpus) <= 8), "CPU topology")
    require(signature(meta["policy"]) == signature(policy(len(cpus), formal, data[2])), "measurement policy")
    validate_builds(builds, formal)
    require(meta["builds"] == load(directory / "builds.json") == builds, "identity mismatch")
    require(meta["survey_sha256"] == LOCK and meta["stable_inventory"] == data[3]["stable_inventory"]
            and meta["formula_sha256"] == data[3]["formula_sha256"],
            "comparison roster mismatch")
    require(meta["script_sha256"] == {k: sha((HERE / k).read_bytes()) for k in ("measure.py", "plan.py")},
            "replay program changed")
    for key, name in (("plan", "plan.json"), ("raw", "samples.jsonl"), ("summary", "summary.json")):
        require(sha((directory / name).read_bytes()) == meta[key + "_sha256"], f"changed {name}")
    jobs, _, excluded = make_plan(builds, data, formal)
    plan = dict(jobs=jobs, excluded=excluded, source_only=load(SURVEY / "source-only.json"))
    require(signature(load(directory / "plan.json")) == signature(plan), "plan or commands changed")
    raw = (directory / "samples.jsonl").read_bytes()
    require(raw.endswith(b"\n") and b"\r" not in raw, "expected LF-terminated JSONL")
    result = analyze(jobs, [parse(s) for s in raw[:-1].split(b"\n")], formal)
    require(not result["invalid"] and signature(load(directory / "summary.json")) == signature(result),
            "invalid reference run or inconsistent summary")
    return meta, plan, result["jobs"]
