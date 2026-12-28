# Benchmark comparison

English | [简体中文](stable-comparison.zh-CN.md)

**Stable release · 2026-12-28** · Linux x86-64 · 8 available cores · AMD EPYC

After one warm-up, we report separate medians for wall time and peak RSS for verified outputs. Compare tools within each group. Identical commands and native equivalents run separately.

[Run details](benchmarks/stable.json) · [Programs and commands](benchmarks/stable-tools.json) · [All samples and failures](benchmarks/stable.jsonl)

Expand a group for its command, all results and exclusions. The plots show verified medians as dots and the full range as lines on logarithmic axes.

Grouping SWE-smith attempts by model with the same filter and redirected input took a median of 327.67 ms with qj and 358.81 ms with rjaq. The filename group has its own rjaq baseline.

For grouping, yq projects `model` and `resolved` first. qq slurps JSON to avoid the JSONL reader’s line limit. DuckDB and Polars read files directly. Timings include the query and serialization. We check qsv and dsq bytes and order against each tool’s native output format.

For the two totals, dasel and jp required conversion to a single array. We excluded the converted runs. jql returned indices and jj returned lengths per record. For the model breakdown, jg extracted the grouping fields. Each of the last three commands still needed a separate aggregation.

logq reads files directly. The sq JSONL reader drops arrays from redirected input, so we excluded message and turn counts. We ran jdx only on the wide record, using YAML scalar output for the integer and its final newline. Its wildcard returned the whole array in our JSONL probe.

## Count SWE-smith messages

3,013 records · 369,037,209 bytes

<details><summary>Same command · File redirected to stdin · 8 cores · 7/7 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 543.31 | 9.35 | Exact output |
| jq | 2298.20 | 593.00 | Exact output |
| jaq | 3717.18 | 762.63 | Exact output |
| gojq | 2004.86 | 607.21 | Exact output |
| qj | 1215.08 | 494.46 | Exact output |
| sjq | 1282.27 | 1421.99 | Exact output |
| zq | 601.93 | 733.75 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 17/22 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 545.44 | 10.14 | Exact output |
| dsq | 32872.34 | 2193.14 | Verified native framing |
| DuckDB 1 thread | 1310.69 | 297.66 | Exact output with threads=1 |
| DuckDB 2 threads | 989.08 | 345.41 | Exact output with threads=2 |
| DuckDB 8 threads | 760.89 | 779.23 | Exact output with threads=8 |
| fq | 5127.69 | 3120.28 | Exact output |
| fx | 4002.02 | 2537.73 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 1071.06 | 25.72 | Exact output |
| jg | 1217.35 | 3.14 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 6731.16 | 520.79 | Exact output |
| mlr | 3412.69 | 685.64 | Exact output |
| polars | 510.90 | 491.94 | Exact output |
| qq | 19108.56 | 1286.29 | Exact output |
| qsv | 140.25 | 474.76 | Verified native framing |
| tq | 1923.08 | 622.91 | Exact output |
| trdsql | 3553.87 | 257.07 | Exact output |
| yq | 4527.61 | 2019.79 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/3 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 535.20 | 10.25 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |
| sq | — | — | Excluded · Unsupported input |

</details>

## Group SWE-smith attempts by model

3,013 records · 369,037,209 bytes

<details><summary>Same command · File redirected to stdin · 8 cores · 5/7 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 358.81 | 2.35 | Exact output |
| jq | 2271.59 | 593.25 | Exact output |
| jaq | 1095.97 | 816.87 | Exact output |
| gojq | — | — | Mismatch · Output bytes differ |
| qj | 327.67 | 504.30 | Exact output |
| sjq | 1200.77 | 1422.06 | Exact output |
| zq | — | — | Failed · Command failed |

</details>

<details><summary>Native equivalents · File path · 8 cores · 16/22 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 355.80 | 2.35 | Exact output |
| dsq | 32430.55 | 2918.51 | Verified native framing |
| DuckDB 1 thread | 310.50 | 93.84 | Exact output with threads=1 |
| DuckDB 2 threads | 183.40 | 113.16 | Exact output with threads=2 |
| DuckDB 8 threads | 95.93 | 250.03 | Exact output with threads=8 |
| fq | 5034.74 | 3121.29 | Exact output |
| fx | 4027.99 | 2082.91 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 1035.52 | 26.12 | Exact output |
| jg | — | — | Excluded · No equivalent query |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · No equivalent query |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 180.27 | 13.30 | Exact output |
| mlr | 3315.04 | 624.04 | Exact output |
| polars | 480.19 | 489.88 | Exact output |
| qq | 19034.69 | 1287.11 | Exact output |
| qsv | 118.62 | 461.00 | Verified native framing |
| tq | 939.19 | 640.38 | Exact output |
| trdsql | 3238.81 | 255.60 | Exact output |
| yq | 4495.45 | 1994.62 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 2/3 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 358.73 | 2.35 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |
| sq | 3412.50 | 1638.62 | Exact output |

</details>

## Count BFCL turns

200 records · 392,651 bytes

<details><summary>Same command · File redirected to stdin · 8 cores · 7/7 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 3.75 | 2.35 | Exact output |
| jq | 8.08 | 4.50 | Exact output |
| jaq | 7.03 | 12.52 | Exact output |
| gojq | 8.64 | 7.78 | Exact output |
| qj | 5.19 | 12.32 | Exact output |
| sjq | 7.46 | 5.53 | Exact output |
| zq | 3.66 | 2.04 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 17/22 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 3.73 | 2.35 | Exact output |
| dsq | 48.17 | 59.68 | Verified native framing |
| DuckDB 1 thread | 53.57 | 47.30 | Exact output with threads=1 |
| DuckDB 2 threads | 54.01 | 47.88 | Exact output with threads=2 |
| DuckDB 8 threads | 53.76 | 47.98 | Exact output with threads=8 |
| fq | 127.18 | 40.70 | Exact output |
| fx | 20.32 | 21.46 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 49.27 | 22.29 | Exact output |
| jg | 4.04 | 1.56 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 4.96 | 6.59 | Exact output |
| mlr | 32.40 | 41.83 | Exact output |
| polars | 355.02 | 70.12 | Exact output |
| qq | 14.21 | 31.16 | Exact output |
| qsv | 22.29 | 59.15 | Verified native framing |
| tq | 8.05 | 16.72 | Exact output |
| trdsql | 14.03 | 16.39 | Exact output |
| yq | 23.50 | 23.39 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/3 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 3.42 | 2.35 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |
| sq | — | — | Excluded · Unsupported input |

</details>

## Project JSONL token counts

40,000 records · 14,229,526 bytes

<details><summary>Same command · File redirected to stdin · 8 cores · 7/7 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 57.29 | 2.35 | Exact output |
| jq | 112.97 | 2.25 | Exact output |
| jaq | 105.52 | 12.30 | Exact output |
| gojq | 202.12 | 11.69 | Exact output |
| qj | 7.56 | 53.14 | Exact output |
| sjq | 11.05 | 19.79 | Exact output |
| zq | 13.99 | 16.89 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 20/22 verified</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 56.52 | 2.35 | Exact output |
| dsq | 412.48 | 123.21 | Verified native framing |
| DuckDB 1 thread | 87.93 | 75.23 | Exact output with threads=1 |
| DuckDB 2 threads | 91.68 | 88.68 | Exact output with threads=2 |
| DuckDB 8 threads | 92.37 | 89.18 | Exact output with threads=8 |
| fq | 18477.71 | 128.95 | Exact output |
| fx | 509.79 | 72.67 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 338.96 | 22.54 | Exact output |
| jg | 51.98 | 1.56 | Exact output |
| jj | 32.74 | 22.12 | Exact output |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | 35.29 | 71.21 | Exact output |
| jsift | 8.42 | 8.04 | Exact output |
| logq | 19.24 | 5.59 | Exact output |
| mlr | 304.31 | 99.83 | Exact output |
| polars | 354.74 | 94.21 | Exact output |
| qq | 172.50 | 136.66 | Exact output |
| qsv | 26.01 | 75.91 | Verified native framing |
| tq | 3461.04 | 14.30 | Exact output |
| trdsql | 224.55 | 20.35 | Exact output |
| yq | 573.85 | 18.67 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/3 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 56.55 | 2.35 | Exact output |
| dasel | 316.83 | 154.04 | Exact output |
| sq | 1075.14 | 136.16 | Exact output |

</details>

<details><summary>Same command · Pipe · 8 cores · 7/7 verified</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[Time and memory distribution over 5 runs](stable-projection-pipe-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 61.02 | 2.35 | Exact output |
| jq | 122.42 | 2.25 | Exact output |
| jaq | 108.15 | 12.36 | Exact output |
| gojq | 208.18 | 11.95 | Exact output |
| qj | 19.84 | 32.49 | Exact output |
| sjq | 15.66 | 4.53 | Exact output |
| zq | 14.58 | 3.96 | Exact output |

</details>

<details><summary>Same command · File redirected to stdin · 1 core · 7/7 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-single-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 56.86 | 2.35 | Exact output |
| jq | 116.85 | 2.25 | Exact output |
| jaq | 106.53 | 12.30 | Exact output |
| gojq | 221.59 | 11.03 | Exact output |
| qj | 15.54 | 18.26 | Exact output |
| sjq | 10.54 | 19.79 | Exact output |
| zq | 36.86 | 15.39 | Exact output |

</details>

## Skip a 64 MiB trailing field

1 record · 67,108,905 bytes

<details><summary>Same command · File redirected to stdin · 8 cores · 7/7 verified</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 21.29 | 2.35 | Exact output |
| jq | 317.99 | 130.25 | Exact output |
| jaq | 92.23 | 152.29 | Exact output |
| gojq | 166.15 | 262.78 | Exact output |
| qj | 32.33 | 138.00 | Exact output |
| sjq | 15.84 | 65.79 | Exact output |
| zq | 84.17 | 193.00 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 21/22 verified</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 20.79 | 2.35 | Exact output |
| DuckDB 1 thread | 793.85 | 490.71 | Exact output with threads=1 |
| DuckDB 2 threads | 790.48 | 490.95 | Exact output with threads=2 |
| DuckDB 8 threads | 810.34 | 490.67 | Exact output with threads=8 |
| fq | 341.31 | 390.01 | Exact output |
| fx | 373.46 | 412.20 | Exact output |
| jdx | 62.04 | 133.99 | Exact output |
| jello | 176.94 | 214.47 | Exact output |
| jg | 18.85 | 65.56 | Exact output |
| jj | 12.96 | 68.02 | Exact output |
| jp | 229.10 | 272.21 | Exact output |
| jql | 29.69 | 141.24 | Exact output |
| jsift | 69.29 | 64.79 | Exact output |
| logq | 45.98 | 71.34 | Exact output |
| mlr | 341.33 | 284.58 | Exact output |
| polars | 526.43 | 451.24 | Exact output |
| qq | 162.51 | 349.16 | Exact output |
| qsv | 262.15 | 388.48 | Verified native framing |
| tq | — | — | Failed · Command failed |
| tq (128 MiB) | 81.50 | 158.72 | Exact output with --max-token-bytes 134217728 |
| trdsql | 418.25 | 398.64 | Exact output |
| yq | 271.39 | 526.14 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/4 verified</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 21.48 | 2.35 | Exact output |
| dasel | 189.21 | 393.29 | Exact output |
| dsq | 400.14 | 838.52 | Verified native framing |
| sq | — | — | Failed · Command failed |

</details>

## Reproduce this comparison

A fixed seed shuffles each round. Time includes process startup. GNU time records peak RSS. Inputs are converted before timing. Each run has a 120 second and 4 GiB RSS limit. Failures, limit violations and mismatches stay visible and unranked. DuckDB runs the same SQL with 1, 2 and 8 threads and a 2 GB memory setting. Native framing is checked separately. The single-core CLI control uses 1 logical CPU.

Check the release page, the commit behind the tag and the downloaded digests, or the source commit and local build for a candidate. Offline checks can only validate the recorded evidence. In a private `paths.json`, map each tool to absolute paths for `program` and each key in its `files`, for example `{"jq":{"program":"/opt/bin/jq"}}`. Include `rjaq`. Omit the aliases `duckdb-single`, `duckdb-eight` and `tq-raised`.

Use the Linux setup above with Python supporting `hashlib.file_digest`, the DuckDB Python package, jq, curl, GNU time and util-linux. These commands download the pinned inputs. Select 8 distinct physical cores for your topology and a new output directory. Inspect `wall_ns`, `peak_kib`, exit codes and output hashes for each trial.

```sh
mkdir -p inputs
PYTHONPATH=scripts python3 - <<'PY'
from pathlib import Path
import public_data as data
for source in (data.SWE, data.BFCL):
    data.checked(Path('inputs'), source, True)
PY
jq '{channel, rjaq, release}' docs/benchmarks/stable.json > identity.json
taskset -c 0,2,4,6,16,18,20,22 python3 scripts/stable_trials.py --identity identity.json --paths paths.json --public inputs --output new-run
```

Grouping expects keys in the order `model`, `attempts`, `solved`. Even a change in key order counts as a byte mismatch. To check gojq key order, pipe the rjaq grouping result through `jq -cS .` and compare its digest with gojq’s. The command below shows each expected digest, exit code and output digest, including all zq exits. The first run is the warm-up.

```sh
jq -c 'select(.group == "swe-outcomes") | [.tool, .expected_sha256, [.samples[] | [.exit, .stdout]]]' docs/benchmarks/stable.jsonl
```

## Archive

[Historical comparison](ai-benchmarks.md#stable-releases) · [Raw samples](ai-benchmarks.md#measurement-log) · [Reproduction steps](ai-benchmarks.md#reproduce-the-comparison)
