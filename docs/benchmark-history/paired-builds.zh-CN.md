# 双构建测量

[English](paired-builds.md) | 简体中文

[历史基准](../ai-benchmarks.zh-CN.md)

## 对比长日志内存和落盘

如果不取大字段，内存还会随它增长吗？2026-12-28，我们用两个发布版 A 和 B 分别对照同一个源码构建 C。
A 为较早的发布版，B 为测量时的稳定版，每组跨越多次提交。第一份归档对比 A 和 C，第二份对比 B 和 C。

| 构建 | 源码提交 | 程序 SHA-256 |
| --- | ---: | ---: |
| A | [a2d1f2b1fee9](https://github.com/Constantine3/rjaq/commit/a2d1f2b1fee96d25e6790f7a02ff79614296f9a0) | `779e0872f6c762d834eb7c6bdd1e5dddeeb14a15b0d780055ce0d12229fed335` |
| B | [bf0685d72a3a](https://github.com/Constantine3/rjaq/commit/bf0685d72a3abd7cb81410386f0c590b37ab82e7) | `dad6c64738190bf279803b1673313848530f46c7ecc42b9586bcff53badadac2` |
| C | [a5621342748f](https://github.com/Constantine3/rjaq/commit/a5621342748f95da7573faa553a7a38e3b2d3c09) | `73223629a3c306204c9fe234790acda1ca65380bcdd5a53669684f03166d092f` |

[prior.json](../benchmarks/paired-builds/prior.json) · [stable.json](../benchmarks/paired-builds/stable.json)

每份文件包含 61 个用例、732 条观测，在 Linux x86_64 上绑定 CPU 24 采集。
每个构建先预热一次，再计时 5 轮，每轮交换先后顺序。
两个程序都从标准输入读取同一份文件。每次运行都核对预期字节、记录数、诊断和退出状态，也核对预期失败。

**峰值 RSS 中位数的增量（KiB）**

前 4 行把 JSON 字段从 8 MiB 增至 64 MiB，分别按固定下标取值并设置默认值、按有符号事件路径选择、返回大值和返回整个对象。
后 4 行把一列从 64 KiB 增至 16 MiB。每个范围覆盖 CSV 和 TSV，且大列分别位于 ID 两侧。
原始文件还包含 2 MiB 的用例。C (A) 和 C (B) 是同一程序的两次独立测量。

两项输出较小的 JSON 查询在 B 和 C 中的增量都为零。
跳过 CSV 或 TSV 字段或统计字段数时，只有 C 的峰值 RSS 中位数保持不变。
返回大字段或整行仍需要更多内存。

| 查询 | A | C (A) | B | C (B) |
| --- | ---: | ---: | ---: | ---: |
| `default` | +57,344 | 0 | 0 | 0 |
| `event` | +57,344 | 0 | 0 | 0 |
| `value` | +114,688 | +114,688 | +114,688 | +114,688 |
| `full` | +114,688 | +114,688 | +114,688 | +114,688 |
| `skip` | +32,768 | 0 | +32,768 | 0 |
| `skip-length` | +32,768 | 0 | +32,768 | 0 |
| `skip-value` | +49,152 | +32,768 | +49,152 | +32,768 |
| `skip-full` | +49,152 | +49,152 | +49,152 | +49,152 |

**分组预算为 64 KiB**

输入共 30,000 行，分别有 2 个键和 30,000 个键。开启与禁用落盘时都核对排序后的计数。
短横线表示无法取得该计数，箭头表示变更前后。峰值 B 和落盘 B 分别是分组记账的峰值字节数和写入磁盘的字节数。
若禁止落盘且预算不足以保存计数，预期退出码为 5，报 `spill_disabled`，标准输出为空。

两组的分组统计和退出状态一致。

| 用例 | 峰值 B | 落盘 B | 合并轮数 | 状态 |
| --- | ---: | ---: | ---: | ---: |
| `two-allow` | 65,488 → 2,197 | 2,038,140 → 0 | 3 → 0 | `ok` → `ok` |
| `two-deny` | – → 2,197 | – → 0 | – → 0 | `spill_disabled` → `ok` |
| `many-allow` | 65,536 → 65,536 | 2,734,502 → 865,202 | 3 → 3 | `ok` → `ok` |
| `many-deny` | – → – | – → – | – → – | `spill_disabled` → `spill_disabled` |

**部分用例的耗时中位数（ms）**

表中时间含进程启动，保留三位小数。JSON 用例使用 64 MiB 字段。
CSV 查询返回 16 MiB 字段之后的 ID，TSV 查询在大字段位于末尾时统计字段数。
短任务的耗时会随系统负载波动。

| 查询 | A | C (A) | B | C (B) |
| --- | ---: | ---: | ---: | ---: |
| `json-67108864-default` | 37.073 | 21.013 | 21.700 | 22.235 |
| `json-67108864-event` | 36.326 | 20.422 | 21.171 | 21.329 |
| `csv-16777216-skip-before` | 50.041 | 8.945 | 39.507 | 8.691 |
| `tsv-16777216-skip-after-length` | 16.771 | 8.404 | 16.181 | 8.367 |
| `two-allow` | 33.784 | 6.810 | 33.678 | 6.686 |
| `many-allow` | 39.451 | 25.240 | 39.235 | 25.564 |

**回退**

逐项统计两边都成功且该项中位数升高的用例数，包含小幅波动。报告使用未取整的数值。
原始文件逐例保留耗时（ns）、峰值 RSS（KiB）、分组统计、差值和结果。
失败单列，不计入耗时对照。

| 对照 | 两侧成功 | 耗时 | RSS | 峰值 | 落盘 | 轮数 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A → C | 59 | 7 | 0 | 0 | 0 | 0 |
| B → C | 59 | 13 | 0 | 0 | 0 | 0 |

从 B 到 C，耗时增加最多的是 16 MiB 大字段在前的 CSV 整行读取。
耗时中位数从 54.860 增至 60.653 ms。同一输入只取 ID 时则从 39.507 降至 8.691 ms。

**2026-12-28 核验的 JSON 工具**

[明细表](../benchmarks/paired-builds/peers-json/matrix.json)记录了 30 个锁定配置、jonq 和 flatjsonl 的逐项结论。即使大文件通过，表里也保留未通过的小样。下表按 32 个配置统计，每对数字依次对应单个 JSON 字符串内的 8 MiB 和 64 MiB `x`。对象结构和末尾的 LF 另占 59 字节，事件输入另占 125 字节。

| 查询 | 相同 CLI | 原生写法、相同字节 | 单列的记录格式 | 排除 |
| --- | ---: | ---: | ---: | ---: |
| `.messages[0].usage.total_tokens // 0` | 6 / 6 | 6 / 4 | 0 / 0 | 20 / 22 |
| `--stream` 配合路径下标 `0` 和 `-1` | 4 / 3 | 1 / 1 | 0 / 0 | 27 / 28 |
| `.messages[0].content` | 5 / 5 | 13 / 11 | 2 / 2 | 12 / 14 |
| `.` | 5 / 5 | 9 / 7 | 0 / 0 | 18 / 20 |

**准入条件**

只在工作负载、大小、输入方式和输出格式一致时比较。`same-cli` 表示参数列表与 `scripts/paired_cases.py` 一致。`native` 使用各工具原生语法或选项。`record` 按独立的带类型字段或数组封装逐字节核验。[commands.json](../benchmarks/paired-builds/peers-json/commands.json) 锁定了参数列表，`{input}` 表示传入文件名。其他命令从重定向到标准输入的普通文件读取。所有命令都写到普通文件。

[筛选记录](../benchmarks/paired-builds/peers-json/screen/rows.jsonl)包含 528 个小样和 216 个完整输入。[来源清单](../benchmarks/paired-builds/peers-json/sources.json)解释了 40 项未找到对应正负下标事件查询的原因。默认值查询应输出 `314`，另检查字段缺失、假值、空值、空数组、转义键、零和字符串。事件依次输出 `314`、`2`，忽略 `99`，因为它位于 `messages` 之外。其他小样覆盖嵌套命中、重复键、空值、闭合事件，以及非法输入下先输出应有前缀、再报错并以 5 退出。这里只验证普通流式行为，不涵盖 `--stream-errors` 恢复。大值输出含引号和 LF。完整对象保留键顺序和末尾 LF。每种非流式查询都应拒绝两种错误尾部，给出诊断且标准输出为空。

单看大文件输出可能误判。DuckDB 的三个配置都成功读过了两种错误尾部，sjq 默认的大值查询也是如此。gojq、fq、jp 和 trdsql 调整了对象键顺序。jonq 把错误写入标准输出。flatjsonl 在合法投影时也输出了诊断。明细表逐项列出失败的小样名称，记录中保留退出状态、字节数、摘要和限长的标准错误摘录。

**开销与限制**

[通过筛选的 95 项](../benchmarks/paired-builds/peers-json/timing/rows.jsonl)各在预留的单个逻辑 CPU（26，AMD EPYC 9K65）上预热一次，再正式启动五次。每轮使用固定种子打乱顺序。耗时从进程启动计至退出，包含资源限制和 GNU time 包装开销。输出校验在计时结束后执行。`usage` 依次记录峰值 RSS（KiB）、读入和写出的块数。[计时清单](../benchmarks/paired-builds/peers-json/timing/manifest.json)记录了对应的输入和命令摘要。明细表分别取耗时纳秒数和峰值 RSS 的中位数。限制为 120 s、4 GiB RSS、24 GiB 地址空间、单文件 1 GiB。每次成功运行都要求输出完全一致、退出码为 0、标准错误为空。预热或正式运行中任一次失败都会排除该项。

在 64 MiB 事件查询上，jq 为 327.55 ms、133372 KiB，qj 为 58.12 ms、219136 KiB，gojq 为 153.23 ms、269600 KiB。较快的两项也占用更多内存。提高单个词元上限后，tq 在此事件查询上为 121.57 ms、163044 KiB。输出完整对象的开销又不同。例如，yq 在 64 MiB 输入下的峰值中位数为 998548 KiB。这里不作总排名。

[补充筛选](../benchmarks/paired-builds/peers-json/options-screen.json)和[补充样本](../benchmarks/paired-builds/peers-json/options-timing.json)单独记录七种替代命令。22 项中 19 项通过，其中 3 项使用相同 CLI，14 项采用原生写法，2 项采用封装输出。tq 自动识别输入时，三个 64 MiB 用例都仍超出词元上限。显式指定 JSONL 时，仅提高词元上限仍会触发行长度限制。两项上限同时提高至 128 MiB 后，六个非流式用例全部通过。sjq `--no-od` 拒绝了两种错误尾部。jello 和 Miller 显式处理空数组后通过。jql `{0:}` 通过了额外的多键检查。dsq 在 64 MiB 输入上输出封装字符串，用时 1852.12 ms，峰值为 1196516 KiB。

两批共保留 114 次预热和 570 次正式启动。历史上匹配的 17 项使用了不同的硬件和轮数，原始记录单列。两批都未对 rjaq 程序计时。

**离线验证和重放**

在 `docs/benchmarks/paired-builds/` 下，将 `REPO` 指向可信的仓库副本，其中辅助脚本和工具清单的摘要应与[清单](../benchmarks/paired-builds/peers-json/screen/manifest.json)一致。`TMPDIR` 应为可写的绝对路径。下面的命令会重新计算输入输出摘要、准入结果、执行顺序和中位数，再比对全部 278 行。不需要安装同行工具或联网。

```sh
sh peers-json/check.sh "$REPO" > "$TMPDIR/verified.tsv"
```

如需在 Linux 上另行实测，先预留一个 CPU 和一把锁，设好 `CPU` 和 `LOCK`，按[示例](../benchmarks/paired-builds/peers-json/paths.example.json)准备私有的 `PATHS_JSON`。除工作空间外，至少留出 6 GiB 可用临时空间。需有 GNU time、prlimit、libseccomp、procfs 及对应的工具、加载器和库。在 `extra` 下，将核验过的 flatjsonl、jq 和逐字一致的 jonq 启动脚本放入 `bin/`，把锁定的三个 wheel 原样解压到 `site/`。命令清单锁定额外工具身份、Python 可执行文件及启动脚本源码。请使用新输出目录，另存本次结果，保留原有批次。

```sh
flock -x "$LOCK" taskset -c "$CPU" sh peers-json/fresh.sh "$REPO" "$PATHS_JSON" "$TMPDIR/fresh"
sh peers-json/check.sh "$REPO" "$TMPDIR/fresh" > "$TMPDIR/fresh-verified.tsv"
```

各工具的行读取和分组结果及排除原因见[行读取对照](delimited-projection.zh-CN.md)与[分组对照](repeated-counts.zh-CN.md)。
这些测量各有自己的输入和方法。

**复验**

按照 [Linux 操作说明](../development.zh-CN.md#逐项对比内存和耗时)运行，在采集命令后加上 `--full --repeats 5`。
可用以下命令离线检查归档数据。

```sh
p=docs/benchmarks/paired-builds
python3 scripts/compare_builds.py read "$p/prior.json"
python3 scripts/compare_builds.py read "$p/stable.json"
```
