# Benchmark comparison

English | [简体中文](stable-comparison.zh-CN.md)

**Release candidate · 2026-12-30** · Linux x86-64 · 8 available cores · AMD EPYC

After one warm-up, we report separate medians for wall time and peak RSS for verified outputs. Compare tools within each group. Identical commands and native equivalents run separately.

[Run details](benchmarks/stable.json) · [Programs and commands](benchmarks/stable-tools.json) · [All samples and failures](benchmarks/stable.jsonl)

Expand a group for its command, all results and exclusions. The plots show verified medians as dots and the full range as lines on logarithmic axes.

Grouping SWE-smith attempts by model with the same filter and redirected input took a median of 310.39 ms with qj and 355.14 ms with rjaq. The filename group has its own rjaq baseline.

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
| rjaq | 357.23 | 2.60 | Exact output |
| jq | 2221.88 | 593.00 | Exact output |
| jaq | 1057.99 | 816.40 | Exact output |
| gojq | 1931.69 | 613.53 | Exact output |
| qj | 309.55 | 504.21 | Exact output |
| sjq | 1208.88 | 1422.31 | Exact output |
| zq | 577.42 | 733.75 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 18/23 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 347.59 | 2.60 | Exact output |
| dsq | 30064.51 | 2295.46 | Verified native framing |
| DuckDB 1 thread | 1248.40 | 298.14 | Exact output with threads=1 |
| DuckDB 2 threads | 904.31 | 345.22 | Exact output with threads=2 |
| DuckDB 8 threads | 682.76 | 779.71 | Exact output with threads=8 |
| fq | 4740.21 | 3121.49 | Exact output |
| fx | 3733.89 | 2534.21 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 994.23 | 25.97 | Exact output |
| jg | 1154.97 | 3.17 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 2688.11 | 525.88 | Exact output |
| mlr | 3202.06 | 710.09 | Exact output |
| polars | 388.35 | 477.07 | Exact output |
| qq | 18789.00 | 1286.64 | Exact output |
| qsv | 121.59 | 478.02 | Verified native framing |
| SuperDB | 599.03 | 1820.94 | Exact output |
| tq | 894.57 | 638.67 | Exact output |
| trdsql | 3359.54 | 248.34 | Exact output |
| yq | 4072.04 | 1900.05 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/3 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 355.20 | 2.60 | Exact output |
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
| rjaq | 355.14 | 2.35 | Exact output |
| jq | 2223.11 | 593.25 | Exact output |
| jaq | 1065.99 | 816.87 | Exact output |
| gojq | — | — | Mismatch · Output bytes differ |
| qj | 310.39 | 504.27 | Exact output |
| sjq | 1207.11 | 1422.31 | Exact output |
| zq | — | — | Failed · Command failed |

</details>

<details><summary>Native equivalents · File path · 8 cores · 17/23 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 348.06 | 2.34 | Exact output |
| dsq | 29814.11 | 2185.50 | Verified native framing |
| DuckDB 1 thread | 288.35 | 93.41 | Exact output with threads=1 |
| DuckDB 2 threads | 172.15 | 113.70 | Exact output with threads=2 |
| DuckDB 8 threads | 91.69 | 249.79 | Exact output with threads=8 |
| fq | 4775.00 | 3121.02 | Exact output |
| fx | 3738.15 | 2083.59 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 992.55 | 25.93 | Exact output |
| jg | — | — | Excluded · No equivalent query |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · No equivalent query |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 153.98 | 13.32 | Exact output |
| mlr | 3226.77 | 719.40 | Exact output |
| polars | 394.63 | 490.45 | Exact output |
| qq | 18799.21 | 1287.12 | Exact output |
| qsv | 108.52 | 477.29 | Verified native framing |
| SuperDB | 355.30 | 762.41 | Exact output |
| tq | 900.15 | 640.57 | Exact output |
| trdsql | 3118.89 | 261.59 | Exact output |
| yq | 4150.87 | 2015.20 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 2/3 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 356.50 | 2.35 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |
| sq | 3178.34 | 1652.88 | Exact output |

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
| rjaq | 2.74 | 2.60 | Exact output |
| jq | 6.68 | 4.50 | Exact output |
| jaq | 5.73 | 12.55 | Exact output |
| gojq | 7.41 | 7.78 | Exact output |
| qj | 3.94 | 10.29 | Exact output |
| sjq | 6.51 | 5.53 | Exact output |
| zq | 2.81 | 2.05 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 18/23 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 3.19 | 2.60 | Exact output |
| dsq | 42.16 | 60.31 | Verified native framing |
| DuckDB 1 thread | 44.48 | 47.39 | Exact output with threads=1 |
| DuckDB 2 threads | 45.81 | 47.68 | Exact output with threads=2 |
| DuckDB 8 threads | 46.14 | 47.95 | Exact output with threads=8 |
| fq | 104.29 | 41.20 | Exact output |
| fx | 17.04 | 21.26 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 40.41 | 22.39 | Exact output |
| jg | 3.54 | 1.56 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 4.30 | 6.59 | Exact output |
| mlr | 29.89 | 41.58 | Exact output |
| polars | 310.37 | 71.70 | Exact output |
| qq | 12.68 | 31.16 | Exact output |
| qsv | 19.54 | 59.32 | Verified native framing |
| SuperDB | 15.18 | 40.24 | Exact output |
| tq | 6.93 | 16.57 | Exact output |
| trdsql | 12.18 | 16.63 | Exact output |
| yq | 18.63 | 23.14 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/3 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 2.67 | 2.60 | Exact output |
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
| rjaq | 56.32 | 2.35 | Exact output |
| jq | 112.68 | 2.25 | Exact output |
| jaq | 104.06 | 10.30 | Exact output |
| gojq | 184.77 | 11.68 | Exact output |
| qj | 6.44 | 52.61 | Exact output |
| sjq | 9.80 | 19.79 | Exact output |
| zq | 12.32 | 17.02 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 21/23 verified</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 55.64 | 2.35 | Exact output |
| dsq | 372.69 | 124.92 | Verified native framing |
| DuckDB 1 thread | 81.69 | 75.12 | Exact output with threads=1 |
| DuckDB 2 threads | 85.92 | 87.98 | Exact output with threads=2 |
| DuckDB 8 threads | 86.45 | 88.65 | Exact output with threads=8 |
| fq | 16185.71 | 128.95 | Exact output |
| fx | 409.60 | 72.76 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 330.65 | 22.38 | Exact output |
| jg | 50.82 | 1.56 | Exact output |
| jj | 31.28 | 22.12 | Exact output |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | 33.84 | 71.21 | Exact output |
| jsift | 7.66 | 9.04 | Exact output |
| logq | 17.70 | 5.59 | Exact output |
| mlr | 293.62 | 97.83 | Exact output |
| polars | 309.30 | 95.88 | Exact output |
| qq | 165.45 | 136.21 | Exact output |
| qsv | 23.98 | 75.95 | Verified native framing |
| SuperDB | 42.42 | 70.30 | Exact output |
| tq | 2667.28 | 14.27 | Exact output |
| trdsql | 201.28 | 20.45 | Exact output |
| yq | 446.92 | 18.61 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/3 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 56.66 | 2.35 | Exact output |
| dasel | 291.62 | 153.79 | Exact output |
| sq | 1002.68 | 154.60 | Exact output |

</details>

<details><summary>Same command · Pipe · 8 cores · 7/7 verified</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[Time and memory distribution over 5 runs](stable-projection-pipe-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 59.54 | 2.35 | Exact output |
| jq | 118.10 | 2.25 | Exact output |
| jaq | 106.85 | 10.30 | Exact output |
| gojq | 190.38 | 12.03 | Exact output |
| qj | 17.67 | 32.27 | Exact output |
| sjq | 13.59 | 4.53 | Exact output |
| zq | 13.20 | 3.88 | Exact output |

</details>

<details><summary>Same command · File redirected to stdin · 1 core · 7/7 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-single-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 56.66 | 2.35 | Exact output |
| jq | 113.21 | 2.25 | Exact output |
| jaq | 103.73 | 10.26 | Exact output |
| gojq | 204.95 | 11.25 | Exact output |
| qj | 14.85 | 18.04 | Exact output |
| sjq | 9.85 | 19.79 | Exact output |
| zq | 35.59 | 15.39 | Exact output |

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
| rjaq | 19.86 | 2.35 | Exact output |
| jq | 322.60 | 130.25 | Exact output |
| jaq | 89.78 | 152.32 | Exact output |
| gojq | 166.71 | 262.78 | Exact output |
| qj | 34.75 | 137.98 | Exact output |
| sjq | 15.56 | 65.79 | Exact output |
| zq | 91.17 | 193.00 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 22/23 verified</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 19.67 | 2.35 | Exact output |
| DuckDB 1 thread | 701.80 | 490.70 | Exact output with threads=1 |
| DuckDB 2 threads | 724.82 | 490.57 | Exact output with threads=2 |
| DuckDB 8 threads | 722.49 | 490.78 | Exact output with threads=8 |
| fq | 322.18 | 393.20 | Exact output |
| fx | 344.71 | 374.20 | Exact output |
| jdx | 62.07 | 133.96 | Exact output |
| jello | 169.83 | 214.34 | Exact output |
| jg | 18.68 | 65.56 | Exact output |
| jj | 12.15 | 68.02 | Exact output |
| jp | 223.86 | 272.17 | Exact output |
| jql | 28.98 | 141.22 | Exact output |
| jsift | 66.95 | 64.79 | Exact output |
| logq | 40.35 | 71.59 | Exact output |
| mlr | 329.60 | 221.08 | Exact output |
| polars | 488.87 | 452.45 | Exact output |
| qq | 156.79 | 349.16 | Exact output |
| qsv | 253.17 | 388.65 | Verified native framing |
| SuperDB | 218.62 | 614.31 | Exact output |
| tq | — | — | Failed · Command failed |
| tq (128 MiB) | 80.26 | 158.71 | Exact output with --max-token-bytes 134217728 |
| trdsql | 398.71 | 398.71 | Exact output |
| yq | 246.42 | 526.64 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/4 verified</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 19.81 | 2.35 | Exact output |
| dasel | 185.93 | 393.54 | Exact output |
| dsq | 387.39 | 837.79 | Verified native framing |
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
