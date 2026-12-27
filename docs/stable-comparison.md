# Benchmark comparison

English | [简体中文](stable-comparison.zh-CN.md)

**Release candidate · 2026-12-27** · Linux x86-64 · 8 available cores · AMD EPYC

After one warm-up, we report separate medians for wall time and peak RSS for verified outputs. Compare tools within each group. Identical commands and native equivalents run separately.

[Run details](benchmarks/stable.json) · [Programs and commands](benchmarks/stable-tools.json) · [All samples and failures](benchmarks/stable.jsonl)

Expand a group for its command, all results and exclusions. The plots show verified medians as dots and the full range as lines on logarithmic axes.

## Count SWE-smith messages

3,013 records · 369,037,209 bytes

<details><summary>Same command · File redirected to stdin · 8 cores · 7/7 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 521.40 | 10.26 | Exact output |
| jq | 2250.17 | 593.00 | Exact output |
| jaq | 4342.91 | 750.81 | Exact output |
| gojq | 1974.50 | 618.53 | Exact output |
| qj | 2148.08 | 489.67 | Exact output |
| sjq | 1202.72 | 1422.27 | Exact output |
| zq | 583.67 | 733.75 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 16/20 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 520.17 | 10.24 | Exact output |
| dsq | 31591.34 | 3051.68 | Verified native framing |
| DuckDB 1 thread | 1252.51 | 298.06 | Exact output with threads=1 |
| DuckDB 2 threads | 921.10 | 345.02 | Exact output with threads=2 |
| DuckDB 8 threads | 698.51 | 779.67 | Exact output with threads=8 |
| fq | 4863.08 | 3120.50 | Exact output |
| fx | 3962.45 | 2537.88 | Exact output |
| jello | 1000.55 | 26.07 | Exact output |
| jg | 1157.59 | 3.32 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| mlr | 3245.96 | 677.52 | Exact output |
| polars | 404.40 | 491.11 | Exact output |
| qq | 18849.35 | 1285.89 | Exact output |
| qsv | 122.09 | 461.67 | Verified native framing |
| tq | 1805.24 | 620.43 | Exact output |
| trdsql | 3454.75 | 244.01 | Exact output |
| yq | 4359.75 | 1926.73 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/2 verified</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-messages-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 523.16 | 10.25 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |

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
| rjaq | 353.24 | 2.35 | Exact output |
| jq | 2272.01 | 592.95 | Exact output |
| jaq | 3335.54 | 767.98 | Exact output |
| gojq | — | — | Mismatch · Output bytes differ |
| qj | 1338.89 | 495.53 | Exact output |
| sjq | 1215.65 | 1422.30 | Exact output |
| zq | — | — | Failed · Command failed |

</details>

<details><summary>Native equivalents · File path · 8 cores · 15/20 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 348.27 | 2.35 | Exact output |
| dsq | 30054.87 | 2194.75 | Verified native framing |
| DuckDB 1 thread | 293.58 | 93.96 | Exact output with threads=1 |
| DuckDB 2 threads | 181.12 | 129.31 | Exact output with threads=2 |
| DuckDB 8 threads | 92.64 | 248.80 | Exact output with threads=8 |
| fq | 4839.78 | 3116.30 | Exact output |
| fx | 3900.78 | 2534.25 | Exact output |
| jello | 998.20 | 26.09 | Exact output |
| jg | — | — | Excluded · No equivalent query |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · No equivalent query |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| mlr | 3251.14 | 690.93 | Exact output |
| polars | 399.76 | 489.11 | Exact output |
| qq | 18852.25 | 1286.84 | Exact output |
| qsv | 105.86 | 458.95 | Verified native framing |
| tq | 899.26 | 640.55 | Exact output |
| trdsql | 3180.19 | 256.26 | Exact output |
| yq | 4360.94 | 2031.79 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/2 verified</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[Time and memory distribution over 5 runs](stable-swe-outcomes-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 351.97 | 2.35 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |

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
| rjaq | 3.20 | 2.35 | Exact output |
| jq | 6.86 | 4.20 | Exact output |
| jaq | 6.46 | 12.46 | Exact output |
| gojq | 7.88 | 7.78 | Exact output |
| qj | 4.55 | 12.35 | Exact output |
| sjq | 6.54 | 5.53 | Exact output |
| zq | 3.13 | 2.04 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 16/20 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 3.72 | 2.35 | Exact output |
| dsq | 46.75 | 57.34 | Verified native framing |
| DuckDB 1 thread | 50.05 | 47.37 | Exact output with threads=1 |
| DuckDB 2 threads | 51.44 | 46.86 | Exact output with threads=2 |
| DuckDB 8 threads | 50.37 | 48.10 | Exact output with threads=8 |
| fq | 123.83 | 40.45 | Exact output |
| fx | 20.21 | 21.19 | Exact output |
| jello | 42.60 | 22.25 | Exact output |
| jg | 3.90 | 1.56 | Exact output |
| jj | — | — | Excluded · No equivalent query |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | — | — | Excluded · No equivalent query |
| jsift | — | — | Mismatch · Output bytes differ |
| mlr | 31.29 | 41.19 | Exact output |
| polars | 318.58 | 71.44 | Exact output |
| qq | 13.51 | 31.14 | Exact output |
| qsv | 21.54 | 58.56 | Verified native framing |
| tq | 7.77 | 16.47 | Exact output |
| trdsql | 13.36 | 16.54 | Exact output |
| yq | 22.83 | 23.57 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 1/2 verified</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[Time and memory distribution over 5 runs](stable-bfcl-turns-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 3.13 | 2.35 | Exact output |
| dasel | — | — | Excluded · Requires a separate conversion |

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
| rjaq | 54.34 | 2.35 | Exact output |
| jq | 114.85 | 1.95 | Exact output |
| jaq | 109.26 | 10.12 | Exact output |
| gojq | 194.00 | 11.62 | Exact output |
| qj | 7.08 | 52.62 | Exact output |
| sjq | 10.61 | 19.79 | Exact output |
| zq | 13.70 | 16.78 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 19/20 verified</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 55.01 | 2.35 | Exact output |
| dsq | 410.55 | 122.55 | Verified native framing |
| DuckDB 1 thread | 84.78 | 75.15 | Exact output with threads=1 |
| DuckDB 2 threads | 88.79 | 89.19 | Exact output with threads=2 |
| DuckDB 8 threads | 88.70 | 88.96 | Exact output with threads=8 |
| fq | 18091.78 | 128.95 | Exact output |
| fx | 484.74 | 72.58 | Exact output |
| jello | 331.00 | 22.25 | Exact output |
| jg | 51.34 | 1.56 | Exact output |
| jj | 32.08 | 22.16 | Exact output |
| jp | — | — | Excluded · Requires a separate conversion |
| jql | 34.16 | 71.29 | Exact output |
| jsift | 8.17 | 8.54 | Exact output |
| mlr | 303.44 | 101.36 | Exact output |
| polars | 316.63 | 95.16 | Exact output |
| qq | 172.79 | 136.14 | Exact output |
| qsv | 25.29 | 75.53 | Verified native framing |
| tq | 3406.82 | 14.21 | Exact output |
| trdsql | 218.75 | 20.32 | Exact output |
| yq | 549.17 | 18.48 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 2/2 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 54.29 | 2.35 | Exact output |
| dasel | 347.29 | 153.17 | Exact output |

</details>

<details><summary>Same command · Pipe · 8 cores · 7/7 verified</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[Time and memory distribution over 5 runs](stable-projection-pipe-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 59.50 | 2.35 | Exact output |
| jq | 122.13 | 1.95 | Exact output |
| jaq | 112.71 | 10.12 | Exact output |
| gojq | 202.31 | 11.44 | Exact output |
| qj | 19.40 | 32.50 | Exact output |
| sjq | 15.38 | 4.53 | Exact output |
| zq | 14.64 | 4.00 | Exact output |

</details>

<details><summary>Same command · File redirected to stdin · 1 core · 7/7 verified</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[Time and memory distribution over 5 runs](stable-projection-single-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 53.94 | 2.35 | Exact output |
| jq | 111.47 | 1.95 | Exact output |
| jaq | 108.17 | 10.12 | Exact output |
| gojq | 202.70 | 10.84 | Exact output |
| qj | 15.02 | 18.26 | Exact output |
| sjq | 9.70 | 19.79 | Exact output |
| zq | 35.30 | 15.39 | Exact output |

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
| rjaq | 21.53 | 2.35 | Exact output |
| jq | 319.95 | 129.95 | Exact output |
| jaq | 91.40 | 152.17 | Exact output |
| gojq | 169.07 | 262.53 | Exact output |
| qj | 35.43 | 138.01 | Exact output |
| sjq | 16.51 | 65.79 | Exact output |
| zq | 91.60 | 193.00 | Exact output |

</details>

<details><summary>Native equivalents · File path · 8 cores · 19/20 verified</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 20.68 | 2.35 | Exact output |
| DuckDB 1 thread | 690.07 | 490.69 | Exact output with threads=1 |
| DuckDB 2 threads | 707.05 | 490.65 | Exact output with threads=2 |
| DuckDB 8 threads | 702.76 | 490.87 | Exact output with threads=8 |
| fq | 325.91 | 391.95 | Exact output |
| fx | 329.70 | 374.56 | Exact output |
| jello | 166.68 | 214.41 | Exact output |
| jg | 19.38 | 65.56 | Exact output |
| jj | 13.99 | 68.05 | Exact output |
| jp | 222.58 | 272.19 | Exact output |
| jql | 30.38 | 141.21 | Exact output |
| jsift | 68.61 | 64.79 | Exact output |
| mlr | 341.26 | 283.97 | Exact output |
| polars | 480.39 | 452.32 | Exact output |
| qq | 152.09 | 349.20 | Exact output |
| qsv | 250.33 | 388.12 | Verified native framing |
| tq | — | — | Failed · Command failed |
| tq (128 MiB) | 81.87 | 158.52 | Exact output with --max-token-bytes 134217728 |
| trdsql | 387.00 | 398.59 | Exact output |
| yq | 247.57 | 526.31 | Exact output |

</details>

<details><summary>Native equivalents · File redirected to stdin · 8 cores · 3/3 verified</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[Time and memory distribution over 5 runs](stable-wide-stdin-native-benchmarks.svg)

| Tool | Wall time (ms) | Peak RSS (MiB) | Outcome |
|---|---:|---:|---|
| rjaq | 21.68 | 2.35 | Exact output |
| dasel | 185.34 | 393.02 | Exact output |
| dsq | 382.20 | 835.06 | Verified native framing |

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

## Archive

[Historical comparison](ai-benchmarks.md#stable-releases) · [Raw samples](ai-benchmarks.md#measurement-log) · [Reproduction steps](ai-benchmarks.md#reproduce-the-comparison)
