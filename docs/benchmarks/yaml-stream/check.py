"""Audit the recorded synthetic YAML workload and print exact medians. No CLI is run."""
import hashlib
import json
from pathlib import Path
from statistics import median

from cases import ONE, cases, generate, held, sizes

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, what):
    if not ok:
        raise ValueError(what)


def summarize(root):
    method = json.loads((root / "method.json").read_bytes())
    survey = json.loads((root / "survey.json").read_bytes())
    programs = method["readers"]
    require(set(programs) == set(survey["checked"]), "survey coverage")
    require(method["rounds"] == 7 and method["open_seconds"] == 0.75, "measurement controls")
    for name in ("cases.py", "replay.py"):
        require(method["scripts"][name] == digest((root / name).read_bytes()), name)

    rows = {}
    raw = (root / "samples.jsonl").read_bytes()
    require(raw.endswith(b"\n"), "missing LF")
    for line in raw[:-1].split(b"\n"):
        row = json.loads(line)
        key = (row["tool"], row["suite"], row["case"], row.get("query"), row.get("round"))
        require(key not in rows and type(row["status"]) is int, key)
        rows[key] = row

    def checked(key, expected, status=0):
        row = rows.pop(key)
        ok = (row["status"] == status and not row.get("timeout")
              and row["out_bytes"] == len(expected) and row["out_sha256"] == digest(expected)
              and (row["err_bytes"] > 0 if status else
                   row["err_bytes"] == 0 and row["err_sha256"] == digest(b"")))
        if key[1] == "file":
            ok = ok and row["rss_kib"] is not None and row["rss_kib"] > 0
            require(type(row["wall_ns"]) is int and row["wall_ns"] > 0, key)
        require(row["match"] is ok, key)
        if key[1] == "open":
            ns = row["first_ns"]
            if ns is not None:
                require(0 < ns <= 750000000 and row["prefix_sha256"] == digest(ONE)
                        and row["prefix_bytes"] == len(ONE), key)
            ok = ok and ns is not None and (key[3] != "first" or row["exited_while_open"] is True)
            require(row["ready"] is ok, key)
        return row if ok else None

    def rounds(tool, suite, name, query, expected, fields):
        samples = []
        for n in range(8):
            row = checked((tool, suite, name, query, n), expected)
            if row is None:
                return {"excluded_round": n}
            if n:
                samples.append(row)
        return {key: median(r[key] for r in samples) for key in fields}

    summary = {tool: {} for tool in programs}
    for tool, commands in programs.items():
        missed = []
        for name, (_, out, status) in cases.items():
            if name == "utf8" and tool in ("before", "ordinary", "stable"):
                out = b""
            if not checked((tool, "closed", name, None, None), out, status):
                missed.append(name)
        summary[tool]["differences"] = missed
        for query in ("flush" if "flush" in commands else "row", "first"):
            if query in commands:
                summary[tool][query] = {
                    name: rounds(tool, "open", name, query, ONE if query == "first" else out, ("first_ns",))
                    for name, (_, _, out) in held.items()
                }

    for name, (count, width) in sizes.items():
        data, expected = generate(name)
        require(method["files"][name] == dict(documents=count, width=width, sha256=digest(data),
                                              out_sha256=digest(expected)), name)
        for tool in programs:
            summary[tool][name] = rounds(tool, "file", name, None, expected, ("wall_ns", "rss_kib"))
    require(not rows, "unexpected extra sample")
    return summary


if __name__ == "__main__":
    print(json.dumps(summarize(HERE), indent=2))
