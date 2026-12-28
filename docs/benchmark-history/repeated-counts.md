# Repeated keys and spill

English | [简体中文](repeated-counts.zh-CN.md)

[Benchmark history](../ai-benchmarks.md)

## Counting repeated keys under a grouping budget

On 2026-12-28 we grouped 30,000 rows by status on Linux x86-64 using 8 physical cores
of an AMD EPYC 9K65. With a 64 KiB grouping budget, the development build wrote
0 temporary bytes, down from 2,038,140. It took 6.470 ms compared with 34.317 ms.
The nested control took 1.76% longer. Short runs include process startup and can vary with host load.

For a direct `map(length)`, the first grouping can count repeated keys before sorting,
following the [local aggregation approach in DuckDB](https://duckdb.org/2024/03/29/external-aggregation).
The grouping budget covers the index capacity, the retained keys and the inline counts.
When the index fills or a key cannot be indexed, rjaq releases the index and carries
the accumulated counts through the existing sort and merge. Other reductions and
nested sorts keep their original plans.

**Two source builds**

[Build identities and SHA-256 digests](../benchmarks/repeated-counts/final/builds.json) · [Environment and limits](../benchmarks/repeated-counts/final/manifest.json) · [Commands and digests](../benchmarks/repeated-counts/final/plan.json) · [Raw observations](../benchmarks/repeated-counts/final/samples.jsonl) · [Summary](../benchmarks/repeated-counts/final/summary.json)

Use `0411cb08` for the original and `966034a6` for the candidate. The build record
pins both commits, trees, `src` trees and executables. These samples describe those
revisions. Run this example in a scratch directory with each build as `rjaq`.

```sh
python3 -EB - <<'PYTHON'
from pathlib import Path
rows = b'{"status":"ok"}\n{"status":"err"}\n{"status":"ok"}\n'
Path("status.jsonl").write_bytes(rows * 10000)
PYTHON
rjaq -cs --max-group-bytes 65536 --group-stats 'group_by(.status) | map(length)' < status.jsonl
```

Both builds return `[10000,20000]` in key order. The candidate also succeeds with
`--no-spill` and a missing spill directory, tested separately. The original reports
`spill_disabled` and `spill_io_error` respectively. A late syntax error still takes
precedence over a deferred budget error.

Arrows show before → after. The accounted peak and writes are in bytes.
Off rows omit `--group-stats`. Their command arguments still specify the budget.
A dash marks an unmeasured quantity. Positive time or RSS changes indicate regressions.

| Case (stats) | Budget (B) | Wall (ms) | Peak RSS (MiB) | Accounted peak | Writes | Passes |
| --- | --- | --- | --- | --- | --- | --- |
| ok-err-ok (on) | 65,536 | 34.317 → 6.470 (-81.15%) | 2.348 → 2.348 (+0.00%) | 65,488 → 2,197 | 2,038,140 → 0 | 3 → 0 |
| err-ok-ok (on) | 65,536 | 34.524 → 6.345 (-81.62%) | 2.348 → 2.348 (+0.00%) | 65,489 → 2,197 | 2,038,144 → 0 | 3 → 0 |
| high (on) | 65,536 | 38.317 → 24.354 (-36.44%) | 2.598 → 2.598 (+0.00%) | 65,536 → 65,536 | 2,734,502 → 865,202 | 3 → 3 |
| nested (on) | 65,536 | 70.457 → 71.699 (+1.76%) | 2.348 → 2.348 (+0.00%) | 65,507 → 65,507 | 5,792,959 → 5,792,959 | 3 → 3 |
| one-kib (on) | 1,024 | 2.291 → 2.271 (-0.88%) | 2.348 → 2.348 (+0.00%) | 1,012 → 1,012 | 3,344 → 2,736 | 2 → 2 |
| keys-128 (on) | 65,536 | 38.406 → 6.400 (-83.34%) | 2.598 → 2.348 (-9.62%) | 65,524 → 11,264 | 2,250,947 → 0 | 3 → 0 |
| keys-1024 (on) | 65,536 | 36.015 → 29.090 (-19.23%) | 2.598 → 2.598 (+0.00%) | 65,524 → 65,524 | 2,394,637 → 1,668,690 | 3 → 3 |
| keys-128 (on) | 16,777,216 | 18.834 → 5.917 (-68.58%) | 7.098 → 2.348 (-66.92%) | 4,719,104 → 41,984 | 0 → 0 | 0 → 0 |
| keys-128 (off) | 65,536 | 37.995 → 6.286 (-83.46%) | 2.598 → 2.348 (-9.62%) | — | — | — |
| keys-128 (off) | 16,777,216 | 18.243 → 5.688 (-68.82%) | 7.098 → 2.348 (-66.92%) | — | — | — |
| keys-1024 (off) | 65,536 | 35.883 → 29.154 (-18.75%) | 2.598 → 2.598 (+0.00%) | — | — | — |

Both integer workloads have 65,536 values. With 128 keys repeated 512 times,
the candidate fits in 64 KiB. The 16 MiB control fits on both builds. To force
both to spill at 64 KiB, use 1,024 keys repeated 64 times. Keep those timings
separate from the historical 128-key runs. At 1 KiB, both builds spill and
perform 2 merge passes on 192 integers (`1 2 1` repeated 64 times).
The nested control groups 30,000 rows by status and then by 17 part IDs.

**Stable tools on ASCII string keys**

[Survey method](../benchmarks/repeated-counts/survey/method.json) · [Tool identities](../benchmarks/repeated-counts/survey/identities.json) · [Command templates](../benchmarks/repeated-counts/survey/templates.json) · [Input digests](../benchmarks/repeated-counts/survey/inputs.json) · [Probe results](../benchmarks/repeated-counts/survey/probes.jsonl) · [Decisions](../benchmarks/repeated-counts/survey/decisions.json)

Use the published `rjaq` on the same input without a grouping budget.
The first command reads a regular file on standard input. The second passes its name.
Each measurement includes parsing, grouping, ordering and serialization.

```sh
rjaq -cs 'group_by(.status) | map(length)' < status.jsonl
rjaq -cs 'group_by(.status) | map(length)' status.jsonl
```

Cells show elapsed ms / peak RSS MiB for 30,000 rows. The `high` case uses
30,000 distinct descending keys. The other cases change the order of two keys.
Mixed key types and repeated object member names have separate correctness checks
(✓ matched, × differed, — no separate probe). The timings cover string keys only.

**Identical command on standard input**

| Command | ok-err-ok | high | err-ok-ok | Mixed | Duplicate |
| --- | --- | --- | --- | --- | --- |
| rjaq | 6.516 / 2.348 | 10.034 / 5.848 | 6.530 / 2.348 | ✓ | ✓ |
| jq | 54.120 / 19.102 | 52.539 / 25.828 | 51.845 / 19.102 | ✓ | ✓ |
| jaq | 25.432 / 34.781 | 29.039 / 36.770 | 23.281 / 34.766 | ✓ | ✓ |
| gojq | 44.777 / 27.531 | 54.199 / 31.281 | 45.418 / 27.281 | ✓ | ✓ |
| qj | 24.175 / 22.199 | 21.031 / 22.133 | 23.360 / 22.133 | ✓ | ✓ |
| tq | 37.784 / 43.047 | 45.012 / 43.336 | 37.447 / 43.055 | ✓ | ✓ |

**Native SQL on standard input**

| Command | ok-err-ok | high | err-ok-ok | Mixed | Duplicate |
| --- | --- | --- | --- | --- | --- |
| sq | 629.917 / 111.984 | 629.924 / 99.566 | 623.318 / 101.137 | × | ✓ |

**Native queries on a file**

| Command | ok-err-ok | high | err-ok-ok | Mixed | Duplicate |
| --- | --- | --- | --- | --- | --- |
| rjaq-file | 6.590 / 2.348 | 10.304 / 5.848 | 6.640 / 2.348 | — | — |
| duckdb-single | 51.209 / 54.355 | 54.138 / 53.613 | 50.516 / 54.199 | × | × |
| duckdb | 51.267 / 54.414 | 55.159 / 58.434 | 51.180 / 54.695 | × | × |
| duckdb-eight | 51.344 / 53.242 | 55.881 / 61.695 | 50.305 / 53.672 | × | × |
| polars | 326.234 / 73.109 | 322.428 / 80.645 | 321.582 / 72.684 | × | × |
| yq | 231.237 / 201.395 | 415.845 / 238.645 | 221.963 / 184.395 | × | ✓ |
| fx | 66.865 / 60.707 | 99.173 / 59.758 | 67.362 / 60.008 | × | ✓ |
| fq-file | 13217.760 / 90.285 | 13086.608 / 96.023 | 13102.171 / 90.379 | ✓ | ✓ |
| jello | 91.291 / 22.289 | 94.372 / 24.902 | 87.718 / 22.289 | × | ✓ |
| trdsql | 26.908 / 17.715 | 31.718 / 17.965 | 26.671 / 17.637 | × | ✓ |
| sjq-lines | 60.404 / 24.070 | 56.541 / 30.258 | 64.113 / 24.074 | ✓ | ✓ |
| mlr-lines | 98.239 / 101.395 | 126.656 / 108.879 | 94.338 / 101.332 | × | ✓ |

**Ordered records with an n column**

| Command | ok-err-ok | high | err-ok-ok | Mixed | Duplicate |
| --- | --- | --- | --- | --- | --- |
| qsv | 21.892 / 59.695 | 25.188 / 66.770 | 21.902 / 60.086 | × | × |
| dsq | 80.801 / 64.602 | 118.225 / 65.469 | 78.683 / 68.098 | × | ✓ |
| logq | 5.363 / 6.086 | 12.102 / 8.816 | 5.252 / 6.086 | × | ✓ |

**Other settings for the same executable**

| Command | ok-err-ok | high | err-ok-ok | Mixed | Duplicate |
| --- | --- | --- | --- | --- | --- |
| tq-file | 36.036 / 42.906 | 43.083 / 42.527 | 35.384 / 42.574 | ✓ | ✓ |
| tq-raised | 35.879 / 42.559 | 42.473 / 42.555 | 35.121 / 42.578 | ✓ | ✓ |

DuckDB reads only `status` as `VARCHAR` with 1, 2 or 8 threads. Its 2 GB setting
reads back as 1.8 GiB. Polars reads strings and aggregates in streaming mode.
Miller parses each line explicitly. sq reads a regular file on standard input.
For qsv, dsq and logq the checker compares each ordered `n` column against its own
exact byte format. The extra tq settings reuse the same executable.
The other tools do not report equivalent spill counters. Database limits, RSS and
rjaq grouping charges measure different resources.

**Exclusions**

[Reader controls](../benchmarks/repeated-counts/survey/controls.json) · [Repeated probes](../benchmarks/repeated-counts/survey/repeat.json) · [Source checks](../benchmarks/repeated-counts/survey/source-only.json)

| Command or project | Reason |
| --- | --- |
| sjq | Both invalid tails leak counts despite exit 2. See sjq-lines. |
| zq | Signal 11 with 30,000 keys. Both invalid tails leak counts. Duplicate fields differ. |
| qq | Invalid tails send diagnostics to stdout with exit 1. |
| fq | Reads one value. The tiny case gives [1]. See fq-file. |
| mlr | The JSONL reader emits [1,2] and exits 1 on malformed input. See mlr-lines. |
| dasel | Rejected JSONL mode. An array wrapper changes the input. |
| jql | Projects status per line. No grouped count found. |
| jg | Projects status or counts all matches. |
| jj | Projects values or counts all matches. |
| jp | JSONL projection returns null. Array mode also rejects group_by. |
| qq-file | File mode also sends errors to stdout. |
| jsift | First-seen order. ORDER BY becomes a filename. Both invalid tails exit 0 with partial groups. |
| zq-lines | Extra checks hit signal 11 in 2 of 6 high runs and 4 of 6 err/ok/ok runs. |
| jdx | The non-interactive wildcard returned rows on all 3 large inputs. It rejected the grouped count. |
| jqp | Interactive query UI. No one-shot command in the documented flags. |
| jless | Interactive viewer. No grouped count command found. |
| gron | Flattening requires another tool to group. |
| pyyaml | YAML parser. No comparable JSONL grouping command. |

The survey tested 37 commands on 10 inputs. It retained 23 configurations and
added a named-file rjaq control for timing. Each string-key configuration must
match sorted counts and reject both malformed tails without emitting partial output.
The compressed lookup in `survey/output-text.json.gz` omits 2 Polars tracebacks
with local paths. The probes retain their byte counts and digests.

The runner executed one command at a time without network access, using a
private working directory and regular output files. Each timed job had 1 warm-up
and 5 measured rounds. The order within each group and input varied with seed 617.
Time and peak RSS use separate medians. A failed round excludes the result.
Each invocation was limited to 120 seconds, 4 GiB RSS and 16 GiB of virtual address space.

**Verify the saved run offline**

Start at the repository root. The original reports are
`final/report.md` and `final/report.zh-CN.md` in the evidence directory below.
Use a trusted checkout and Python with assertions enabled. The check reconstructs
the inputs and expected outputs, then reads 684 observations (120 controls, 94
warm-ups and 470 timed runs). It verifies the summaries and both original reports
without running benchmarks, contacting a server or requiring local tool paths.

```sh
set -eu
cd docs/benchmarks/repeated-counts
sha256sum --strict --check SHA256SUMS
(cd survey && sha256sum --strict --check SHA256SUMS)
python3 -EB check.py final --formal
```

`plan.py` and `survey/inputs.py` define the workloads. `measure.py` runs them.
The offline check verifies consistency. To authenticate the measured executables,
compare the local files and proofs with the recorded identities.

**Prepare a new run**

Use Linux x86-64 with AVX2, Python, Git, GNU time, `prlimit`, `taskset` and
`libseccomp`. For measurements, work in a private copy of the evidence directory. Set these shell variables to absolute paths.

- `REPO` is a clean checkout of the commit introducing the measured tool
  inventory, before the grouping benchmark inputs changed. The manifest records
  direct dependencies under `helpers`, `stable_inventory` and `formula_sha256`.
  The saved run did not identify this checkout by commit. For a reproducible
  reference environment, `REPO.sha256` also pins indirectly imported modules,
  the reviewed tool list digest and the CLI version source. From the evidence
  directory, run the commands below to check all 16 files.
- `SOURCE` is a Git repository containing both revisions in `final/builds.json`.
  These identify the two source builds. Their own tool inventory predates this survey.
- `PATHS` points to a private copy of [paths.example.json](../benchmarks/repeated-counts/paths.example.json).
  Replace every example with a local file path. The runner reads literal strings.
- `OUTPUT` names a new sibling of `final` in that copy, such as `replay`.
  This keeps the generated reports’ relative links valid. The runner creates it.

```sh
set -eu
git -C "$REPO" diff --quiet HEAD -- scripts tests docs/benchmarks/stable-tools.json Formula/rjaq.rb src/main.rt
inventory="$PWD/REPO.sha256"
(cd "$REPO" && sha256sum --strict --check "$inventory")
```

Install the [build prerequisites](../development.md#build) and run these commands in a separate clean checkout of each source revision.
Save each executable and its proof before switching builds. Compare the hashes,
Git tree and `src` tree against the build record.

```sh
set -eu
RJAQ_PREBUILT=1 ./scripts/setup.sh
cmp bazel-bin/rjaq bazel-bin/rjaq.verdict
sha256sum bazel-bin/rjaq bazel-bin/rjaq.verdict
```

The `before` and `after` entries each take `program` and either `verdict`
(the matching proof output) or `proofs` (a saved receipt containing the two
`sha256sum` lines above). The separate `rjaq` entry points to the published
executable identified by the release and formula.

**Match the tools**

Use `survey/identities.json` and `docs/benchmarks/stable-tools.json`
in `REPO` to locate each official asset, archive member or documented build.
Check the archive, executable and runtime digests. Each tool needs `program`
and exactly the fields in `files`, including tools excluded from timing.
Keep the completed path map private.

- For `qj`, `qsv` and `jdx`, point `loader` and the named libraries at the
  recorded files. The loader must resolve that exact set at startup.
- For `polars`, supply the interpreter and both original wheels. Keep the
  unpacked package and runtime directories under a common parent. The `program`
  field points to the runtime extension. The runner extracts the verified wheels
  in a fresh directory.

On another host, use the official build instructions and check the same hashes.
If the artifacts differ, refresh the survey and record a separate comparison
with its own evidence. Keep the archived identities unchanged.

**Measure and check**

Return to the private copy of the evidence directory. Set `CPUS` to a list of
8 available logical CPUs on distinct physical cores.
Use a private temporary directory with enough free space. With the inputs and
tools prepared, the runner disables network access and checks the probes before
timing. It runs one command at a time with 1 warm-up and 5 measured rounds per
timed job. The final commands write and verify reports in `OUTPUT`.

```sh
set -eu
taskset -c "$CPUS" python3 -EB measure.py --root "$REPO" --git "$SOURCE" \
  --paths "$PATHS" --builds final/builds.json --output "$OUTPUT" --formal
python3 -EB check.py "$OUTPUT" --builds final/builds.json --formal --render
python3 -EB check.py "$OUTPUT" --builds final/builds.json --formal
```
