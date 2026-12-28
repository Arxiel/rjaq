"""Replay the YAML reader probes on Linux, using generated data and an explicit CLI."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import tempfile
import time

from cases import ONE, cases, generate, held, sizes

OPEN_SECONDS = 0.75
TIMEOUT = 45
ROUNDS = 7


def digest(data):
    return hashlib.sha256(data).hexdigest()


def result(status, out, err, expected, code, timed_out=False):
    # Keep hashes over the original bytes. Strip local paths from the previews.
    row = {
        "status": status,
        "match": not timed_out and (status, out) == (code, expected)
                 and (not err if code == 0 else bool(err)),
    }
    if timed_out:
        row["timeout"] = True
    for name, data in (("out", out), ("err", err)):
        row[name + "_bytes"] = len(data)
        row[name + "_sha256"] = digest(data)
        if data and (name == "err" or len(data) <= 96 or not row["match"]):
            text = data[:384].decode("utf-8", "replace")
            text = re.sub(r"/(?:mnt|home|tmp|data|private)/[^\s\"'<>]*", "{path}", text)
            row[name + "_preview"] = text[:192]
    return row


def finish(child, data=None):
    try:
        out, err = child.communicate(data, timeout=TIMEOUT)
        return out, err, False
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        out, err = child.communicate()
        return out, err, True


def launch(cmd, stdin):
    return subprocess.Popen(cmd, stdin=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=True)


def closed(cmd, name, mode):
    data, expected, code = cases[name]
    # The original whole-file reader validates all UTF-8 before parsing any YAML.
    if name == "utf8" and mode == "yaml":
        expected = b""
    with launch(cmd, subprocess.PIPE) as child:
        out, err, timeout = finish(child, data)
        return result(child.returncode, out, err, expected, code, timeout)


def pipe(cmd, name, early_exit=False):
    prefix, suffix, expected = held[name]
    start = time.monotonic_ns()
    deadline = start + int(OPEN_SECONDS * 1e9)
    with launch(cmd, subprocess.PIPE) as child:
        try:
            child.stdin.write(prefix)
            child.stdin.flush()
        except BrokenPipeError:
            pass
        seen = b""
        elapsed = None
        exited = False
        while b"\n" not in seen:
            left = (deadline - time.monotonic_ns()) / 1e9
            if left <= 0 or not select.select([child.stdout], [], [], left)[0]:
                break
            block = os.read(child.stdout.fileno(), 4096)
            if not block:
                break
            seen += block
        if seen == ONE and time.monotonic_ns() <= deadline:
            elapsed = time.monotonic_ns() - start
        if early_exit:
            expected = ONE
            try:
                child.wait(timeout=max(0, (deadline - time.monotonic_ns()) / 1e9))
                exited = True
            except subprocess.TimeoutExpired:
                pass
        rest, err, timeout = finish(child, suffix if not early_exit else None)
        row = result(child.returncode, seen + rest, err, expected, 0, timeout)
        row.update(first_ns=elapsed, prefix_bytes=len(seen), prefix_sha256=digest(seen),
                   ready=row["match"] and elapsed is not None and (exited or not early_exit))
        if early_exit:
            row["exited_while_open"] = exited
        return row


def projection(cmd, source, expected, rss_file):
    argv = ["/usr/bin/time", "-q", "-f", "%M", "-o", str(rss_file), *cmd]
    rss_file.unlink(missing_ok=True)
    with source.open("rb") as stream:
        start = time.monotonic_ns()
        with launch(argv, stream) as child:
            out, err, timeout = finish(child)
            elapsed = time.monotonic_ns() - start
            row = result(child.returncode, out, err, expected, 0, timeout)
    rss = rss_file.read_text().strip() if rss_file.exists() else ""
    row.update(wall_ns=elapsed, rss_kib=int(rss) if rss.isdecimal() else None)
    row["match"] &= bool(row["rss_kib"])
    return row


def run(plans, directory, write):
    """Round zero qualifies each tool independently per case. Never replace a failed sample."""
    for tool, (mode, commands) in plans.items():
        for case in cases:
            write(dict(tool=tool, suite="closed", case=case, **closed(commands["row"], case, mode)))
    for name in held:
        eligible = [(key, "flush" if "flush" in cmds else "row") for key, (_, cmds) in plans.items()]
        eligible.extend((key, "first") for key, (_, cmds) in plans.items() if "first" in cmds)
        for rnd in range(ROUNDS + 1):
            for key, query in list(eligible):
                row = pipe(plans[key][1][query], name, query == "first")
                write(dict(tool=key, suite="open", query=query, case=name, round=rnd, **row))
                if not row["ready"]:
                    eligible.remove((key, query))
            eligible.reverse()
    for name in sizes:
        data, expected = generate(name)
        path = directory / (name + ".yaml")
        path.write_bytes(data)
        del data
        eligible = list(plans)
        for rnd in range(ROUNDS + 1):
            for key in list(eligible):
                row = projection(plans[key][1]["id"], path, expected, directory / "rss")
                write(dict(tool=key, suite="file", case=name, round=rnd, **row))
                if not row["match"]:
                    eligible.remove(key)
            eligible.reverse()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", type=Path)
    parser.add_argument("--from", dest="mode", required=True, choices=("yaml", "yaml-stream"))
    opts = parser.parse_args()
    base = [str(opts.program.resolve(strict=True)), "--from", opts.mode]
    cmds = {"row": base + ["-c", "."], "flush": base + ["--unbuffered", "-c", "."],
            "first": base + ["-nc", "first(inputs)"], "id": base + ["-c", ".id"]}
    with tempfile.TemporaryDirectory() as tmp:
        run({opts.mode: (opts.mode, cmds)}, Path(tmp), lambda r: print(json.dumps(r), flush=True))


if __name__ == "__main__":
    main()
