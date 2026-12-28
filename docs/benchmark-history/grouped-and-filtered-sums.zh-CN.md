# 分组与条件求和

[English](grouped-and-filtered-sums.md) | 简体中文

[历史基准](../ai-benchmarks.zh-CN.md)

## 按固定对象路径分组求和

为解决 [#474](https://github.com/Constantine3/rjaq/issues/474)，
读取器在排序器将这一行计入预算前，保留顶层分组键以及一条固定对象路径上的完整值。
首个适用场景是直接对每组执行 `map(…)|add` 得到一个标量。
计算得到的输出和多键分组仍沿用原有计划。保留下来的值仍计入预算。

```sh
q='group_by(.run) | map(map(.response.usage.total_tokens) | add)'
rjaq --json-errors -cs --max-group-bytes 4096 --group-stats "$q" < usage.jsonl
```

无论采用哪种布局，两条输入记录共占 16,504 字节。
先允许溢写，再加上 `--no-spill` 重测，候选构建均返回 `[5]`，
统计到两行输入、一个组，溢写字节数为零。六次运行计入预算的字节数峰值均为 942。
较早构建在正文位于根对象时计入 1,838 字节。
将正文移至 `response` 或 `response.usage` 下后，
两种模式都报 `group_budget_exceeded`，退出状态为 5。
这些计数器衡量分组预算的使用量，与进程的常驻内存（RSS）分开统计。

回归测试还涵盖大键、选中的大值、重复键、跳过的内容格式错误，以及查找失败后遇到的解析错误。
预算更小时，现在一行数据可能单独放得下，但缓冲区仍需溢写。
在 1,024 字节预算下加上 `--no-spill`，让 4、8、24 和 131 行数据在三个键之间循环，
每行含 512 个用不到的字节。四种行数下的错误均从 `group_budget_exceeded` 变成 `spill_disabled`。
允许溢写时，四种情况下的结果均与常规求值一致。

本节的两个开发构建测于 2026-12-27。对照的是
[`8c69fd2`](https://github.com/Constantine3/rjaq/commit/8c69fd25de05228d36ff04bd8f48136f755e7e88)
及仅应用本补丁后的构建（Git 中 `src` 的树为 `69ad581`）。
[构建记录](../benchmarks/group-sum-8c69fd2-69ad581-builds.json)
列出了修订号、二进制文件摘要、工具链、主机及资源限制。
表中各格按较早构建 → 候选构建的顺序列出中位数。两次运行分别使用随机种子 617 和 701。

| 输入与查询 | 首次峰值（KiB） | 复测峰值（KiB） | 首次实际耗时（ms） | 复测实际耗时（ms） |
|---|---:|---:|---:|---:|
| `root.group` | 2,796 → 2,672 | 2,732 → 2,732 | 2.036 → 2.059 (+1.12%) | 1.694 → 1.902 (+12.28%) |
| `root.group.spill` | 2,728 → 2,728 | 2,728 → 2,728 | 2.268 → 2.136 (-5.82%) | 1.845 → 1.767 (-4.23%) |
| `root.group.no-spill` | 2,728 → 2,668 | 2,664 → 2,732 | 2.181 → 2.234 (+2.44%) | 1.663 → 1.672 (+0.53%) |
| `response.group` | 2,760 → 2,732 | 2,756 → 2,736 | 2.307 → 2.378 (+3.10%) | 1.784 → 1.823 (+2.18%) |
| `usage.group` | 2,756 → 2,732 | 2,760 → 2,732 | 1.539 → 1.529 (-0.67%) | 1.852 → 1.724 (-6.93%) |
| `short.group` | 2,752 → 2,752 | 2,752 → 2,752 | 16.669 → 16.852 (+1.10%) | 16.535 → 15.444 (-6.60%) |
| `wide.group` | 5,096 → 2,748 | 5,036 → 2,684 | 8.003 → 7.157 (-10.57%) | 8.128 → 7.268 (-10.58%) |

较宽的多组用例在两次运行中的峰值 RSS 都降到了原来的一半左右。
短记录文件的耗时变化方向相反（+1.10% 和 −6.60%）。
对于较早构建未通过预算检查的行，不计算耗时比。两种结果都保留在样本中。

在额外的 10 项对照中，耗时增幅最大的是 `general.int`（按运行顺序为 +4.09% 和 +0.84%）。
内存峰值增加最多的是 `general.copy`（+68 和 +68 KiB）。
[对照样本](../benchmarks/group-sum-8c69fd2-69ad581-controls.jsonl)
保留了每个用例的两次运行。主机负载和进程启动开销都会影响测量，输入较小时尤其如此。

[工具调研](../benchmarks/group-sum-8c69fd2-69ad581-survey.json)
记录了 2026-12-27 核对的最新稳定版发布产物、命令、文档、标准输出、诊断信息和排除理由。
19 种工具都运行了小型测试数据（114 次探测），并对每种结果匹配的输入结构进行了实测。
作为对照的 rjaq 发行版以及 jq、jaq、gojq 和 qj 通过了全部小型查询检查。
其余七种使用 jq 风格的命令行工具都拒绝了 `--max-group-bytes`。
它们在不限预算时的结果无法验证内存计量或溢写限制。
对于错误输入，调研要求命令失败、标准输出为空并返回诊断信息。rjaq 回归测试还会比对诊断信息本身。

仅对核验通过的命令计时，共 25 种工具与输入组合，预热一次，再按打乱的顺序重复五次。
使用工具原生语法的等价查询和只能完成部分查找的命令分别标记。
调研记录包含执行顺序和原始测量数据。上表只对比两个源码构建。

### 复现按固定对象路径分组求和

用 `./scripts/setup.sh` 分别构建两棵源码树。在 `PATH` 中创建名为 `before` 和 `candidate` 的符号链接，
用绝对路径分别指向两边核验过的 `bazel-bin/rjaq` 可执行文件。
以下操作都在候选构建的仓库根目录执行。

使用紧凑的 JSONL，末尾保留 LF。对于 `root`、`response` 和 `usage` 三种布局，
分别写入 `n` 为 2 和 3 的两行数据。以
`{"run":1,"response":{"usage":{"total_tokens":n}}}` 为起点，
在指定对象末尾添加 `body`，其值由 8,192 个 `x` 字符组成。
`spill` 允许溢写，`no-spill` 加上 `--no-spill`，没有后缀的查询只用 `-cs`。
`short` 有 16,384 行，不含 `body`。`wide` 有 1,024 行，在 `usage` 内含有 `body`。
后两种输入都从零开始按 `run = i % 16` 取键，计数值均为 1。

[配对样本](../benchmarks/group-sum-8c69fd2-69ad581-cases.jsonl)
列出了完整参数、字节数、输入和输出摘要以及执行顺序。
每个随机种子只初始化一次 Python 的 `random.Random(seed)`。
按文件顺序处理用例，每次都从新的 `["before", "after"]` 列表开始打乱顺序，
预热时一次，此后每对测量各一次（共 11 对）。
将两个进程绑定到同一个逻辑 CPU（这里是 39），每次只运行一个进程。
将普通文件重定向到标准输入，捕获标准输出和标准错误，每次核对退出状态和输出字节。
用 `time.perf_counter_ns()` 在进程运行前后计时，包含启动开销。
用 GNU `time -q -o FILE -f '%M %I %O'` 记录峰值 RSS 和文件 I/O。

额外的对照每次都要用新的报告文件名。这套测试以 MiB 记录 RSS。用生成各份报告的同一对程序核验报告。

```sh
python3 tests/spill.py ./bazel-bin/rjaq
for seed in 617 701
do
  for suite in group-stats general
  do
    file=$(mktemp)
    set -- --suite "$suite" --before before --rjaq candidate --repeat 7 --seed "$seed"
    taskset -c 39 python3 scripts/bench-queries.py "$@" > "$file"
    taskset -c 39 python3 scripts/bench-queries.py "$@" --check-report "$file"
  done
done
```

## 筛选后对嵌套字段求和

为解决 [#477](https://github.com/Constantine3/rjaq/issues/477)，
带筛选条件的 `map` 后接 `add` 时，可以保留顶层标记和一条固定对象路径。
读取器会验证跳过的字节。映射时仍然先检查标记，再查找嵌套字段。没有匹配项时返回 `null`。

假设先选中了 `1` 和 `"abc"`，随后遇到一条含 `usage: true` 的记录。
选中最后一条记录时报告查找失败，滤掉它时报告加法失败。
测试还覆盖重复的上层键、重复标记，以及跳过的内容中格式错误的输入。

- `plain` 执行 `-cs 'map(.response.usage.total_tokens) | add'`。
- `pass` 执行 `-cs 'map(select(.ok) | .response.usage.total_tokens) | add'`。
- `drop` 执行 `-cs 'map(select(.ok == false) | .response.usage.total_tokens) | add'`。

本节的两个开发构建测于 2026-12-27。对照的是
[`8c69fd2`](https://github.com/Constantine3/rjaq/commit/8c69fd25de05228d36ff04bd8f48136f755e7e88)
及仅应用本补丁后的构建（Git 中 `src` 的树为 `56bd3ab`）。
[构建记录](../benchmarks/filtered-sum-8c69fd2-56bd3ab-builds.json)
列出了修订号、二进制文件摘要、工具链、主机及资源限制。
表中各格按较早构建 → 候选构建的顺序列出中位数。两次运行分别使用随机种子 617 和 701。

| 输入与查询 | 首次峰值（KiB） | 复测峰值（KiB） | 首次实际耗时（ms） | 复测实际耗时（ms） |
|---|---:|---:|---:|---:|
| `8MiB.plain` | 2,712 → 2,716 | 2,716 → 2,716 | 4.180 → 4.214 (+0.82%) | 6.754 → 6.596 (-2.34%) |
| `64MiB.plain` | 2,652 → 2,716 | 2,716 → 2,716 | 26.262 → 26.270 (+0.03%) | 30.340 → 33.514 (+10.46%) |
| `short.plain` | 2,716 → 2,716 | 2,716 → 2,716 | 15.134 → 14.988 (-0.96%) | 20.685 → 20.255 (-2.08%) |
| `8MiB.pass` | 11,144 → 2,720 | 11,144 → 2,844 | 7.072 → 4.466 (-36.85%) | 11.931 → 7.921 (-33.61%) |
| `64MiB.pass` | 68,164 → 2,720 | 68,224 → 2,780 | 50.214 → 26.363 (-47.50%) | 61.263 → 30.808 (-49.71%) |
| `short.pass` | 2,776 → 2,716 | 2,716 → 2,720 | 16.812 → 16.075 (-4.38%) | 20.338 → 18.722 (-7.94%) |
| `8MiB.drop` | 11,080 → 2,652 | 11,144 → 2,716 | 7.586 → 4.737 (-37.55%) | 9.470 → 5.508 (-41.84%) |
| `64MiB.drop` | 68,032 → 2,656 | 68,032 → 2,780 | 51.490 → 28.027 (-45.57%) | 61.311 → 31.927 (-47.93%) |
| `short.drop` | 2,716 → 2,716 | 2,716 → 2,780 | 16.613 → 15.856 (-4.56%) | 20.808 → 19.138 (-8.03%) |

同级字段有 64 MiB 时，两种筛选查询在两次运行中都用时更短。
同样大小的输入上，不筛选的查询耗时分别增加了 0.03% 和 10.46%。短记录上的筛选查询提速较少。

在额外的 32 项对照中，耗时增幅最大的是 `selection.usage1.predicate`（按运行顺序为 -1.41% 和 +21.31%）。
内存峰值增加最多的是 `slurp-add.rows8192.plain`（-60 和 +124 KiB）。
[对照样本](../benchmarks/filtered-sum-8c69fd2-56bd3ab-controls.jsonl)
保留了每个用例的两次运行。主机负载和进程启动开销都会影响测量，输入较小时尤其如此。

另用 `tests/stream_scale.py` 单独检查内存，地址空间上限为 320 MiB，峰值 RSS 必须严格低于 8,192 KiB。
在 8 MiB 输入上，较早构建的受影响查询超过了 RSS 上限。
在 64 MiB 输入上，相同的查询在这一地址空间限制下以状态 133 退出。
上方配对表采用未施加该限制且正常完成的运行结果。候选构建通过了全部三种规模的检查。

| 查询 | 8 MiB，较早构建 | 8 MiB，候选构建 | 64 MiB，候选构建 | 1 GiB，候选构建 |
|---|---:|---:|---:|---:|
| `plain` | 2648 | 2780 | 2844 | 2648 |
| `pass` | 11080 | 2652 | 2652 | 2720 |
| `drop` | 11080 | 2652 | 2588 | 2716 |

上表的内存峰值单位均为 KiB。1 GiB 文件采用相同布局。

[工具调研](../benchmarks/filtered-sum-8c69fd2-56bd3ab-survey.json)
记录了 2026-12-27 核对的最新稳定版发布产物、命令、文档、标准输出、诊断信息和排除理由。
19 种工具都运行了小型测试数据（665 次探测），并对每种结果匹配的输入结构进行了实测。
作为对照的 rjaq 发行版以及 jq、jaq、gojq 和 qj 通过了全部小型查询检查。
yq 对短记录执行筛选查询时达到了 45 秒的文件处理时限。sjq 对错误输入的探测结果与预期不同。
对于错误输入，调研要求命令失败、标准输出为空并返回诊断信息。rjaq 回归测试还会比对诊断信息本身。

仅对核验通过的命令计时，共 45 种工具与输入组合，预热一次，再按打乱的顺序重复五次。
使用工具原生语法的等价查询和只能完成部分查找的命令分别标记。
调研记录包含执行顺序和原始测量数据。上表只对比两个源码构建。

### 复现筛选后对嵌套字段求和

用 `./scripts/setup.sh` 分别构建两棵源码树。在 `PATH` 中创建名为 `before` 和 `candidate` 的符号链接，
用绝对路径分别指向两边核验过的 `bazel-bin/rjaq` 可执行文件。
以下操作都在候选构建的仓库根目录执行。

对于每个宽记录输入，将 `{"ok":true,"response":{"usage":{"total_tokens":314},"content":"…"}}`
写成一行紧凑 JSON，以 LF 结尾。把省略号替换为 8 或 64 MiB 的 ASCII 字符 `x`。
`short` 文件有 16,384 行，内容字段为空，逐行交替写入 `true` 配 2 和 `false` 配 1。
所有记录都使用相同的字段顺序。
`pass` 和 `drop` 是按宽记录能否通过筛选命名的。在短记录中，每种筛选条件都恰好选中一半的行。

[配对样本](../benchmarks/filtered-sum-8c69fd2-56bd3ab-cases.jsonl)
列出了完整参数、字节数、输入和输出摘要以及执行顺序。
每个随机种子只初始化一次 Python 的 `random.Random(seed)`。
按文件顺序处理用例，每次都从新的 `["before", "after"]` 列表开始打乱顺序，
预热时一次，此后每对测量各一次（共 11 对）。
将两个进程绑定到同一个逻辑 CPU（这里是 39），每次只运行一个进程。
将普通文件重定向到标准输入，捕获标准输出和标准错误，每次核对退出状态和输出字节。
用 `time.perf_counter_ns()` 在进程运行前后计时，包含启动开销。
用 GNU `time -q -o FILE -f '%M %I %O'` 记录峰值 RSS 和文件 I/O。

额外的对照每次都要用新的报告文件名。这套测试以 MiB 记录 RSS。用生成各份报告的同一对程序核验报告。

```sh
python3 tests/flags.py ./bazel-bin/rjaq
python3 tests/streaming.py ./bazel-bin/rjaq --baseline before
for seed in 617 701
do
  for suite in slurp-add selection general
  do
    file=$(mktemp)
    set -- --suite "$suite" --before before --rjaq candidate --repeat 7 --seed "$seed"
    taskset -c 39 python3 scripts/bench-queries.py "$@" > "$file"
    taskset -c 39 python3 scripts/bench-queries.py "$@" --check-report "$file"
  done
done
```

对每个宽记录输入制作一份可写的副本 `wide.jsonl`，再检查内存。
要复现较早构建的失败，在 8 和 64 MiB 下换用 `before`。
Linux 辅助程序会加上 `-c`，并从 `/usr/bin/time` 调用 GNU time。
在测量主机上，运行脚本换用了 GNU time 本地副本的路径，辅助程序和限制均保持原样。

```sh
PYTHONPATH=tests python3 - <<'PY'
from pathlib import Path
from stream_scale import measure

for query, expected in [
    ('map(.response.usage.total_tokens) | add', b'314\n'),
    ('map(select(.ok) | .response.usage.total_tokens) | add', b'314\n'),
    ('map(select(.ok == false) | .response.usage.total_tokens) | add', b'null\n'),
]:
    peak, error = measure("candidate", Path("wide.jsonl"), ['-s'], query, expected)
    print(query, peak, error)
    assert error is None
PY
```
