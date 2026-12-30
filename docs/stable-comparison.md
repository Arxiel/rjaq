# Benchmark comparison

English | [简体中文](stable-comparison.zh-CN.md)

**Stable release · 2026-12-30** · Linux x86-64 · 8 available cores · AMD EPYC

After one warm-up, we report separate medians for wall time and peak RSS for verified outputs. Compare tools within each group. Identical commands and native equivalents run separately.

[Run details](benchmarks/stable.json) · [Programs and commands](benchmarks/stable-tools.json) · [All samples and failures](benchmarks/stable.jsonl)

Expand a group for its command, all results and exclusions. The plots show verified medians as dots and the full range as lines on logarithmic axes.

Grouping SWE-smith attempts by model with the same filter and redirected input took a median of 310.88 ms with qj and 351.77 ms with rjaq. The filename group has its own rjaq baseline.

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
| rjaq | 522.93 | 10.26 | Exact output |
| jq | 2240.20 | 593.00 | Exact output |
| jaq | 1057.65 | 816.60 | Exact output |
| gojq | 1938.76 | 618.03 | Exact output |
| qj | 309.80 | 504.24 | Exact output |
| sjq | 1268.74 | 1422.31 | Exact output |
| zq | 589.14 | 733.75 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 18/23 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 519.78 | 10.25 | Exact output |
| dsq | 30240.74 | 3047.64 | Verified native framing |
| DuckDB 1 thread | 1239.24 | 297.93 | Exact output with threads=1 |
| DuckDB 2 threads | 915.04 | 344.39 | Exact output with threads=2 |
| DuckDB 8 threads | 707.39 | 779.43 | Exact output with threads=8 |
| fq | 4785.27 | 3116.96 | Exact output |
| fx | 3822.38 | 2513.19 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 999.59 | 25.99 | Exact output |
| jg | 1120.05 | 3.03 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 2701.66 | 526.98 | Exact output |
| mlr | 3229.84 | 708.09 | Exact output |
| polars | 399.28 | 494.57 | Exact output |
| qq | 18844.11 | 1286.37 | Exact output |
| qsv | 121.05 | 476.87 | Verified native framing |
| SuperDB | 650.23 | 1952.12 | Exact output |
| tq | 900.17 | 638.72 | Exact output |
| trdsql | 3365.80 | 237.49 | Exact output |
| yq | 4237.17 | 1978.10 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/3 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 522.51 | 10.26 | Exact output |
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
| rjaq | 351.77 | 2.35 | Exact output |
| jq | 2276.06 | 593.25 | Exact output |
| jaq | 1078.16 | 816.92 | Exact output |
| gojq | — | — | Mismatch · Output bytes differ |
| qj | 310.88 | 504.30 | Exact output |
| sjq | 1260.80 | 1422.31 | Exact output |
| zq | — | — | Failed · Command failed |

</details>

<details><summary>Native equivalents · File path · 8 cores · 17/23 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 346.73 | 2.35 | Exact output |
| dsq | 33160.13 | 2192.77 | Verified native framing |
| DuckDB 1 thread | 286.54 | 94.14 | Exact output with threads=1 |
| DuckDB 2 threads | 169.40 | 113.87 | Exact output with threads=2 |
| DuckDB 8 threads | 91.63 | 249.66 | Exact output with threads=8 |
| fq | 4773.17 | 3119.27 | Exact output |
| fx | 3797.20 | 2087.43 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 1004.07 | 25.96 | Exact output |
| jg | — | — | Excluded · No equivalent query |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · No equivalent query |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 161.91 | 13.38 | Exact output |
| mlr | 3218.41 | 682.02 | Exact output |
| polars | 391.66 | 493.41 | Exact output |
| qq | 18824.21 | 1287.41 | Exact output |
| qsv | 101.11 | 459.10 | Verified native framing |
| SuperDB | 369.98 | 762.16 | Exact output |
| tq | 1924.77 | 620.26 | Exact output |
| trdsql | 3067.83 | 243.53 | Exact output |
| yq | 4181.27 | 1998.70 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 2/3 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 350.74 | 2.35 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |
| sq | 3179.80 | 1645.75 | Exact output |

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
| rjaq | 3.00 | 2.35 | Exact output |
| jq | 6.83 | 4.50 | Exact output |
| jaq | 5.88 | 12.52 | Exact output |
| gojq | 7.47 | 7.78 | Exact output |
| qj | 4.10 | 10.29 | Exact output |
| sjq | 6.60 | 5.53 | Exact output |
| zq | 2.95 | 2.02 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 18/23 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 3.32 | 2.35 | Exact output |
| dsq | 40.99 | 58.56 | Verified native framing |
| DuckDB 1 thread | 44.25 | 47.24 | Exact output with threads=1 |
| DuckDB 2 threads | 45.10 | 47.09 | Exact output with threads=2 |
| DuckDB 8 threads | 45.70 | 47.93 | Exact output with threads=8 |
| fq | 101.86 | 41.17 | Exact output |
| fx | 16.67 | 21.20 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 40.58 | 22.40 | Exact output |
| jg | 3.57 | 1.56 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 4.22 | 6.59 | Exact output |
| mlr | 29.03 | 41.39 | Exact output |
| polars | 300.15 | 71.55 | Exact output |
| qq | 12.48 | 31.41 | Exact output |
| qsv | 19.63 | 59.42 | Verified native framing |
| SuperDB | 15.21 | 39.93 | Exact output |
| tq | 6.91 | 16.59 | Exact output |
| trdsql | 12.12 | 16.62 | Exact output |
| yq | 18.55 | 23.39 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/3 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 2.78 | 2.35 | Exact output |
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
| rjaq | 54.35 | 2.35 | Exact output |
| jq | 114.86 | 2.25 | Exact output |
| jaq | 104.75 | 12.30 | Exact output |
| gojq | 183.45 | 11.78 | Exact output |
| qj | 6.20 | 53.56 | Exact output |
| sjq | 9.84 | 19.79 | Exact output |
| zq | 12.41 | 16.83 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 21/23 verified</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 55.26 | 2.35 | Exact output |
| dsq | 366.71 | 123.38 | Verified native framing |
| DuckDB 1 thread | 81.71 | 74.01 | Exact output with threads=1 |
| DuckDB 2 threads | 86.11 | 88.62 | Exact output with threads=2 |
| DuckDB 8 threads | 85.22 | 87.98 | Exact output with threads=8 |
| fq | 16206.93 | 128.95 | Exact output |
| fx | 409.39 | 72.80 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 332.07 | 22.39 | Exact output |
| jg | 50.60 | 1.56 | Exact output |
| jj | 31.66 | 22.13 | Exact output |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | 34.04 | 71.22 | Exact output |
| jsift | 7.75 | 8.79 | Exact output |
| logq | 17.93 | 5.59 | Exact output |
| mlr | 293.87 | 100.08 | Exact output |
| polars | 313.39 | 95.78 | Exact output |
| qq | 164.97 | 136.41 | Exact output |
| qsv | 23.81 | 76.21 | Verified native framing |
| SuperDB | 42.09 | 69.00 | Exact output |
| tq | 2666.41 | 14.27 | Exact output |
| trdsql | 201.65 | 20.67 | Exact output |
| yq | 444.21 | 18.78 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/3 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 55.30 | 2.35 | Exact output |
| dasel | 288.76 | 154.54 | Exact output |
| sq | 990.71 | 153.52 | Exact output |

</details>

<details><summary>Same command · Pipe · 8 cores · 7/7 verified</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[Time and memory distribution over 5 runs](stable-projection-pipe-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 57.22 | 2.35 | Exact output |
| jq | 117.85 | 2.25 | Exact output |
| jaq | 106.75 | 12.28 | Exact output |
| gojq | 190.15 | 12.03 | Exact output |
| qj | 17.55 | 32.50 | Exact output |
| sjq | 13.46 | 4.53 | Exact output |
| zq | 13.19 | 3.98 | Exact output |

</details>

<details><summary>Same command · File redirected to stdin · 1 core · 7/7 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-single-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 55.19 | 2.35 | Exact output |
| jq | 113.45 | 2.25 | Exact output |
| jaq | 105.26 | 12.29 | Exact output |
| gojq | 206.22 | 11.28 | Exact output |
| qj | 14.92 | 18.27 | Exact output |
| sjq | 9.51 | 19.79 | Exact output |
| zq | 35.69 | 15.39 | Exact output |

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
| rjaq | 21.62 | 2.35 | Exact output |
| jq | 323.71 | 130.25 | Exact output |
| jaq | 91.24 | 152.28 | Exact output |
| gojq | 167.81 | 262.78 | Exact output |
| qj | 36.49 | 138.01 | Exact output |
| sjq | 15.53 | 65.79 | Exact output |
| zq | 93.92 | 193.00 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 22/23 verified</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 21.21 | 2.35 | Exact output |
| DuckDB 1 thread | 710.55 | 490.67 | Exact output with threads=1 |
| DuckDB 2 threads | 733.63 | 490.77 | Exact output with threads=2 |
| DuckDB 8 threads | 732.10 | 490.94 | Exact output with threads=8 |
| fq | 320.42 | 390.20 | Exact output |
| fx | 333.74 | 374.70 | Exact output |
| jdx | 62.78 | 133.99 | Exact output |
| jello | 171.94 | 214.34 | Exact output |
| jg | 19.70 | 65.56 | Exact output |
| jj | 14.08 | 68.04 | Exact output |
| jp | 222.71 | 272.14 | Exact output |
| jql | 31.09 | 141.26 | Exact output |
| jsift | 69.00 | 64.79 | Exact output |
| logq | 41.45 | 71.34 | Exact output |
| mlr | 332.19 | 221.38 | Exact output |
| polars | 486.08 | 452.56 | Exact output |
| qq | 153.48 | 348.91 | Exact output |
| qsv | 253.56 | 388.22 | Verified native framing |
| SuperDB | 218.18 | 614.69 | Exact output |
| tq | — | — | Failed · Command failed |
| tq (128 MiB) | 83.57 | 159.05 | Exact output with --max-token-bytes 134217728 |
| trdsql | 406.28 | 398.62 | Exact output |
| yq | 244.72 | 526.39 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/4 verified</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 21.89 | 2.35 | Exact output |
| dasel | 189.73 | 393.29 | Exact output |
| dsq | 1058.76 | 977.27 | Verified native framing |
| sq | — | — | Failed · Command failed |

</details>

## Reproduce this comparison

A fixed seed shuffles each round. Time includes process startup. GNU time records peak RSS. Inputs are converted before timing. Each run has a 120 second and 4 GiB RSS limit. Failures, limit violations and mismatches stay visible and unranked. DuckDB runs the same SQL with 1, 2 and 8 threads and a 2 GB memory setting. Native framing is checked separately. The single-core CLI control uses 1 logical CPU.

Check the release page, the commit behind the tag and the downloaded digests, or the source commit and local build for a candidate. Offline checks can only validate the recorded evidence. In a private `paths.json`, map each tool to absolute paths for `program` and each key in its `files`, for example `{"jq":{"program":"/opt/bin/jq"}}`. Include `rjaq`. Omit the aliases `duckdb-single`, `duckdb-eight` and `tq-raised`.

Use the Linux setup above with Python supporting `hashlib.file_digest`, the DuckDB Python package, jq, curl, GNU time and util-linux. These commands download pinned inputs and reuse the recorded CPU IDs. If your topology differs, adjust `cpus` to select 8 distinct physical cores. Use a new output directory. Inspect `wall_ns`, `peak_kib`, exit codes and output hashes for each trial.

```sh
mkdir -p inputs
PYTHONPATH=scripts python3 - <<'PY'
from pathlib import Path
import public_data as data
for source in (data.SWE, data.BFCL):
    data.checked(Path('inputs'), source, True)
PY
jq '{channel, rjaq, release}' docs/benchmarks/stable.json > identity.json
cpus=$(jq -r '.cpus | join(",")' docs/benchmarks/stable.json)
taskset -c "$cpus" python3 scripts/stable_trials.py --identity identity.json --paths paths.json --public inputs --output new-run
```

Grouping expects keys in the order `model`, `attempts`, `solved`. Even a change in key order counts as a byte mismatch. To check gojq key order, pipe the rjaq grouping result through `jq -cS .` and compare its digest with gojq’s. The command below shows each expected digest, exit code and output digest, including all zq exits. The first run is the warm-up.

```sh
jq -c 'select(.group == "swe-outcomes") | [.tool, .expected_sha256, [.samples[] | [.exit, .stdout]]]' docs/benchmarks/stable.jsonl
```

## Archive

[Historical comparison](ai-benchmarks.md#stable-releases) · [Raw samples](ai-benchmarks.md#measurement-log) · [Reproduction steps](ai-benchmarks.md#reproduce-the-comparison)
