# 性能对比

[English](stable-comparison.md) | 简体中文

**候选版 · 2026-12-27** · Linux x86-64 · 8 个可用核心 · AMD EPYC

每项先预热一次，耗时和峰值常驻内存分别取中位数。仅统计输出通过校验的工具。相同命令和原生等价查询分开列出，请在各组内比较。

[测量条件](benchmarks/stable.json) · [程序和命令](benchmarks/stable-tools.json) · [全部样本和失败记录](benchmarks/stable.jsonl)

按任务展开各组，查看命令、所有结果和排除原因。分布图只绘制已核验的结果，圆点为中位数，线段为最小值至最大值，横轴使用对数刻度。

## 统计 SWE-smith 消息数

3,013 条记录 · 369,037,209 字节

<details><summary>相同命令 · 文件重定向到标准输入 · 8 核 · 7/7 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 521.40 | 10.26 | 输出完全一致 |
| jq | 2250.17 | 593.00 | 输出完全一致 |
| jaq | 4342.91 | 750.81 | 输出完全一致 |
| gojq | 1974.50 | 618.53 | 输出完全一致 |
| qj | 2148.08 | 489.67 | 输出完全一致 |
| sjq | 1202.72 | 1422.27 | 输出完全一致 |
| zq | 583.67 | 733.75 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 16/20 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 520.17 | 10.24 | 输出完全一致 |
| dsq | 31591.34 | 3051.68 | 已核验原生输出格式 |
| DuckDB 1 线程 | 1252.51 | 298.06 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 921.10 | 345.02 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 698.51 | 779.67 | 设定 threads=8 后输出一致 |
| fq | 4863.08 | 3120.50 | 输出完全一致 |
| fx | 3962.45 | 2537.88 | 输出完全一致 |
| jello | 1000.55 | 26.07 | 输出完全一致 |
| jg | 1157.59 | 3.32 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| mlr | 3245.96 | 677.52 | 输出完全一致 |
| polars | 404.40 | 491.11 | 输出完全一致 |
| qq | 18849.35 | 1285.89 | 输出完全一致 |
| qsv | 122.09 | 461.67 | 已核验原生输出格式 |
| tq | 1805.24 | 620.43 | 输出完全一致 |
| trdsql | 3454.75 | 244.01 | 输出完全一致 |
| yq | 4359.75 | 1926.73 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/2 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 523.16 | 10.25 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |

</details>

## 按模型汇总 SWE-smith 尝试结果

3,013 条记录 · 369,037,209 字节

<details><summary>相同命令 · 文件重定向到标准输入 · 8 核 · 5/7 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 353.24 | 2.35 | 输出完全一致 |
| jq | 2272.01 | 592.95 | 输出完全一致 |
| jaq | 3335.54 | 767.98 | 输出完全一致 |
| gojq | — | — | 结果不符 · 输出字节不符 |
| qj | 1338.89 | 495.53 | 输出完全一致 |
| sjq | 1215.65 | 1422.30 | 输出完全一致 |
| zq | — | — | 失败 · 命令失败 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 15/20 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 348.27 | 2.35 | 输出完全一致 |
| dsq | 30054.87 | 2194.75 | 已核验原生输出格式 |
| DuckDB 1 线程 | 293.58 | 93.96 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 181.12 | 129.31 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 92.64 | 248.80 | 设定 threads=8 后输出一致 |
| fq | 4839.78 | 3116.30 | 输出完全一致 |
| fx | 3900.78 | 2534.25 | 输出完全一致 |
| jello | 998.20 | 26.09 | 输出完全一致 |
| jg | — | — | 已排除 · 无等价查询 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 无等价查询 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| mlr | 3251.14 | 690.93 | 输出完全一致 |
| polars | 399.76 | 489.11 | 输出完全一致 |
| qq | 18852.25 | 1286.84 | 输出完全一致 |
| qsv | 105.86 | 458.95 | 已核验原生输出格式 |
| tq | 899.26 | 640.55 | 输出完全一致 |
| trdsql | 3180.19 | 256.26 | 输出完全一致 |
| yq | 4360.94 | 2031.79 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/2 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 351.97 | 2.35 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |

</details>

## 统计 BFCL 对话轮数

200 条记录 · 392,651 字节

<details><summary>相同命令 · 文件重定向到标准输入 · 8 核 · 7/7 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 3.20 | 2.35 | 输出完全一致 |
| jq | 6.86 | 4.20 | 输出完全一致 |
| jaq | 6.46 | 12.46 | 输出完全一致 |
| gojq | 7.88 | 7.78 | 输出完全一致 |
| qj | 4.55 | 12.35 | 输出完全一致 |
| sjq | 6.54 | 5.53 | 输出完全一致 |
| zq | 3.13 | 2.04 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 16/20 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 3.72 | 2.35 | 输出完全一致 |
| dsq | 46.75 | 57.34 | 已核验原生输出格式 |
| DuckDB 1 线程 | 50.05 | 47.37 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 51.44 | 46.86 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 50.37 | 48.10 | 设定 threads=8 后输出一致 |
| fq | 123.83 | 40.45 | 输出完全一致 |
| fx | 20.21 | 21.19 | 输出完全一致 |
| jello | 42.60 | 22.25 | 输出完全一致 |
| jg | 3.90 | 1.56 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| mlr | 31.29 | 41.19 | 输出完全一致 |
| polars | 318.58 | 71.44 | 输出完全一致 |
| qq | 13.51 | 31.14 | 输出完全一致 |
| qsv | 21.54 | 58.56 | 已核验原生输出格式 |
| tq | 7.77 | 16.47 | 输出完全一致 |
| trdsql | 13.36 | 16.54 | 输出完全一致 |
| yq | 22.83 | 23.57 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/2 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 3.13 | 2.35 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |

</details>

## 提取 JSONL 词元数

40,000 条记录 · 14,229,526 字节

<details><summary>相同命令 · 文件重定向到标准输入 · 8 核 · 7/7 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 54.34 | 2.35 | 输出完全一致 |
| jq | 114.85 | 1.95 | 输出完全一致 |
| jaq | 109.26 | 10.12 | 输出完全一致 |
| gojq | 194.00 | 11.62 | 输出完全一致 |
| qj | 7.08 | 52.62 | 输出完全一致 |
| sjq | 10.61 | 19.79 | 输出完全一致 |
| zq | 13.70 | 16.78 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 19/20 项通过</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 55.01 | 2.35 | 输出完全一致 |
| dsq | 410.55 | 122.55 | 已核验原生输出格式 |
| DuckDB 1 线程 | 84.78 | 75.15 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 88.79 | 89.19 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 88.70 | 88.96 | 设定 threads=8 后输出一致 |
| fq | 18091.78 | 128.95 | 输出完全一致 |
| fx | 484.74 | 72.58 | 输出完全一致 |
| jello | 331.00 | 22.25 | 输出完全一致 |
| jg | 51.34 | 1.56 | 输出完全一致 |
| jj | 32.08 | 22.16 | 输出完全一致 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | 34.16 | 71.29 | 输出完全一致 |
| jsift | 8.17 | 8.54 | 输出完全一致 |
| mlr | 303.44 | 101.36 | 输出完全一致 |
| polars | 316.63 | 95.16 | 输出完全一致 |
| qq | 172.79 | 136.14 | 输出完全一致 |
| qsv | 25.29 | 75.53 | 已核验原生输出格式 |
| tq | 3406.82 | 14.21 | 输出完全一致 |
| trdsql | 218.75 | 20.32 | 输出完全一致 |
| yq | 549.17 | 18.48 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 2/2 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 54.29 | 2.35 | 输出完全一致 |
| dasel | 347.29 | 153.17 | 输出完全一致 |

</details>

<details><summary>相同命令 · 管道 · 8 核 · 7/7 项通过</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[5 次测量的耗时与内存分布图](stable-projection-pipe-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 59.50 | 2.35 | 输出完全一致 |
| jq | 122.13 | 1.95 | 输出完全一致 |
| jaq | 112.71 | 10.12 | 输出完全一致 |
| gojq | 202.31 | 11.44 | 输出完全一致 |
| qj | 19.40 | 32.50 | 输出完全一致 |
| sjq | 15.38 | 4.53 | 输出完全一致 |
| zq | 14.64 | 4.00 | 输出完全一致 |

</details>

<details><summary>相同命令 · 文件重定向到标准输入 · 1 核 · 7/7 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-single-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 53.94 | 2.35 | 输出完全一致 |
| jq | 111.47 | 1.95 | 输出完全一致 |
| jaq | 108.17 | 10.12 | 输出完全一致 |
| gojq | 202.70 | 10.84 | 输出完全一致 |
| qj | 15.02 | 18.26 | 输出完全一致 |
| sjq | 9.70 | 19.79 | 输出完全一致 |
| zq | 35.30 | 15.39 | 输出完全一致 |

</details>

## 跳过 64 MiB 尾字段

1 条记录 · 67,108,905 字节

<details><summary>相同命令 · 文件重定向到标准输入 · 8 核 · 7/7 项通过</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 21.53 | 2.35 | 输出完全一致 |
| jq | 319.95 | 129.95 | 输出完全一致 |
| jaq | 91.40 | 152.17 | 输出完全一致 |
| gojq | 169.07 | 262.53 | 输出完全一致 |
| qj | 35.43 | 138.01 | 输出完全一致 |
| sjq | 16.51 | 65.79 | 输出完全一致 |
| zq | 91.60 | 193.00 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 19/20 项通过</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 20.68 | 2.35 | 输出完全一致 |
| DuckDB 1 线程 | 690.07 | 490.69 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 707.05 | 490.65 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 702.76 | 490.87 | 设定 threads=8 后输出一致 |
| fq | 325.91 | 391.95 | 输出完全一致 |
| fx | 329.70 | 374.56 | 输出完全一致 |
| jello | 166.68 | 214.41 | 输出完全一致 |
| jg | 19.38 | 65.56 | 输出完全一致 |
| jj | 13.99 | 68.05 | 输出完全一致 |
| jp | 222.58 | 272.19 | 输出完全一致 |
| jql | 30.38 | 141.21 | 输出完全一致 |
| jsift | 68.61 | 64.79 | 输出完全一致 |
| mlr | 341.26 | 283.97 | 输出完全一致 |
| polars | 480.39 | 452.32 | 输出完全一致 |
| qq | 152.09 | 349.20 | 输出完全一致 |
| qsv | 250.33 | 388.12 | 已核验原生输出格式 |
| tq | — | — | 失败 · 命令失败 |
| tq (128 MiB) | 81.87 | 158.52 | 设定 --max-token-bytes 134217728 后输出一致 |
| trdsql | 387.00 | 398.59 | 输出完全一致 |
| yq | 247.57 | 526.31 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/3 项通过</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 21.68 | 2.35 | 输出完全一致 |
| dasel | 185.34 | 393.02 | 输出完全一致 |
| dsq | 382.20 | 835.06 | 已核验原生输出格式 |

</details>

## 复现本次对比

每轮按固定种子打乱顺序。耗时包括启动进程，峰值常驻内存由 GNU time 记录。输入转换在计时前完成。每次限 120 秒和 4 GiB 常驻内存。记录失败、超限和输出差异，均不参与排名。DuckDB 用相同的 SQL 分别设置 1、2、8 个线程，内存参数为 2 GB。原生输出格式单独核验，单核对照只给命令行组分配 1 个逻辑 CPU。

先核对发布页、标签指向的提交和下载文件摘要，候选版则核对源提交和本地构建。离线检查只能核对所记录的证据。按工具清单准备私有的 `paths.json`，为每个工具填入 `program` 和 `files` 中各项的绝对路径，例如 `{"jq":{"program":"/opt/bin/jq"}}`。包含 `rjaq`，省略复用程序的 `duckdb-single`、`duckdb-eight`、`tq-raised`。

在上述 Linux 环境中使用带 `hashlib.file_digest` 的 Python、DuckDB 的 Python 包、jq、curl、GNU time 和 util-linux。以下命令会下载固定输入。按本机拓扑选择 8 个不同的物理核，并指定尚不存在的输出目录。逐次核对 `wall_ns`、`peak_kib`、退出码和输出摘要。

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

## 历史数据

[历史对比](ai-benchmarks.md#stable-releases) · [原始样本](ai-benchmarks.md#measurement-log) · [复现方法](ai-benchmarks.md#reproduce-the-comparison)
