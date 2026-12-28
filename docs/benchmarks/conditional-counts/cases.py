"""Rebuild the #479 workloads and command list, without running any of the tools."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "repeated-counts"))
from plan import ROLES, encode, load, require, sha, signature, validate_builds

QUERY = "group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})"
CLI = ("rjaq", "jq", "jaq", "gojq", "qj", "sjq", "zq")
PUBLIC = ("37d3afe6bb6c42ada9a075da7f112692c0d824fe228440edc133370be14b369f", 369037209, 3013)
ANSWER = ("078856daa9170c637e0e2bd9edafe23b6169581295d000b85fcff018e84fb787", 138)
CASES = ("two", "high", "public")
SHAPES = {"gojq": "sorted-fields", "qsv": "no-final-lf", "dsq": "wrapped-rows"}
SKIP = {
    "dasel": "conversion", "jdx": "no-query", "jg": "no-query", "jj": "no-query",
    "jp": "no-query", "jql": "no-query", "jsift": "boolean-sum", "zq": "whole-array-counts",
}


def fixtures():
    low = [("z" if i % 2 else "a", i % 3 == 0) for i in range(2048)]
    # Both keys occur before and after a run with many distinct keys.
    high = ([("m0001", True), ("m0002", False)] * 80
            + [(f"m{i % 1700:04d}", i % 3 == 0) for i in range(34000)]
            + [("m0001", False), ("m0002", True)] * 80)
    pairs = {
        "two": low, "high": high,
        "boolean": [("z", False), ("a", True), ("z", True), ("a", False), ("z", False), ("aa", False)],
        "truthy": [("x", flag) for flag in (0, False, None, "", {}, [], True)],
        "missing": [(None, True), ("z", False), ("a", True), (None, False)],
        "escaped": [('a"b', True), ("a\\b", True), ('a"b', False), ("a\nb", False)],
    }
    data, expected, inputs = {}, {}, {}
    for case, rows in pairs.items():
        data[case] = b"".join(encode(dict(model=k, resolved=v) if k is not None else dict(resolved=v))
                              + b"\n" for k, v in rows)
        inputs[case] = sha(data[case]), len(data[case]), len(rows)
        groups = {}
        for k, v in rows:
            item = groups.setdefault(k, dict(model=k, attempts=0, solved=0))
            item["attempts"] += 1
            item["solved"] += int(v is not False and v is not None)
        expected[case] = [groups[k] for k in sorted(groups, key=lambda k: (k is not None, k))]
    # scripts/public_data.py, with the entire input pinned by stable_evidence.py.
    inputs["public"] = PUBLIC
    expected["public"] = [
        dict(model="claude-3-5-sonnet-20241022", attempts=590, solved=162),
        dict(model="claude-3-7-sonnet-20250219", attempts=2423, solved=1250),
    ]
    payload = encode(expected["public"]) + b"\n"
    require((sha(payload), len(payload)) == ANSWER, "public answer")
    data["late"] = data["two"] + b'{"unused":1,}\n'
    inputs["late"] = sha(data["late"]), len(data["late"]), 2049
    expected["late"] = []
    return data, expected, inputs


def output(tool, rows):
    if tool == "gojq":
        return json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    if tool == "dsq":
        return b"[" + b",\n".join(encode({"t": encode(row).decode()}) for row in rows) + b"]\n"
    return encode(rows) + (b"" if tool == "qsv" else b"\n")


def make_plan(tools):
    builds = load(HERE / "builds.json")
    validate_builds(builds, True)
    data, expected, inputs = fixtures()
    normal = ["-c", "-s", QUERY]
    profiles = {}
    for name, info in tools.items():
        if name in CLI or name in ROLES:
            mode, args = "stdin-file", normal
        else:
            native = tools["tq" if name == "tq-raised" else name]["queries"]["swe-outcomes"]
            args, mode = native["args"], native.get("input", "file")
            if name == "tq-raised":
                args = ["--max-token-bytes", "134217728", *args]
            if "reason" in native:
                require(SKIP.get(name) == native["reason"], f"{name} exclusion")
        profiles[name] = dict(args=args, transport=mode, identity=signature(info),
                              framing=SHAPES.get(name, "exact"), exclusion=SKIP.get(name))

    jobs = {}

    def add(group, case, name, *, flags=(), limit=None, spill=None, error=None, control=False):
        profile = profiles[name]
        args, mode = profile["args"], profile["transport"]
        if group == "native-file" and name in ("rjaq", *ROLES):
            args, mode = [*args, "{input}"], "file"
        if limit:
            args = ["-cs", "--group-stats", "--json-errors", "--max-group-bytes", str(limit), *flags, QUERY]
        elif flags:
            args = ["-cs", *flags, QUERY]
        answer = b"" if error else output(name, expected[case])
        inp, size, rows = inputs[case]
        label = f"{group}/{case}/{name}"
        require(label not in jobs, label)
        jobs[label] = dict(group=group, case=case, tool=name, args=args, transport=mode,
                           input_sha256=inp, input_bytes=size, input_rows=rows, groups=len(expected[case]),
                           expected_sha256=sha(answer), expected_bytes=len(answer), budget=limit,
                           spill=spill, error=error, syntax=False, control=control)
    for case in CASES:
        for name in tools:
            if name in SKIP:
                continue
            group = ("framed" if name in SHAPES else "ordinary" if name in CLI or name in ROLES
                     else "native-" + profiles[name]["transport"])
            add(group, case, name)
            if name in ("rjaq", *ROLES):
                add("native-file", case, name)
        for role in ROLES:
            spill = (role == "before" or case == "high")
            add("bounded", case, role, limit=65536, spill=spill)
            add("stats-off", case, role, flags=("--max-group-bytes", "65536"))
            add("disabled", case, role, limit=65536, flags=("--no-spill",), spill=False,
                error="spill_disabled" if spill else None, control=True)
    for role in ROLES:
        add("minimum", "two", role, limit=1024, spill=True)
        add("roomy", "two", role, limit=16 << 20, spill=False)
        add("late", "late", role, limit=65536, flags=("--no-spill",), error="invalid_input", control=True)
        add("unavailable", "high", role, limit=65536, flags=("--spill-dir", "missing"),
            error="spill_io_error", control=True)
        add("max-groups", "two", role, limit=65536, flags=("--max-groups", "1"),
            error="group_limit_exceeded", control=True)
    return dict(builds=builds, inputs=inputs, profiles=profiles, jobs=jobs), data, expected
