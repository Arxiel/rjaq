"""Characterize each delimited reader. No timings or user data."""
import argparse
import tempfile
from pathlib import Path
from rows import FORMATS, QUERIES, SAME, digest, formats, jsonl, output, probes, readers, separator, transport
from tools import Locked


def command_cases(fmt):
    for side in range(2):
        cases = list(probes(fmt, side))
        for query in ("length", QUERIES[side+1]):
            for name, tool, args in readers(fmt, query):
                parser = name in ("jaq", "rjaq") or name not in SAME and not name.endswith("-line")
                fixtures = cases if parser else cases[1:2]
                if side and query == "length" and not parser:
                    continue
                for case, raw, rows in fixtures:
                    yield (name, tool, args, side, query, case, raw, output(rows, query))
    d = separator(fmt).encode()
    for name, tool, args in formats(fmt):
        data = b"7" + d + b"8\n0" + d + b"3\n"
        yield name, tool, args, None, ".", "headerless", data, jsonl([[7,8],[0,3]])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "runner", "paths", "out"):
        p.add_argument("--"+key, type=Path, required=True)
    opts = p.parse_args()
    opts.out.mkdir(exist_ok=False)
    scripts = {key:digest(Path(__file__).with_name(key).read_bytes()) for key in ("rows.py","probe.py","tools.py")}
    with tempfile.TemporaryDirectory() as work, (opts.out/"probes.jsonl").open("xb") as log:
        runner = Locked(opts.root.resolve(), opts.runner.resolve(), opts.paths, Path(work))
        tools, programs, fixtures = set(), {}, {}
        for fmt in FORMATS:
            for name, tool, args, side, query, case, data, expected in command_cases(fmt):
                program = "/".join((fmt, name, query))
                sample = "/".join((fmt, str(side), case))
                mode = transport(args)
                plan = dict(tool=tool, args=args, input=mode)
                assert programs.setdefault(program, plan) == plan
                raw = dict(sha256=digest(data), bytes=len(data))
                assert fixtures.setdefault(sample, raw) == raw
                tools.add(tool)
                result, out, err = runner.invoke(tool, args, data, mode, fmt)
                match = not result["limit"] and result["exit"] == 0 and not err and out == expected
                log.write(jsonl([dict(program=program,sample=sample,expected=digest(expected),match=match,**result)]))
                log.flush()
            print(fmt, len(programs), flush=True)
        assert tools == set(runner.tools), tools.symmetric_difference(runner.tools)
        runner.verify()
        meta = dict(**runner.meta, scripts=scripts, programs=programs, fixtures=fixtures)
    (opts.out/"manifest.json").write_bytes(jsonl([meta]))


if __name__ == "__main__":
    main()
