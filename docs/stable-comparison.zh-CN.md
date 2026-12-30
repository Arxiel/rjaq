# 性能对比

[English](stable-comparison.md) | 简体中文

**稳定版 · 2026-12-30** · Linux x86-64 · 8 个可用核心 · AMD EPYC

每项先预热一次，耗时和峰值常驻内存分别取中位数。仅统计输出通过校验的工具。相同命令和原生等价查询分开列出，请在各组内比较。

[测量条件](benchmarks/stable.json) · [程序和命令](benchmarks/stable-tools.json) · [全部样本和失败记录](benchmarks/stable.jsonl)

按任务展开各组，查看命令、所有结果和排除原因。分布图只绘制已核验的结果，圆点为中位数，线段为最小值至最大值，横轴使用对数刻度。

用同一条命令从标准输入按模型汇总 SWE-smith 记录，qj 耗时中位数为 310.88 ms，rjaq 为 351.77 ms。通过文件名读取时，另测一组 rjaq 作为对照。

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
| rjaq | 522.93 | 10.26 | 输出完全一致 |
| jq | 2240.20 | 593.00 | 输出完全一致 |
| jaq | 1057.65 | 816.60 | 输出完全一致 |
| gojq | 1938.76 | 618.03 | 输出完全一致 |
| qj | 309.80 | 504.24 | 输出完全一致 |
| sjq | 1268.74 | 1422.31 | 输出完全一致 |
| zq | 589.14 | 733.75 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 18/23 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 519.78 | 10.25 | 输出完全一致 |
| dsq | 30240.74 | 3047.64 | 已核验原生输出格式 |
| DuckDB 1 线程 | 1239.24 | 297.93 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 915.04 | 344.39 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 707.39 | 779.43 | 设定 threads=8 后输出一致 |
| fq | 4785.27 | 3116.96 | 输出完全一致 |
| fx | 3822.38 | 2513.19 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 999.59 | 25.99 | 输出完全一致 |
| jg | 1120.05 | 3.03 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 2701.66 | 526.98 | 输出完全一致 |
| mlr | 3229.84 | 708.09 | 输出完全一致 |
| polars | 399.28 | 494.57 | 输出完全一致 |
| qq | 18844.11 | 1286.37 | 输出完全一致 |
| qsv | 121.05 | 476.87 | 已核验原生输出格式 |
| SuperDB | 650.23 | 1952.12 | 输出完全一致 |
| tq | 900.17 | 638.72 | 输出完全一致 |
| trdsql | 3365.80 | 237.49 | 输出完全一致 |
| yq | 4237.17 | 1978.10 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/3 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 522.51 | 10.26 | 输出完全一致 |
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
| rjaq | 351.77 | 2.35 | 输出完全一致 |
| jq | 2276.06 | 593.25 | 输出完全一致 |
| jaq | 1078.16 | 816.92 | 输出完全一致 |
| gojq | — | — | 结果不符 · 输出字节不符 |
| qj | 310.88 | 504.30 | 输出完全一致 |
| sjq | 1260.80 | 1422.31 | 输出完全一致 |
| zq | — | — | 失败 · 命令失败 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 17/23 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 346.73 | 2.35 | 输出完全一致 |
| dsq | 33160.13 | 2192.77 | 已核验原生输出格式 |
| DuckDB 1 线程 | 286.54 | 94.14 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 169.40 | 113.87 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 91.63 | 249.66 | 设定 threads=8 后输出一致 |
| fq | 4773.17 | 3119.27 | 输出完全一致 |
| fx | 3797.20 | 2087.43 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 1004.07 | 25.96 | 输出完全一致 |
| jg | — | — | 已排除 · 无等价查询 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 无等价查询 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 161.91 | 13.38 | 输出完全一致 |
| mlr | 3218.41 | 682.02 | 输出完全一致 |
| polars | 391.66 | 493.41 | 输出完全一致 |
| qq | 18824.21 | 1287.41 | 输出完全一致 |
| qsv | 101.11 | 459.10 | 已核验原生输出格式 |
| SuperDB | 369.98 | 762.16 | 输出完全一致 |
| tq | 1924.77 | 620.26 | 输出完全一致 |
| trdsql | 3067.83 | 243.53 | 输出完全一致 |
| yq | 4181.27 | 1998.70 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 2/3 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 350.74 | 2.35 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |
| sq | 3179.80 | 1645.75 | 输出完全一致 |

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
| rjaq | 3.00 | 2.35 | 输出完全一致 |
| jq | 6.83 | 4.50 | 输出完全一致 |
| jaq | 5.88 | 12.52 | 输出完全一致 |
| gojq | 7.47 | 7.78 | 输出完全一致 |
| qj | 4.10 | 10.29 | 输出完全一致 |
| sjq | 6.60 | 5.53 | 输出完全一致 |
| zq | 2.95 | 2.02 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 18/23 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 3.32 | 2.35 | 输出完全一致 |
| dsq | 40.99 | 58.56 | 已核验原生输出格式 |
| DuckDB 1 线程 | 44.25 | 47.24 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 45.10 | 47.09 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 45.70 | 47.93 | 设定 threads=8 后输出一致 |
| fq | 101.86 | 41.17 | 输出完全一致 |
| fx | 16.67 | 21.20 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 40.58 | 22.40 | 输出完全一致 |
| jg | 3.57 | 1.56 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 4.22 | 6.59 | 输出完全一致 |
| mlr | 29.03 | 41.39 | 输出完全一致 |
| polars | 300.15 | 71.55 | 输出完全一致 |
| qq | 12.48 | 31.41 | 输出完全一致 |
| qsv | 19.63 | 59.42 | 已核验原生输出格式 |
| SuperDB | 15.21 | 39.93 | 输出完全一致 |
| tq | 6.91 | 16.59 | 输出完全一致 |
| trdsql | 12.12 | 16.62 | 输出完全一致 |
| yq | 18.55 | 23.39 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/3 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 2.78 | 2.35 | 输出完全一致 |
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
| rjaq | 54.35 | 2.35 | 输出完全一致 |
| jq | 114.86 | 2.25 | 输出完全一致 |
| jaq | 104.75 | 12.30 | 输出完全一致 |
| gojq | 183.45 | 11.78 | 输出完全一致 |
| qj | 6.20 | 53.56 | 输出完全一致 |
| sjq | 9.84 | 19.79 | 输出完全一致 |
| zq | 12.41 | 16.83 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 21/23 项通过</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 55.26 | 2.35 | 输出完全一致 |
| dsq | 366.71 | 123.38 | 已核验原生输出格式 |
| DuckDB 1 线程 | 81.71 | 74.01 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 86.11 | 88.62 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 85.22 | 87.98 | 设定 threads=8 后输出一致 |
| fq | 16206.93 | 128.95 | 输出完全一致 |
| fx | 409.39 | 72.80 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 332.07 | 22.39 | 输出完全一致 |
| jg | 50.60 | 1.56 | 输出完全一致 |
| jj | 31.66 | 22.13 | 输出完全一致 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | 34.04 | 71.22 | 输出完全一致 |
| jsift | 7.75 | 8.79 | 输出完全一致 |
| logq | 17.93 | 5.59 | 输出完全一致 |
| mlr | 293.87 | 100.08 | 输出完全一致 |
| polars | 313.39 | 95.78 | 输出完全一致 |
| qq | 164.97 | 136.41 | 输出完全一致 |
| qsv | 23.81 | 76.21 | 已核验原生输出格式 |
| SuperDB | 42.09 | 69.00 | 输出完全一致 |
| tq | 2666.41 | 14.27 | 输出完全一致 |
| trdsql | 201.65 | 20.67 | 输出完全一致 |
| yq | 444.21 | 18.78 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/3 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 55.30 | 2.35 | 输出完全一致 |
| dasel | 288.76 | 154.54 | 输出完全一致 |
| sq | 990.71 | 153.52 | 输出完全一致 |

</details>

<details><summary>相同命令 · 管道 · 8 核 · 7/7 项通过</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[5 次测量的耗时与内存分布图](stable-projection-pipe-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 57.22 | 2.35 | 输出完全一致 |
| jq | 117.85 | 2.25 | 输出完全一致 |
| jaq | 106.75 | 12.28 | 输出完全一致 |
| gojq | 190.15 | 12.03 | 输出完全一致 |
| qj | 17.55 | 32.50 | 输出完全一致 |
| sjq | 13.46 | 4.53 | 输出完全一致 |
| zq | 13.19 | 3.98 | 输出完全一致 |

</details>

<details><summary>相同命令 · 文件重定向到标准输入 · 1 核 · 7/7 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-single-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 55.19 | 2.35 | 输出完全一致 |
| jq | 113.45 | 2.25 | 输出完全一致 |
| jaq | 105.26 | 12.29 | 输出完全一致 |
| gojq | 206.22 | 11.28 | 输出完全一致 |
| qj | 14.92 | 18.27 | 输出完全一致 |
| sjq | 9.51 | 19.79 | 输出完全一致 |
| zq | 35.69 | 15.39 | 输出完全一致 |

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
| rjaq | 21.62 | 2.35 | 输出完全一致 |
| jq | 323.71 | 130.25 | 输出完全一致 |
| jaq | 91.24 | 152.28 | 输出完全一致 |
| gojq | 167.81 | 262.78 | 输出完全一致 |
| qj | 36.49 | 138.01 | 输出完全一致 |
| sjq | 15.53 | 65.79 | 输出完全一致 |
| zq | 93.92 | 193.00 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 22/23 项通过</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 21.21 | 2.35 | 输出完全一致 |
| DuckDB 1 线程 | 710.55 | 490.67 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 733.63 | 490.77 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 732.10 | 490.94 | 设定 threads=8 后输出一致 |
| fq | 320.42 | 390.20 | 输出完全一致 |
| fx | 333.74 | 374.70 | 输出完全一致 |
| jdx | 62.78 | 133.99 | 输出完全一致 |
| jello | 171.94 | 214.34 | 输出完全一致 |
| jg | 19.70 | 65.56 | 输出完全一致 |
| jj | 14.08 | 68.04 | 输出完全一致 |
| jp | 222.71 | 272.14 | 输出完全一致 |
| jql | 31.09 | 141.26 | 输出完全一致 |
| jsift | 69.00 | 64.79 | 输出完全一致 |
| logq | 41.45 | 71.34 | 输出完全一致 |
| mlr | 332.19 | 221.38 | 输出完全一致 |
| polars | 486.08 | 452.56 | 输出完全一致 |
| qq | 153.48 | 348.91 | 输出完全一致 |
| qsv | 253.56 | 388.22 | 已核验原生输出格式 |
| SuperDB | 218.18 | 614.69 | 输出完全一致 |
| tq | — | — | 失败 · 命令失败 |
| tq (128 MiB) | 83.57 | 159.05 | 设定 --max-token-bytes 134217728 后输出一致 |
| trdsql | 406.28 | 398.62 | 输出完全一致 |
| yq | 244.72 | 526.39 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/4 项通过</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 21.89 | 2.35 | 输出完全一致 |
| dasel | 189.73 | 393.29 | 输出完全一致 |
| dsq | 1058.76 | 977.27 | 已核验原生输出格式 |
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
