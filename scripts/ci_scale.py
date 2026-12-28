"""Run the full bench workload on the verified CLI without sealing release evidence."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

import release
import long_logs
from stable_evidence import fingerprint, read_json, require


# Pin [label, argv, input bytes, output SHA-256] in execution order. Keep
# unrounded KiB separate from the published stream.txt format.
PEAKS = {
    "stream": (16, "d71f050acd56e0d88a828c63ce76b9aa6227977a8e3e88fdfa9de9e9a3efcfa9", [(0, 1)]),
    "nested": (6, "0a1550f0d7a7e728884567b342e363cbdfc34cee56715013a9dafbe80490cdcf", [(0, 3), (1, 4), (2, 5)]),
}


def check_peaks(report, suite, digest):
    count, pin, pairs = PEAKS[suite]
    require(isinstance(report, dict) and set(report) == {"sha256", "rows"} and report["sha256"] == digest,
            f"{suite} peak report identity")
    rows = report["rows"]
    require(isinstance(rows, list) and len(rows) == count
            and all(isinstance(r, list) and len(r) == 5 for r in rows)
            and fingerprint([r[:-1] for r in rows]) == pin, f"{suite} peak report inventory")
    for label, _, _, _, peak in rows:
        require(type(peak) is int and 0 < peak < 8192, f"{label} peak RSS must be below 8192 KiB")
    for small, large in pairs:
        a, b = rows[small][-1], rows[large][-1]
        require(b - a <= 2048, f"{rows[large][0]} peak RSS grew from {a} to {b} KiB (limit 2048 KiB)")
    return rows


def check_results(work, version, digest):
    stream = (work / "stream.txt").read_bytes()
    scenarios = release.check_stream(stream)
    release.check_response((work / "response.txt").read_bytes())
    records = samples = 0
    for name in release.MEASUREMENT_REPORTS:
        data = (work / Path(name).name).read_bytes()
        release.check_measurements(name, data, version)
        for _, row in release.report_rows(name, data):
            records += 1
            samples += len(row["samples"])
    for suite in PEAKS:
        try:
            peaks = read_json((work / f"{suite}-peaks.json").read_bytes())
            rows = check_peaks(peaks, suite, digest)
            text = stream if suite == "stream" else (work / "nested.txt").read_bytes()
            require([f"{name}, {peak / 1024:.2f} MiB peak RSS, {' '.join(args)}"
                     for name, args, _, _, peak in rows] == release.text_lines(f"{suite}.txt", text),
                    f"{suite}.txt differs from the raw readings")
        except (ValueError, OSError) as error:
            script = "stream_scale" if suite == "stream" else "nested_input"
            raise ValueError(f"{error}\nReplay: python3 tests/{script}.py bazel-bin/rjaq") from None
        print(f"Scale {suite} peaks", json.dumps(peaks, separators=(",", ":")))
    try:
        report = read_json((work / "long-logs.json").read_bytes())
        long_logs.validate(report, digest)
    except long_logs.CaseError:
        raise
    except (OSError, ValueError) as error:
        raise ValueError(f"{error}\n{long_logs.replay(digest)}") from None
    # Retain portable, independently readable rows after scratch cleanup.
    rows = report.pop("rows")
    print("Long-log header", json.dumps(report, separators=(",", ":")))
    for row in rows:
        print("Long-log row", json.dumps(row, separators=(",", ":")))
    print(f"Verified {len(rows)} long-log cases and {sum(len(r['samples']) for r in rows)} samples")
    print(f"Verified {scenarios} stream scenarios, one response, {records} records and {samples} samples")


def main(expected):
    candidate = Path("bazel-bin/rjaq")
    files = (candidate, candidate.with_suffix(".verdict"))
    identity = [long_logs.identity(path, expected) for path in files]
    version = release.output(candidate, "--version")
    print(f"Scale candidate {version}, SHA-256 {expected}", flush=True)
    with tempfile.TemporaryDirectory(prefix="rjaq-scale-ci-") as tmp:
        work = Path(tmp)
        started = time.monotonic()
        initial = lowest = shutil.disk_usage(work).free
        command = ["bash", "scripts/run-scale.sh", candidate, work, work / "rjaq-0.10.0", expected]
        with subprocess.Popen(command, env=dict(os.environ, TMPDIR=tmp)) as child:
            try:
                while child.poll() is None:
                    try:
                        child.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        pass
                    lowest = min(lowest, shutil.disk_usage(work).free)
            except BaseException:
                child.terminate()
                raise
        print(f"Scale workload took {time.monotonic() - started:.1f} s. Scratch filesystem free space "
              f"started at {initial >> 20} MiB and reached a sampled minimum of {lowest >> 20} MiB.", flush=True)
        if child.returncode:
            raise SystemExit(child.returncode)
        require([long_logs.identity(path, expected) for path in files] == identity, "CLI or verdict changed")
        check_results(work, version, expected)


if __name__ == "__main__":
    def interrupted(signum, frame):
        raise InterruptedError("interrupted scale check")

    signal.signal(signal.SIGTERM, interrupted)
    try:
        if len(sys.argv) == 1 and os.environ.get("RJAQ_CI_SCALE") != "1":
            main(release.sha(Path("bazel-bin/rjaq.verdict")))
        else:
            require(len(sys.argv) == 2, "expected the proof-checked CLI digest")
            main(sys.argv[1])
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from None
