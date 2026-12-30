# 性能对比

[English](stable-comparison.md) | 简体中文

**候选版 · 2026-12-30** · Linux x86-64 · 8 个可用核心 · AMD EPYC

每项先预热一次，耗时和峰值常驻内存分别取中位数。仅统计输出通过校验的工具。相同命令和原生等价查询分开列出，请在各组内比较。

[测量条件](benchmarks/stable.json) · [程序和命令](benchmarks/stable-tools.json) · [全部样本和失败记录](benchmarks/stable.jsonl)

按任务展开各组，查看命令、所有结果和排除原因。分布图只绘制已核验的结果，圆点为中位数，线段为最小值至最大值，横轴使用对数刻度。

用同一条命令从标准输入按模型汇总 SWE-smith 记录，qj 耗时中位数为 310.39 ms，rjaq 为 355.14 ms。通过文件名读取时，另测一组 rjaq 作为对照。

分组时，yq 先提取 `model` 和 `resolved`。qq 用 JSON 模式一次读入全部记录，避开 JSONL 模式的长行限制。DuckDB 和 Polars 直接读取文件，计时包括查询和输出。qsv 和 dsq 按各自的输出格式单独核验字节和顺序。

统计总数时，dasel 和 jp 的命令要先把多条记录转成一个数组，转换后的结果未纳入对比。jql 返回各行的索引，jj 返回各行的长度。按模型分组时，jg 提取了分组所需的字段。这三项都还需要另行汇总。

logq 直接读文件。sq 从标准输入读 JSONL 时会丢弃数组，因而无法统计消息数和对话轮数。jdx 只测长记录，整数用 YAML 标量输出以保留行尾换行符。对照小样中，jdx 的通配符返回整个数组，无法逐条提取所需的值。

## 统计 SWE-smith 消息数

3,013 条记录 · 369,037,209 字节

<details><summary>相同命令 · 文件重定向到标准输入 · 8 核 · 7/7 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 357.23 | 2.60 | 输出完全一致 |
| jq | 2221.88 | 593.00 | 输出完全一致 |
| jaq | 1057.99 | 816.40 | 输出完全一致 |
| gojq | 1931.69 | 613.53 | 输出完全一致 |
| qj | 309.55 | 504.21 | 输出完全一致 |
| sjq | 1208.88 | 1422.31 | 输出完全一致 |
| zq | 577.42 | 733.75 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 18/23 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 347.59 | 2.60 | 输出完全一致 |
| dsq | 30064.51 | 2295.46 | 已核验原生输出格式 |
| DuckDB 1 线程 | 1248.40 | 298.14 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 904.31 | 345.22 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 682.76 | 779.71 | 设定 threads=8 后输出一致 |
| fq | 4740.21 | 3121.49 | 输出完全一致 |
| fx | 3733.89 | 2534.21 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 994.23 | 25.97 | 输出完全一致 |
| jg | 1154.97 | 3.17 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 2688.11 | 525.88 | 输出完全一致 |
| mlr | 3202.06 | 710.09 | 输出完全一致 |
| polars | 388.35 | 477.07 | 输出完全一致 |
| qq | 18789.00 | 1286.64 | 输出完全一致 |
| qsv | 121.59 | 478.02 | 已核验原生输出格式 |
| SuperDB | 599.03 | 1820.94 | 输出完全一致 |
| tq | 894.57 | 638.67 | 输出完全一致 |
| trdsql | 3359.54 | 248.34 | 输出完全一致 |
| yq | 4072.04 | 1900.05 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/3 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 355.20 | 2.60 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |
| sq | — | — | 已排除 · 不支持此输入 |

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
| rjaq | 355.14 | 2.35 | 输出完全一致 |
| jq | 2223.11 | 593.25 | 输出完全一致 |
| jaq | 1065.99 | 816.87 | 输出完全一致 |
| gojq | — | — | 结果不符 · 输出字节不符 |
| qj | 310.39 | 504.27 | 输出完全一致 |
| sjq | 1207.11 | 1422.31 | 输出完全一致 |
| zq | — | — | 失败 · 命令失败 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 17/23 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 348.06 | 2.34 | 输出完全一致 |
| dsq | 29814.11 | 2185.50 | 已核验原生输出格式 |
| DuckDB 1 线程 | 288.35 | 93.41 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 172.15 | 113.70 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 91.69 | 249.79 | 设定 threads=8 后输出一致 |
| fq | 4775.00 | 3121.02 | 输出完全一致 |
| fx | 3738.15 | 2083.59 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 992.55 | 25.93 | 输出完全一致 |
| jg | — | — | 已排除 · 无等价查询 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 无等价查询 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 153.98 | 13.32 | 输出完全一致 |
| mlr | 3226.77 | 719.40 | 输出完全一致 |
| polars | 394.63 | 490.45 | 输出完全一致 |
| qq | 18799.21 | 1287.12 | 输出完全一致 |
| qsv | 108.52 | 477.29 | 已核验原生输出格式 |
| SuperDB | 355.30 | 762.41 | 输出完全一致 |
| tq | 900.15 | 640.57 | 输出完全一致 |
| trdsql | 3118.89 | 261.59 | 输出完全一致 |
| yq | 4150.87 | 2015.20 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 2/3 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 356.50 | 2.35 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |
| sq | 3178.34 | 1652.88 | 输出完全一致 |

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
| rjaq | 2.74 | 2.60 | 输出完全一致 |
| jq | 6.68 | 4.50 | 输出完全一致 |
| jaq | 5.73 | 12.55 | 输出完全一致 |
| gojq | 7.41 | 7.78 | 输出完全一致 |
| qj | 3.94 | 10.29 | 输出完全一致 |
| sjq | 6.51 | 5.53 | 输出完全一致 |
| zq | 2.81 | 2.05 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 18/23 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 3.19 | 2.60 | 输出完全一致 |
| dsq | 42.16 | 60.31 | 已核验原生输出格式 |
| DuckDB 1 线程 | 44.48 | 47.39 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 45.81 | 47.68 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 46.14 | 47.95 | 设定 threads=8 后输出一致 |
| fq | 104.29 | 41.20 | 输出完全一致 |
| fx | 17.04 | 21.26 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 40.41 | 22.39 | 输出完全一致 |
| jg | 3.54 | 1.56 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 4.30 | 6.59 | 输出完全一致 |
| mlr | 29.89 | 41.58 | 输出完全一致 |
| polars | 310.37 | 71.70 | 输出完全一致 |
| qq | 12.68 | 31.16 | 输出完全一致 |
| qsv | 19.54 | 59.32 | 已核验原生输出格式 |
| SuperDB | 15.18 | 40.24 | 输出完全一致 |
| tq | 6.93 | 16.57 | 输出完全一致 |
| trdsql | 12.18 | 16.63 | 输出完全一致 |
| yq | 18.63 | 23.14 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/3 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 2.67 | 2.60 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |
| sq | — | — | 已排除 · 不支持此输入 |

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
| rjaq | 56.32 | 2.35 | 输出完全一致 |
| jq | 112.68 | 2.25 | 输出完全一致 |
| jaq | 104.06 | 10.30 | 输出完全一致 |
| gojq | 184.77 | 11.68 | 输出完全一致 |
| qj | 6.44 | 52.61 | 输出完全一致 |
| sjq | 9.80 | 19.79 | 输出完全一致 |
| zq | 12.32 | 17.02 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 21/23 项通过</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 55.64 | 2.35 | 输出完全一致 |
| dsq | 372.69 | 124.92 | 已核验原生输出格式 |
| DuckDB 1 线程 | 81.69 | 75.12 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 85.92 | 87.98 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 86.45 | 88.65 | 设定 threads=8 后输出一致 |
| fq | 16185.71 | 128.95 | 输出完全一致 |
| fx | 409.60 | 72.76 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 330.65 | 22.38 | 输出完全一致 |
| jg | 50.82 | 1.56 | 输出完全一致 |
| jj | 31.28 | 22.12 | 输出完全一致 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | 33.84 | 71.21 | 输出完全一致 |
| jsift | 7.66 | 9.04 | 输出完全一致 |
| logq | 17.70 | 5.59 | 输出完全一致 |
| mlr | 293.62 | 97.83 | 输出完全一致 |
| polars | 309.30 | 95.88 | 输出完全一致 |
| qq | 165.45 | 136.21 | 输出完全一致 |
| qsv | 23.98 | 75.95 | 已核验原生输出格式 |
| SuperDB | 42.42 | 70.30 | 输出完全一致 |
| tq | 2667.28 | 14.27 | 输出完全一致 |
| trdsql | 201.28 | 20.45 | 输出完全一致 |
| yq | 446.92 | 18.61 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/3 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 56.66 | 2.35 | 输出完全一致 |
| dasel | 291.62 | 153.79 | 输出完全一致 |
| sq | 1002.68 | 154.60 | 输出完全一致 |

</details>

<details><summary>相同命令 · 管道 · 8 核 · 7/7 项通过</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[5 次测量的耗时与内存分布图](stable-projection-pipe-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 59.54 | 2.35 | 输出完全一致 |
| jq | 118.10 | 2.25 | 输出完全一致 |
| jaq | 106.85 | 10.30 | 输出完全一致 |
| gojq | 190.38 | 12.03 | 输出完全一致 |
| qj | 17.67 | 32.27 | 输出完全一致 |
| sjq | 13.59 | 4.53 | 输出完全一致 |
| zq | 13.20 | 3.88 | 输出完全一致 |

</details>

<details><summary>相同命令 · 文件重定向到标准输入 · 1 核 · 7/7 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-single-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 56.66 | 2.35 | 输出完全一致 |
| jq | 113.21 | 2.25 | 输出完全一致 |
| jaq | 103.73 | 10.26 | 输出完全一致 |
| gojq | 204.95 | 11.25 | 输出完全一致 |
| qj | 14.85 | 18.04 | 输出完全一致 |
| sjq | 9.85 | 19.79 | 输出完全一致 |
| zq | 35.59 | 15.39 | 输出完全一致 |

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
| rjaq | 19.86 | 2.35 | 输出完全一致 |
| jq | 322.60 | 130.25 | 输出完全一致 |
| jaq | 89.78 | 152.32 | 输出完全一致 |
| gojq | 166.71 | 262.78 | 输出完全一致 |
| qj | 34.75 | 137.98 | 输出完全一致 |
| sjq | 15.56 | 65.79 | 输出完全一致 |
| zq | 91.17 | 193.00 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 22/23 项通过</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 19.67 | 2.35 | 输出完全一致 |
| DuckDB 1 线程 | 701.80 | 490.70 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 724.82 | 490.57 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 722.49 | 490.78 | 设定 threads=8 后输出一致 |
| fq | 322.18 | 393.20 | 输出完全一致 |
| fx | 344.71 | 374.20 | 输出完全一致 |
| jdx | 62.07 | 133.96 | 输出完全一致 |
| jello | 169.83 | 214.34 | 输出完全一致 |
| jg | 18.68 | 65.56 | 输出完全一致 |
| jj | 12.15 | 68.02 | 输出完全一致 |
| jp | 223.86 | 272.17 | 输出完全一致 |
| jql | 28.98 | 141.22 | 输出完全一致 |
| jsift | 66.95 | 64.79 | 输出完全一致 |
| logq | 40.35 | 71.59 | 输出完全一致 |
| mlr | 329.60 | 221.08 | 输出完全一致 |
| polars | 488.87 | 452.45 | 输出完全一致 |
| qq | 156.79 | 349.16 | 输出完全一致 |
| qsv | 253.17 | 388.65 | 已核验原生输出格式 |
| SuperDB | 218.62 | 614.31 | 输出完全一致 |
| tq | — | — | 失败 · 命令失败 |
| tq (128 MiB) | 80.26 | 158.71 | 设定 --max-token-bytes 134217728 后输出一致 |
| trdsql | 398.71 | 398.71 | 输出完全一致 |
| yq | 246.42 | 526.64 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/4 项通过</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 19.81 | 2.35 | 输出完全一致 |
| dasel | 185.93 | 393.54 | 输出完全一致 |
| dsq | 387.39 | 837.79 | 已核验原生输出格式 |
| sq | — | — | 失败 · 命令失败 |

</details>

## 复现本次对比

每轮按固定种子打乱顺序。耗时包括启动进程，峰值常驻内存由 GNU time 记录。输入转换在计时前完成。每次限 120 秒和 4 GiB 常驻内存。记录失败、超限和输出差异，均不参与排名。DuckDB 用相同的 SQL 分别设置 1、2、8 个线程，内存参数为 2 GB。原生输出格式单独核验，单核对照只给命令行组分配 1 个逻辑 CPU。

先核对发布页、标签指向的提交和下载文件摘要，候选版则核对源提交和本地构建。离线检查只能核对所记录的证据。按工具清单准备私有的 `paths.json`，为每个工具填入 `program` 和 `files` 中各项的绝对路径，例如 `{"jq":{"program":"/opt/bin/jq"}}`。包含 `rjaq`，省略复用程序的 `duckdb-single`、`duckdb-eight`、`tq-raised`。

在上述 Linux 环境中使用带 `hashlib.file_digest` 的 Python、DuckDB 的 Python 包、jq、curl、GNU time 和 util-linux。以下命令会下载固定输入，并复用本次记录的 CPU 编号。若本机拓扑不同，请调整 `cpus`，选取 8 个不同的物理核。指定尚不存在的输出目录。逐次核对 `wall_ns`、`peak_kib`、退出码和输出摘要。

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

分组的输出键依次为 `model`、`attempts`、`solved`。仅键序不同也算字节不符。要检查 gojq 的键序，可将 rjaq 的分组结果传给 `jq -cS .`，再将其摘要与 gojq 的实际摘要比较。下列命令逐项显示预期摘要、各轮退出码和实际摘要，首轮为预热。zq 的退出码也在其中。

```sh
jq -c 'select(.group == "swe-outcomes") | [.tool, .expected_sha256, [.samples[] | [.exit, .stdout]]]' docs/benchmarks/stable.jsonl
```

## 历史数据

[历史对比](ai-benchmarks.zh-CN.md#历史稳定版) · [原始样本](ai-benchmarks.zh-CN.md#测量记录) · [复现方法](ai-benchmarks.zh-CN.md#复现对比)
