"""Offline by default. --formal requires two reviewed commits and an eight-core CPU set."""
import argparse
import ctypes
from datetime import datetime, timezone
import errno
import hashlib
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
import tempfile
import time

from plan import (HERE, LOCK, ROLES, RSS, WALL, analyze, encode, load, make_plan,
                  outcome, parse, policy, require, rounds, signature, survey, validate_builds)


def hashfile(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def isolate():
    # Apply only to this process and its children. Do not export any caller credentials.
    syslib = Path("/lib64/libseccomp.so.2")
    lib = ctypes.CDLL(str(syslib) if syslib.is_file() else "libseccomp.so.2")
    c = ctypes
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_load.argtypes = lib.seccomp_release.argtypes = [c.c_void_p]
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint]
    ctx = lib.seccomp_init(0x7FFF0000)
    require(ctx, "libseccomp initialization failed")
    try:
        for name in (b"socket", b"connect", b"sendto", b"sendmsg", b"sendmmsg", b"io_uring_setup"):
            n = lib.seccomp_syscall_resolve_name(name)
            require(n >= 0 and not lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, n, 0), "network filter")
        require(lib.seccomp_load(ctx) == 0, "network filter not applied")
    finally:
        lib.seccomp_release(ctx)


def topology(formal):
    cpus = sorted(os.sched_getaffinity(0))
    coords = []
    for n in cpus:
        path = Path(f"/sys/devices/system/cpu/cpu{n}/topology")
        coords.append([int((path / key).read_text()) for key in ("physical_package_id", "core_id")])
    require(len(set(map(tuple, coords))) == len(cpus) and (len(cpus) == 8 if formal else len(cpus) <= 8),
            "select distinct physical cores with taskset")
    info = Path("/proc/cpuinfo").read_text()
    model = re.search(r"^model name\s*:\s*(.+)$", info, re.M)[1]
    require(platform.system() == "Linux" and platform.machine() == "x86_64" and " avx2 " in info,
            "expected Linux x86-64 AVX2")
    return dict(system="Linux", machine="x86_64", kernel=platform.release(), cpu=model,
                cpus=cpus, topology=coords, python=platform.python_version(), timer=hashfile(Path("/usr/bin/time")))


def source_check(repo, paths, builds):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", repo, *args],
                                       env={**os.environ, "GIT_NO_LAZY_FETCH": "1",
                                            "GIT_OPTIONAL_LOCKS": "0"}, text=True).strip()
    for role, identity in builds.items():
        rev, tree, digest = (identity[n] for n in ("revision", "tree", "sha256"))
        if rev:
            require(git("cat-file", "-t", rev) == "commit" and git("rev-parse", rev + "^{tree}") == tree,
                    f"{role} commit/tree mismatch")
        require(git("cat-file", "-t", tree) == "tree" and git("rev-parse", tree + ":src") == identity["src"],
                f"{role} source tree mismatch")
        files = paths[role]
        require(hashfile(files["program"]) == digest, f"{role} executable differs from expected SHA")
        if set(files) == {"program", "verdict"}:
            require(files["program"] != files["verdict"] and hashfile(files["verdict"]) == digest,
                    f"{role} verdict mismatch")
        else:
            require(set(files) == {"program", "proofs"}, f"{role} missing proof")
            lines = files["proofs"].read_text().splitlines()
            for suffix in ("", ".verdict"):
                field = "  bazel-bin/rjaq" + suffix
                require([s for s in lines if s.endswith(field)] == [digest + field], f"{role} invalid proof receipt")


def run(job, command, data, folder, env, timed, wait_bounded):
    source, output, error, rss = (folder / n for n in ("status.jsonl", "stdout", "stderr", "rss"))
    source.write_bytes(data)
    for name in ("HOME", "TMP", "TEMP", "TMPDIR", "SQLITE_TMPDIR", "XDG_CONFIG_HOME",
                 "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR", "XDG_STATE_HOME"):
        env[name] = str(folder)
    argv = ["/usr/bin/prlimit", "--core=0", "--as=17179869184", "--fsize=1073741824", "--"]
    if timed:
        argv += ["/usr/bin/time", "-q", "-f", "%M", "-o", rss, "--"]
    limit, ns, peak = None, None, None
    with source.open("rb") as inp, output.open("xb") as out, error.open("xb") as err:
        given = inp if job["transport"] == "stdin-file" else subprocess.DEVNULL
        start = time.perf_counter_ns() if timed else None
        with subprocess.Popen(argv + command, cwd=folder, env=env, stdin=given, stdout=out, stderr=err,
                              start_new_session=True) as child:
            try:
                wait_bounded(child, WALL)
            except ValueError as exc:
                limit = "rss" if "RSS" in str(exc) else "timeout"
                if child.poll() is None:
                    os.killpg(child.pid, signal.SIGKILL)
                    child.wait()
            if timed:
                ns = time.perf_counter_ns() - start
    if timed:
        if ns > WALL * 10**9:
            limit = "timeout"
        if not limit:
            peak = int(rss.read_text().strip())
            if peak > RSS:
                limit = "rss"
    require(hashfile(source) == job["input_sha256"], "input changed during command")
    event = None
    if job["budget"] and 0 < error.stat().st_size < 4096:
        payload = error.read_bytes()
        try:
            obj = parse(payload)
            if encode(obj) + b"\n" == payload and str(folder).encode() not in payload:
                event = obj
        except (ValueError, UnicodeError):
            pass
    return dict(exit=child.returncode, limit=limit, wall_ns=ns, rss_kib=peak, stdout=hashfile(output),
                stdout_bytes=output.stat().st_size, stderr=hashfile(error), stderr_bytes=error.stat().st_size,
                event=event)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True, help="trusted checkout containing the stable comparison helpers")
    p.add_argument("--git", type=Path, help="repository containing both commits, defaults to --root")
    p.add_argument("--paths", type=Path, required=True, help="private absolute path map, never publish")
    p.add_argument("--builds", type=Path, required=True, help="reviewed commits, trees, source trees and artifact hashes")
    p.add_argument("--output", type=Path, required=True, help="a new directory")
    p.add_argument("--formal", action="store_true", help="one warm-up and five interleaved observations")
    args = p.parse_args()
    data = survey()
    _, _, templates, ids = data
    builds = load(args.builds)
    formal = args.formal
    validate_builds(builds, formal)
    jobs, files, excluded = make_plan(builds, data, formal)
    host = topology(formal)
    paths = {k: {f: Path(path).resolve(strict=True) for f, path in row.items()}
             for k, row in load(args.paths).items()}
    peers = {k: row for k, row in paths.items() if k not in ROLES}
    root = args.root.resolve()
    sys.path.insert(0, str(root / "scripts"))
    from release_bench import RSS_GIB, wait_bounded
    from stable_evidence import check_inventory, check_programs
    from stable_trials import prefix, polars_root, check_version
    require(RSS_GIB << 20 == RSS, "runner RSS policy changed")
    isolate()
    stamp = datetime.now(timezone.utc).date().isoformat()
    source_check(args.git or root, paths, builds)
    tools = dict(ids["tools"], rjaq=ids["rjaq"]["rjaq"])
    registry = root / "docs/benchmarks/stable-tools.json"
    require(hashfile(registry) == ids["stable_inventory"], "refresh the survey for this roster")
    formula = hashfile(root / "Formula/rjaq.rb")
    require(formula == ids["formula_sha256"], "formula changed")
    check_inventory(root, dict(ids["rjaq"], date=stamp, formula_sha256=formula),
                    dict(load(registry), rjaq=tools["rjaq"]))
    check_programs(tools, peers)
    settings = policy(len(host["cpus"]), formal, templates)
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    plan = dict(jobs=jobs, excluded=excluded, source_only=load(HERE / "survey/source-only.json"))
    (out / "plan.json").write_bytes(encode(plan) + b"\n")
    (out / "builds.json").write_bytes(encode(builds) + b"\n")
    manifest = dict(schema=1, mode="formal" if formal else "smoke", date=stamp, host=host, builds=builds,
                    policy=settings, script_sha256={k: hashfile(HERE / k) for k in ("measure.py", "plan.py")},
                    stable_inventory=ids["stable_inventory"], formula_sha256=formula, survey_sha256=LOCK,
                    helpers={k: hashfile(root / "scripts" / (k + ".py"))
                             for k in ("stable_trials", "stable_evidence", "release_bench")},
                    plan_sha256=hashfile(out / "plan.json"))
    (out / "manifest.json").write_bytes(encode(manifest) + b"\n")
    rows = []
    failures = []
    with tempfile.TemporaryDirectory() as td, (out / "samples.jsonl").open("xb") as raw:
        work = Path(td)
        check_version(peers["rjaq"]["program"], tools["rjaq"]["version"], work)
        prefixes = {k: prefix(k, info, peers[k], work) for k, info in tools.items()}
        prefixes.update({role: [str(paths[role]["program"])] for role in ROLES})
        polars = polars_root(peers["polars"], work)
        for key, i, j in rounds(jobs, formal):
            spec = jobs[key]
            require(i < 0 or not failures, f"preflight failed at {failures}, partial observations retained")
            args_ = [v.replace("{input}", "status.jsonl").replace("{polars_root}", str(polars))
                     for v in spec["args"]]
            with tempfile.TemporaryDirectory(dir=work) as wd:
                result = run(spec, prefixes[spec["tool"]] + args_, files[spec["case"]][0], Path(wd),
                             settings["env"].copy(), formal and i >= 0, wait_bounded)
            row = dict(job=key, round=i, position=j, **result)
            rows.append(row)
            raw.write(encode(row) + b"\n")
            raw.flush()
            verdict = outcome(spec, row)
            if verdict != "ok":
                print(key, i, verdict, flush=True)
                if spec["control"]:
                    failures.append(key)
    check_programs(tools, peers)
    source_check(args.git or root, paths, builds)
    summary = analyze(jobs, rows, formal)
    (out / "summary.json").write_bytes(encode(summary) + b"\n")
    manifest.update(raw_sha256=hashfile(out / "samples.jsonl"), summary_sha256=hashfile(out / "summary.json"))
    (out / "manifest.json").write_bytes(encode(manifest) + b"\n")
    require(not summary["invalid"], "source or stable verification failed, all observations retained")
    print(manifest["mode"], len(jobs), "jobs,", len(rows), "observations,", len(excluded), "excluded commands")


if __name__ == "__main__":
    main()
