# Benchmark comparison

English | [简体中文](stable-comparison.zh-CN.md)

**Stable release · 2026-12-29** · Linux x86-64 · 8 available cores · AMD EPYC

After one warm-up, we report separate medians for wall time and peak RSS for verified outputs. Compare tools within each group. Identical commands and native equivalents run separately.

[Run details](benchmarks/stable.json) · [Programs and commands](benchmarks/stable-tools.json) · [All samples and failures](benchmarks/stable.jsonl)

Expand a group for its command, all results and exclusions. The plots show verified medians as dots and the full range as lines on logarithmic axes.

Grouping SWE-smith attempts by model with the same filter and redirected input took a median of 313.96 ms with qj and 354.25 ms with rjaq. The filename group has its own rjaq baseline.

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
| rjaq | 526.94 | 10.25 | Exact output |
| jq | 2257.72 | 593.00 | Exact output |
| jaq | 1060.67 | 816.41 | Exact output |
| gojq | 1932.67 | 633.78 | Exact output |
| qj | 311.04 | 504.25 | Exact output |
| sjq | 1221.71 | 1422.31 | Exact output |
| zq | 587.41 | 733.75 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 18/23 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 529.67 | 10.25 | Exact output |
| dsq | 30257.43 | 2899.32 | Verified native framing |
| DuckDB 1 thread | 1242.45 | 297.91 | Exact output with threads=1 |
| DuckDB 2 threads | 918.76 | 344.66 | Exact output with threads=2 |
| DuckDB 8 threads | 692.60 | 778.89 | Exact output with threads=8 |
| fq | 4726.82 | 2702.42 | Exact output |
| fx | 3853.44 | 2085.20 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 1004.65 | 25.98 | Exact output |
| jg | 1134.35 | 3.05 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 2722.02 | 527.98 | Exact output |
| mlr | 3232.06 | 696.78 | Exact output |
| polars | 389.49 | 475.96 | Exact output |
| qq | 18876.05 | 1286.34 | Exact output |
| qsv | 121.63 | 460.13 | Verified native framing |
| SuperDB | 641.40 | 1992.62 | Exact output |
| tq | 1884.11 | 624.66 | Exact output |
| trdsql | 3394.00 | 225.51 | Exact output |
| yq | 4141.89 | 1952.53 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/3 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 530.64 | 10.26 | Exact output |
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
| rjaq | 354.25 | 2.35 | Exact output |
| jq | 2255.74 | 593.25 | Exact output |
| jaq | 1073.07 | 816.88 | Exact output |
| gojq | — | — | Mismatch · Output bytes differ |
| qj | 313.96 | 504.31 | Exact output |
| sjq | 1235.65 | 1422.06 | Exact output |
| zq | — | — | Failed · Command failed |

</details>

<details><summary>Native equivalents · File path · 8 cores · 17/23 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 356.14 | 2.35 | Exact output |
| dsq | 30006.03 | 3054.71 | Verified native framing |
| DuckDB 1 thread | 291.08 | 93.65 | Exact output with threads=1 |
| DuckDB 2 threads | 174.09 | 113.36 | Exact output with threads=2 |
| DuckDB 8 threads | 91.63 | 249.86 | Exact output with threads=8 |
| fq | 4804.91 | 3120.36 | Exact output |
| fx | 3850.07 | 2085.96 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 1002.48 | 25.93 | Exact output |
| jg | — | — | Excluded · No equivalent query |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · No equivalent query |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 157.25 | 13.29 | Exact output |
| mlr | 3210.05 | 654.56 | Exact output |
| polars | 408.84 | 488.98 | Exact output |
| qq | 18863.26 | 1287.12 | Exact output |
| qsv | 111.54 | 473.12 | Verified native framing |
| SuperDB | 374.60 | 761.95 | Exact output |
| tq | 907.70 | 640.57 | Exact output |
| trdsql | 3102.47 | 241.90 | Exact output |
| yq | 4243.71 | 1947.10 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 2/3 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 354.93 | 2.35 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |
| sq | 3187.64 | 1645.48 | Exact output |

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
| rjaq | 2.95 | 2.35 | Exact output |
| jq | 6.56 | 4.50 | Exact output |
| jaq | 5.87 | 12.59 | Exact output |
| gojq | 7.60 | 7.78 | Exact output |
| qj | 4.33 | 12.35 | Exact output |
| sjq | 6.21 | 5.53 | Exact output |
| zq | 2.90 | 2.02 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 18/23 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 3.28 | 2.35 | Exact output |
| dsq | 41.19 | 57.99 | Verified native framing |
| DuckDB 1 thread | 45.59 | 47.14 | Exact output with threads=1 |
| DuckDB 2 threads | 45.89 | 46.94 | Exact output with threads=2 |
| DuckDB 8 threads | 45.74 | 47.21 | Exact output with threads=8 |
| fq | 103.55 | 40.76 | Exact output |
| fx | 16.83 | 20.96 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 42.60 | 22.39 | Exact output |
| jg | 3.61 | 1.56 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| logq | 4.24 | 6.59 | Exact output |
| mlr | 29.13 | 41.58 | Exact output |
| polars | 304.01 | 71.40 | Exact output |
| qq | 12.77 | 31.15 | Exact output |
| qsv | 19.83 | 59.15 | Verified native framing |
| SuperDB | 15.32 | 39.81 | Exact output |
| tq | 7.08 | 16.47 | Exact output |
| trdsql | 12.43 | 16.39 | Exact output |
| yq | 18.55 | 23.64 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/3 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 2.87 | 2.35 | Exact output |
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
| rjaq | 54.28 | 2.35 | Exact output |
| jq | 113.59 | 2.25 | Exact output |
| jaq | 103.22 | 10.31 | Exact output |
| gojq | 184.24 | 11.68 | Exact output |
| qj | 6.57 | 53.12 | Exact output |
| sjq | 9.76 | 19.79 | Exact output |
| zq | 12.28 | 17.07 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 21/23 verified</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 55.13 | 2.35 | Exact output |
| dsq | 366.67 | 127.69 | Verified native framing |
| DuckDB 1 thread | 80.28 | 74.00 | Exact output with threads=1 |
| DuckDB 2 threads | 85.84 | 88.48 | Exact output with threads=2 |
| DuckDB 8 threads | 86.62 | 88.96 | Exact output with threads=8 |
| fq | 16331.17 | 129.20 | Exact output |
| fx | 407.40 | 72.58 | Exact output |
| jdx | — | — | Excluded · No equivalent query |
| jello | 333.10 | 22.45 | Exact output |
| jg | 51.12 | 1.56 | Exact output |
| jj | 31.04 | 22.17 | Exact output |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | 33.22 | 71.21 | Exact output |
| jsift | 7.60 | 9.04 | Exact output |
| logq | 17.51 | 5.59 | Exact output |
| mlr | 294.07 | 99.88 | Exact output |
| polars | 315.70 | 95.79 | Exact output |
| qq | 168.05 | 136.66 | Exact output |
| qsv | 24.16 | 76.33 | Verified native framing |
| SuperDB | 41.60 | 70.49 | Exact output |
| tq | 2674.92 | 14.31 | Exact output |
| trdsql | 200.69 | 20.77 | Exact output |
| yq | 447.76 | 18.85 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/3 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 54.94 | 2.35 | Exact output |
| dasel | 291.41 | 154.23 | Exact output |
| sq | 989.77 | 153.95 | Exact output |

</details>

<details><summary>Same command · Pipe · 8 cores · 7/7 verified</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[Time and memory distribution over 5 runs](stable-projection-pipe-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 57.81 | 2.35 | Exact output |
| jq | 118.53 | 2.25 | Exact output |
| jaq | 105.67 | 10.28 | Exact output |
| gojq | 189.77 | 11.76 | Exact output |
| qj | 17.52 | 32.50 | Exact output |
| sjq | 13.64 | 4.53 | Exact output |
| zq | 13.52 | 3.85 | Exact output |

</details>

<details><summary>Same command · File redirected to stdin · 1 core · 7/7 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-single-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 54.89 | 2.35 | Exact output |
| jq | 114.63 | 2.25 | Exact output |
| jaq | 104.10 | 10.34 | Exact output |
| gojq | 204.61 | 10.84 | Exact output |
| qj | 14.81 | 18.20 | Exact output |
| sjq | 9.73 | 19.79 | Exact output |
| zq | 35.78 | 15.39 | Exact output |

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
| rjaq | 20.69 | 2.35 | Exact output |
| jq | 322.39 | 130.25 | Exact output |
| jaq | 90.84 | 152.29 | Exact output |
| gojq | 171.01 | 262.78 | Exact output |
| qj | 35.89 | 138.00 | Exact output |
| sjq | 15.48 | 65.79 | Exact output |
| zq | 93.58 | 193.00 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 22/23 verified</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 19.96 | 2.35 | Exact output |
| DuckDB 1 thread | 749.25 | 490.81 | Exact output with threads=1 |
| DuckDB 2 threads | 769.68 | 490.42 | Exact output with threads=2 |
| DuckDB 8 threads | 768.40 | 490.60 | Exact output with threads=8 |
| fq | 325.87 | 392.70 | Exact output |
| fx | 346.23 | 374.45 | Exact output |
| jdx | 61.98 | 133.98 | Exact output |
| jello | 169.21 | 214.33 | Exact output |
| jg | 18.76 | 65.56 | Exact output |
| jj | 12.42 | 68.06 | Exact output |
| jp | 215.08 | 271.70 | Exact output |
| jql | 29.15 | 141.21 | Exact output |
| jsift | 67.03 | 64.79 | Exact output |
| logq | 40.42 | 71.34 | Exact output |
| mlr | 343.79 | 284.33 | Exact output |
| polars | 491.55 | 452.30 | Exact output |
| qq | 157.68 | 349.21 | Exact output |
| qsv | 259.21 | 388.18 | Verified native framing |
| SuperDB | 226.92 | 614.80 | Exact output |
| tq | — | — | Failed · Command failed |
| tq (128 MiB) | 80.99 | 158.63 | Exact output with --max-token-bytes 134217728 |
| trdsql | 400.22 | 398.64 | Exact output |
| yq | 258.14 | 526.39 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/4 verified</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 20.73 | 2.35 | Exact output |
| dasel | 192.07 | 392.98 | Exact output |
| dsq | 391.91 | 838.81 | Verified native framing |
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
