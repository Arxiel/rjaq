# 路径、默认值与投影

[English](paths-and-projections.md) | 简体中文

[历史基准](../ai-benchmarks.zh-CN.md)

## 带默认值的下标路径

[#268](https://github.com/Constantine3/rjaq/issues/268) 的每条测试记录都有一条消息，其中 `usage.total_tokens` 为 314，
另有一个与查询无关的 8 或 64 MiB `content` 字符串。使用较大的字符串时，两种带默认值的下标查询均将峰值 RSS 中位数
从 66.641 MiB 降至 2.469 MiB。每次运行都精确输出 `314\n`，退出码为 0，标准错误为空。

2026-12-26，我们测量了 [rjaq 改动前的构建](https://github.com/Constantine3/rjaq/commit/cc42e3dea27ae35602274f82e65f16b143e51144)
和 [rjaq 候选构建](https://github.com/Constantine3/rjaq/commit/484adb04a73c5ca58102283c3b7163843a8ccac1)。
这两个开发构建都与各自的 [Rattle 验证产物](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56)一致。
[构建记录](../benchmarks/indexed-builds-cc42e3d-484adb0.json)标明了可执行文件和测量环境。
[稳定版对比](../ai-benchmarks.zh-CN.md#历史稳定版)另用正式发布的程序进行。

[下标查询样本](../benchmarks/indexed-defaults-cc42e3d-484adb0.jsonl)以 `.messages[0].usage.total_tokens` 为直接查询路径。
两种默认值查询分别追加 ` // 0` 和 ` // empty`。只有这两种查询的 `--explain` 结果从 `records` 变为 `path`。
管道对照追加 ` | . // 0`，在两个构建中都使用 `path`。完整记录对照用 `def original: .; original | (...)`
包装默认返回零的查询，让两个构建都保持使用 `records`。这些对照在本例输入上结果相同。
如果回退表达式要读取原始记录，跨管道移动它可能会改变语义。

表中分别列出实际耗时（ms）和峰值 RSS（MiB）的中位数。耗时包含进程启动。
百分比按未舍入的中位数计算。

| 正文字段大小 | 查询 | rjaq 改动前（ms / MiB） | rjaq 候选构建（ms / MiB） | 耗时变化 |
|---|---|---:|---:|---:|
| 8 MiB | 直接查询 | 6.822 / 2.391 | 7.084 / 2.469 | +3.85% |
| 8 MiB | 默认返回零 | 13.120 / 10.641 | 7.115 / 2.469 | -45.77% |
| 8 MiB | 默认不输出 | 13.218 / 10.641 | 7.113 / 2.469 | -46.19% |
| 8 MiB | 管道 | 6.904 / 2.391 | 7.102 / 2.469 | +2.88% |
| 8 MiB | 完整记录 | 13.057 / 10.641 | 13.274 / 10.719 | +1.67% |
| 64 MiB | 直接查询 | 32.814 / 2.391 | 34.806 / 2.469 | +6.07% |
| 64 MiB | 默认返回零 | 81.705 / 66.641 | 34.571 / 2.469 | -57.69% |
| 64 MiB | 默认不输出 | 81.773 / 66.641 | 34.734 / 2.469 | -57.52% |
| 64 MiB | 管道 | 33.094 / 2.391 | 34.497 / 2.469 | +4.24% |
| 64 MiB | 完整记录 | 81.172 / 66.641 | 82.717 / 66.719 | +1.90% |

三个对照在两种输入大小下都变慢了，耗时增幅为 1.67% 至 6.07%，峰值 RSS 中位数均增加 0.078 MiB。
已有的十项[对象字段对照](../benchmarks/defaults-cc42e3d-484adb0.jsonl)也多耗时 2.80% 至 5.76%，
RSS 变化为 -0.047 至 +0.078 MiB。这些结果来自同一台主机。
内存仍须容纳选中的值和报告类型错误所需的值。读取器会校验整条输入记录，包括跳过的同级字段。

<details>
<summary>用同一对改动前后的程序检查对象字段对照</summary>

| 用例 | rjaq 改动前（ms / MiB） | rjaq 候选构建（ms / MiB） | 耗时变化 |
|---|---:|---:|---:|
| `prompt8.direct` | 6.830 / 2.391 | 7.036 / 2.344 | +3.02% |
| `prompt8.zero` | 6.963 / 2.391 | 7.197 / 2.469 | +3.36% |
| `prompt8.empty` | 6.940 / 2.391 | 7.134 / 2.344 | +2.80% |
| `prompt64.direct` | 33.127 / 2.391 | 34.679 / 2.344 | +4.68% |
| `prompt64.zero` | 32.937 / 2.391 | 34.836 / 2.469 | +5.76% |
| `prompt64.empty` | 33.055 / 2.391 | 34.918 / 2.344 | +5.63% |
| `nested32.direct` | 18.144 / 2.391 | 19.081 / 2.344 | +5.16% |
| `nested32.zero` | 18.459 / 2.391 | 19.275 / 2.469 | +4.42% |
| `nested32.empty` | 18.278 / 2.391 | 18.983 / 2.344 | +3.85% |
| `nested32.piped` | 18.275 / 2.391 | 19.062 / 2.469 | +4.31% |

</details>

### 复现下标路径测量

测量在 Linux x86-64 上进行，绑定 AMD EPYC 7K62 的逻辑 CPU 6，使用 Python 和 GNU time。
每个套件预热一轮，再用种子 617 打乱顺序计时七轮。用 `./scripts/setup.sh` 分别构建上面两个修订版本，
对比 `bazel-bin/rjaq` 和 `bazel-bin/rjaq.verdict`。在包含新基准测试的工作目录中，
将两个通过验证的程序复制到 `out/issue-268/`，分别命名为 `rjaq-before` 和 `rjaq-after`。
请在本机选择一颗可用的逻辑 CPU。

```sh
set -eu
for suite in indexed-defaults defaults
do
  set -- --suite "$suite" --rjaq ./out/issue-268/rjaq-after \
    --before ./out/issue-268/rjaq-before --repeat 7 --seed 617
  taskset -c 6 python3 scripts/bench-queries.py "$@" > "$suite.jsonl"
  python3 scripts/bench-queries.py "$@" --check-report "$suite.jsonl"
done
```

### 其他读取工具对下标路径的处理

2026-12-26，我们检查了 [#267](https://github.com/Constantine3/rjaq/issues/267) 中的六款 JSON 查询工具，
以及另外两款带有原生路径语法的读取工具。此任务要求对标准输入执行一条非交互式 JSON 查询，
无需聚合、推断模式或转换成表格。[观测记录和样本](../benchmarks/indexed-peers-cc42e3d-484adb0.jsonl)列出每个程序的摘要、
项目地址、修订版本、命令、输入、预期输出和实际结果。本轮测试独立于前面的双构建基线测量。

每条查询都检查了 314、叶字段缺失、false、null、零和空 `messages` 数组（下标 0 越界）。
每份有效输入都必须逐字节输出预期结果，以状态码 0 退出，且标准错误为空。
第七份输入在选中的值之后加入 `"tail":[1,]`，要求查询失败、输出诊断信息且标准输出为空。
诊断文字和具体的正整数退出码可以不同。记录中 `expected` 字段为 null 表示应拒绝此输入。
只有通过全部七项检查的查询才会计时。共执行 210 次探测，30 种工具与查询组合中有 26 种符合计时条件。

单元格给出字符串为 64 MiB 时的耗时中位数（ms）和峰值内存中位数（MiB），以斜杠分隔。
表中所有工具使用相同的 `-c` 选项和过滤器。

| Linux x86-64 构建 | 直接查询 | 默认返回零 | 默认不输出 |
|---|---:|---:|---:|
| rjaq 改动前 | 33.368 / 2.391 | 82.315 / 66.641 | 83.662 / 66.641 |
| rjaq 候选构建 | 35.460 / 2.469 | 35.590 / 2.469 | 35.582 / 2.469 |
| [jq](https://github.com/jqlang/jq/releases/tag/jq-1.8.2) | 673.497 / 130.285 | 682.953 / 130.285 | 694.862 / 130.285 |
| [jaq](https://github.com/01mf02/jaq/releases/tag/v3.2.0) | 314.491 / 152.359 | 316.612 / 152.398 | 317.038 / 152.398 |
| [gojq](https://github.com/itchyny/gojq/releases/tag/v0.12.21) | 346.542 / 263.406 | 344.848 / 263.406 | 348.340 / 263.406 |
| [6/qj](https://github.com/6/qj/commit/67569d66af8cb337b6c33e65060cd0a55385eac2) | 82.073 / 203.531 | 80.921 / 203.527 | 82.442 / 203.594 |
| [simdjson/sjq](https://github.com/simdjson/sjq/releases/tag/v0.4.1) | 排除 | 74.205 / 129.785 | 72.585 / 129.785 |
| [Enriquefft/zq](https://github.com/Enriquefft/zq/releases/tag/v0.2.3) | 181.509 / 193.207 | 179.558 / 193.203 | 177.630 / 193.207 |

sjq 的直接查询遇到损坏的尾部数据仍返回 `314`，退出码为 0。两种带默认值的查询都拒绝了这份输入。
因此 rjaq 即使已经确定结果，也应继续校验跳过的数据。两种规模下，rjaq 的直接路径查询都再次比先前构建耗时更长、占用更多内存。

**原生命令。** [Mike Farah yq](https://github.com/mikefarah/yq/releases/tag/v4.55.1) 使用 `-p json -o json -I=0`。
默认不输出的用例按原样执行会出现词法错误，因此将 `// empty` 换为 `| select(. != false and . != null)`。
三个 64 MiB 用例的结果依次为 846.803 / 785.957、843.434 / 786.082 和 852.652 / 786.082。
[tidwall/jj](https://github.com/tidwall/jj/releases/tag/v1.9.2) 使用 `-n messages.0.usage.total_tokens` 时，
对缺失、null 和越界的值均无输出，且会接受损坏的尾部数据。它的键路径不支持回退运算符。
追加任何一种后缀都会导致即使值是 314 也没有输出。三项都排除在计时之外。

**复核结果。** 本轮单独比较同一条索引路径和两种默认值写法。每种写法都先检查
正常值、字段缺失、假值、空值、零、数组越界和跳过字段中的语法错误。
直接查询时，sjq 接受了错误输入，故只计入通过检查的两种默认值写法。
yq 的原生写法单列，jj 三项均未纳入计时。上表为 64 MiB 正文下的耗时和峰值常驻内存中位数，
单位为毫秒和 MiB。两个输入规模下，rjaq 的两种默认值写法都减少了耗时和内存用量，
但直接查询都变慢了，峰值内存也略有增加。两种规模的逐次结果和排除依据都在原始记录中。

<details>
<summary>复现其他工具的检查与计时</summary>

使用上面列出的发布构建和两个通过验证的 rjaq 可执行文件。qj 发布版需要更高版本的 C 库，
因此我们按构建记录中的命令，使用锁定的依赖，从其发布标签对应的源码构建。
先对照样本文件中的哈希核对本机程序。以普通文件作为标准输入，按记录的参数运行 `checks` 中的每份测试数据。
例如，即使用了回退表达式，以下错误尾部也必须被拒绝。

```sh
printf '%s\n' '{"messages":[{"usage":{"total_tokens":314},"tail":[1,]}]}' > invalid.json
rjaq -c '.messages[0].usage.total_tokens // 0' < invalid.json
```

使用与上述双构建测试相同的 CPU、主机、种子和轮数。
[bench-queries.py](../../scripts/bench-queries.py) 中的 `indexed_defaults` 生成器会写出相同的 8 和 64 MiB 测试数据。
将每条符合条件的记录中的 `argv` 按此顺序分别与两份输入配对。绑定 CPU 6，每次只运行一个进程。
`positions` 数组从零开始编号，从预热起记录程序在每轮中的执行次序。
脚本中的 `measure` 函数将 GNU time 和进程启动都计入耗时，标准输入和标准输出重定向到普通文件。
每次运行都确认退出码为 0、标准错误为空、标准输出精确等于 `314\n`。
364 对测量值的单位分别为 ms 和 MiB。测试不涉及溢写或临时查询数据。这些观测结果只适用于本次单记录任务。

</details>

## 带默认值的固定字段

[#25](https://github.com/Constantine3/rjaq/issues/25) 让固定字段查询追加 `// 0` 或 `// empty` 后无需再将无关的提示词留在内存中。
提示词为 64 MiB 时，两种过滤器的峰值 RSS 都减少 64.250 MiB。
提示词位于 `usage` 内且大小为 32 MiB 时，两者都减少 32.250 MiB。
第一张表中的每个过滤器都精确输出 `314\n`，退出码为 0，标准错误为空。

读取器先校验每条普通 JSON 记录，求值器再执行原始过滤器。
这条规则要求 `//` 位于顶层，左侧为必选对象键组成的路径，右侧为标量字面量或内置的 `empty`。
[差分测试](../../tests/differential.py)会核对回退表达式的作用域。
输入为 `{"usage":{},"tail":{"num":42}}` 时，`.usage.total // .tail.num` 返回 `42`。
若把回退表达式移入管道，`.usage.total | (. // .tail.num)` 则返回 `null`。
用户定义的 `empty` 仍优先于内置实现。

两个构建都报告 `rjaq 0.14.0`。父提交
[`8ceeb6c`](https://github.com/Constantine3/rjaq/commit/8ceeb6c344df4b67bcb2703fea4f2bda4a48f302)
中 `src/` 对应的 Git 树为 `2fc71b920818aa0708785f2723580b2d46cd4f9a`，
加入 #25 后为 `6b64ea76268acb1cd5f33adedcc492d934371f8a`。两个可执行文件均与各自的
[Rattle `3237c14`](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56) 验证产物一致。
[字段样本](../benchmarks/defaults-8ceeb6c.jsonl)、[通用对照](../benchmarks/general-defaults-8ceeb6c.jsonl)
和[等价过滤器](../benchmarks/equivalent-defaults-8ceeb6c.jsonl)记录了 `before`（父提交）
和 `rjaq`（加入 #25 后）两个程序的 SHA-256。

测量在 Linux x86-64（AMD EPYC 9K65）的 CPU 26 上进行，使用 Python 3.15.3 和 GNU time 1.9。
每个构建和过滤器组合都预热一次，再用种子 617 打乱顺序计时五轮。
单元格分别列出**实际耗时（ms）和峰值 RSS（MiB）**的中位数，以斜杠分隔。
耗时包含进程启动。百分比按未舍入的中位数计算。

| 提示词 | 过滤器 | `8ceeb6c` | 加入 #25 后 | 耗时变化 |
|---|---|---:|---:|---:|
| 8 MiB | `.usage.total_tokens` | 3.928 / 2.062 | 3.905 / 2.062 | -0.60% |
| 8 MiB | `.usage.total_tokens // 0` | 6.365 / 10.312 | 4.077 / 2.062 | -35.94% |
| 8 MiB | `.usage.total_tokens // empty` | 6.242 / 10.312 | 3.887 / 2.062 | -37.72% |
| 64 MiB | `.usage.total_tokens` | 20.894 / 2.062 | 20.382 / 2.062 | -2.45% |
| 64 MiB | `.usage.total_tokens // 0` | 39.925 / 66.312 | 20.443 / 2.062 | -48.80% |
| 64 MiB | `.usage.total_tokens // empty` | 40.649 / 66.312 | 20.224 / 2.062 | -50.25% |
| 32 MiB，位于 `usage` | `.usage.total` | 11.072 / 2.062 | 11.255 / 2.062 | +1.65% |
| 32 MiB，位于 `usage` | `.usage.total // 0` | 20.433 / 34.312 | 11.181 / 2.062 | -45.28% |
| 32 MiB，位于 `usage` | `.usage.total // empty` | 20.358 / 34.312 | 11.152 / 2.062 | -45.22% |
| 32 MiB，位于 `usage` | `.usage.total \| (. // 0)` | 11.306 / 2.062 | 11.057 / 2.062 | -2.20% |

上表中加入 #25 后的所有 50 次计时运行的峰值 RSS 均为 2,112 KiB。
[规模测试](../../tests/stream_scale.py)将提示词扩大到 1 GiB，同时将地址空间限制为 320 MiB。
直接查询和两种默认值写法的峰值 RSS 都是 2.06 MiB，低于 8 MiB 上限。

<details>
<summary>通用对照与等价过滤器</summary>

六项通用对照中 `dynamic` 的耗时增幅最大，为 4.05%。等价过滤器中 `fold.identity` 多耗时 2.59%。
没有对照用例的耗时增幅同时超过 10% 和 2 ms，也没有用例的峰值 RSS 增加超过 2 MiB。
这些耗时只反映本次在该主机上的测量结果。

| 用例 | `8ceeb6c` | 加入 #25 后 | 耗时变化 |
|---|---:|---:|---:|
| `copy` | 182.389 / 2.062 | 187.100 / 2.062 | +2.58% |
| `dynamic` | 217.356 / 2.062 | 226.158 / 2.062 | +4.05% |
| `update` | 243.914 / 2.062 | 250.257 / 2.062 | +2.60% |
| `sort` | 90.391 / 84.703 | 90.206 / 84.699 | -0.21% |
| `input` | 89.210 / 2.312 | 90.545 / 2.312 | +1.50% |
| `int` | 13.579 / 2.312 | 13.656 / 2.312 | +0.57% |
| `path.direct` | 11.393 / 2.062 | 10.975 / 2.062 | -3.67% |
| `path.pipe` | 11.317 / 2.062 | 10.821 / 2.062 | -4.38% |
| `path.parenthesized` | 11.264 / 2.062 | 11.018 / 2.062 | -2.19% |
| `path.quoted` | 11.449 / 2.062 | 11.037 / 2.062 | -3.60% |
| `fold.map` | 10.364 / 2.348 | 10.533 / 2.348 | +1.63% |
| `fold.parenthesized` | 10.390 / 2.348 | 10.556 / 2.348 | +1.59% |
| `fold.identity` | 10.509 / 2.348 | 10.782 / 2.348 | +2.59% |
| `fold.collect` | 10.419 / 2.348 | 10.456 / 2.348 | +0.35% |
| `group.count` | 40.432 / 6.098 | 40.345 / 6.098 | -0.22% |
| `group.identity` | 40.482 / 6.098 | 40.117 / 6.098 | -0.90% |
| `group.tail` | 40.342 / 6.098 | 40.078 / 6.098 | -0.65% |
| `group.quoted` | 40.257 / 6.098 | 39.898 / 6.098 | -0.89% |
| `group.key-identity` | 39.798 / 6.098 | 39.872 / 6.098 | +0.19% |
| `group.ordinary` | 104.959 / 93.531 | 102.390 / 93.523 | -2.45% |

</details>

要复现测量，在 `8ceeb6c` 上构建 `//:rjaq`，再将 `bazel-bin/rjaq` 复制到 `./out/issue-25/rjaq-before`。
切换到更新后的源码，在本机选择一颗可用的逻辑 CPU 执行以下命令。

```sh
set -eu
bazel build //:rjaq
cmp bazel-bin/rjaq bazel-bin/rjaq.verdict
for suite in defaults general equivalent
do
  set -- --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before ./out/issue-25/rjaq-before --repeat 5 --seed 617
  taskset -c 26 python3 scripts/bench-queries.py "$@" > "$suite.jsonl"
  python3 scripts/bench-queries.py "$@" --check-report "$suite.jsonl"
done
python3 tests/stream_scale.py ./bazel-bin/rjaq
```

## select 中的嵌套字段

[#50 的源码构建](https://github.com/Constantine3/rjaq/issues/50)让固定谓词和输出共用分组读取器的嵌套投影树。
每条普通 JSON 记录都包含 `ok: true`、`usage.total: 314` 和 `usage.blob` 中一个未使用的字符串。
无论记录是否匹配，都仍会校验其 JSON 格式。请求 `.usage` 本身会保留它的所有子项。
按下标查找时，会保留路径所属的顶层成员。可选步骤仍由普通求值器处理。

下表给出字符串为 32 MiB 时的**耗时（ms）和峰值 RSS（MiB）**中位数，以斜杠分隔。
前三个筛选器的输出依次为 `314` 加 LF、零字节、`true` 加 LF。六条命令的退出码均为 0，标准错误均为空。

| 使用 `-c` 时传入的过滤器 | `d4bc18e` | #50 | 耗时变化 |
|---|---:|---:|---:|
| `select(.ok) \| .usage.total` | 19.920 / 34.312 | 11.100 / 2.066 | -44.28% |
| `select(.ok == false) \| .usage.total` | 20.148 / 34.312 | 10.926 / 2.066 | -45.77% |
| `select(.usage.total == 314) \| .ok` | 19.888 / 34.312 | 10.962 / 2.066 | -44.88% |
| `.usage.total` | 11.239 / 2.062 | 10.846 / 2.066 | -3.49% |
| `{total:.usage.total,ok:.ok}` | 11.161 / 2.062 | 11.163 / 2.066 | +0.01% |
| `def orig: .; orig \| (select(.ok) \| .usage.total)` | 20.230 / 34.562 | 20.248 / 34.566 | +0.09% |

[筛选样本](../benchmarks/selection-d4bc18e.jsonl)还包括 1 和 8 MiB 的字符串。
在每种规模下，三个筛选器的峰值 RSS 都降到 2.066 MiB，原来三个规模的峰值依次为 3.312、10.312 和 34.312 MiB。
[通用套件](../benchmarks/general-select-d4bc18e.jsonl)中耗时增幅最大的是 `input`，为 7.49%。
[等价套件](../benchmarks/equivalent-select-d4bc18e.jsonl)中增幅最大的是 `fold.parenthesized`，为 3.24%。
比值按未舍入的中位数计算。对照用例的峰值 RSS 增加 4 KiB。

运行环境为 Linux x86-64、AMD EPYC 9K65、CPU 26、Python 3.15.3 和 GNU time 1.9。
绑定 CPU 无法隔离主机上的其他负载。每种组合预热一次，再以种子 617 打乱顺序运行五轮。
每次运行时，驱动脚本都将输出与独立生成的答案逐字节比较。
两个程序都报告 `rjaq 0.14.0`，各自的 SHA-256 摘要如下。

- [d4bc18e](https://github.com/Constantine3/rjaq/commit/d4bc18ec8fecad626154b8558c12b422f9c85246) · `1fe0c5acc280fa9c8d7bb90a48ee928f581be09b20d29e4f73be2567fb45c5d2`
- [6409c00](https://github.com/Constantine3/rjaq/commit/6409c00ba684d081869a8450648b1663f3942038) (#50) · `b192741b313355e903a17e306549b3a70f115d2cefe19d9c08da5ccf336ef9f0`

在独立工作目录中构建较早的提交，将程序复制到 `./out/d4bc18e`。
以下命令用于核对已归档的数据。要重新测量，去掉 `--check-report "$log"` 并另存标准输出。

```sh
bazel build //:rjaq
for suite in selection general equivalent; do
  log=docs/benchmarks/$suite-select-d4bc18e.jsonl
  if [ "$suite" = selection ]; then log=docs/benchmarks/selection-d4bc18e.jsonl; fi
  taskset -c 26 python3 scripts/bench-queries.py --suite "$suite" \
    --rjaq ./bazel-bin/rjaq --before ./out/d4bc18e --repeat 5 --seed 617 --check-report "$log"
done
python3 tests/stream_scale.py ./bazel-bin/rjaq --mib 32
python3 tests/planner.py ./bazel-bin/rjaq
```

## 固定对象路径

[#41 的改动](https://github.com/Constantine3/rjaq/issues/41)使读取器在通过管道或括号查找 `usage.total` 时，
可以跳过 32 MiB 的 `usage.prompt` 字符串。先前的构建对管道写法保留整个 `usage`，对带括号的写法保留整条记录。
现在这两种写法和 `.usage.total` 一样只读取两个键。读取器执行原始过滤器前仍会校验整条记录。
四个过滤器都输出 `314` 和一个换行符，退出码为 0，标准错误为空。

这项优化适用于使用必选字面字符串键的普通 JSON 输入。带引号的名称可以包含点号。
在当时的修订版中，可选查找、数组下标、计算得到的键和备选表达式都保留原有执行计划。

两个从源码构建的程序都报告 `rjaq 0.14.0`。父提交是
[`de9f908`](https://github.com/Constantine3/rjaq/commit/de9f90830a6b47be2c4b3f239c83c7dfbfadd7a5)。
[查询样本](../benchmarks/equivalent-path-de9f908.jsonl)和[通用对照](../benchmarks/general-path-de9f908.jsonl)用可执行文件的 SHA-256 标识各构建。
两个程序都在 Linux x86-64 主机（AMD EPYC 9K65）的 CPU 26 上运行，使用 Python 3.15.3 和 GNU time 1.9。
每个构建和过滤器组合预热一次，再交错运行五轮。
单元格分别列出**实际耗时（ms）和峰值 RSS（MiB）**的中位数，以斜杠分隔。
最后一列将改动后各过滤器的耗时与改动后 `.usage.total` 的耗时比较。

| 过滤器 | `de9f908` | 加入 #41 后 | 耗时变化 | 相对直接查询的耗时倍数 |
|---|---:|---:|---:|---:|
| `.usage.total` | 11.910 / 2.305 | 11.863 / 2.305 | -0.39% | 1.000× |
| `.usage \| .total` | 21.780 / 34.555 | 11.780 / 2.305 | -45.91% | 0.993× |
| `(.usage).total` | 21.631 / 34.555 | 12.011 / 2.305 | -44.47% | 1.013× |
| `.usage["total"]` | 11.962 / 2.305 | 11.548 / 2.305 | -3.46% | 0.973× |

两个优化后的过滤器都节省了 32.250 MiB 峰值 RSS，耗时均在 16.83 ms 的上限以内（直接查询耗时中位数的 1.25 倍再加 2 ms）。
两个构建还都通过了 [1 GiB 流式测试套件](../../tests/stream_scale.py)。

<details>
<summary>通用对照、归约与分组计数</summary>

前六行是通用对照。没有用例的耗时增幅同时超过 10% 和 2 ms，也没有用例的峰值 RSS 增加超过 2 MiB。
两个套件中耗时增幅最大的是 `group_by(.call_id) | . | length`，为 5.14%。这些数据均为本机测量结果。

| 用例 | `de9f908` | 加入 #41 后 | 耗时变化 |
|---|---:|---:|---:|
| `copy` | 180.473 / 2.305 | 177.177 / 2.305 | -1.83% |
| `dynamic` | 220.447 / 2.305 | 221.334 / 2.305 | +0.40% |
| `update` | 249.538 / 2.305 | 245.090 / 2.305 | -1.78% |
| `sort` | 89.859 / 84.695 | 90.245 / 84.691 | +0.43% |
| `input` | 97.468 / 2.305 | 89.371 / 2.305 | -8.31% |
| `int` | 13.610 / 2.305 | 13.928 / 2.305 | +2.34% |
| `fold.map` | 11.252 / 2.340 | 11.241 / 2.340 | -0.10% |
| `fold.parenthesized` | 14.224 / 26.605 | 14.385 / 26.602 | +1.13% |
| `fold.identity` | 14.285 / 26.609 | 14.449 / 26.605 | +1.15% |
| `fold.collect` | 11.339 / 2.340 | 11.197 / 2.340 | -1.25% |
| `group.count` | 40.807 / 6.090 | 41.166 / 6.090 | +0.88% |
| `group.identity` | 103.406 / 93.664 | 108.726 / 93.660 | +5.14% |
| `group.tail` | 109.002 / 93.664 | 111.060 / 93.660 | +1.89% |
| `group.quoted` | 41.622 / 6.090 | 41.499 / 6.090 | -0.30% |
| `group.key-identity` | 251.342 / 117.418 | 247.121 / 117.414 | -1.68% |
| `group.ordinary` | 109.386 / 93.520 | 107.370 / 93.516 | -1.84% |

</details>

要复现对比，先将父提交构建出的可执行文件另存到 `$BEFORE`，再构建更新后的源码。
两个构建使用同一颗可用的逻辑 CPU。[运行脚本](../../scripts/bench-queries.py)每次都会检查标准输出、标准错误和退出码，包括预热。

```sh
BEFORE=./out/issue-41/rjaq-de9f908
for suite in general equivalent; do
  taskset -c 26 python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 > "$suite.jsonl" || exit 1
  python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 --check-report "$suite.jsonl" || exit 1
done
```

## 用 map 读取已物化数组的字面字段

[Issue #54](https://github.com/Constantine3/rjaq/issues/54) 在含 20,000 个对象的已物化数组上，
比较 `map({f0:.x.y,...})` 和 `map({f0:.x["y"],...})`。每行都含有一个嵌套的整数，值为行号对 97 取模的结果。
投影套件通过管道捕获完整的紧凑输出，再与 Python 生成的 JSON 输出逐字节比较。
在所有列数下，同一个有序字段布局现在可同时处理两种写法。输入路径必须只含必选的字面字符串步骤。
可选步骤、计算得到的键，以及可能因目标不是对象而失败的查找都采用普通求值。

环境为 Linux x86-64、AMD EPYC 9K65、GNU time 1.9 和 Python 3.15.3。先使用逻辑 CPU 26，再使用 16。
每个用例在每个程序上预热一次，再用种子 617 打乱顺序运行 7 轮。
单元格给出**耗时（ms）和峰值 RSS（MiB）**的中位数，以斜杠分隔。耗时包括进程启动。
每次运行都用 Python 参考实现核对完整标准输出，并确认标准错误为空、退出码为 0。
百分比按表中显示的中位数计算。两个从源码构建的程序都报告 `rjaq 0.14.0`。

| 源码 | 可执行文件 SHA-256 |
|---|---|
| [`24f93b4`](https://github.com/Constantine3/rjaq/commit/24f93b4b58fa9d948035144014f1506ae7ee7536) | `b192741b313355e903a17e306549b3a70f115d2cefe19d9c08da5ccf336ef9f0` |
| [`7725dbc`](https://github.com/Constantine3/rjaq/commit/7725dbc09fb24832a67ddd478cb83ccdd4fd4f23) | `a44e91d8bac84a81e389f4590fb5184c50d97d632d25c6338f5718664cfe2450` |

第一批在 16 列时超过了 1.5× 的耗时上限。第 4 轮后，点号写法的样本耗时从 27–30 ms 跳至 47–49 ms。
方括号写法比它早一轮出现跃升。检查时，该核心上的两颗逻辑 CPU 都很忙。
我们在 CPU 16 上使用相同的程序和种子，将两个套件都重跑了两次。下表包含全部批次，首次超限也在其中。

| 批次 | CPU | 16 列 | 32 列 | 33 列 | 64 列 |
|---|---:|---:|---:|---:|---:|
| 1 | 26 | 1.582 / 1.000 | 1.029 / 0.999 | 0.989 / 0.998 | 0.996 / 0.999 |
| 2 | 16 | 1.003 / 1.000 | 0.986 / 0.999 | 1.014 / 1.000 | 0.997 / 0.999 |
| 3 | 16 | 0.984 / 1.000 | 1.003 / 0.999 | 0.998 / 1.000 | 0.997 / 1.001 |

上表列出改动后方括号写法相对于点号写法的倍数，分别对应**耗时和峰值 RSS**，以斜杠分隔。
两次复测中的最高倍数经舍入后分别为 1.014 和 1.001。点号写法的耗时全部下降，峰值 RSS 增幅最多为 0.16%。
复制、动态查找和更新这三项通用对照在每一批的峰值都增加了 0.289 MiB（13.99%）。
通用套件中耗时增幅最大的是第 2 批的整数加法，达 4.73%。

### 第 1 批投影

| 用例 | `24f93b4` | `7725dbc` | 耗时变化 | RSS 变化 |
|---|---:|---:|---:|---:|
| `columns16.dot` | 53.800 / 40.898 | 29.429 / 40.961 | -45.30% | +0.15% |
| `columns16.bracket` | 215.293 / 58.273 | 46.545 / 40.961 | -78.38% | -29.71% |
| `columns32.dot` | 104.292 / 67.699 | 45.178 / 67.762 | -56.68% | +0.09% |
| `columns32.bracket` | 483.055 / 100.930 | 46.499 / 67.699 | -90.37% | -32.92% |
| `columns33.dot` | 172.080 / 143.766 | 76.652 / 71.734 | -55.46% | -50.10% |
| `columns33.bracket` | 537.245 / 143.184 | 75.836 / 71.586 | -85.88% | -50.00% |
| `columns64.dot` | 291.326 / 213.207 | 126.521 / 116.918 | -56.57% | -45.16% |
| `columns64.bracket` | 1849.038 / 283.309 | 125.996 / 116.855 | -93.19% | -58.75% |
| `copy` | 298.896 / 2.066 | 294.555 / 2.355 | -1.45% | +13.99% |
| `dynamic` | 332.202 / 2.066 | 327.989 / 2.355 | -1.27% | +13.99% |
| `update` | 389.679 / 2.066 | 387.906 / 2.355 | -0.45% | +13.99% |
| `sort` | 172.554 / 84.703 | 172.142 / 84.707 | -0.24% | +0.00% |
| `input` | 194.137 / 2.316 | 185.687 / 2.320 | -4.35% | +0.17% |
| `int` | 24.622 / 2.316 | 24.298 / 2.320 | -1.32% | +0.17% |

[投影用例](../benchmarks/projections-columns-24f93b4.jsonl)和[通用对照](../benchmarks/general-columns-24f93b4.jsonl)中保存了原始样本及输出哈希。

### 第 2 批投影

| 用例 | `24f93b4` | `7725dbc` | 耗时变化 | RSS 变化 |
|---|---:|---:|---:|---:|
| `columns16.dot` | 34.586 / 40.895 | 29.835 / 40.957 | -13.74% | +0.15% |
| `columns16.bracket` | 223.538 / 58.273 | 29.938 / 40.957 | -86.61% | -29.72% |
| `columns32.dot` | 61.448 / 67.695 | 45.512 / 67.758 | -25.93% | +0.09% |
| `columns32.bracket` | 535.050 / 100.930 | 44.875 / 67.699 | -91.61% | -32.92% |
| `columns33.dot` | 182.176 / 143.766 | 46.142 / 71.582 | -74.67% | -50.21% |
| `columns33.bracket` | 569.131 / 143.184 | 46.808 / 71.582 | -91.78% | -50.01% |
| `columns64.dot` | 291.346 / 213.207 | 75.372 / 116.918 | -74.13% | -45.16% |
| `columns64.bracket` | 1597.454 / 282.598 | 75.141 / 116.855 | -95.30% | -58.65% |
| `copy` | 185.753 / 2.066 | 182.661 / 2.355 | -1.66% | +13.99% |
| `dynamic` | 224.537 / 2.066 | 219.884 / 2.355 | -2.07% | +13.99% |
| `update` | 254.417 / 2.066 | 251.510 / 2.355 | -1.14% | +13.99% |
| `sort` | 90.897 / 84.703 | 90.956 / 84.707 | +0.06% | +0.00% |
| `input` | 97.347 / 2.316 | 88.165 / 2.320 | -9.43% | +0.17% |
| `int` | 13.877 / 2.316 | 14.534 / 2.320 | +4.73% | +0.17% |

[投影用例](../benchmarks/projections-columns-2-24f93b4.jsonl)和[通用对照](../benchmarks/general-columns-2-24f93b4.jsonl)中保存了原始样本及输出哈希。

### 第 3 批投影

| 用例 | `24f93b4` | `7725dbc` | 耗时变化 | RSS 变化 |
|---|---:|---:|---:|---:|
| `columns16.dot` | 33.092 / 40.895 | 29.626 / 40.961 | -10.47% | +0.16% |
| `columns16.bracket` | 218.584 / 58.273 | 29.145 / 40.961 | -86.67% | -29.71% |
| `columns32.dot` | 62.395 / 67.695 | 45.147 / 67.758 | -27.64% | +0.09% |
| `columns32.bracket` | 493.660 / 101.879 | 45.268 / 67.703 | -90.83% | -33.55% |
| `columns33.dot` | 172.299 / 143.762 | 46.838 / 71.582 | -72.82% | -50.21% |
| `columns33.bracket` | 546.472 / 143.184 | 46.760 / 71.582 | -91.44% | -50.01% |
| `columns64.dot` | 293.364 / 213.242 | 74.299 / 116.922 | -74.67% | -45.17% |
| `columns64.bracket` | 1522.095 / 282.602 | 74.110 / 117.008 | -95.13% | -58.60% |
| `copy` | 184.599 / 2.066 | 182.693 / 2.355 | -1.03% | +13.99% |
| `dynamic` | 224.350 / 2.066 | 218.995 / 2.355 | -2.39% | +13.99% |
| `update` | 255.475 / 2.066 | 250.570 / 2.355 | -1.92% | +13.99% |
| `sort` | 91.545 / 84.703 | 91.551 / 84.707 | +0.01% | +0.00% |
| `input` | 95.958 / 2.316 | 88.302 / 2.320 | -7.98% | +0.17% |
| `int` | 14.174 / 2.316 | 14.113 / 2.320 | -0.43% | +0.17% |

[投影用例](../benchmarks/projections-columns-3-24f93b4.jsonl)和[通用对照](../benchmarks/general-columns-3-24f93b4.jsonl)中保存了原始样本及输出哈希。

### 复现列测量

将先前的程序保存为 `./out/24f93b4`，使用 `bazel build //:rjaq` 构建第二个修订版，再从仓库根目录运行。
要直接检查已提交的报告，跳过计时命令，将 `docs/benchmarks/$suite-columns-3-24f93b4.jsonl` 传给 `--check-report`。

```sh
for suite in projections general
do
  set -- --suite "$suite" --rjaq ./bazel-bin/rjaq --before ./out/24f93b4 --repeat 7 --seed 617
  taskset -c 16 python3 scripts/bench-queries.py "$@" > "out/$suite.jsonl" || exit 1
  python3 scripts/bench-queries.py "$@" --check-report "out/$suite.jsonl" || exit 1
done
```

对较早的批次请使用各自对应的文件名，第 1 批请用 CPU 26。
已有的通用套件和不同写法对照套件仍沿用各自原来的用例清单。
