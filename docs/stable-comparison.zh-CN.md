# 性能对比

[English](stable-comparison.md) | 简体中文

**稳定版 · 2026-12-28** · Linux x86-64 · 8 个可用核心 · AMD EPYC

每项先预热一次，耗时和峰值常驻内存分别取中位数。仅统计输出通过校验的工具。相同命令和原生等价查询分开列出，请在各组内比较。

[测量条件](benchmarks/stable.json) · [程序和命令](benchmarks/stable-tools.json) · [全部样本和失败记录](benchmarks/stable.jsonl)

按任务展开各组，查看命令、所有结果和排除原因。分布图只绘制已核验的结果，圆点为中位数，线段为最小值至最大值，横轴使用对数刻度。

用同一条命令从标准输入按模型汇总 SWE-smith 记录，qj 耗时中位数为 327.67 ms，rjaq 为 358.81 ms。通过文件名读取时，另测一组 rjaq 作为对照。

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
| rjaq | 543.31 | 9.35 | 输出完全一致 |
| jq | 2298.20 | 593.00 | 输出完全一致 |
| jaq | 3717.18 | 762.63 | 输出完全一致 |
| gojq | 2004.86 | 607.21 | 输出完全一致 |
| qj | 1215.08 | 494.46 | 输出完全一致 |
| sjq | 1282.27 | 1421.99 | 输出完全一致 |
| zq | 601.93 | 733.75 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 17/22 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 545.44 | 10.14 | 输出完全一致 |
| dsq | 32872.34 | 2193.14 | 已核验原生输出格式 |
| DuckDB 1 线程 | 1310.69 | 297.66 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 989.08 | 345.41 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 760.89 | 779.23 | 设定 threads=8 后输出一致 |
| fq | 5127.69 | 3120.28 | 输出完全一致 |
| fx | 4002.02 | 2537.73 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 1071.06 | 25.72 | 输出完全一致 |
| jg | 1217.35 | 3.14 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 6731.16 | 520.79 | 输出完全一致 |
| mlr | 3412.69 | 685.64 | 输出完全一致 |
| polars | 510.90 | 491.94 | 输出完全一致 |
| qq | 19108.56 | 1286.29 | 输出完全一致 |
| qsv | 140.25 | 474.76 | 已核验原生输出格式 |
| tq | 1923.08 | 622.91 | 输出完全一致 |
| trdsql | 3553.87 | 257.07 | 输出完全一致 |
| yq | 4527.61 | 2019.79 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/3 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 535.20 | 10.25 | 输出完全一致 |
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
| rjaq | 358.81 | 2.35 | 输出完全一致 |
| jq | 2271.59 | 593.25 | 输出完全一致 |
| jaq | 1095.97 | 816.87 | 输出完全一致 |
| gojq | — | — | 结果不符 · 输出字节不符 |
| qj | 327.67 | 504.30 | 输出完全一致 |
| sjq | 1200.77 | 1422.06 | 输出完全一致 |
| zq | — | — | 失败 · 命令失败 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 16/22 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 355.80 | 2.35 | 输出完全一致 |
| dsq | 32430.55 | 2918.51 | 已核验原生输出格式 |
| DuckDB 1 线程 | 310.50 | 93.84 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 183.40 | 113.16 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 95.93 | 250.03 | 设定 threads=8 后输出一致 |
| fq | 5034.74 | 3121.29 | 输出完全一致 |
| fx | 4027.99 | 2082.91 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 1035.52 | 26.12 | 输出完全一致 |
| jg | — | — | 已排除 · 无等价查询 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 无等价查询 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 180.27 | 13.30 | 输出完全一致 |
| mlr | 3315.04 | 624.04 | 输出完全一致 |
| polars | 480.19 | 489.88 | 输出完全一致 |
| qq | 19034.69 | 1287.11 | 输出完全一致 |
| qsv | 118.62 | 461.00 | 已核验原生输出格式 |
| tq | 939.19 | 640.38 | 输出完全一致 |
| trdsql | 3238.81 | 255.60 | 输出完全一致 |
| yq | 4495.45 | 1994.62 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 2/3 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 358.73 | 2.35 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |
| sq | 3412.50 | 1638.62 | 输出完全一致 |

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
| rjaq | 3.75 | 2.35 | 输出完全一致 |
| jq | 8.08 | 4.50 | 输出完全一致 |
| jaq | 7.03 | 12.52 | 输出完全一致 |
| gojq | 8.64 | 7.78 | 输出完全一致 |
| qj | 5.19 | 12.32 | 输出完全一致 |
| sjq | 7.46 | 5.53 | 输出完全一致 |
| zq | 3.66 | 2.04 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 17/22 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 3.73 | 2.35 | 输出完全一致 |
| dsq | 48.17 | 59.68 | 已核验原生输出格式 |
| DuckDB 1 线程 | 53.57 | 47.30 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 54.01 | 47.88 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 53.76 | 47.98 | 设定 threads=8 后输出一致 |
| fq | 127.18 | 40.70 | 输出完全一致 |
| fx | 20.32 | 21.46 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 49.27 | 22.29 | 输出完全一致 |
| jg | 4.04 | 1.56 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 4.96 | 6.59 | 输出完全一致 |
| mlr | 32.40 | 41.83 | 输出完全一致 |
| polars | 355.02 | 70.12 | 输出完全一致 |
| qq | 14.21 | 31.16 | 输出完全一致 |
| qsv | 22.29 | 59.15 | 已核验原生输出格式 |
| tq | 8.05 | 16.72 | 输出完全一致 |
| trdsql | 14.03 | 16.39 | 输出完全一致 |
| yq | 23.50 | 23.39 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/3 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 3.42 | 2.35 | 输出完全一致 |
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
| rjaq | 57.29 | 2.35 | 输出完全一致 |
| jq | 112.97 | 2.25 | 输出完全一致 |
| jaq | 105.52 | 12.30 | 输出完全一致 |
| gojq | 202.12 | 11.69 | 输出完全一致 |
| qj | 7.56 | 53.14 | 输出完全一致 |
| sjq | 11.05 | 19.79 | 输出完全一致 |
| zq | 13.99 | 16.89 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 20/22 项通过</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 56.52 | 2.35 | 输出完全一致 |
| dsq | 412.48 | 123.21 | 已核验原生输出格式 |
| DuckDB 1 线程 | 87.93 | 75.23 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 91.68 | 88.68 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 92.37 | 89.18 | 设定 threads=8 后输出一致 |
| fq | 18477.71 | 128.95 | 输出完全一致 |
| fx | 509.79 | 72.67 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 338.96 | 22.54 | 输出完全一致 |
| jg | 51.98 | 1.56 | 输出完全一致 |
| jj | 32.74 | 22.12 | 输出完全一致 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | 35.29 | 71.21 | 输出完全一致 |
| jsift | 8.42 | 8.04 | 输出完全一致 |
| logq | 19.24 | 5.59 | 输出完全一致 |
| mlr | 304.31 | 99.83 | 输出完全一致 |
| polars | 354.74 | 94.21 | 输出完全一致 |
| qq | 172.50 | 136.66 | 输出完全一致 |
| qsv | 26.01 | 75.91 | 已核验原生输出格式 |
| tq | 3461.04 | 14.30 | 输出完全一致 |
| trdsql | 224.55 | 20.35 | 输出完全一致 |
| yq | 573.85 | 18.67 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/3 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 56.55 | 2.35 | 输出完全一致 |
| dasel | 316.83 | 154.04 | 输出完全一致 |
| sq | 1075.14 | 136.16 | 输出完全一致 |

</details>

<details><summary>相同命令 · 管道 · 8 核 · 7/7 项通过</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[5 次测量的耗时与内存分布图](stable-projection-pipe-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 61.02 | 2.35 | 输出完全一致 |
| jq | 122.42 | 2.25 | 输出完全一致 |
| jaq | 108.15 | 12.36 | 输出完全一致 |
| gojq | 208.18 | 11.95 | 输出完全一致 |
| qj | 19.84 | 32.49 | 输出完全一致 |
| sjq | 15.66 | 4.53 | 输出完全一致 |
| zq | 14.58 | 3.96 | 输出完全一致 |

</details>

<details><summary>相同命令 · 文件重定向到标准输入 · 1 核 · 7/7 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-single-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 56.86 | 2.35 | 输出完全一致 |
| jq | 116.85 | 2.25 | 输出完全一致 |
| jaq | 106.53 | 12.30 | 输出完全一致 |
| gojq | 221.59 | 11.03 | 输出完全一致 |
| qj | 15.54 | 18.26 | 输出完全一致 |
| sjq | 10.54 | 19.79 | 输出完全一致 |
| zq | 36.86 | 15.39 | 输出完全一致 |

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
| rjaq | 21.29 | 2.35 | 输出完全一致 |
| jq | 317.99 | 130.25 | 输出完全一致 |
| jaq | 92.23 | 152.29 | 输出完全一致 |
| gojq | 166.15 | 262.78 | 输出完全一致 |
| qj | 32.33 | 138.00 | 输出完全一致 |
| sjq | 15.84 | 65.79 | 输出完全一致 |
| zq | 84.17 | 193.00 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 21/22 项通过</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 20.79 | 2.35 | 输出完全一致 |
| DuckDB 1 线程 | 793.85 | 490.71 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 790.48 | 490.95 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 810.34 | 490.67 | 设定 threads=8 后输出一致 |
| fq | 341.31 | 390.01 | 输出完全一致 |
| fx | 373.46 | 412.20 | 输出完全一致 |
| jdx | 62.04 | 133.99 | 输出完全一致 |
| jello | 176.94 | 214.47 | 输出完全一致 |
| jg | 18.85 | 65.56 | 输出完全一致 |
| jj | 12.96 | 68.02 | 输出完全一致 |
| jp | 229.10 | 272.21 | 输出完全一致 |
| jql | 29.69 | 141.24 | 输出完全一致 |
| jsift | 69.29 | 64.79 | 输出完全一致 |
| logq | 45.98 | 71.34 | 输出完全一致 |
| mlr | 341.33 | 284.58 | 输出完全一致 |
| polars | 526.43 | 451.24 | 输出完全一致 |
| qq | 162.51 | 349.16 | 输出完全一致 |
| qsv | 262.15 | 388.48 | 已核验原生输出格式 |
| tq | — | — | 失败 · 命令失败 |
| tq (128 MiB) | 81.50 | 158.72 | 设定 --max-token-bytes 134217728 后输出一致 |
| trdsql | 418.25 | 398.64 | 输出完全一致 |
| yq | 271.39 | 526.14 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/4 项通过</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 21.48 | 2.35 | 输出完全一致 |
| dasel | 189.21 | 393.29 | 输出完全一致 |
| dsq | 400.14 | 838.52 | 已核验原生输出格式 |
| sq | — | — | 失败 · 命令失败 |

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

分组的输出键依次为 `model`、`attempts`、`solved`。仅键序不同也算字节不符。要检查 gojq 的键序，可将 rjaq 的分组结果传给 `jq -cS .`，再将其摘要与 gojq 的实际摘要比较。下列命令逐项显示预期摘要、各轮退出码和实际摘要，首轮为预热。zq 的退出码也在其中。

```sh
jq -c 'select(.group == "swe-outcomes") | [.tool, .expected_sha256, [.samples[] | [.exit, .stdout]]]' docs/benchmarks/stable.jsonl
```

## 历史数据

[历史对比](ai-benchmarks.zh-CN.md#历史稳定版) · [原始样本](ai-benchmarks.zh-CN.md#测量记录) · [复现方法](ai-benchmarks.zh-CN.md#复现对比)
