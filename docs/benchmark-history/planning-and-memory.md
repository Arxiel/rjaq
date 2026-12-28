# Planning, summaries and memory

English | [简体中文](planning-and-memory.zh-CN.md)

[Benchmark history](../ai-benchmarks.md)

## Input planner integration

The [combined check for #44](https://github.com/Constantine3/rjaq/issues/44)
tested the three optimizations on one build. All 13 target filters met
their time and memory limits together in batches 2, 4 and 5. Two different
group counts exceeded their time limits once each. Both passed their two
rechecks. The full-input control still used 93.520 MiB.

Both source builds identify themselves as `rjaq 0.14.0`. The baseline
precedes the introduction of the planner. The candidate includes all
[nine changes](../ai-benchmarks.md#what-the-checks-cover).

| Source | Executable SHA-256 |
|---|---|
| Before, [`9c8e41a`](https://github.com/Constantine3/rjaq/commit/9c8e41a7e518b764bda4921153aac8eb29c0137e) | `1508de1a60092027088dd39ee565ded7d269c0c88de0fa30239db7e78bfc423c` |
| Candidate, [`9c9ff4b`](https://github.com/Constantine3/rjaq/commit/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b) | `c5a76c7a068cb8b36672fdb04fa42483e91f158e55f18339a15718069d6c5e59` |

### Results on the same build

These tables use the last complete batch, with one warmup and five
interleaved rounds per filter and build. Cells give independent medians
of **wall time in ms / peak RSS in MiB**. Time change compares the two
builds. The ratio compares each candidate time to the first candidate
time in its family. All runs matched the expected stdout including the
final newline, with empty stderr and exit status 0.

| Filter ID | `9c8e41a` | `9c9ff4b` | Time change | Ratio |
|---|---:|---:|---:|---:|
| `path.direct` | 11.693 / 2.328 | 11.194 / 2.059 | -4.27% | 1.000× |
| `path.pipe` | 21.352 / 34.578 | 11.531 / 2.059 | -46.00% | 1.030× |
| `path.parenthesized` | 20.990 / 34.578 | 11.578 / 2.059 | -44.84% | 1.034× |
| `path.quoted` | 11.492 / 2.328 | 11.394 / 2.059 | -0.85% | 1.018× |
| `fold.map` | 10.873 / 2.328 | 10.994 / 2.344 | +1.11% | 1.000× |
| `fold.parenthesized` | 13.935 / 26.633 | 11.178 / 2.344 | -19.78% | 1.017× |
| `fold.identity` | 14.389 / 26.602 | 11.286 / 2.344 | -21.57% | 1.027× |
| `fold.collect` | 11.032 / 2.328 | 11.238 / 2.344 | +1.86% | 1.022× |
| `group.count` | 41.863 / 6.078 | 40.866 / 6.094 | -2.38% | 1.000× |
| `group.identity` | 112.074 / 93.652 | 40.736 / 6.094 | -63.65% | 0.997× |
| `group.tail` | 111.078 / 93.652 | 41.567 / 6.094 | -62.58% | 1.017× |
| `group.quoted` | 41.209 / 6.078 | 40.649 / 6.094 | -1.36% | 0.995× |
| `group.key-identity` | 254.132 / 117.406 | 40.870 / 6.094 | -83.92% | 1.000× |
| `group.ordinary` | 109.870 / 93.512 | 112.412 / 93.520 | +2.31% | 2.751× |

- [Object paths](../ai-benchmarks.md#fixed-object-paths) returned `314` past a 32 MiB prompt.
  The two new forms took at most 11.578 ms against a 15.993 ms limit.
- [Array folds](../ai-benchmarks.md#streaming-map-and-add) returned `16384` for 16,384 rows.
  The two new forms took at most 11.286 ms against a 15.742 ms limit.
- [Distinct counts](../ai-benchmarks.md#counting-distinct-groups) returned `100000` on
  200,000 rows. The three new forms took at most 41.567 ms against a
  55.126 ms limit. The function wrapper in `group.ordinary` forces the
  ordinary evaluator and is excluded from the targets.

The time limit is 1.25 times the candidate reference median plus 2 ms
for paths and folds, and 1.30 times that median plus 2 ms for counts.
All five batches had the same candidate median peaks of 2.059 MiB for
paths, 2.344 MiB for folds and 6.094 MiB for indexed counts, below the
respective limits of 8, 8 and 12 MiB.

| General control | `9c8e41a` | `9c9ff4b` | Time change |
|---|---:|---:|---:|
| `copy` | 178.462 / 2.328 | 181.984 / 2.059 | +1.97% |
| `dynamic` | 222.118 / 2.328 | 221.060 / 2.059 | -0.48% |
| `update` | 244.860 / 2.328 | 248.854 / 2.059 | +1.63% |
| `sort` | 91.776 / 84.688 | 91.852 / 84.695 | +0.08% |
| `input` | 93.202 / 2.293 | 92.820 / 2.309 | -0.41% |
| `int` | 13.879 / 2.293 | 13.746 / 2.309 | -0.95% |

### Rechecks and raw samples

We repeated both suites twice after `group.identity` exceeded its limit
in batch 1, then twice more after `group.tail` exceeded its limit in
batch 3. The table shows each batch separately. Bold times exceeded the
limit computed from that batch's unrounded `group.count` median. Each
pair of reports has 40 rows and 200 timed samples.

| Batch | Samples | Reference ms | Limit ms | `group.identity` ms | `group.tail` ms | Largest general slowdown |
|---|---|---:|---:|---:|---:|---:|
| 1 | [general](../benchmarks/general-planner-9c9ff4b-1.jsonl) · [equivalent](../benchmarks/equivalent-planner-9c9ff4b-1.jsonl) | 43.672 | 58.774 | **62.099** | 42.920 | `dynamic` +1.06% |
| 2 | [general](../benchmarks/general-planner-9c9ff4b-2.jsonl) · [equivalent](../benchmarks/equivalent-planner-9c9ff4b-2.jsonl) | 45.290 | 60.877 | 45.195 | 43.879 | `copy` +2.75% |
| 3 | [general](../benchmarks/general-planner-9c9ff4b-3.jsonl) · [equivalent](../benchmarks/equivalent-planner-9c9ff4b-3.jsonl) | 42.202 | 56.862 | 41.201 | **57.625** | `copy` +3.18% |
| 4 | [general](../benchmarks/general-planner-9c9ff4b-4.jsonl) · [equivalent](../benchmarks/equivalent-planner-9c9ff4b-4.jsonl) | 41.327 | 55.725 | 40.919 | 41.235 | `update` +1.62% |
| 5 | [general](../benchmarks/general-planner-9c9ff4b-5.jsonl) · [equivalent](../benchmarks/equivalent-planner-9c9ff4b-5.jsonl) | 40.866 | 55.126 | 40.736 | 41.567 | `copy` +1.97% |

No general control slowed by both more than 10% and more than 2 ms,
or added over 2 MiB of peak RSS in any batch. The largest increases
were 3.18% in time and 0.016 MiB in peak RSS. Measurements are local
to this machine. CPU affinity still allows contention and variation
in clock speed.

### What the checks cover

Both binaries passed [2,206 planner comparisons](../../tests/planner.py)
against the ordinary evaluator, including 94 independently specified
answers. Replaying the same 2,206 commands across the two builds also
matched stdout and stderr byte for byte and preserved every exit status.

- A bad escape after a requested field still invalidated that record.
  An earlier valid record kept its output.
- With `-e`, the [four array folds](../ai-benchmarks.md#error-order-and-fallback) returned
  `null` and exited 1 on an empty array. When addition failed before a
  later lookup, the lookup error took precedence.
- On two distinct IDs, the [group limit checks](../ai-benchmarks.md#explicit-group-limits)
  preserved the direct count's statuses 0 and 5 and the three identity
  forms' usage status 2 in both text and JSON diagnostics.

The candidate passed 238 native tests, including all 128 combinations of
input modes and limits, 42 differential cases, 1,027 streaming comparisons,
15 agent CLI tests and 380 spill checks plus formatting comparisons.
The [stream scale suite](../../tests/stream_scale.py) passed at 1 GiB.
Both the executable and native test harness matched their Rattle verdicts
byte for byte.

Rattle checks necessary and sufficient **mode conditions** for trying a
reader and the precedence of unmatched limits. In an isolated copy of the source,
we tested two changes separately. Removing `!self.null_input` failed
`events_require`, and adding `!self.seq` failed `events_accept`. Both
failures occurred at the theorem step with the original contracts.
Filter recognition and output equivalence are tested separately.
See the [guide](../guide.md#examples-of-checked-contracts).

<details>
<summary>All nine changes in the measured build</summary>

| Issue | Merged PR | Implementation in `9c9ff4b` |
|---|---|---|
| [#35](https://github.com/Constantine3/rjaq/issues/35) | [#48](https://github.com/Constantine3/rjaq/pull/48) | [Six general queries with independent expected outputs](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/scripts/bench-queries.py#L37-L65) |
| [#36](https://github.com/Constantine3/rjaq/issues/36) | [#49](https://github.com/Constantine3/rjaq/pull/49) | [Fourteen spellings, including the whole-input control](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/scripts/bench-queries.py#L67-L108) |
| [#37](https://github.com/Constantine3/rjaq/issues/37) | [#52](https://github.com/Constantine3/rjaq/pull/52) | [One reader choice per file before reading input](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner.rt#L30-L84) |
| [#38](https://github.com/Constantine3/rjaq/issues/38) | [#58](https://github.com/Constantine3/rjaq/pull/58) | [Mode eligibility and precedence of unmatched limits](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner/mode.rt) |
| [#39](https://github.com/Constantine3/rjaq/issues/39) | [#59](https://github.com/Constantine3/rjaq/pull/59) | [Planned execution compared with a whole-record reader](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner/tests/reference.rt) |
| [#40](https://github.com/Constantine3/rjaq/issues/40) | [#60](https://github.com/Constantine3/rjaq/pull/60) | [Read-only view of stages, grouping and path steps](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner/view.rt) |
| [#41](https://github.com/Constantine3/rjaq/issues/41) | [#61](https://github.com/Constantine3/rjaq/pull/61) | [Full object paths through pipes and parentheses](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner.rt#L90-L112) |
| [#42](https://github.com/Constantine3/rjaq/issues/42) | [#68](https://github.com/Constantine3/rjaq/pull/68) | [Eager map and add across a grouped prefix or identity](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/aggregate.rt#L464-L488) |
| [#43](https://github.com/Constantine3/rjaq/issues/43) | [#67](https://github.com/Constantine3/rjaq/pull/67) | [Distinct count using just the key index](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/aggregate.rt#L507-L531) |

</details>

### Repeating the planner comparison

The runs used CPU 26 on Linux x86-64 (AMD EPYC 9K65), GNU time 1.9,
Python 3.15.3 and Rattle [`3237c14`](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56).
[Build](../guide.md#build) the unmodified baseline and save its executable
at `$BEFORE` before building the candidate. From the candidate checkout,
choose the same available CPU for both programs. The following commands
produce and check one new batch.

```sh
BEFORE=./out/issue-44/rjaq-9c8e41a
for suite in general equivalent; do
  taskset -c 26 python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 > "$suite.jsonl" || exit 1
  python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 --check-report "$suite.jsonl" || exit 1
done
```

To check a saved batch without timing it again, use only the second
command with the corresponding JSONL path. The [checker](../../scripts/bench-queries.py)
requires matching executable hashes and argument paths and recomputes
medians and ratios. Compare those values with the limits above.

## Wide summary objects

For [#57](https://github.com/Constantine3/rjaq/issues/57), the [summary
reader](../../src/aggregate/summary.rt) visits the input tree once to put
borrowed plans in their output positions. It finishes each plan only
when its column is reached. An error in an earlier column still wins,
including when a duplicate output name would replace that value. Missing
arrays still use the ordinary expression. An empty array can yield a
completed `null`. Up to four slots fit inline, and a plain projection
allocates no fold index.

The native test counts one registration and one lookup per fold for one
batch, including reversed registration order. At 128 and 2,048 columns
that is 256 and 4,096 visits respectively. Searching from the beginning
each time previously required 2,098,176 comparisons at the larger width.

Linux x86-64, AMD EPYC 9K65, logical CPU 26, GNU time 1.9 and Python 3.15.3.
After one warmup per case and executable, we ran 7 shuffled rounds
with seed 617. Cells show median **ms / peak RSS in MiB**. Time includes
process startup. Each run checked complete stdout against a Python
reference, empty stderr and exit status 0. Percentages use the displayed
medians. Both source builds reported `rjaq 0.14.0`.

| Source | Executable SHA-256 |
|---|---|
| [`24f93b4`](https://github.com/Constantine3/rjaq/commit/24f93b4b58fa9d948035144014f1506ae7ee7536) | `b192741b313355e903a17e306549b3a70f115d2cefe19d9c08da5ccf336ef9f0` |
| [`357d112`](https://github.com/Constantine3/rjaq/commit/357d11259512148725e5f4fcb364d6168b95afc2) | `89be3039bf8c2e4ee86fadccc333247298343b8487499531a97db6e860781e12` |

Each query builds a fixed object with keys `f0` through the final
column. For 256 copies of `{"x":[1,2],"n":2}`, both `(.x|length)`
and `.n` write 2 in each column. On 256 copies of `{"x":[],"n":null}`,
column I of the distinct case uses `(.x|map(.kI)|add)` and writes `null`.
All 15 complete outputs matched their independent JSON byte strings.

| Width and case | `24f93b4` | `357d112` | Time change | RSS change |
|---|---:|---:|---:|---:|
| 128 · repeated | 7.709 / 2.602 | 5.955 / 2.602 | -22.75% | 0.00% |
| 128 · plain | 7.531 / 2.066 | 7.423 / 2.066 | -1.43% | 0.00% |
| 128 · distinct | 7.630 / 2.852 | 5.857 / 2.852 | -23.24% | 0.00% |
| 256 · repeated | 18.349 / 3.102 | 10.679 / 3.102 | -41.80% | 0.00% |
| 256 · plain | 13.548 / 2.316 | 13.433 / 2.316 | -0.85% | 0.00% |
| 256 · distinct | 17.657 / 3.352 | 10.616 / 3.352 | -39.88% | 0.00% |
| 512 · repeated | 37.796 / 3.602 | 20.067 / 3.602 | -46.91% | 0.00% |
| 512 · plain | 25.082 / 2.566 | 25.253 / 2.566 | +0.68% | 0.00% |
| 512 · distinct | 38.027 / 4.102 | 20.202 / 4.102 | -46.87% | 0.00% |
| 1024 · repeated | 119.578 / 4.602 | 40.170 / 4.602 | -66.41% | 0.00% |
| 1024 · plain | 49.012 / 3.066 | 49.416 / 3.066 | +0.82% | 0.00% |
| 1024 · distinct | 116.182 / 5.602 | 40.144 / 5.602 | -65.45% | 0.00% |
| 2048 · repeated | 381.896 / 6.602 | 85.598 / 6.602 | -77.59% | 0.00% |
| 2048 · plain | 100.101 / 4.066 | 101.716 / 4.066 | +1.61% | 0.00% |
| 2048 · distinct | 379.628 / 10.039 | 85.017 / 10.039 | -77.61% | 0.00% |

At 2,048 columns, repeated and distinct folds took 22.41% and 22.39%
of their earlier times. Doubling the width from 1,024 increased time
by factors of 2.13 and 2.12. Median RSS was unchanged throughout the
sweep. Plain-field time increased up to 1.61% at the widest setting.
The largest general slowdown was 0.52% for sorting.

| General control | `24f93b4` | `357d112` | Time change | RSS change |
|---|---:|---:|---:|---:|
| `copy` | 180.169 / 2.066 | 180.563 / 2.066 | +0.22% | 0.00% |
| `dynamic` | 221.137 / 2.066 | 217.501 / 2.066 | -1.64% | 0.00% |
| `update` | 247.695 / 2.066 | 246.409 / 2.066 | -0.52% | 0.00% |
| `sort` | 90.791 / 84.703 | 91.264 / 84.703 | +0.52% | 0.00% |
| `input` | 95.520 / 2.316 | 93.696 / 2.316 | -1.91% | 0.00% |
| `int` | 14.394 / 2.316 | 13.970 / 2.316 | -2.95% | 0.00% |

Raw samples and output hashes — [summary](../benchmarks/summary-slots-24f93b4.jsonl) · [general](../benchmarks/general-slots-24f93b4.jsonl).

Save the earlier executable as `./out/24f93b4`, build the second revision
with `bazel build //:rjaq` and run from the repository root. To validate
the committed reports directly, skip the timing command and pass
`docs/benchmarks/$suite-slots-24f93b4.jsonl` to `--check-report`.

```sh
for suite in summary general
do
  set -- --suite "$suite" --rjaq ./bazel-bin/rjaq --before ./out/24f93b4 --repeat 7 --seed 617
  taskset -c 26 python3 scripts/bench-queries.py "$@" > "out/$suite.jsonl" || exit 1
  python3 scripts/bench-queries.py "$@" --check-report "out/$suite.jsonl" || exit 1
done
```

## Streaming map and add

The [#42 change](https://github.com/Constantine3/rjaq/issues/42) lets
`(.rows | map(.n)) | add` and `.rows | map(.n) | . | add` read one array
item at a time. The first row below already used this path. The last row
uses the existing array collection rule. Each of the 16,384 items contains
`"n":1` and a 1 KiB `name` string. Every run printed `16384` followed by a
newline, with exit status 0 and empty stderr.

Both source builds report `rjaq 0.14.0`. The parent is
[`547b82e`](https://github.com/Constantine3/rjaq/commit/547b82ef1420d5d6bb76c227e32c6746b2c93e75).
The [equivalent queries](../benchmarks/equivalent-map-add-547b82e.jsonl)
and [general controls](../benchmarks/general-map-add-547b82e.jsonl) identify
the binaries by SHA-256. Both builds ran on CPU 26 on Linux x86-64
(AMD EPYC 9K65) with Python 3.15.3 and GNU time 1.9. Each build and
filter had one warmup and five interleaved runs with seed 617.

Cells give independent medians of **wall time in ms / peak RSS in MiB**.
The last column divides the new time by the new time for the first filter.

| Filter | `547b82e` | With #42 | Time change | Relative to first row |
|---|---:|---:|---:|---:|
| `.rows \| map(.n) \| add` | 11.133 / 2.344 | 10.999 / 2.344 | -1.20% | 1.000× |
| `(.rows \| map(.n)) \| add` | 13.969 / 26.609 | 11.149 / 2.344 | -20.19% | 1.014× |
| `.rows \| map(.n) \| . \| add` | 14.099 / 26.613 | 11.109 / 2.344 | -21.21% | 1.010× |
| `[.rows[].n] \| add` | 11.212 / 2.344 | 11.151 / 2.344 | -0.54% | 1.014× |

Both new cases ran below the 15.75 ms limit (1.25 times the first row
plus 2 ms). All four filters stayed below 8 MiB. As a separate check,
increasing each `name` to 64 KiB (1 GiB in total) under a 320 MiB address
space limit gave the same answer and 2.34 MiB peak RSS for each filter
on the updated build.

### Error order and fallback

The two new forms require ordinary JSON records, a fixed array path,
a single mandatory field path as the built-in `map` argument and the
zero-argument built-in `add`. The planner keeps the original filter for
missing or non-array targets. User definitions, multi-result mappers and
mappers reading `input` keep their existing execution paths.

On a valid record, a later field lookup can still take precedence over
an earlier addition error. To replay this case and the empty array, run
each command separately with `-e`.

```sh
printf '%s\n' '{"rows":[]}' | ./bazel-bin/rjaq -ce '(.rows | map(.n)) | add'
printf '%s\n' '{"rows":[{"n":1},{"n":"s"},false]}' | ./bazel-bin/rjaq -ce '.rows | map(.n) | . | add'
```

For all four filters, the empty array prints `null` and exits 1. The second
input gives `Error: cannot index false with "n"`, empty stdout and exit 5.
The [CLI tests](../../tests/planner.py) also check a zero-seeded
`reduce .rows[].n as $n (0; . + $n)`. It prints `0` for the first input
and reports `Error: cannot calculate 1 + "s"` for the second. Invalid JSON
anywhere in the record takes precedence over either evaluation error.

<details>
<summary>General controls, object paths and distinct counts</summary>

The first six rows are general controls. None slowed by both more than
10% and more than 2 ms or added more than 2 MiB of peak RSS. The largest
relative slowdown among these controls was 1.03% for `int`. Across both
suites the largest was 4.03% for `group.count`. The ordinary group control
still reads whole records. These are local measurements.

| Case | `547b82e` | With #42 | Time change |
|---|---:|---:|---:|
| `copy` | 182.453 / 2.309 | 181.996 / 2.059 | -0.25% |
| `dynamic` | 221.378 / 2.309 | 223.552 / 2.059 | +0.98% |
| `update` | 246.825 / 2.309 | 249.184 / 2.059 | +0.96% |
| `sort` | 93.522 / 84.699 | 92.185 / 84.695 | -1.43% |
| `input` | 94.295 / 2.309 | 92.531 / 2.309 | -1.87% |
| `int` | 13.540 / 2.309 | 13.679 / 2.309 | +1.03% |
| `path.direct` | 11.688 / 2.309 | 11.507 / 2.059 | -1.55% |
| `path.pipe` | 11.616 / 2.309 | 11.341 / 2.059 | -2.37% |
| `path.parenthesized` | 11.639 / 2.309 | 11.403 / 2.059 | -2.03% |
| `path.quoted` | 11.677 / 2.309 | 11.381 / 2.059 | -2.53% |
| `group.count` | 39.971 / 6.094 | 41.582 / 6.094 | +4.03% |
| `group.identity` | 39.895 / 6.094 | 40.483 / 6.094 | +1.47% |
| `group.tail` | 39.413 / 6.094 | 39.914 / 6.094 | +1.27% |
| `group.quoted` | 39.735 / 6.094 | 40.448 / 6.094 | +1.79% |
| `group.key-identity` | 39.980 / 6.094 | 39.813 / 6.094 | -0.42% |
| `group.ordinary` | 109.258 / 93.523 | 107.137 / 93.520 | -1.94% |

</details>

To repeat the comparison, save the parent executable at `$BEFORE` before
building the updated source. Use the same available CPU for both programs.
The [runner](../../scripts/bench-queries.py) checks full stdout, stderr and
status on every run, including warmups.

```sh
BEFORE=./out/issue-42/rjaq-547b82e
for suite in general equivalent; do
  taskset -c 26 python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 > "$suite.jsonl" || exit 1
  python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 --check-report "$suite.jsonl" || exit 1
done
```

## Single 1 GiB string

Run this rjaq 0.14.0 comparison on a machine with several GiB of free memory
and disk space. It uses CPU 20 and medians of five runs.
The input contains a single 1 GiB ASCII string followed by a usage object.
The fixed path and the streaming path return `314`. The streaming character
count returns `1073741824`. All three jq 1.8.2 queries consistently exited
with status 5 and `Token too long` on this input. The script records this
diagnostic separately and excludes failed runs from performance figures.
A dash indicates an unsupported option. Cells show ms / peak RSS in MiB.

```sh
taskset -c 20 python3 scripts/bench-ai.py --rjaq /path/to/rjaq-0.14.0 \
  --before /path/to/rjaq-0.13.0 --jq /path/to/jq-1.8.2 \
  --jaq /path/to/jaq-3.2.0 --repeat 5 --large-prompt > large.jsonl
```

| Workload | rjaq 0.14.0 | jq 1.8.2 | jaq 3.2.0 |
|---|---:|---:|---:|
| Read token count by fixed path | 294.67 / 2.32 | Token too long | 1488.65 / 2584.52 |
| Read token count via `--stream` | 278.84 / 2.28 | Token too long | — |
| Count characters via `--stream` | 305.80 / 2.28 | Token too long | — |

| Workload | rjaq 0.13.0 | rjaq 0.14.0 |
|---|---:|---:|
| Read token count by fixed path | 302.05 / 2.04 | 294.67 / 2.32 |
| Read token count via `--stream` | 279.00 / 2.04 | 278.84 / 2.28 |
| Count characters via `--stream` | 304.55 / 2.04 | 305.80 / 2.28 |

The separate [0.14.0 release check](https://github.com/Constantine3/rjaq/blob/v0.14.0/tests/stream_scale.py) ran eight queries under
a 320 MiB virtual address space limit. It required each to stay below
8 MiB peak RSS. On 0.14.0 the error scan peaked at 2.03 MiB. The other
seven queries, including sequence recovery and reconstruction of 16,384
array elements one at a time, each peaked at 2.28 MiB.

```sh
git show v0.14.0:tests/stream_scale.py | taskset -c 20 python3 - /path/to/rjaq-0.14.0
```

## Checking for keys and indices

On 2026-12-28, the development build at `41dbbf2` checked membership by
borrowing the matched object field, XJON map value or array item. For a
64 MiB string under `"z"`, `has("z")` used 68,298 KiB peak RSS, down from
133,924 KiB at `76dead6` in the first run. The input is still materialized in memory.

[Builds and SHA-256](../benchmarks/membership-76dead6-41dbbf2-builds.json) · [First pairs](../benchmarks/membership-76dead6-41dbbf2-pairs.jsonl) · [Repeat pairs](../benchmarks/membership-76dead6-41dbbf2-pairs-repeat.jsonl)

Each cell shows the median before → after. Input sizes refer to the string
alone. The object has keys `"a"` and `"z"`, and the array and map use
indices or integer keys 0 and 1. The small value is 1. The `in` rows use
`. as $v | "z" | in($v)` or `. as $v | 1 | in($v)`. Absent keys return
`false`. All other timed probes return `true`.

| Input and query | First ms | First KiB | Repeat ms | Repeat KiB |
|---|---:|---:|---:|---:|
| Object 8 MiB `has("a")` | 8.579 → 9.150 | 11,150 → 11,220 | 8.861 → 8.971 | 11,096 → 11,150 |
| Object 8 MiB `has("z")` | 11.527 → 8.994 | 19,386 → 11,096 | 11.971 → 9.487 | 19,320 → 11,096 |
| Object 8 MiB `has("absent")` | 8.578 → 8.973 | 11,160 → 11,150 | 9.058 → 8.921 | 11,152 → 11,124 |
| Object 8 MiB `in` | 11.769 → 8.914 | 19,388 → 11,100 | 12.214 → 9.314 | 19,298 → 11,132 |
| Object 64 MiB `has("a")` | 57.916 → 58.706 | 68,270 → 68,272 | 59.416 → 59.036 | 68,264 → 68,210 |
| Object 64 MiB `has("z")` | 83.378 → 58.378 | 133,924 → 68,298 | 86.432 → 60.697 | 133,886 → 68,210 |
| Object 64 MiB `has("absent")` | 58.291 → 58.679 | 68,208 → 68,206 | 58.822 → 60.545 | 68,208 → 68,238 |
| Object 64 MiB `in` | 82.991 → 59.220 | 133,862 → 68,278 | 87.030 → 60.164 | 133,800 → 68,298 |
| Array 8 MiB `has(0)` | 8.677 → 8.830 | 11,150 → 11,122 | 8.594 → 8.901 | 11,218 → 11,096 |
| Array 8 MiB `has(1)` | 11.811 → 9.038 | 19,384 → 11,190 | 12.444 → 9.000 | 19,318 → 11,150 |
| Array 8 MiB `has(2)` | 8.308 → 8.503 | 11,152 → 11,222 | 9.197 → 9.320 | 11,158 → 11,096 |
| Array 8 MiB `in` | 11.533 → 8.839 | 19,352 → 11,100 | 11.824 → 9.068 | 19,360 → 11,154 |
| Array 64 MiB `has(0)` | 57.142 → 58.090 | 68,274 → 68,216 | 58.284 → 59.300 | 68,272 → 68,344 |
| Array 64 MiB `has(1)` | 83.783 → 58.989 | 133,804 → 68,342 | 86.606 → 60.823 | 133,830 → 68,338 |
| Array 64 MiB `has(2)` | 56.595 → 57.617 | 68,248 → 68,214 | 58.703 → 60.592 | 68,344 → 68,342 |
| Array 64 MiB `in` | 83.875 → 58.039 | 133,904 → 68,346 | 86.189 → 61.222 | 133,836 → 68,282 |
| Map 8 MiB `has(0)` | 8.551 → 9.003 | 11,258 → 11,100 | 8.990 → 9.056 | 11,166 → 11,100 |
| Map 8 MiB `has(1)` | 11.576 → 8.830 | 19,360 → 11,164 | 12.647 → 9.420 | 19,330 → 11,164 |
| Map 8 MiB `has(2)` | 8.526 → 8.763 | 11,162 → 11,194 | 9.107 → 9.075 | 11,164 → 11,194 |
| Map 8 MiB `in` | 11.568 → 9.045 | 19,432 → 11,234 | 11.937 → 8.920 | 19,460 → 11,168 |
| Map 64 MiB `has(0)` | 57.100 → 58.948 | 68,296 → 68,300 | 59.517 → 61.176 | 68,202 → 68,206 |
| Map 64 MiB `has(1)` | 83.021 → 59.309 | 133,822 → 68,236 | 86.533 → 60.362 | 133,886 → 68,202 |
| Map 64 MiB `has(2)` | 56.730 → 58.020 | 68,206 → 68,266 | 59.726 → 60.146 | 68,236 → 68,296 |
| Map 64 MiB `in` | 82.511 → 57.739 | 133,850 → 68,208 | 84.523 → 60.007 | 133,854 → 68,208 |

All 12 large hits per run took less time and memory, including `in`.
The 12 small-hit and miss controls were 0.7% to 6.7% slower in the first run.
On repeat, 9 were slower, by up to 3.6%. The largest control RSS increase
was 72 KiB. The measurements include process startup.

**Other controls**

[First general run](../benchmarks/membership-76dead6-41dbbf2-general.jsonl) · [Repeat general run](../benchmarks/membership-76dead6-41dbbf2-general-repeat.jsonl) · [Separate sort pairs](../benchmarks/membership-76dead6-41dbbf2-sort.json)

| Control | First ms | First KiB | Repeat ms | Repeat KiB |
|---|---:|---:|---:|---:|
| `copy` | 277.977 → 279.398 | 2,528 → 2,588 | 280.064 → 282.212 | 2,524 → 2,528 |
| `dynamic` | 325.876 → 328.682 | 2,620 → 2,620 | 330.537 → 335.857 | 2,612 → 2,620 |
| `update` | 399.326 → 396.956 | 2,668 → 2,672 | 397.579 → 401.395 | 2,668 → 2,612 |
| `sort` | 208.082 → 264.573 | 85,300 → 85,300 | 200.975 → 215.236 | 85,304 → 85,424 |
| `input` | 161.139 → 161.200 | 2,744 → 2,808 | 163.067 → 160.085 | 2,744 → 2,744 |
| `int` | 20.597 → 20.603 | 2,728 → 2,708 | 20.711 → 20.557 | 2,728 → 2,764 |
| Sort only | 222.674 → 247.322 | 85,362 → 85,424 | 221.168 → 221.909 | 85,360 → 85,424 |

The general sort median rose by 27.15% and 7.10% in the two runs. In 30
additional alternating pairs, it rose by 11.07%. In another 100 pairs it
rose by 0.34%, with the candidate faster in 51 pairs. The size of the
slowdown varied considerably. These controls do not establish its cause.

**Tool survey on 2026-12-28**

The [survey](../benchmarks/membership-76dead6-41dbbf2-survey.json) records exact artifacts, documentation,
decisions, commands, output and exclusions. I checked the published rjaq
binary against its release and formula. Each tool received the 24 inputs
and filters above plus 13 valid boundary cases and 3 malformed inputs.
A match requires exit 0, the expected boolean and LF on stdout, and empty
stderr. A rejection requires a positive exit code, no stdout and a
diagnostic. These are untimed compatibility probes.

| Invocation | Tools | Valid matches per tool | Rejections per tool | Limit |
|---|---|---:|---:|---|
| Same | Published rjaq, jaq | 37 | 3 | All three input shapes matched |
| Same | jq, gojq, qj, sjq | 24 | 3 | Two negative hits differ, integer-key maps fail |
| Same | zq | 23 | 3 | Also fails on the minimum signed index |
| Same | qq | 24 | 0 | Parse errors on stdout |
| Native | fx, jp, DuckDB, jello | 26 | 3 | JSON only |
| Native | yq | 24 | 3 | Two negative hits differ, maps fail |
| Native | dasel | 23 | 3 | Also fails on the minimum signed index |
| Native | Miller | 11 | 3 | Only the object cases match |
| Native | Polars | 12 | 3 | Object cases and the empty array match |
| Different operation | jg, jql, qsv | — | 3 | Count, key list or non-null check |
| Different operation | jj | — | 0 | Counts can succeed on malformed inputs |

The [additional checks](../benchmarks/membership-76dead6-41dbbf2-peers.json)
used the same 40 cases without timing. DuckDB with 1 thread repeats the
original command. The 8-thread run changes only the thread setting.

| Invocation | Tools | Valid matches per tool | Rejections per tool | Limit |
|---|---|---:|---:|---|
| Same | tq | 18 | 3 | The default token limit also rejects 8 JSON cases at 64 MiB |
| Same | fq | 24 | 2 | Accepts the malformed object and returns `false` for both negative hits |
| Higher limit | tq | 26 | 3 | `--max-token-bytes 134217728` admits the large JSON inputs |
| Native | trdsql, DuckDB | 26 | 3 | Both DuckDB settings match the same JSON cases |
| Native | sq | 17 | 3 | Single-record schema check, fails on the empty array and 64 MiB inputs |
| Native | logq | 11 | 3 | Only the object cases match |
| Different operation | jsift | — | 0 | Emits counts |
| Different operation | dsq, jdx | — | 3 | Emit wrapped rows or selected values |

Both source builds matched all 37 valid cases and rejected all 3 bad
inputs. A non-null check would miss a present `null`. Keep membership
independent of truthiness, and test signed indices and typed keys separately.

**Reproduction**

Build each source revision with `RJAQ_PREBUILT=1 ./scripts/setup.sh` and
compare `bazel-bin/rjaq` with `bazel-bin/rjaq.verdict`. Put those binaries
on `PATH` as `before` and `candidate`. Use GNU time, Linux x86-64, UTC and
`LC_ALL=C.UTF-8`. The two runs used one logical CPU each on a shared AMD
EPYC 7K83 host. Choose available CPU numbers locally.

The following replays the recorded case and build order with regular files
on stdin. Discard trial 0 only for medians. A total of 10 measured pairs followed one
warm-up per case, with each build first 5 times. The samples contain wall
nanoseconds, peak KiB and GNU time input and output block counts. Both block
counts were zero for these membership runs. The general suite used 7
then 11 repetitions after warm-up, with each report verified using
`--check-report`. For the sort-only probes, use the same general sort case
with file output and alternate the first executable after each pair,
including one warm-up pair at the start.

```sh
for run in first repeat; do
  cpu=43 seed=617 count=7 suffix=
  if [ "$run" = repeat ]; then cpu=47 seed=701 count=11 suffix=-repeat; fi
  taskset -c "$cpu" python3 - "$suffix" <<'PY'
import hashlib, json, subprocess, sys, tempfile, time
from pathlib import Path

prefix = "docs/benchmarks/membership-76dead6-41dbbf2-pairs"
rows = [json.loads(s) for s in Path(prefix + sys.argv[1] + ".jsonl").read_text().splitlines()]
forms = {"object": b'{"z":"%s","a":1}', "array": b'[1,"%s"]', "map": b'{0:1,1:"%s"}'}
with tempfile.TemporaryDirectory() as d:
    stats = Path(d, "stats")
    for row in rows:
        path = Path(d, row["source"])
        if not path.exists():
            kind, size = path.name.split("-")
            data = forms[kind] % (b"x" * (int(size) << 20)) + b"\n"
            assert hashlib.sha256(data).hexdigest() == row["stdin_sha256"]
            path.write_bytes(data)
    for trial in range(11):
        for row in sorted(rows, key=lambda r: r["pairs"][trial]["position"]):
            order = ["before", "candidate"]
            if row["pairs"][trial]["first"] == "after":
                order.reverse()
            for program in order:
                cmd = ["time", "-q", "-o", stats, "-f", "%M %I %O", program, *row["argv"]]
                with Path(d, row["source"]).open("rb") as f:
                    start = time.perf_counter_ns()
                    p = subprocess.run(cmd, stdin=f, capture_output=True, timeout=60)
                    elapsed = time.perf_counter_ns() - start
                assert p.returncode == 0 and not p.stderr and p.stdout == row["stdout"].encode()
                print(trial, row["case"], program, elapsed, stats.read_text().strip())
PY
  taskset -c "$cpu" python3 scripts/bench-queries.py --suite general \
    --before before --rjaq candidate --seed "$seed" --repeat "$count"
done
```

## Memory and compatibility limits

`--max-groups N` counts distinct keys at the first streaming level under
`-s`. `--max-group-bytes N` shares a limit across active sort buffers,
variable-size accumulator state, merge buffers, supported later stages
and staged JSON output. The current record, scratch space, diagnostics,
fixed control structures and whole-array evaluation can raise RSS above
the allowance. `--group-stats` reports when an array is materialized.
See the [guide](../guide.md#budget-the-grouping-buffer) for scope and errors.

Simple reductions retain the current selected fields and accumulator.
Distinct object keys, a large selected element or a growing result may
use substantial memory. Expressions with dynamic indexes, branching
updates or additional input reads use the general evaluator. A type
error can retain the offending value for diagnostics. When a filter requests the
original string, `--stream` returns it as one event. Collecting complete
events can also use substantial memory.

The event format follows [jq streaming](https://jqlang.org/manual/v1.8/#streaming).
rjaq preserves decimal spellings such as `1.2e3`. jq may print `1.2E+3`.
rjaq reports an error for nonstandard numbers such as `.5` or `2.`.
With `--stream-errors`, recovery skips the rest of the damaged line.
Unescaped newlines inside strings can produce different positions or
additional diagnostics. Use one complete JSON record per line for recovery.
