# 下标汇总与筛选

[English](indexed-summaries-and-selection.md) | 简体中文

[历史基准](../ai-benchmarks.zh-CN.md)

## 带下标汇总的标量默认值

在 [#476](https://github.com/Constantine3/rjaq/issues/476) 中，汇总对象里按下标读取的字段，
无论是否指定标量默认值，都可以用同一种方式归约数组。
先处理查找错误，再在确定该字段的最终值时应用默认值。
使用 `// 7` 时，下标不存在、数组为空、值为 null 或 false 都会得到 7。零仍然是零。

这里 `content` 和 `usage` 是同级字段。归约时仍可能保留 `usage` *内部*的大值。
测试涵盖类型错误、重复键取最后一个值、跳过的内容格式有误，以及同时输出多个字段。

### 同时保留数组和下标默认值

[首版补丁的评审](https://github.com/Constantine3/rjaq/pull/487#pullrequestreview-6521788615)
发现了性能回退。同时请求 `.messages` 整个数组和带默认值的下标读取时，执行计划变成了 `records`。
这样一来，无关的顶层字符串也增加了峰值常驻内存。
现在，如果规划器无法生成包含下标默认值的执行计划，就按原有的默认值处理方式重试。
两种字段顺序都能用 `summary` 计划保留 `.messages` 并跳过 `.unused`。
只按下标读取一个字段时，仍然归约数组。

```sh
python3 -c 'import json; print(json.dumps({"messages":[{"usage":{"total_tokens":314}}],"unused":"x"*(64<<20)},separators=(",",":")))' > wide.jsonl
for q in '{all:.messages,tokens:(.messages[0].usage.total_tokens // 7)}' '{tokens:(.messages[0].usage.total_tokens // 7),all:.messages}'
do
  for program in before candidate
  do
    "$program" --explain -c "$q"
    /usr/bin/time -f '%M KiB' "$program" -c "$q" < wide.jsonl
  done
done
```

[复测样本、构建标识和工具调查](../benchmarks/indexed-summary-mixed-383f1b1-a5e75ed.json)
记录了 2026-12-27 对
[`383f1b1`](https://github.com/ForeverEnjoy/rjaq/commit/383f1b11f74d0b8b543d5dd3c3b266498059491a)
和修正后的 `src` 树 `a5e75ed` 的对比。按下文的配对流程，使用种子 617 和 701。
对 `all-first` 和 `all-last` 分别使用上面两条查询。
生成较小的输入时，把 64 换成 8。要生成 `short`，把 `unused` 设为空字符串，重复该行 2,048 次。
`plain` 和 `default` 沿用下文的单字段测试数据。

| 输入与查询 | 峰值 KiB | 耗时 ms | 变化 | 复测峰值 KiB | 复测耗时 ms | 变化 |
|---|---:|---:|---:|---:|---:|---:|
| `short.all-first` | 2,672 → 2,600 | 29.513 → 27.592 | -6.51% | 2,736 → 2,600 | 23.702 → 22.387 | -5.55% |
| `8MiB.all-first` | 11,100 → 2,600 | 9.537 → 5.938 | -37.74% | 11,100 → 2,600 | 8.926 → 5.772 | -35.34% |
| `64MiB.all-first` | 68,076 → 2,600 | 61.402 → 34.602 | -43.65% | 67,952 → 2,600 | 60.303 → 33.518 | -44.42% |
| `short.all-last` | 2,680 → 2,604 | 31.876 → 30.410 | -4.60% | 2,740 → 2,604 | 22.776 → 21.598 | -5.17% |
| `8MiB.all-last` | 11,104 → 2,608 | 11.601 → 7.801 | -32.75% | 11,168 → 2,604 | 8.421 → 5.498 | -34.72% |
| `64MiB.all-last` | 68,072 → 2,604 | 72.782 → 35.806 | -50.80% | 68,016 → 2,604 | 61.370 → 33.184 | -45.93% |
| `8MiB.plain` | 2,656 → 2,596 | 8.883 → 9.228 | +3.89% | 2,596 → 2,600 | 5.351 → 5.512 | +3.01% |
| `64MiB.plain` | 2,660 → 2,596 | 46.773 → 52.154 | +11.50% | 2,656 → 2,660 | 32.153 → 33.644 | +4.64% |
| `short.plain` | 2,596 → 2,600 | 115.041 → 121.757 | +5.84% | 2,600 → 2,596 | 108.205 → 107.244 | -0.89% |
| `8MiB.default` | 2,596 → 2,596 | 6.751 → 6.881 | +1.92% | 2,600 → 2,600 | 4.684 → 4.949 | +5.66% |
| `64MiB.default` | 2,656 → 2,596 | 40.367 → 39.391 | -2.42% | 2,596 → 2,656 | 31.059 → 32.572 | +4.87% |
| `short.default` | 2,660 → 2,600 | 144.049 → 139.797 | -2.95% | 2,656 → 2,600 | 114.673 → 112.650 | -1.76% |

在现有 Linux 限制下，输入含 1 GiB 字符串时，两条混合查询的峰值分别为 2,664 和 2,604 KiB。
`content` 与 `usage` 同级时，单独使用 `// 0` 的查询峰值为 2,600 KiB。
用两个种子分别对 `summary` 和 `indexed-defaults` 重跑下文的对照。
在 25 项对照中，耗时增幅最大的是 `indexed-defaults.messages64.piped`
（按运行顺序为 +45.59% 和 +4.01%）。
峰值增量最大的是 `summary.columns1024.distinct`（+4 和 +124 KiB）。

对两种字段顺序，都用同样的 19 种工具测试了十份小输入和两份宽记录文件。
作为对照的 rjaq 发行版、jq、jaq 和 qj 在两种顺序下的结果都符合预期。
原始记录将原生替代查询、只能完成部分查找的查询和排除项分开列出。这里没有推算其他工具的耗时。

### 最初的单字段对比

- `path` 运行 `-c '.messages[0].usage.total_tokens // 0'`。
- `plain` 运行 `-c '{tokens:.messages[0].usage.total_tokens}'`。
- `default` 运行 `-c '{tokens:(.messages[0].usage.total_tokens // 0)}'`。

以下为 2026-12-27 测量的开发构建。对比
[`8c69fd2`](https://github.com/Constantine3/rjaq/commit/8c69fd25de05228d36ff04bd8f48136f755e7e88)
与仅在该提交上应用本补丁的构建（Git `src` 树 `fb5ee20`）。
[构建记录](../benchmarks/indexed-summary-8c69fd2-fb5ee20-builds.json)列出了修订、二进制文件摘要、工具链、主机和限制。
各单元格按此前构建 → 候选构建的顺序显示中位数。两轮分别使用种子 617 和 701。

| 输入与查询 | 首轮峰值 KiB | 复测峰值 KiB | 首轮耗时 ms | 复测耗时 ms |
|---|---:|---:|---:|---:|
| `8MiB.path` | 2,532 → 2,592 | 2,660 → 2,656 | 5.423 → 5.515 (+1.69%) | 7.156 → 6.905 (-3.51%) |
| `64MiB.path` | 2,656 → 2,592 | 2,652 → 2,592 | 35.575 → 37.203 (+4.58%) | 36.355 → 37.371 (+2.79%) |
| `short.path` | 2,592 → 2,592 | 2,652 → 2,592 | 137.447 → 136.512 (-0.68%) | 176.087 → 171.913 (-2.37%) |
| `8MiB.plain` | 2,588 → 2,652 | 2,652 → 2,648 | 4.259 → 4.436 (+4.15%) | 6.680 → 7.523 (+12.62%) |
| `64MiB.plain` | 2,592 → 2,588 | 2,588 → 2,592 | 28.035 → 29.215 (+4.21%) | 37.082 → 38.782 (+4.58%) |
| `short.plain` | 2,652 → 2,592 | 2,648 → 2,592 | 107.033 → 109.800 (+2.59%) | 131.698 → 128.988 (-2.06%) |
| `8MiB.default` | 11,080 → 2,588 | 11,080 → 2,592 | 7.110 → 4.633 (-34.85%) | 9.731 → 5.850 (-39.88%) |
| `64MiB.default` | 68,156 → 2,652 | 68,156 → 2,652 | 48.391 → 28.140 (-41.85%) | 58.616 → 30.973 (-47.16%) |
| `short.default` | 2,592 → 2,648 | 2,588 → 2,652 | 135.779 → 109.307 (-19.50%) | 147.417 → 114.102 (-22.60%) |

无论是短记录文件还是宽记录文件，带默认值的汇总耗时都缩短了。
在 64 MiB 时，普通汇总的耗时分别增加了 4.21% 和 4.58%。
这里的内存上限只适用于这组测试数据中未使用的同级字段。

在 31 项额外对照中，耗时增幅最大的是
`indexed-defaults.messages8.piped`（按运行顺序为 +25.26% 和 +5.57%）。
峰值增量最大的是 `summary.columns512.repeated`（+120 和 +0 KiB）。
[对照样本](../benchmarks/indexed-summary-8c69fd2-fb5ee20-controls.jsonl)
包含各用例的两轮运行记录。主机负载和进程启动会影响这些测量，尤其是在输入较小时。

另一次测试使用 `tests/stream_scale.py`，将地址空间限制为 320 MiB，并严格要求峰值 RSS 低于 8,192 KiB。
对受影响的查询，此前构建在 8 MiB 时超过了 RSS 上限。
在 64 MiB 时，这些查询在上述地址空间限制下以状态码 133 退出。
上面的配对表采用未设该上限且已完成的运行记录。候选构建在三种大小下都通过了测试。

| 查询 | 此前构建 8 MiB | 候选构建 8 MiB | 候选构建 64 MiB | 候选构建 1 GiB |
|---|---:|---:|---:|---:|
| `plain` | 2652 | 2524 | 2584 | 2588 |
| `default` | 11084 | 2652 | 2588 | 2588 |

本表中所有峰值的单位都是 KiB。1 GiB 文件采用相同的布局。

[工具调查](../benchmarks/indexed-summary-8c69fd2-fb5ee20-survey.json)
记录了 2026-12-27 核对的当时最新稳定版产物、命令、文档、标准输出、诊断和排除项。
全部 19 种工具都用小型数据做了测试（570 次探测），也分别测试了各自适用的输入结构。
作为对照的 rjaq 发行版、jq、jaq、gojq 和 qj 通过了所有小型查询检查。
例如，使用默认值查找时，zq 输出了不同的对象。类型错误时，yq 的探测结果与预期不符。
遇到错误时，调查要求命令以失败退出、标准输出为空且给出诊断。rjaq 的回归测试还会核对诊断内容。

只对通过验证的命令计时（45 种工具与输入的组合，预热一次，再打乱顺序重复五次）。
原生等价查询和只能完成部分查找的查询各有单独标记。调查保留了运行顺序和原始测量记录。
上表只比较两份源码构建。

### 复现带下标汇总的标量默认值

使用 `./scripts/setup.sh` 分别构建两棵源码树。
用绝对路径创建符号链接 `before` 和 `candidate`，分别指向验证过的 `bazel-bin/rjaq`，放在 `PATH` 中。
在候选构建的检出目录中运行以下命令。

每份宽记录输入都把 `{"ok":true,"messages":[{"usage":{"total_tokens":314},"content":"…"}]}` 写成一行紧凑 JSON，以 LF 结尾。
把省略号换成 8 或 64 MiB 的 ASCII 字符 `x`。
`short` 文件有 16,384 行，内容字段为空，交替写入 `true` 配 2 和 `false` 配 1。始终使用同一字段顺序。

[配对样本](../benchmarks/indexed-summary-8c69fd2-fb5ee20-cases.jsonl)
给出了准确的参数、字节数、输入和输出摘要及执行顺序。每个种子只初始化一次 Python 的 `random.Random(seed)`。
按文件顺序遍历用例。每个用例先配对预热一次，再实测 11 对。
每一对（含预热）开始前，都重新创建 `["before", "after"]` 并打乱一次顺序。
把两个进程固定在同一逻辑 CPU 上（这里是 39），每次只运行一个。将普通文件用作标准输入。
每次都捕获标准输出和标准错误，核对退出状态和输出字节。
用 `time.perf_counter_ns()` 测量整个进程的耗时，包括启动时间。
用 GNU `time -q -o FILE -f '%M %I %O'` 记录峰值 RSS 和文件 I/O。

为额外对照的每份报告使用新文件名。套件以 MiB 记录 RSS。
核对每份报告时，使用生成它的那两份二进制文件。

```sh
python3 tests/flags.py ./bazel-bin/rjaq
python3 tests/streaming.py ./bazel-bin/rjaq --baseline before
for seed in 617 701
do
  for suite in summary indexed-defaults general
  do
    file=$(mktemp)
    set -- --suite "$suite" --before before --rjaq candidate --repeat 7 --seed "$seed"
    taskset -c 39 python3 scripts/bench-queries.py "$@" > "$file"
    taskset -c 39 python3 scripts/bench-queries.py "$@" --check-report "$file"
  done
done
```

把每种宽记录输入分别复制成可写的 `wide.jsonl`，重做内存检查。
要复现此前的失败，在 8 和 64 MiB 时换用 `before`。
Linux 辅助程序会补上 `-c`，默认使用 `/usr/bin/time` 下的 GNU time。
测量主机上的运行器替换成了本地 GNU time 副本的路径，辅助程序和限制均保持不变。

```sh
PYTHONPATH=tests python3 - <<'PY'
from pathlib import Path
from stream_scale import measure

for query, expected in [
    ('{tokens:.messages[0].usage.total_tokens}', b'{"tokens":314}\n'),
    ('{tokens:(.messages[0].usage.total_tokens // 0)}', b'{"tokens":314}\n'),
]:
    peak, error = measure("candidate", Path("wide.jsonl"), [], query, expected)
    print(query, peak, error)
    assert error is None
PY
```

## 在 select 后读取固定数组下标

在 [#475](https://github.com/Constantine3/rjaq/issues/475) 中，直接读取器可同时保留一次稀疏数组查找和另一个顶层标志字段。
选中的值保留原下标。下标缺失或特别大时，无需为此前的元素分配位置。
先计算筛选条件，之后查找才可能报错。若两者共享根字段、输出需要读取整个数组或还要读取第二个下标，就沿用原来的投影。

原生规划器测试用一字节缓冲区读取非零下标，并检查映射中只有一项。
命令行对照涵盖标志的两种取值、缺失和极大的下标、重复的上层键和标志字段、类型错误以及格式有误的输入尾部。

- `path` 运行 `-c '.messages[0].usage.total_tokens'`。
- `pass` 运行 `-c 'select(.ok) | .messages[0].usage.total_tokens'`。
- `drop` 运行 `-c 'select(.ok == false) | .messages[0].usage.total_tokens'`。

以下为 2026-12-27 测量的开发构建。对比
[`8c69fd2`](https://github.com/Constantine3/rjaq/commit/8c69fd25de05228d36ff04bd8f48136f755e7e88)
与仅在该提交上应用本补丁的构建（Git `src` 树 `4f5d9a2`）。
[构建记录](../benchmarks/selected-index-8c69fd2-4f5d9a2-builds.json)列出了修订、二进制文件摘要、工具链、主机和限制。
各单元格按此前构建 → 候选构建的顺序显示中位数。两轮分别使用种子 617 和 701。

| 输入与查询 | 首轮峰值 KiB | 复测峰值 KiB | 首轮耗时 ms | 复测耗时 ms |
|---|---:|---:|---:|---:|
| `8MiB.path` | 2,648 → 2,592 | 2,652 → 2,588 | 8.154 → 8.331 (+2.17%) | 5.816 → 6.319 (+8.65%) |
| `64MiB.path` | 2,648 → 2,656 | 2,584 → 2,652 | 33.748 → 31.658 (-6.19%) | 32.789 → 33.706 (+2.80%) |
| `short.path` | 2,588 → 2,656 | 2,588 → 2,592 | 147.191 → 169.802 (+15.36%) | 128.352 → 134.472 (+4.77%) |
| `8MiB.pass` | 10,932 → 2,512 | 10,996 → 2,508 | 9.908 → 6.332 (-36.10%) | 8.800 → 6.010 (-31.70%) |
| `64MiB.pass` | 68,152 → 2,572 | 68,212 → 2,572 | 65.956 → 44.714 (-32.21%) | 58.443 → 31.461 (-46.17%) |
| `short.pass` | 2,504 → 2,572 | 2,568 → 2,512 | 96.182 → 109.942 (+14.31%) | 85.957 → 88.320 (+2.75%) |
| `8MiB.drop` | 10,928 → 2,444 | 10,868 → 2,444 | 12.162 → 8.074 (-33.61%) | 9.325 → 5.720 (-38.66%) |
| `64MiB.drop` | 68,020 → 2,444 | 67,952 → 2,448 | 63.875 → 31.955 (-49.97%) | 63.835 → 31.589 (-50.51%) |
| `short.drop` | 2,568 → 2,636 | 2,568 → 2,508 | 80.281 → 80.802 (+0.65%) | 86.573 → 88.233 (+1.92%) |

在 64 MiB 时，两种筛选条件的耗时在两轮中都缩短了。
对短记录文件，条件 `.ok` 的耗时增加了 14.31% 和 2.75%，条件 `.ok == false` 的耗时增加了 0.65% 和 1.92%。
在同一文件上，单纯的路径查询耗时也变化了 +15.36% 和 +4.77%。
本次改动旨在减少保留在内存中的数据，不能保证处理短记录时更快。

在 34 项额外对照中，耗时增幅最大的是
`indexed-defaults.messages64.piped`（按运行顺序为 +50.31% 和 +3.36%）。
峰值增量最大的是 `selection.usage1.object`（+72 和 -120 KiB）。
[对照样本](../benchmarks/selected-index-8c69fd2-4f5d9a2-controls.jsonl)
包含各用例的两轮运行记录。主机负载和进程启动会影响这些测量，尤其是在输入较小时。

另一次测试使用 `tests/stream_scale.py`，将地址空间限制为 320 MiB，并严格要求峰值 RSS 低于 8,192 KiB。
对受影响的查询，此前构建在 8 MiB 时超过了 RSS 上限。
在 64 MiB 时，这些查询在上述地址空间限制下以状态码 133 退出。
上面的配对表采用未设该上限且已完成的运行记录。候选构建在三种大小下都通过了测试。

| 查询 | 此前构建 8 MiB | 候选构建 8 MiB | 候选构建 64 MiB | 候选构建 1 GiB |
|---|---:|---:|---:|---:|
| `path` | 2648 | 2592 | 2656 | 2712 |
| `pass` | 11060 | 2508 | 2512 | 2572 |
| `drop` | 10932 | 2504 | 2508 | 2512 |

本表中所有峰值的单位都是 KiB。1 GiB 文件采用相同的布局。

[工具调查](../benchmarks/selected-index-8c69fd2-4f5d9a2-survey.json)
记录了 2026-12-27 核对的当时最新稳定版产物、命令、文档、标准输出、诊断和排除项。
全部 19 种工具都用小型数据做了测试（551 次探测），也分别测试了各自适用的输入结构。
作为对照的 rjaq 发行版、jq、jaq、gojq 和 qj 通过了所有小型查询检查。
zq 也通过了单纯的路径查询，但在标志字段重复时，带筛选的查询结果与预期不符。
遇到错误时，调查要求命令以失败退出、标准输出为空且给出诊断。rjaq 的回归测试还会核对诊断内容。

只对通过验证的命令计时（48 种工具与输入的组合，预热一次，再打乱顺序重复五次）。
原生等价查询和只能完成部分查找的查询各有单独标记。调查保留了运行顺序和原始测量记录。
上表只比较两份源码构建。

### 复现在 select 后读取固定数组下标

使用 `./scripts/setup.sh` 分别构建两棵源码树。
用绝对路径创建符号链接 `before` 和 `candidate`，分别指向验证过的 `bazel-bin/rjaq`，放在 `PATH` 中。
在候选构建的检出目录中运行以下命令。

每份宽记录输入都把 `{"ok":true,"messages":[{"usage":{"total_tokens":314},"content":"…"}]}` 写成一行紧凑 JSON，以 LF 结尾。
把省略号换成 8 或 64 MiB 的 ASCII 字符 `x`。
`short` 文件有 16,384 行，内容字段为空，交替写入 `true` 配 2 和 `false` 配 1。始终使用同一字段顺序。
`pass` 和 `drop` 的名称指宽记录的筛选结果。每个条件都接受一半的短记录。

[配对样本](../benchmarks/selected-index-8c69fd2-4f5d9a2-cases.jsonl)
给出了准确的参数、字节数、输入和输出摘要及执行顺序。每个种子只初始化一次 Python 的 `random.Random(seed)`。
按文件顺序遍历用例。每个用例先配对预热一次，再实测 11 对。
每一对（含预热）开始前，都重新创建 `["before", "after"]` 并打乱一次顺序。
把两个进程固定在同一逻辑 CPU 上（这里是 39），每次只运行一个。将普通文件用作标准输入。
每次都捕获标准输出和标准错误，核对退出状态和输出字节。
用 `time.perf_counter_ns()` 测量整个进程的耗时，包括启动时间。
用 GNU `time -q -o FILE -f '%M %I %O'` 记录峰值 RSS 和文件 I/O。

为额外对照的每份报告使用新文件名。套件以 MiB 记录 RSS。
核对每份报告时，使用生成它的那两份二进制文件。

```sh
python3 tests/streaming.py ./bazel-bin/rjaq --baseline before
for seed in 617 701
do
  for suite in selection indexed-defaults general
  do
    file=$(mktemp)
    set -- --suite "$suite" --before before --rjaq candidate --repeat 7 --seed "$seed"
    taskset -c 39 python3 scripts/bench-queries.py "$@" > "$file"
    taskset -c 39 python3 scripts/bench-queries.py "$@" --check-report "$file"
  done
done
```

把每种宽记录输入分别复制成可写的 `wide.jsonl`，重做内存检查。
要复现此前的失败，在 8 和 64 MiB 时换用 `before`。
Linux 辅助程序会补上 `-c`，默认使用 `/usr/bin/time` 下的 GNU time。
测量主机上的运行器替换成了本地 GNU time 副本的路径，辅助程序和限制均保持不变。

```sh
PYTHONPATH=tests python3 - <<'PY'
from pathlib import Path
from stream_scale import measure

for query, expected in [
    ('.messages[0].usage.total_tokens', b'314\n'),
    ('select(.ok) | .messages[0].usage.total_tokens', b'314\n'),
    ('select(.ok == false) | .messages[0].usage.total_tokens', b''),
]:
    peak, error = measure("candidate", Path("wide.jsonl"), [], query, expected)
    print(query, peak, error)
    assert error is None
PY
```
