# 性能对比

[English](stable-comparison.md) | 简体中文

**稳定版 · 2026-12-29** · Linux x86-64 · 8 个可用核心 · AMD EPYC

每项先预热一次，耗时和峰值常驻内存分别取中位数。仅统计输出通过校验的工具。相同命令和原生等价查询分开列出，请在各组内比较。

[测量条件](benchmarks/stable.json) · [程序和命令](benchmarks/stable-tools.json) · [全部样本和失败记录](benchmarks/stable.jsonl)

按任务展开各组，查看命令、所有结果和排除原因。分布图只绘制已核验的结果，圆点为中位数，线段为最小值至最大值，横轴使用对数刻度。

用同一条命令从标准输入按模型汇总 SWE-smith 记录，qj 耗时中位数为 313.96 ms，rjaq 为 354.25 ms。通过文件名读取时，另测一组 rjaq 作为对照。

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
| rjaq | 526.94 | 10.25 | 输出完全一致 |
| jq | 2257.72 | 593.00 | 输出完全一致 |
| jaq | 1060.67 | 816.41 | 输出完全一致 |
| gojq | 1932.67 | 633.78 | 输出完全一致 |
| qj | 311.04 | 504.25 | 输出完全一致 |
| sjq | 1221.71 | 1422.31 | 输出完全一致 |
| zq | 587.41 | 733.75 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 18/23 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 529.67 | 10.25 | 输出完全一致 |
| dsq | 30257.43 | 2899.32 | 已核验原生输出格式 |
| DuckDB 1 线程 | 1242.45 | 297.91 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 918.76 | 344.66 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 692.60 | 778.89 | 设定 threads=8 后输出一致 |
| fq | 4726.82 | 2702.42 | 输出完全一致 |
| fx | 3853.44 | 2085.20 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 1004.65 | 25.98 | 输出完全一致 |
| jg | 1134.35 | 3.05 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 2722.02 | 527.98 | 输出完全一致 |
| mlr | 3232.06 | 696.78 | 输出完全一致 |
| polars | 389.49 | 475.96 | 输出完全一致 |
| qq | 18876.05 | 1286.34 | 输出完全一致 |
| qsv | 121.63 | 460.13 | 已核验原生输出格式 |
| SuperDB | 641.40 | 1992.62 | 输出完全一致 |
| tq | 1884.11 | 624.66 | 输出完全一致 |
| trdsql | 3394.00 | 225.51 | 输出完全一致 |
| yq | 4141.89 | 1952.53 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/3 项通过</summary>

```sh
rjaq -c -s 'map(.messages | length) | add' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-messages-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 530.64 | 10.26 | 输出完全一致 |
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
| rjaq | 354.25 | 2.35 | 输出完全一致 |
| jq | 2255.74 | 593.25 | 输出完全一致 |
| jaq | 1073.07 | 816.88 | 输出完全一致 |
| gojq | — | — | 结果不符 · 输出字节不符 |
| qj | 313.96 | 504.31 | 输出完全一致 |
| sjq | 1235.65 | 1422.06 | 输出完全一致 |
| zq | — | — | 失败 · 命令失败 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 17/23 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 356.14 | 2.35 | 输出完全一致 |
| dsq | 30006.03 | 3054.71 | 已核验原生输出格式 |
| DuckDB 1 线程 | 291.08 | 93.65 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 174.09 | 113.36 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 91.63 | 249.86 | 设定 threads=8 后输出一致 |
| fq | 4804.91 | 3120.36 | 输出完全一致 |
| fx | 3850.07 | 2085.96 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 1002.48 | 25.93 | 输出完全一致 |
| jg | — | — | 已排除 · 无等价查询 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 无等价查询 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 157.25 | 13.29 | 输出完全一致 |
| mlr | 3210.05 | 654.56 | 输出完全一致 |
| polars | 408.84 | 488.98 | 输出完全一致 |
| qq | 18863.26 | 1287.12 | 输出完全一致 |
| qsv | 111.54 | 473.12 | 已核验原生输出格式 |
| SuperDB | 374.60 | 761.95 | 输出完全一致 |
| tq | 907.70 | 640.57 | 输出完全一致 |
| trdsql | 3102.47 | 241.90 | 输出完全一致 |
| yq | 4243.71 | 1947.10 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 2/3 项通过</summary>

```sh
rjaq -c -s 'group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})' < traces.jsonl
```

[5 次测量的耗时与内存分布图](stable-swe-outcomes-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 354.93 | 2.35 | 输出完全一致 |
| dasel | — | — | 已排除 · 需要单独转换 |
| sq | 3187.64 | 1645.48 | 输出完全一致 |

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
| rjaq | 2.95 | 2.35 | 输出完全一致 |
| jq | 6.56 | 4.50 | 输出完全一致 |
| jaq | 5.87 | 12.59 | 输出完全一致 |
| gojq | 7.60 | 7.78 | 输出完全一致 |
| qj | 4.33 | 12.35 | 输出完全一致 |
| sjq | 6.21 | 5.53 | 输出完全一致 |
| zq | 2.90 | 2.02 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 18/23 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 3.28 | 2.35 | 输出完全一致 |
| dsq | 41.19 | 57.99 | 已核验原生输出格式 |
| DuckDB 1 线程 | 45.59 | 47.14 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 45.89 | 46.94 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 45.74 | 47.21 | 设定 threads=8 后输出一致 |
| fq | 103.55 | 40.76 | 输出完全一致 |
| fx | 16.83 | 20.96 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 42.60 | 22.39 | 输出完全一致 |
| jg | 3.61 | 1.56 | 输出完全一致 |
| jj | — | — | 已排除 · 无等价查询 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | — | — | 已排除 · 无等价查询 |
| jsift | — | — | 结果不符 · 输出字节不符 |
| logq | 4.24 | 6.59 | 输出完全一致 |
| mlr | 29.13 | 41.58 | 输出完全一致 |
| polars | 304.01 | 71.40 | 输出完全一致 |
| qq | 12.77 | 31.15 | 输出完全一致 |
| qsv | 19.83 | 59.15 | 已核验原生输出格式 |
| SuperDB | 15.32 | 39.81 | 输出完全一致 |
| tq | 7.08 | 16.47 | 输出完全一致 |
| trdsql | 12.43 | 16.39 | 输出完全一致 |
| yq | 18.55 | 23.64 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 1/3 项通过</summary>

```sh
rjaq -c -s 'map(.question | length) | add' < bfcl.jsonl
```

[5 次测量的耗时与内存分布图](stable-bfcl-turns-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 2.87 | 2.35 | 输出完全一致 |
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
| rjaq | 54.28 | 2.35 | 输出完全一致 |
| jq | 113.59 | 2.25 | 输出完全一致 |
| jaq | 103.22 | 10.31 | 输出完全一致 |
| gojq | 184.24 | 11.68 | 输出完全一致 |
| qj | 6.57 | 53.12 | 输出完全一致 |
| sjq | 9.76 | 19.79 | 输出完全一致 |
| zq | 12.28 | 17.07 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 21/23 项通过</summary>

```sh
rjaq -c .usage.total_tokens events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 55.13 | 2.35 | 输出完全一致 |
| dsq | 366.67 | 127.69 | 已核验原生输出格式 |
| DuckDB 1 线程 | 80.28 | 74.00 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 85.84 | 88.48 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 86.62 | 88.96 | 设定 threads=8 后输出一致 |
| fq | 16331.17 | 129.20 | 输出完全一致 |
| fx | 407.40 | 72.58 | 输出完全一致 |
| jdx | — | — | 已排除 · 无等价查询 |
| jello | 333.10 | 22.45 | 输出完全一致 |
| jg | 51.12 | 1.56 | 输出完全一致 |
| jj | 31.04 | 22.17 | 输出完全一致 |
| jp | — | — | 已排除 · 需要单独转换 |
| jql | 33.22 | 71.21 | 输出完全一致 |
| jsift | 7.60 | 9.04 | 输出完全一致 |
| logq | 17.51 | 5.59 | 输出完全一致 |
| mlr | 294.07 | 99.88 | 输出完全一致 |
| polars | 315.70 | 95.79 | 输出完全一致 |
| qq | 168.05 | 136.66 | 输出完全一致 |
| qsv | 24.16 | 76.33 | 已核验原生输出格式 |
| SuperDB | 41.60 | 70.49 | 输出完全一致 |
| tq | 2674.92 | 14.31 | 输出完全一致 |
| trdsql | 200.69 | 20.77 | 输出完全一致 |
| yq | 447.76 | 18.85 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/3 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 54.94 | 2.35 | 输出完全一致 |
| dasel | 291.41 | 154.23 | 输出完全一致 |
| sq | 989.77 | 153.95 | 输出完全一致 |

</details>

<details><summary>相同命令 · 管道 · 8 核 · 7/7 项通过</summary>

```sh
cat events.jsonl | rjaq -c .usage.total_tokens
```

[5 次测量的耗时与内存分布图](stable-projection-pipe-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 57.81 | 2.35 | 输出完全一致 |
| jq | 118.53 | 2.25 | 输出完全一致 |
| jaq | 105.67 | 10.28 | 输出完全一致 |
| gojq | 189.77 | 11.76 | 输出完全一致 |
| qj | 17.52 | 32.50 | 输出完全一致 |
| sjq | 13.64 | 4.53 | 输出完全一致 |
| zq | 13.52 | 3.85 | 输出完全一致 |

</details>

<details><summary>相同命令 · 文件重定向到标准输入 · 1 核 · 7/7 项通过</summary>

```sh
rjaq -c .usage.total_tokens < events.jsonl
```

[5 次测量的耗时与内存分布图](stable-projection-single-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 54.89 | 2.35 | 输出完全一致 |
| jq | 114.63 | 2.25 | 输出完全一致 |
| jaq | 104.10 | 10.34 | 输出完全一致 |
| gojq | 204.61 | 10.84 | 输出完全一致 |
| qj | 14.81 | 18.20 | 输出完全一致 |
| sjq | 9.73 | 19.79 | 输出完全一致 |
| zq | 35.78 | 15.39 | 输出完全一致 |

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
| rjaq | 20.69 | 2.35 | 输出完全一致 |
| jq | 322.39 | 130.25 | 输出完全一致 |
| jaq | 90.84 | 152.29 | 输出完全一致 |
| gojq | 171.01 | 262.78 | 输出完全一致 |
| qj | 35.89 | 138.00 | 输出完全一致 |
| sjq | 15.48 | 65.79 | 输出完全一致 |
| zq | 93.58 | 193.00 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件路径 · 8 核 · 22/23 项通过</summary>

```sh
rjaq -c .usage.total_tokens wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 19.96 | 2.35 | 输出完全一致 |
| DuckDB 1 线程 | 749.25 | 490.81 | 设定 threads=1 后输出一致 |
| DuckDB 2 线程 | 769.68 | 490.42 | 设定 threads=2 后输出一致 |
| DuckDB 8 线程 | 768.40 | 490.60 | 设定 threads=8 后输出一致 |
| fq | 325.87 | 392.70 | 输出完全一致 |
| fx | 346.23 | 374.45 | 输出完全一致 |
| jdx | 61.98 | 133.98 | 输出完全一致 |
| jello | 169.21 | 214.33 | 输出完全一致 |
| jg | 18.76 | 65.56 | 输出完全一致 |
| jj | 12.42 | 68.06 | 输出完全一致 |
| jp | 215.08 | 271.70 | 输出完全一致 |
| jql | 29.15 | 141.21 | 输出完全一致 |
| jsift | 67.03 | 64.79 | 输出完全一致 |
| logq | 40.42 | 71.34 | 输出完全一致 |
| mlr | 343.79 | 284.33 | 输出完全一致 |
| polars | 491.55 | 452.30 | 输出完全一致 |
| qq | 157.68 | 349.21 | 输出完全一致 |
| qsv | 259.21 | 388.18 | 已核验原生输出格式 |
| SuperDB | 226.92 | 614.80 | 输出完全一致 |
| tq | — | — | 失败 · 命令失败 |
| tq (128 MiB) | 80.99 | 158.63 | 设定 --max-token-bytes 134217728 后输出一致 |
| trdsql | 400.22 | 398.64 | 输出完全一致 |
| yq | 258.14 | 526.39 | 输出完全一致 |

</details>

<details><summary>原生等价查询 · 文件重定向到标准输入 · 8 核 · 3/4 项通过</summary>

```sh
rjaq -c .usage.total_tokens < wide64.json
```

[5 次测量的耗时与内存分布图](stable-wide-stdin-native-benchmarks.zh-CN.svg)

| 工具 | 耗时（ms） | 峰值常驻内存（MiB） | 结果 |
|---|---:|---:|---|
| rjaq | 20.73 | 2.35 | 输出完全一致 |
| dasel | 192.07 | 392.98 | 输出完全一致 |
| dsq | 391.91 | 838.81 | 已核验原生输出格式 |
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
