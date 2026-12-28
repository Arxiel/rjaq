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

## Counting outcomes under a grouping budget

On 2026-12-28 we counted attempts and successes by model on an AMD EPYC
9K65 running Linux x86-64. With `--max-group-bytes` the first grouping in
the example below retains a representative key, the total count and the number
of truthy flags. The query can rename the input and output fields while
keeping the projections in this order. Missing flags, `null` and `false` do
not count as successes. Zero, an empty string, an empty array and an empty
object do.

```sh
q='group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})'
python3 - <<'PY' > attempts.jsonl
import json
for i in range(2048):
    print(json.dumps({'model':'z' if i%2 else 'a','resolved':i%3==0}, separators=(',',':')))
PY
rjaq -cs --group-stats --json-errors --max-group-bytes 65536 "$q" attempts.jsonl
rjaq -cs --group-stats --json-errors --max-group-bytes 65536 --no-spill "$q" attempts.jsonl
```

Both commands now emit this line. The first used to write 116,950 temporary
bytes with two merge passes. The second used to exit 5 with `spill_disabled`.
The new build charges 2,194 bytes at peak, including index capacity and counts,
and writes no temporary data.

```json
[{"model":"a","attempts":1024,"solved":342},{"model":"z","attempts":1024,"solved":341}]
```

The index stops accepting keys when its load or memory limit is reached.
Sorting and merging then combine partial counts with later rows. The first
equal key supplies the representation in the result. A different projection,
a nested sort, another reduction or a following filter retains its previous plan.
The existing direct count and the ordinary evaluator without a budget also stay separate.

**Workloads and limits**

- `two` is the 2,048-row example above.
- `high` has 34,320 rows and 1,700 distinct keys. Two keys reappear on both
  sides of the fallback. Both builds need disk space and report three merge passes.
- `public` is the complete 369,037,209-byte SWE-smith input from `scripts/public_data.py`.
  Its 3,013 rows contain two string keys and Boolean flags. The first group has
  590 attempts and 162 successes, the second 2,423 attempts and 1,250 successes.
  No messages were stripped before timing.

The group budget covers retained grouping and merge state. The process RSS also
includes the program, current input and other allocations. DuckDB reads explicit
string and Boolean columns with `memory_limit='2GB'` and one, two or eight SQL
threads. This engine setting and the runner's 4 GiB RSS limit measure different resources.

**Development builds**

Every arrow runs from the parent to the changed build. The 64 KiB rows use
`--group-stats` and `--json-errors` with regular-file stdin. The 1 KiB control forces
spilling even on the two-key input. At 16 MiB both builds can keep it in memory.
“Without stats” keeps the 64 KiB budget and omits both diagnostic flags. The
ordinary controls run without a grouping budget. Percentages use unrounded time medians.

**1 core**

| Input | Mode | Peak B | Spill B | Passes | Time ms | Time change | RSS MiB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| two | 64 KiB | 65,488 → 2,194 | 116,950 → 0 | 2 → 0 | 4.322 → 2.237 | -48.24% | 2.348 → 2.293 |
| high | 64 KiB | 65,536 → 65,536 | 4,547,538 → 974,084 | 3 → 3 | 55.947 → 34.164 | -38.93% | 2.598 → 2.543 |
| public | 64 KiB | 65,468 → 2,244 | 606,705 → 0 | 3 → 0 | 365.143 → 357.850 | -2.00% | 2.348 → 2.293 |
| two | 1 KiB | 815 → 973 | 292,180 → 29,840 | 4 → 3 | 26.566 → 7.619 | -71.32% | 2.348 → 2.293 |
| two | 16 MiB | 749,571 → 32,914 | 0 → 0 | 0 → 0 | 2.955 → 2.240 | -24.21% | 3.348 → 2.293 |
| two | Without stats | — | — | — | 4.189 → 2.313 | -44.79% | 2.348 → 2.293 |
| high | Without stats | — | — | — | 56.029 → 34.382 | -38.64% | 2.598 → 2.543 |
| public | Without stats | — | — | — | 364.572 → 357.597 | -1.91% | 2.348 → 2.293 |
| two | Ordinary stdin | — | — | — | 2.576 → 2.653 | +3.00% | 2.348 → 2.293 |
| high | Ordinary stdin | — | — | — | 13.437 → 12.863 | -4.27% | 3.348 → 3.293 |
| public | Ordinary stdin | — | — | — | 356.700 → 354.907 | -0.50% | 2.348 → 2.293 |
| two | Ordinary filename | — | — | — | 3.052 → 2.936 | -3.79% | 2.348 → 2.293 |
| high | Ordinary filename | — | — | — | 12.572 → 13.854 | +10.20% | 3.348 → 3.293 |
| public | Ordinary filename | — | — | — | 357.669 → 356.954 | -0.20% | 2.348 → 2.293 |

**8 cores**

| Input | Mode | Peak B | Spill B | Passes | Time ms | Time change | RSS MiB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| two | 64 KiB | 65,488 → 2,194 | 116,950 → 0 | 2 → 0 | 5.044 → 2.754 | -45.41% | 2.348 → 2.293 |
| high | 64 KiB | 65,536 → 65,536 | 4,547,538 → 974,084 | 3 → 3 | 58.880 → 36.767 | -37.56% | 2.598 → 2.543 |
| public | 64 KiB | 65,468 → 2,244 | 606,705 → 0 | 3 → 0 | 357.732 → 350.676 | -1.97% | 2.348 → 2.293 |
| two | 1 KiB | 815 → 973 | 292,180 → 29,840 | 4 → 3 | 26.626 → 7.420 | -72.13% | 2.348 → 2.293 |
| two | 16 MiB | 749,571 → 32,914 | 0 → 0 | 0 → 0 | 3.305 → 2.526 | -23.58% | 3.348 → 2.293 |
| two | Without stats | — | — | — | 4.838 → 2.640 | -45.44% | 2.348 → 2.293 |
| high | Without stats | — | — | — | 57.683 → 35.399 | -38.63% | 2.598 → 2.543 |
| public | Without stats | — | — | — | 357.319 → 352.904 | -1.24% | 2.348 → 2.293 |
| two | Ordinary stdin | — | — | — | 2.839 → 2.926 | +3.09% | 2.348 → 2.293 |
| high | Ordinary stdin | — | — | — | 13.713 → 12.711 | -7.31% | 3.348 → 3.293 |
| public | Ordinary stdin | — | — | — | 356.537 → 355.807 | -0.20% | 2.348 → 2.293 |
| two | Ordinary filename | — | — | — | 3.032 → 3.115 | +2.73% | 2.348 → 2.293 |
| high | Ordinary filename | — | — | — | 13.015 → 14.145 | +8.68% | 3.348 → 3.293 |
| public | Ordinary filename | — | — | — | 348.290 → 349.020 | +0.21% | 2.348 → 2.293 |

At 64 KiB, the single-core run eliminated all 606,705 temporary bytes and
three merge passes on the public input. Elapsed time fell only 2.00%.
The high-cardinality run cut temporary writes from 4,547,538 to 974,084 bytes.
At 1 KiB the two-key case wrote fewer bytes but its charged peak rose from
815 to 973 bytes. Without a budget, the two-key stdin run took 3.00% longer
and the high-cardinality filename run took 10.20% longer.

With eight cores available and a 64 KiB budget, elapsed time changed by
-45.41%, -37.56% and -1.97% for the two-key, high-cardinality and public inputs,
respectively. The charged peaks, writes and merge passes matched the single-core run.
The largest increase in elapsed time (+8.68%) occurred on the high-cardinality
input read by filename without a grouping budget.

With spilling disabled, both development builds still reject the high-cardinality
case. An unavailable spill directory on that case exits 2 with `spill_io_error`.
Limiting the two-key input to one group exits 5 with `group_limit_exceeded`.
Appending malformed JSON after a pending budget failure still reports `invalid_input`
without emitting a result. The separate tests in `tests/spill.py` cover renamed
fields, duplicate names, mixed keys, numeric spellings and writes that fail.

**Published tools on valid inputs**

Each cell shows the median elapsed time in ms and median peak RSS in MiB. These
measurements use ordinary queries, without the development builds' grouping budget.
Keep the three command families separate. Only verified runs with the same output
bytes and input mode can support a direct cost comparison. Short invocations include
process startup, so small differences can reflect host load.

A six-row Boolean input gates the comparison. The separate scope checks describe
behavior beyond that input. A check mark means the complete ordered
output matched on that probe. The mixed flags include zero, empty containers and
an empty string. The missing-key probe puts the group with a null key first.
The last column shows exit status and stdout bytes after a malformed final record.
In particular DuckDB accepted the trailing comma and returned an extra group.
A successful run on data with Boolean flags does not establish equivalent error handling.

**1 core**

| Same command line | two | high | public | Mixed flags | Missing key | Bad tail |
| --- | --- | --- | --- | --- | --- | --- |
| rjaq | 2.504 / 2.348 | 12.360 / 3.348 | 357.187 / 2.348 | ✓ | ✓ | 5 / 0 |
| jaq | 5.937 / 12.766 | 75.000 / 34.773 | 3,005.893 / 762.781 | ✓ | ✓ | 5 / 0 |
| jq | 6.065 / 2.996 | 92.459 / 23.359 | 2,277.137 / 593.246 | ✓ | ✓ | 5 / 0 |
| qj | 5.395 / 12.250 | 41.102 / 24.203 | 1,147.443 / 493.578 | ✓ | ✓ | 5 / 0 |
| sjq | 5.722 / 3.531 | 100.804 / 32.434 | 1,251.495 / 1,422.309 | ✓ | ✓ | 2 / 88 |

| Native queries | two | high | public | Mixed flags | Missing key | Bad tail |
| --- | --- | --- | --- | --- | --- | --- |
| rjaq | 2.887 / 2.348 | 13.000 / 3.348 | 356.719 / 2.348 | ✓ | ✓ | 5 / 0 |
| duckdb | 44.876 / 49.953 | 48.683 / 53.688 | 330.776 / 129.520 | × | × | 0 / 127 |
| duckdb-eight | 43.669 / 48.457 | 47.986 / 52.703 | 401.768 / 234.285 | × | × | 0 / 127 |
| duckdb-single | 43.395 / 49.699 | 48.166 / 54.199 | 305.937 / 94.078 | × | × | 0 / 127 |
| fq | 1,256.805 / 50.066 | 27,272.559 / 65.227 | 5,298.144 / 2,973.754 | ✓ | × | 5 / 0 |
| fx | 10.309 / 16.457 | 109.257 / 66.574 | 4,701.502 / 2,563.922 | × | × | 1 / 0 |
| jello | 44.316 / 22.289 | 115.436 / 22.801 | 1,036.344 / 26.137 | × | × | 1 / 0 |
| logq | 3.235 / 6.586 | 8.378 / 7.086 | 1,001.376 / 7.359 | ✓ | × | 1 / 0 |
| mlr | 24.057 / 32.941 | 115.067 / 83.441 | 3,606.667 / 732.906 | × | × | 1 / 88 |
| polars | 324.746 / 71.016 | 328.532 / 73.332 | 778.076 / 426.492 | × | ✓ | 1 / 0 |
| qq | 13.314 / 29.160 | 88.177 / 64.465 | 19,380.861 / 1,287.219 | ✓ | ✓ | 1 / 87 |
| tq | 6.986 / 20.531 | 67.249 / 40.566 | 954.488 / 640.629 | ✓ | ✓ | 5 / 0 |
| tq-raised | 7.046 / 20.473 | 67.104 / 40.633 | 938.645 / 640.609 | ✓ | ✓ | 5 / 0 |
| trdsql | 7.166 / 12.137 | 44.795 / 18.637 | 3,365.236 / 152.051 | × | × | 1 / 0 |
| yq | 95.996 / 36.625 | 2,095.041 / 416.895 | 6,393.841 / 2,677.582 | ✓ | ✓ | 1 / 0 |
| sq | 511.872 / 97.180 | 676.081 / 96.555 | 3,445.303 / 1,638.559 | × | ✓ | 1 / 0 |

| Native framing or field order | two | high | public | Mixed flags | Missing key | Bad tail |
| --- | --- | --- | --- | --- | --- | --- |
| dsq | 31.958 / 51.102 | 139.917 / 76.562 | 33,015.896 / 2,915.680 | × | ✓ | 1 / 0 |
| gojq | 6.464 / 7.281 | 90.254 / 35.781 | 2,272.155 / 642.031 | ✓ | ✓ | 5 / 0 |
| qsv | 16.493 / 57.609 | 23.087 / 58.922 | 435.237 / 412.910 | × | × | 1 / 0 |

**8 cores**

| Same command line | two | high | public | Mixed flags | Missing key | Bad tail |
| --- | --- | --- | --- | --- | --- | --- |
| rjaq | 2.699 / 2.348 | 12.704 / 3.348 | 354.957 / 2.348 | ✓ | ✓ | 5 / 0 |
| jaq | 6.591 / 12.801 | 124.807 / 31.055 | 1,104.311 / 816.906 | ✓ | ✓ | 5 / 0 |
| jq | 6.388 / 2.996 | 98.552 / 23.359 | 2,323.224 / 593.246 | ✓ | ✓ | 5 / 0 |
| qj | 5.349 / 12.250 | 50.710 / 21.008 | 319.342 / 504.309 | ✓ | ✓ | 5 / 0 |
| sjq | 6.084 / 3.531 | 98.239 / 32.430 | 1,260.456 / 1,422.055 | ✓ | ✓ | 2 / 88 |

| Native queries | two | high | public | Mixed flags | Missing key | Bad tail |
| --- | --- | --- | --- | --- | --- | --- |
| rjaq | 3.061 / 2.348 | 12.975 / 3.348 | 345.626 / 2.348 | ✓ | ✓ | 5 / 0 |
| duckdb | 44.009 / 48.977 | 50.399 / 53.504 | 177.227 / 129.324 | × | × | 0 / 127 |
| duckdb-eight | 44.328 / 47.680 | 51.186 / 51.953 | 92.240 / 234.230 | × | × | 0 / 127 |
| duckdb-single | 44.266 / 49.184 | 48.533 / 53.219 | 290.389 / 94.062 | × | × | 0 / 127 |
| fq | 902.308 / 41.297 | 19,902.409 / 50.664 | 4,862.853 / 3,121.402 | ✓ | × | 5 / 0 |
| fx | 10.179 / 15.699 | 88.458 / 63.949 | 3,899.587 / 2,538.211 | × | × | 1 / 0 |
| jello | 47.095 / 22.289 | 115.568 / 22.789 | 1,018.781 / 26.125 | × | × | 1 / 0 |
| logq | 3.602 / 6.336 | 8.521 / 6.586 | 179.467 / 13.430 | ✓ | × | 1 / 0 |
| mlr | 20.295 / 32.332 | 88.470 / 70.395 | 3,268.423 / 701.750 | × | × | 1 / 88 |
| polars | 337.016 / 73.410 | 331.205 / 77.727 | 397.588 / 473.668 | × | ✓ | 1 / 0 |
| qq | 12.721 / 29.660 | 80.798 / 60.656 | 18,920.661 / 1,286.910 | ✓ | ✓ | 1 / 87 |
| tq | 25.231 / 20.512 | 76.711 / 46.551 | 913.362 / 640.570 | ✓ | ✓ | 5 / 0 |
| tq-raised | 9.282 / 20.484 | 134.780 / 46.582 | 913.300 / 640.605 | ✓ | ✓ | 5 / 0 |
| trdsql | 7.533 / 12.387 | 42.708 / 18.625 | 3,162.029 / 249.410 | × | × | 1 / 0 |
| yq | 82.308 / 31.645 | 1,304.763 / 347.145 | 4,365.906 / 1,969.375 | ✓ | ✓ | 1 / 0 |
| sq | 500.945 / 95.559 | 740.232 / 97.316 | 3,273.427 / 1,637.848 | × | ✓ | 1 / 0 |

| Native framing or field order | two | high | public | Mixed flags | Missing key | Bad tail |
| --- | --- | --- | --- | --- | --- | --- |
| dsq | 29.070 / 49.926 | 109.273 / 69.832 | 30,403.839 / 2,196.160 | × | ✓ | 1 / 0 |
| gojq | 6.965 / 7.531 | 80.633 / 33.031 | 1,994.708 / 605.281 | ✓ | ✓ | 5 / 0 |
| qsv | 19.168 / 60.406 | 23.811 / 65.031 | 108.861 / 459.578 | × | × | 1 / 0 |

For each CPU set, the first table uses `-c -s` and regular-file stdin. The second uses a filename
except for sq, which takes regular-file stdin. In the third table, gojq takes
the same command as the first table but sorts object fields. qsv and dsq take
filenames. qsv omits the final LF and dsq wraps each ordered row in a string
field. We checked their expected bytes separately. The raised tq setting
only changes the token ceiling.

**Exclusions and evidence**

We checked all 30 peer configurations against the [dated survey](../benchmarks/conditional-counts/survey.json).
The [additional commands and outputs](../benchmarks/conditional-counts/extra.json) cover
jonq and flatjsonl. The [source checks](../benchmarks/repeated-counts/survey/source-only.json)
also explain why interactive viewers, a flattener and a YAML library have no matching command here.

- On the six-row control, zq repeated the first key and whole-input counts for every group.
  On both CPU sets, the two-key run exited 0 with incorrect counts. The
  high-cardinality and public runs ended on signal 11, recorded as `-11`.
- jsift summed Boolean values to zero and emitted tabular rows in first-seen order.
- dasel requires conversion for this expression. jdx, jg, jj and jql projected
  rows or fields. jp returned null. Those probes did not produce grouped counts.
- jonq ignored Boolean values in its numeric sum. Counting the field included
  false values. The flatjsonl command extracted a key from each row without grouping.

[Commands, inputs and expected outputs](../benchmarks/conditional-counts/plan.json)

**1 core** [Environment](../benchmarks/conditional-counts/single/manifest.json) · [Semantic probes](../benchmarks/conditional-counts/single/probes.jsonl) · [All rounds](../benchmarks/conditional-counts/single/samples.jsonl) · [Results](../benchmarks/conditional-counts/single/summary.json)

**8 cores** [Environment](../benchmarks/conditional-counts/eight/manifest.json) · [Semantic probes](../benchmarks/conditional-counts/eight/probes.jsonl) · [All rounds](../benchmarks/conditional-counts/eight/samples.jsonl) · [Results](../benchmarks/conditional-counts/eight/summary.json)

**Reproduce the comparison**

Set `REPO` to a clean checkout of the `after` commit in the
[build identities](../benchmarks/conditional-counts/builds.json). Both source commits
must be available there. The earlier `REPO.sha256` belongs to the direct count comparison.
This run has its own helper digests in each manifest. From a checkout containing
this report, check both archives offline. The checker rebuilds the commands, input
and output digests, sample order, decisions and medians without running any measured tool.

```sh
set -eu
d=docs/benchmarks/conditional-counts
expected=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["after"]["revision"])' "$d/builds.json")
test "$(git -C "$REPO" rev-parse HEAD)" = "$expected"
git -C "$REPO" diff --quiet HEAD -- scripts tests docs/benchmarks Formula/rjaq.rb src/main.rt
python3 -EB "$d/audit.py" "$d/single" --root "$REPO"
python3 -EB "$d/audit.py" "$d/eight" --root "$REPO"
```

To measure again, follow the build and path-map instructions above. Use
[the path template](../benchmarks/repeated-counts/paths.example.json) with these
two source builds and the published rjaq. Supply the reviewed peer programs and
runtime files for every entry, including excluded commands. Set `PATHS` to the
completed private path map.

Set `TRACES` to the checked `traces.jsonl`. To prepare it offline, put the pinned
`tool.parquet` and `bfcl.jsonl` from `scripts/public_data.py` in `PUBLIC`. Use the
DuckDB converter pinned in `scripts/release_bench.py`. Set `INPUTS` to a new
private directory. The comparison uses only the SWE input.

```sh
set -eu
python3 -EB - "$REPO" "$PUBLIC" "$INPUTS" <<'PY'
from importlib.metadata import version
from pathlib import Path
import sys
sys.path.insert(0, str(Path(sys.argv[1]) / "scripts"))
import release_bench as bench
if version("duckdb") != bench.CONVERTER:
    raise SystemExit("check the pinned DuckDB converter")
target = Path(sys.argv[3])
target.mkdir()
bench.public_data.fixtures(Path(sys.argv[2]), target, False, bench.ai.compact)
PY
TRACES="$INPUTS/traces.jsonl"
```

The runner checks the complete input digest, the published asset, formula, source
trees, program hashes, proof receipts and loader bindings.
Set `CPUS` to either one logical CPU or one per core on eight distinct physical cores and `OUTPUT` to a new directory.

```sh
set -eu
d=docs/benchmarks/conditional-counts
taskset -c "$CPUS" python3 -EB "$d/record.py" --root "$REPO" \
  --paths "$PATHS" --traces "$TRACES" --out "$OUTPUT" --formal
python3 -EB "$d/audit.py" "$OUTPUT" --root "$REPO"
```

The `cases.py` workloads and `record.py` runner use regular files, an isolated
environment and one command at a time without network access. Timings include
startup, parsing, grouping and serialization. Input preparation, output verification
and the semantic probes are outside the timer. GNU time records peak RSS.
After one warm-up, five measured rounds vary command order within each case and
family using seed 617. A failed round, a 120-second timeout or exceeding 4 GiB
RSS excludes that result. All observations remain available to the
`audit.py` offline checker.
