# 规划、汇总与内存

[English](planning-and-memory.md) | 简体中文

[历史基准](../ai-benchmarks.zh-CN.md)

## 输入规划器集成

[#44 的集成检查](https://github.com/Constantine3/rjaq/issues/44)在同一个构建上验证了三项优化。
第 2、4、5 批中，全部 13 个目标过滤器都同时满足耗时和内存上限。两种分组计数写法各有一批的耗时中位数超过上限，
随后各自的两次复核均通过。读取全部输入的对照仍占用 93.520 MiB。

两个从源码构建的程序都报告 `rjaq 0.14.0`。基线构建取自引入规划器之前，候选构建包含[全部九项改动](../ai-benchmarks.zh-CN.md#检查范围)。

| 源码 | 可执行文件 SHA-256 |
|---|---|
| 改动前，[`9c8e41a`](https://github.com/Constantine3/rjaq/commit/9c8e41a7e518b764bda4921153aac8eb29c0137e) | `1508de1a60092027088dd39ee565ded7d269c0c88de0fa30239db7e78bfc423c` |
| 候选构建，[`9c9ff4b`](https://github.com/Constantine3/rjaq/commit/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b) | `c5a76c7a068cb8b36672fdb04fa42483e91f158e55f18339a15718069d6c5e59` |

### 同一构建的结果

以下各表取最后一批完整结果。每个过滤器在每个构建上各预热一次，再交错运行五轮。
单元格分别给出**实际耗时（ms）和峰值 RSS（MiB）**的中位数，以斜杠分隔。
耗时变化比较两个构建。倍数为候选构建在该过滤器上的耗时除以它在同组第一个过滤器上的耗时。
每次运行的标准输出都符合预期，包括末尾的换行符，标准错误均为空，退出码均为 0。

| 过滤器 ID | `9c8e41a` | `9c9ff4b` | 耗时变化 | 倍数 |
|---|---:|---:|---:|---:|
| `path.direct` | 11.693 / 2.328 | 11.194 / 2.059 | -4.27% | 1.000× |
| `path.pipe` | 21.352 / 34.578 | 11.531 / 2.059 | -46.00% | 1.030× |
| `path.parenthesized` | 20.990 / 34.578 | 11.578 / 2.059 | -44.84% | 1.034× |
| `path.quoted` | 11.492 / 2.328 | 11.394 / 2.059 | -0.85% | 1.018× |
| `fold.map` | 10.873 / 2.328 | 10.994 / 2.344 | +1.11% | 1.000× |
| `fold.parenthesized` | 13.935 / 26.633 | 11.178 / 2.344 | -19.78% | 1.017× |
| `fold.identity` | 14.389 / 26.602 | 11.286 / 2.344 | -21.57% | 1.027× |
| `fold.collect` | 11.032 / 2.328 | 11.238 / 2.344 | +1.86% | 1.022× |
| `group.count` | 41.863 / 6.078 | 40.866 / 6.094 | -2.38% | 1.000× |
| `group.identity` | 112.074 / 93.652 | 40.736 / 6.094 | -63.65% | 0.997× |
| `group.tail` | 111.078 / 93.652 | 41.567 / 6.094 | -62.58% | 1.017× |
| `group.quoted` | 41.209 / 6.078 | 40.649 / 6.094 | -1.36% | 0.995× |
| `group.key-identity` | 254.132 / 117.406 | 40.870 / 6.094 | -83.92% | 1.000× |
| `group.ordinary` | 109.870 / 93.512 | 112.412 / 93.520 | +2.31% | 2.751× |

- [对象路径](../ai-benchmarks.zh-CN.md#固定对象路径)越过 32 MiB 的提示词后返回 `314`。两种新增写法最多用时 11.578 ms，上限为 15.993 ms。
- [数组归约](../ai-benchmarks.zh-CN.md#流式执行-map-和-add)对 16,384 行数据返回 `16384`。两种新增写法最多用时 11.286 ms，上限为 15.742 ms。
- [去重计数](../ai-benchmarks.zh-CN.md#统计不同分组数)对 200,000 行数据返回 `100000`。三种新增写法最多用时 41.567 ms，上限为 55.126 ms。
  `group.ordinary` 用函数包装表达式，强制走普通求值器，故不计入目标过滤器。

对象路径和归约的耗时上限为候选构建参照耗时中位数的 1.25 倍再加 2 ms，计数则取 1.30 倍再加 2 ms。
五个批次中，候选构建在各类查询上的峰值内存中位数保持一致。路径为 2.059 MiB，归约为 2.344 MiB，
索引计数为 6.094 MiB，均低于各自的 8、8、12 MiB 上限。

| 通用对照 | `9c8e41a` | `9c9ff4b` | 耗时变化 |
|---|---:|---:|---:|
| `copy` | 178.462 / 2.328 | 181.984 / 2.059 | +1.97% |
| `dynamic` | 222.118 / 2.328 | 221.060 / 2.059 | -0.48% |
| `update` | 244.860 / 2.328 | 248.854 / 2.059 | +1.63% |
| `sort` | 91.776 / 84.688 | 91.852 / 84.695 | +0.08% |
| `input` | 93.202 / 2.293 | 92.820 / 2.309 | -0.41% |
| `int` | 13.879 / 2.293 | 13.746 / 2.309 | -0.95% |

### 复核与原始样本

第 1 批的 `group.identity` 超过耗时上限后，我们将两个套件都重跑了两次。
第 3 批的 `group.tail` 超过上限后，又将两者各重跑两次。下表按批次列出结果。
粗体耗时超出了按当批 `group.count` 未舍入中位数计算的上限。每对报告共有 40 行，含 200 个计时样本。

| 批次 | 原始样本 | 参照耗时（ms） | 耗时上限（ms） | `group.identity`（ms） | `group.tail`（ms） | 通用对照最大耗时增幅 |
|---|---|---:|---:|---:|---:|---:|
| 1 | [通用对照](../benchmarks/general-planner-9c9ff4b-1.jsonl) · [等价查询](../benchmarks/equivalent-planner-9c9ff4b-1.jsonl) | 43.672 | 58.774 | **62.099** | 42.920 | `dynamic` +1.06% |
| 2 | [通用对照](../benchmarks/general-planner-9c9ff4b-2.jsonl) · [等价查询](../benchmarks/equivalent-planner-9c9ff4b-2.jsonl) | 45.290 | 60.877 | 45.195 | 43.879 | `copy` +2.75% |
| 3 | [通用对照](../benchmarks/general-planner-9c9ff4b-3.jsonl) · [等价查询](../benchmarks/equivalent-planner-9c9ff4b-3.jsonl) | 42.202 | 56.862 | 41.201 | **57.625** | `copy` +3.18% |
| 4 | [通用对照](../benchmarks/general-planner-9c9ff4b-4.jsonl) · [等价查询](../benchmarks/equivalent-planner-9c9ff4b-4.jsonl) | 41.327 | 55.725 | 40.919 | 41.235 | `update` +1.62% |
| 5 | [通用对照](../benchmarks/general-planner-9c9ff4b-5.jsonl) · [等价查询](../benchmarks/equivalent-planner-9c9ff4b-5.jsonl) | 40.866 | 55.126 | 40.736 | 41.567 | `copy` +1.97% |

所有批次的通用对照中，都没有用例同时满足耗时增幅超过 10% 且增加超过 2 ms，也没有用例的峰值 RSS 增加超过 2 MiB。
耗时的最大增幅为 3.18%，峰值 RSS 最多增加 0.016 MiB。测量结果仅反映本机表现。
即使绑定 CPU，仍可能遇到资源争用和时钟频率波动。

### 检查范围

两个程序分别与普通求值器比较，都通过了 [2,206 项规划器对照检查](../../tests/planner.py)，其中 94 项另有独立指定的预期答案。
在两个构建上回放同一组 2,206 条命令，标准输出和标准错误也都逐字节一致，每条命令的退出码都相同。

- 请求的字段之后出现非法转义，仍会导致整条记录无效。此前有效记录的输出会保留。
- 启用 `-e` 时，[四种数组归约写法](../ai-benchmarks.zh-CN.md#错误顺序与回退)遇到空数组都返回 `null`，退出码为 1。
  即使加法先失败，后续的字段查找错误仍优先报告。
- 输入含两个不同的 ID 时，[分组限制检查](../ai-benchmarks.zh-CN.md#显式分组限制)确认，文本和 JSON 诊断下直接计数的退出码均保持为 0 和 5，
  三种含恒等过滤器的写法则都保留了用法错误的退出码 2。

候选构建通过了 238 项原生测试，涵盖输入模式与限制的全部 128 种组合。
此外还通过了 42 个差分用例、1,027 项流式对照、15 项智能体 CLI 测试、380 项溢写检查及格式对照。
[流式规模测试套件](../../tests/stream_scale.py)通过了 1 GiB 输入测试。
可执行文件和原生测试程序均与各自的 Rattle 验证产物逐字节相同。

Rattle 校验尝试使用某个读取器所需的充要**模式条件**，以及限制不匹配时的处理优先级。
我们在独立源码副本中分别做了两处改动。移除 `!self.null_input` 导致 `events_require` 失败，
加入 `!self.seq` 导致 `events_accept` 失败。两次都保留原始合约，均在定理验证步骤失败。
过滤器识别与输出等价性另行测试。详见[指南](../guide.zh-CN.md#已验证的合约示例)。

<details>
<summary>实测构建包含的全部九项改动</summary>

| Issue | 已合入的 PR | `9c9ff4b` 中的实现 |
|---|---|---|
| [#35](https://github.com/Constantine3/rjaq/issues/35) | [#48](https://github.com/Constantine3/rjaq/pull/48) | [六条各自有独立预期输出的通用查询](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/scripts/bench-queries.py#L37-L65) |
| [#36](https://github.com/Constantine3/rjaq/issues/36) | [#49](https://github.com/Constantine3/rjaq/pull/49) | [含全量输入对照在内的十四种写法](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/scripts/bench-queries.py#L67-L108) |
| [#37](https://github.com/Constantine3/rjaq/issues/37) | [#52](https://github.com/Constantine3/rjaq/pull/52) | [读取输入前为每个文件选择一次读取器](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner.rt#L30-L84) |
| [#38](https://github.com/Constantine3/rjaq/issues/38) | [#58](https://github.com/Constantine3/rjaq/pull/58) | [模式适用条件与不匹配限制的处理优先级](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner/mode.rt) |
| [#39](https://github.com/Constantine3/rjaq/issues/39) | [#59](https://github.com/Constantine3/rjaq/pull/59) | [按计划执行与整条记录读取器的对比](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner/tests/reference.rt) |
| [#40](https://github.com/Constantine3/rjaq/issues/40) | [#60](https://github.com/Constantine3/rjaq/pull/60) | [执行阶段、分组和路径步骤的只读视图](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner/view.rt) |
| [#41](https://github.com/Constantine3/rjaq/issues/41) | [#61](https://github.com/Constantine3/rjaq/pull/61) | [跨管道和括号识别完整对象路径](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/planner.rt#L90-L112) |
| [#42](https://github.com/Constantine3/rjaq/issues/42) | [#68](https://github.com/Constantine3/rjaq/pull/68) | [前缀带括号或含恒等过滤器时对 map 和 add 立即求值](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/aggregate.rt#L464-L488) |
| [#43](https://github.com/Constantine3/rjaq/issues/43) | [#67](https://github.com/Constantine3/rjaq/pull/67) | [仅用键索引统计不同分组数](https://github.com/Constantine3/rjaq/blob/9c9ff4b46cd394f0e1d44a1a1ecef300493cb99b/src/aggregate.rt#L507-L531) |

</details>

### 复现规划器对比

运行环境为 Linux x86-64（AMD EPYC 9K65），绑定 CPU 26，使用 GNU time 1.9、Python 3.15.3
和 Rattle [`3237c14`](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56)。
先[构建](../guide.zh-CN.md#构建)未经改动的基线，将可执行文件保存到 `$BEFORE`，再构建候选版本。
在候选版本的工作目录中，为两个程序选择同一颗可用的 CPU。以下命令可生成并检查一批新结果。

```sh
BEFORE=./out/issue-44/rjaq-9c8e41a
for suite in general equivalent; do
  taskset -c 26 python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 > "$suite.jsonl" || exit 1
  python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 --check-report "$suite.jsonl" || exit 1
done
```

要核对已保存的批次且不重新计时，只需将对应 JSONL 文件路径代入第二条命令并执行。
[检查器](../../scripts/bench-queries.py)要求可执行文件哈希和参数中的路径匹配，并重新计算中位数和倍数。
将这些结果与上面的限制逐一比较。

## 宽汇总对象

为解决 [#57](https://github.com/Constantine3/rjaq/issues/57)，[汇总读取器](../../src/aggregate/summary.rt)只遍历一次输入树，
将借用的执行计划放入对应的输出位置。处理到某一列时才完成该列计划的求值。靠前列的错误仍优先报告，
即使重名的输出字段本来会覆盖该值。缺少数组时仍按普通表达式求值。空数组可以得到已完成求值的结果 `null`。
最多四个槽位可内联存放。普通投影不会为归约索引分配空间。

原生测试统计了单批操作中每个归约的一次登记和一次查找，反向登记时也一样。
列数为 128 和 2,048 时分别访问 256 和 4,096 次。原来每次从头查找的做法在较大的列数下需要比较 2,098,176 次。

环境为 Linux x86-64、AMD EPYC 9K65、逻辑 CPU 26、GNU time 1.9 和 Python 3.15.3。
每个用例在每个程序上预热一次，再用种子 617 打乱顺序运行 7 轮。单元格给出**耗时（ms）和峰值 RSS（MiB）**的中位数，
以斜杠分隔。耗时包含进程启动。每次运行都用 Python 参考实现核对完整标准输出，并确认标准错误为空、退出码为 0。
百分比依据表中显示的中位数计算。两个从源码构建的程序都报告 `rjaq 0.14.0`。

| 源码 | 可执行文件 SHA-256 |
|---|---|
| [`24f93b4`](https://github.com/Constantine3/rjaq/commit/24f93b4b58fa9d948035144014f1506ae7ee7536) | `b192741b313355e903a17e306549b3a70f115d2cefe19d9c08da5ccf336ef9f0` |
| [`357d112`](https://github.com/Constantine3/rjaq/commit/357d11259512148725e5f4fcb364d6168b95afc2) | `89be3039bf8c2e4ee86fadccc333247298343b8487499531a97db6e860781e12` |

每条查询都构造一个固定结构的对象，键从 `f0` 依次排到最后一列。输入为 256 份 `{"x":[1,2],"n":2}` 时，
`(.x|length)` 和 `.n` 在每一列都写入 2。输入为 256 份 `{"x":[],"n":null}` 时，
不同归约用例的第 I 列用 `(.x|map(.kI)|add)` 写入 `null`。
全部 15 份完整输出都与独立生成的预期 JSON 字节串相同。

| 列数和用例 | `24f93b4` | `357d112` | 耗时变化 | RSS 变化 |
|---|---:|---:|---:|---:|
| 128 · 重复归约（repeated） | 7.709 / 2.602 | 5.955 / 2.602 | -22.75% | 0.00% |
| 128 · 普通字段（plain） | 7.531 / 2.066 | 7.423 / 2.066 | -1.43% | 0.00% |
| 128 · 不同归约（distinct） | 7.630 / 2.852 | 5.857 / 2.852 | -23.24% | 0.00% |
| 256 · 重复归约（repeated） | 18.349 / 3.102 | 10.679 / 3.102 | -41.80% | 0.00% |
| 256 · 普通字段（plain） | 13.548 / 2.316 | 13.433 / 2.316 | -0.85% | 0.00% |
| 256 · 不同归约（distinct） | 17.657 / 3.352 | 10.616 / 3.352 | -39.88% | 0.00% |
| 512 · 重复归约（repeated） | 37.796 / 3.602 | 20.067 / 3.602 | -46.91% | 0.00% |
| 512 · 普通字段（plain） | 25.082 / 2.566 | 25.253 / 2.566 | +0.68% | 0.00% |
| 512 · 不同归约（distinct） | 38.027 / 4.102 | 20.202 / 4.102 | -46.87% | 0.00% |
| 1024 · 重复归约（repeated） | 119.578 / 4.602 | 40.170 / 4.602 | -66.41% | 0.00% |
| 1024 · 普通字段（plain） | 49.012 / 3.066 | 49.416 / 3.066 | +0.82% | 0.00% |
| 1024 · 不同归约（distinct） | 116.182 / 5.602 | 40.144 / 5.602 | -65.45% | 0.00% |
| 2048 · 重复归约（repeated） | 381.896 / 6.602 | 85.598 / 6.602 | -77.59% | 0.00% |
| 2048 · 普通字段（plain） | 100.101 / 4.066 | 101.716 / 4.066 | +1.61% | 0.00% |
| 2048 · 不同归约（distinct） | 379.628 / 10.039 | 85.017 / 10.039 | -77.61% | 0.00% |

在 2,048 列时，重复归约和不同归约的耗时分别为改动前的 22.41% 和 22.39%。
从 1,024 列加倍后，耗时分别变为原来的 2.13 倍和 2.12 倍。
在所有测试宽度下，改动前后的 RSS 中位数均相同。普通字段在最宽时耗时增幅最大，达 1.61%。
通用对照中排序的耗时增幅最大，为 0.52%。

| 通用对照 | `24f93b4` | `357d112` | 耗时变化 | RSS 变化 |
|---|---:|---:|---:|---:|
| `copy` | 180.169 / 2.066 | 180.563 / 2.066 | +0.22% | 0.00% |
| `dynamic` | 221.137 / 2.066 | 217.501 / 2.066 | -1.64% | 0.00% |
| `update` | 247.695 / 2.066 | 246.409 / 2.066 | -0.52% | 0.00% |
| `sort` | 90.791 / 84.703 | 91.264 / 84.703 | +0.52% | 0.00% |
| `input` | 95.520 / 2.316 | 93.696 / 2.316 | -1.91% | 0.00% |
| `int` | 14.394 / 2.316 | 13.970 / 2.316 | -2.95% | 0.00% |

[汇总用例](../benchmarks/summary-slots-24f93b4.jsonl)和[通用对照](../benchmarks/general-slots-24f93b4.jsonl)中保存了原始样本及输出哈希。

将改动前的可执行文件保存为 `./out/24f93b4`，用 `bazel build //:rjaq` 构建第二个修订版，再从仓库根目录运行。
要直接检查已提交的报告，跳过计时命令，将 `docs/benchmarks/$suite-slots-24f93b4.jsonl` 传给 `--check-report`。

```sh
for suite in summary general
do
  set -- --suite "$suite" --rjaq ./bazel-bin/rjaq --before ./out/24f93b4 --repeat 7 --seed 617
  taskset -c 26 python3 scripts/bench-queries.py "$@" > "out/$suite.jsonl" || exit 1
  python3 scripts/bench-queries.py "$@" --check-report "out/$suite.jsonl" || exit 1
done
```

## 流式执行 map 和 add

[#42 的改动](https://github.com/Constantine3/rjaq/issues/42)让 `(.rows | map(.n)) | add` 和 `.rows | map(.n) | . | add`
能逐项读取数组。下表第一行原本就采用这条执行路径，最后一行使用已有的数组收集规则。
共 16,384 项，每项都包含 `"n":1` 和一个 1 KiB 的 `name` 字符串。
每次运行都输出 `16384` 和一个换行符，退出码为 0，标准错误为空。

两个从源码构建的程序都报告 `rjaq 0.14.0`。父提交为
[`547b82e`](https://github.com/Constantine3/rjaq/commit/547b82ef1420d5d6bb76c227e32c6746b2c93e75)。
[等价查询](../benchmarks/equivalent-map-add-547b82e.jsonl)和[通用对照](../benchmarks/general-map-add-547b82e.jsonl)用 SHA-256 标识可执行文件。
两次构建所得的程序都在 Linux x86-64（AMD EPYC 9K65）的 CPU 26 上运行，使用 Python 3.15.3 和 GNU time 1.9。
每个过滤器在每个构建上都预热一次，再用种子 617 交错运行五轮。

单元格分别列出**实际耗时（ms）和峰值 RSS（MiB）**的中位数，以斜杠分隔。
最后一列是改动后各过滤器的耗时除以改动后第一个过滤器的耗时。

| 过滤器 | `547b82e` | 加入 #42 后 | 耗时变化 | 相对首行的耗时倍数 |
|---|---:|---:|---:|---:|
| `.rows \| map(.n) \| add` | 11.133 / 2.344 | 10.999 / 2.344 | -1.20% | 1.000× |
| `(.rows \| map(.n)) \| add` | 13.969 / 26.609 | 11.149 / 2.344 | -20.19% | 1.014× |
| `.rows \| map(.n) \| . \| add` | 14.099 / 26.613 | 11.109 / 2.344 | -21.21% | 1.010× |
| `[.rows[].n] \| add` | 11.212 / 2.344 | 11.151 / 2.344 | -0.54% | 1.014× |

两个新增用例都低于 15.75 ms 的耗时上限（第一行耗时的 1.25 倍再加 2 ms）。
四个过滤器的峰值内存均低于 8 MiB。另一次检查将每个 `name` 扩大为 64 KiB（合计 1 GiB），并将地址空间限制为 320 MiB。
更新后的构建对每个过滤器都给出相同答案，峰值 RSS 均为 2.34 MiB。

### 错误顺序与回退

两种新增写法要求输入为普通 JSON 记录，数组路径固定，内置 `map` 的参数为单个必选字段路径，
且使用无参数的内置 `add`。目标缺失或类型不是数组时，规划器保留原始过滤器。
用户定义的函数、会产生多个结果或读取 `input` 的映射表达式仍按原有路径执行。

对于有效记录，后续字段查找的错误仍可能比先前发生的加法错误优先报告。
要复现该情形和空数组的处理结果，请带上 `-e`，分别执行以下命令。

```sh
printf '%s\n' '{"rows":[]}' | ./bazel-bin/rjaq -ce '(.rows | map(.n)) | add'
printf '%s\n' '{"rows":[{"n":1},{"n":"s"},false]}' | ./bazel-bin/rjaq -ce '.rows | map(.n) | . | add'
```

四个过滤器遇到空数组都输出 `null`，退出码为 1。第二份输入会报 `Error: cannot index false with "n"`，
标准输出为空，退出码为 5。[CLI 测试](../../tests/planner.py)还检查了以零为初始值的 `reduce .rows[].n as $n (0; . + $n)`。
这条表达式对第一份输入输出 `0`，对第二份输入报 `Error: cannot calculate 1 + "s"`。
记录中任何位置的 JSON 格式错误都优先于这两种求值错误。

<details>
<summary>通用对照、对象路径与不同分组数统计</summary>

前六行是通用对照。没有用例的耗时增幅同时超过 10% 和 2 ms，也没有用例的峰值 RSS 增加超过 2 MiB。
这些对照中 `int` 的相对耗时增幅最大，达 1.03%。合看两个套件，`group.count` 的增幅最大，达 4.03%。
普通分组对照仍读取整条记录。这些结果均在本机测得。

| 用例 | `547b82e` | 加入 #42 后 | 耗时变化 |
|---|---:|---:|---:|
| `copy` | 182.453 / 2.309 | 181.996 / 2.059 | -0.25% |
| `dynamic` | 221.378 / 2.309 | 223.552 / 2.059 | +0.98% |
| `update` | 246.825 / 2.309 | 249.184 / 2.059 | +0.96% |
| `sort` | 93.522 / 84.699 | 92.185 / 84.695 | -1.43% |
| `input` | 94.295 / 2.309 | 92.531 / 2.309 | -1.87% |
| `int` | 13.540 / 2.309 | 13.679 / 2.309 | +1.03% |
| `path.direct` | 11.688 / 2.309 | 11.507 / 2.059 | -1.55% |
| `path.pipe` | 11.616 / 2.309 | 11.341 / 2.059 | -2.37% |
| `path.parenthesized` | 11.639 / 2.309 | 11.403 / 2.059 | -2.03% |
| `path.quoted` | 11.677 / 2.309 | 11.381 / 2.059 | -2.53% |
| `group.count` | 39.971 / 6.094 | 41.582 / 6.094 | +4.03% |
| `group.identity` | 39.895 / 6.094 | 40.483 / 6.094 | +1.47% |
| `group.tail` | 39.413 / 6.094 | 39.914 / 6.094 | +1.27% |
| `group.quoted` | 39.735 / 6.094 | 40.448 / 6.094 | +1.79% |
| `group.key-identity` | 39.980 / 6.094 | 39.813 / 6.094 | -0.42% |
| `group.ordinary` | 109.258 / 93.523 | 107.137 / 93.520 | -1.94% |

</details>

要复现对比，先将父提交构建出的程序保存在 `$BEFORE`，再构建更新后的源码。两个程序应使用同一颗可用的 CPU。
[运行脚本](../../scripts/bench-queries.py)每次都会检查完整的标准输出、标准错误和退出码，包括预热。

```sh
BEFORE=./out/issue-42/rjaq-547b82e
for suite in general equivalent; do
  taskset -c 26 python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 > "$suite.jsonl" || exit 1
  python3 scripts/bench-queries.py --suite "$suite" --rjaq ./bazel-bin/rjaq \
    --before "$BEFORE" --repeat 5 --seed 617 --check-report "$suite.jsonl" || exit 1
done
```

## 单个 1 GiB 字符串

请在内存和磁盘各有数 GiB 可用空间的机器上运行这组 rjaq 0.14.0 对比。测试绑定 CPU 20，取五次运行的中位数。
输入中有一个 1 GiB 的 ASCII 字符串，后面紧跟一个用量对象。固定路径和流式路径均返回 `314`。
流式字符计数返回 `1073741824`。在此输入上，jq 1.8.2 的三条查询每次都报 `Token too long`，退出码为 5。
脚本单独记录这条诊断，失败的运行不计入性能数据。破折号表示不支持该选项。
单元格以斜杠分隔耗时（ms）和峰值 RSS（MiB）。

```sh
taskset -c 20 python3 scripts/bench-ai.py --rjaq /path/to/rjaq-0.14.0 \
  --before /path/to/rjaq-0.13.0 --jq /path/to/jq-1.8.2 \
  --jaq /path/to/jaq-3.2.0 --repeat 5 --large-prompt > large.jsonl
```

| 任务 | rjaq 0.14.0 | jq 1.8.2 | jaq 3.2.0 |
|---|---:|---:|---:|
| 按固定路径读取 token 数 | 294.67 / 2.32 | Token too long | 1488.65 / 2584.52 |
| 使用 `--stream` 读取 token 数 | 278.84 / 2.28 | Token too long | — |
| 使用 `--stream` 统计字符数 | 305.80 / 2.28 | Token too long | — |

| 任务 | rjaq 0.13.0 | rjaq 0.14.0 |
|---|---:|---:|
| 按固定路径读取 token 数 | 302.05 / 2.04 | 294.67 / 2.32 |
| 使用 `--stream` 读取 token 数 | 279.00 / 2.04 | 278.84 / 2.28 |
| 使用 `--stream` 统计字符数 | 304.55 / 2.04 | 305.80 / 2.28 |

独立的 [0.14.0 发布检查](https://github.com/Constantine3/rjaq/blob/v0.14.0/tests/stream_scale.py)
将虚拟地址空间限制为 320 MiB，运行八条查询，要求每条查询的峰值 RSS 低于 8 MiB。
在 0.14.0 上，错误扫描的峰值为 2.03 MiB，其余七条查询的峰值均为 2.28 MiB，
其中包括序列恢复和逐项重建 16,384 个数组元素。

```sh
git show v0.14.0:tests/stream_scale.py | taskset -c 20 python3 - /path/to/rjaq-0.14.0
```

## 查找时区转换时刻

2026-12-29 对比了两个开发构建，`e2ede51` → `6baae64`。
在纽约春季调快时钟前后，将 16,384 个时间戳经 `localtime` 和 `strflocaltime`
格式化，首轮耗时为 459.3 → 404.2 ms，复测为 505.2 → 445.2 ms。耗时包括进程启动和读取时区文件。
对于不存在、重复或能唯一确定的当地时间，两个构建的处理规则一致。

处理日期数组时，每个候选偏移量都要查一次表。纽约的时区文件有 237 条转换记录。
对于 `ny-6` 的四个时刻，从头扫描每次要读取 210 或 211 个时间戳，其中包括首个更晚的时间戳。
二分查找每次读取 8 个。[TZif 按时间顺序存储转换记录](https://www.rfc-editor.org/rfc/rfc9636.html#section-3.2)。
恰好在转换时刻就使用新时段的类型。首次转换前仍然使用类型零。

[构建、输入和摘要](../benchmarks/zone-lookup-e2ede51-6baae64/builds.json) · [首轮](../benchmarks/zone-lookup-e2ede51-6baae64/run1.jsonl) · [复测](../benchmarks/zone-lookup-e2ede51-6baae64/run2.jsonl)

各单元格给出改动前 → 改动后的中位数。实际耗时与 CPU 时间以 ms 计，峰值 RSS 以 KiB 计。
每个进程运行 `-c 'strflocaltime("%s %z %Z")'`，只有 `ny-pipe` 在前面加了 `localtime |`。
前六项使用 2024 年四个季度的当地日期数组，只有 `ny-8` 包含星期和年内日序。
后六项均使用纽约时区，分别覆盖相同的四个时间戳、三月调快时钟前后的几秒
（直接格式化和经管道格式化）、负时间戳，以及 2050 年四个日期的数组和时间戳。

| 用例 | 耗时 1 | CPU 1 | RSS 1 | 耗时 2 | CPU 2 | RSS 2 |
|---|---:|---:|---:|---:|---:|---:|
| `ny-6` | 336.55 → 315.01 | 212.34 → 185.86 | 2,846 → 2,848 | 403.92 → 350.82 | 257.64 → 209.53 | 2,846 → 2,844 |
| `ny-8` | 343.97 → 323.07 | 218.39 → 190.62 | 2,850 → 2,848 | 385.88 → 341.75 | 244.98 → 205.75 | 2,848 → 2,848 |
| `berlin` | 338.27 → 321.78 | 210.21 → 189.88 | 2,850 → 2,848 | 411.46 → 408.23 | 257.42 → 230.30 | 2,852 → 2,820 |
| `lord-howe` | 349.84 → 328.41 | 218.25 → 195.28 | 2,848 → 2,816 | 372.71 → 356.16 | 233.62 → 214.58 | 2,846 → 2,850 |
| `kolkata` | 334.33 → 349.34 | 205.28 → 215.30 | 2,852 → 2,850 | 367.41 → 371.21 | 226.37 → 225.72 | 2,852 → 2,848 |
| `utc` | 157.18 → 161.43 | 75.08 → 77.94 | 2,784 → 2,782 | 166.11 → 170.15 | 79.61 → 81.58 | 2,780 → 2,780 |
| `ny-epoch` | 317.97 → 319.22 | 186.39 → 183.42 | 2,782 → 2,780 | 360.70 → 346.68 | 206.61 → 199.59 | 2,780 → 2,780 |
| `ny-edge` | 298.35 → 307.56 | 174.76 → 175.29 | 2,780 → 2,780 | 375.37 → 344.08 | 202.15 → 197.22 | 2,780 → 2,780 |
| `ny-pipe` | 459.28 → 404.24 | 315.76 → 266.10 | 2,856 → 2,854 | 505.23 → 445.24 | 350.86 → 296.08 | 2,822 → 2,852 |
| `negative` | 294.15 → 294.06 | 170.85 → 169.51 | 2,780 → 2,780 | 346.51 → 349.01 | 202.80 → 192.58 | 2,716 → 2,780 |
| `future` | 346.03 → 351.94 | 209.42 → 218.94 | 2,844 → 2,846 | 376.36 → 411.30 | 233.94 → 251.73 | 2,844 → 2,786 |
| `future-epoch` | 324.20 → 323.03 | 189.79 → 189.05 | 2,780 → 2,774 | 374.56 → 361.99 | 218.03 → 211.82 | 2,718 → 2,746 |

`ny-6` 两轮的实际耗时中位数变化为 -6.4% / -13.2%。
12 个用例中，首轮有 5 个变慢，复测有 4 个变慢。增幅最大的是第 2 轮的
`future`，增加了 9.3%。
UTC 直接返回结果。这里的加尔各答用例和 2050 年日期由末次转换后的规则决定。
这三组对照都绕过了改动的循环。共享主机上的对照结果也有波动，无法把所有差异都归因于查表。
峰值 RSS 的中位数最多增加 64 KiB。528 次运行中，GNU time 记录的输入和输出块数均为零。

**输出检查**

计时用例使用 Python `zoneinfo` 读取同一份 TZif 文件。对每个能唯一确定的时刻，
用原始时间戳和对应的当地偏移量、时区缩写构造预期字符串。
输出与预期逐字节相同，标准错误为空，退出码为零。

[边界检查](../benchmarks/zone-lookup-e2ede51-6baae64/boundaries.json)对比了两个构建在 315 个时区的表现。
用文件中列出的时区名，读取 TZif 的完整精度转换表。对 23,472 个转换时刻分别测试前一秒、
该秒和后一秒，每个时区再测试时间戳 `0` 和 `2524608000`。
记录的查询覆盖直接格式化和两种长度的当地日期数组。两个构建在 71,046 行输入上的输出一致。
两个构建对每个文件开头的标记值 `-2^59` 和相邻的两秒都报相同的错误。
这组检查验证原有行为是否保留，也涵盖有歧义的当地时间。

**2026-12-29 工具调研**

[工具调研](../benchmarks/zone-lookup-e2ede51-6baae64/survey.json)记录了 20 个工具的发布与文档链接、
构建标识、命令、取舍和实际结果。已核对 rjaq 正式版二进制、发布产物和配方。
23 种命令分别读取每个用例的四行输入各一份，再试不完整的 JSON 和用字符串代替日期的输入，均不计时。
有效用例要求退出码为零、标准错误为空，按记录做必要的转换后输出字节与预期一致。
两个开发构建也都拒绝了两种无效输入，退出码为 5，标准输出为空。

| 调用方式 | 工具 | 各工具在 12 个有效用例中的匹配数 | 限制 |
|---|---|---:|---|
| 相同 | jq、jaq、gojq、qj | 12 | 输入均无歧义 |
| 相同 | rjaq 正式版 | 11 | `ny-pipe` 在调快时钟的该秒及之后有差异 |
| 相同 | sjq、tq | 4 | 只有直接传入数值时匹配，tq 指定 JSONL 也一样 |
| 相同 | zq、qq、fq | 0 | 格式、输入分隔方式或查询出错 |
| 适配 | qq、fq、qsv | 12 | 批量输入。qq 把诊断写到标准输出 |
| 适配 | fx、jello、Miller、Polars | 12 | 原生日期转换仅核对最终值 |
| 适配 | yq | 6 | 数值输入和 UTC 匹配 |
| 适配 | DuckDB、SuperDB | 0 | 时区标识和偏移格式不同，或类型转换返回错误值 |
| 不可用 | jqp、dasel | 0 | 需要终端或不支持该函数 |

**复现**

在两个提交上分别用 `RJAQ_PREBUILT=1 ./scripts/setup.sh` 构建，
运行 `cmp bazel-bin/rjaq bazel-bin/rjaq.verdict`。
把二进制分别命名为 `before` 和 `after`，确保二者和 GNU time 都在 `PATH` 中。
从包含报告的工作树运行，使用记录的时区文件。共享的 Linux x86-64 主机使用 AMD EPYC 7K83。
在本机选两个可用的逻辑 CPU，每轮只用一个，标准输入来自普通文件，捕获输出。
代码按原记录顺序重放。去掉第零轮预热后，按首轮或复测、用例和构建取十对样本的中位数。
每个构建在其中五对样本中先运行。CPU 时间为子进程的用户态与系统态时间之和。
每行末尾依次为以纳秒计的实际耗时和 CPU 时间、以 KiB 计的峰值内存、输入和输出块数。

```sh
python3 - <<'PY'
import hashlib, json, os, resource, subprocess, tempfile, time
from pathlib import Path

root = Path("docs/benchmarks/zone-lookup-e2ede51-6baae64")
builds = json.loads((root / "builds.json").read_text())
cases = {c["name"]: c for c in builds["cases"]}

def stream(values):
    return b"".join((json.dumps(v, separators=(",", ":")) + "\n").encode()
                    for v in values) * 4096

with tempfile.TemporaryDirectory() as d:
    inp, stats = Path(d) / "stdin", Path(d) / "usage"
    for run, cpu in [(1, 47), (2, 46)]:
        os.sched_setaffinity(0, {cpu})
        for line in (root / f"run{run}.jsonl").read_text().splitlines():
            row = json.loads(line)
            c = cases[row["case"]]
            if row["order"] == 0:
                inp.write_bytes(stream(c["inputs"]))
            cmd = ["time", "-o", str(stats), "-f", "%M %I %O",
                   row["binary"], "-c", c["query"]]
            with inp.open("rb") as f:
                a = resource.getrusage(resource.RUSAGE_CHILDREN)
                start = time.perf_counter_ns()
                p = subprocess.run(cmd, env=dict(os.environ, TZ=c["zone"], LC_ALL="C.UTF-8"),
                                   stdin=f, capture_output=True, timeout=45)
                elapsed = time.perf_counter_ns() - start
                b = resource.getrusage(resource.RUSAGE_CHILDREN)
            assert p.returncode == 0 and not p.stderr
            assert p.stdout == stream(c["expected"])
            assert hashlib.sha256(p.stdout).hexdigest() == row["stdout_sha256"]
            cpu_ns = round(1e9 * (b.ru_utime + b.ru_stime - a.ru_utime - a.ru_stime))
            print(run, row["round"], c["name"], row["binary"], elapsed, cpu_ns,
                  stats.read_text().strip())
PY
```

## 检查键和下标是否存在

2026-12-28 的测量中，开发构建 `41dbbf2` 检查对象字段、XJON 映射的键或数组下标时，
直接借用匹配的值。对象中 `"z"` 的值是 64 MiB 字符串时，首轮 `has("z")` 的峰值
RSS 从 `76dead6` 的 133,924 KiB 降至 68,298 KiB。输入本身仍需完整载入内存。

[构建信息与 SHA-256](../benchmarks/membership-76dead6-41dbbf2-builds.json) · [首轮配对样本](../benchmarks/membership-76dead6-41dbbf2-pairs.jsonl) · [复测配对样本](../benchmarks/membership-76dead6-41dbbf2-pairs-repeat.jsonl)

每格均为修改前 → 修改后的中位数。输入大小仅指字符串大小。对象的键为
`"a"` 和 `"z"`，数组下标和映射的整数键为 0 和 1。小值均为 1。
`in` 各行使用 `. as $v | "z" | in($v)` 或 `. as $v | 1 | in($v)`。
键或下标不存在时返回 `false`，其余计时用例均返回 `true`。

| 输入和查询 | 首轮 ms | 首轮 KiB | 复测 ms | 复测 KiB |
|---|---:|---:|---:|---:|
| 对象 8 MiB `has("a")` | 8.579 → 9.150 | 11,150 → 11,220 | 8.861 → 8.971 | 11,096 → 11,150 |
| 对象 8 MiB `has("z")` | 11.527 → 8.994 | 19,386 → 11,096 | 11.971 → 9.487 | 19,320 → 11,096 |
| 对象 8 MiB `has("absent")` | 8.578 → 8.973 | 11,160 → 11,150 | 9.058 → 8.921 | 11,152 → 11,124 |
| 对象 8 MiB `in` | 11.769 → 8.914 | 19,388 → 11,100 | 12.214 → 9.314 | 19,298 → 11,132 |
| 对象 64 MiB `has("a")` | 57.916 → 58.706 | 68,270 → 68,272 | 59.416 → 59.036 | 68,264 → 68,210 |
| 对象 64 MiB `has("z")` | 83.378 → 58.378 | 133,924 → 68,298 | 86.432 → 60.697 | 133,886 → 68,210 |
| 对象 64 MiB `has("absent")` | 58.291 → 58.679 | 68,208 → 68,206 | 58.822 → 60.545 | 68,208 → 68,238 |
| 对象 64 MiB `in` | 82.991 → 59.220 | 133,862 → 68,278 | 87.030 → 60.164 | 133,800 → 68,298 |
| 数组 8 MiB `has(0)` | 8.677 → 8.830 | 11,150 → 11,122 | 8.594 → 8.901 | 11,218 → 11,096 |
| 数组 8 MiB `has(1)` | 11.811 → 9.038 | 19,384 → 11,190 | 12.444 → 9.000 | 19,318 → 11,150 |
| 数组 8 MiB `has(2)` | 8.308 → 8.503 | 11,152 → 11,222 | 9.197 → 9.320 | 11,158 → 11,096 |
| 数组 8 MiB `in` | 11.533 → 8.839 | 19,352 → 11,100 | 11.824 → 9.068 | 19,360 → 11,154 |
| 数组 64 MiB `has(0)` | 57.142 → 58.090 | 68,274 → 68,216 | 58.284 → 59.300 | 68,272 → 68,344 |
| 数组 64 MiB `has(1)` | 83.783 → 58.989 | 133,804 → 68,342 | 86.606 → 60.823 | 133,830 → 68,338 |
| 数组 64 MiB `has(2)` | 56.595 → 57.617 | 68,248 → 68,214 | 58.703 → 60.592 | 68,344 → 68,342 |
| 数组 64 MiB `in` | 83.875 → 58.039 | 133,904 → 68,346 | 86.189 → 61.222 | 133,836 → 68,282 |
| 映射 8 MiB `has(0)` | 8.551 → 9.003 | 11,258 → 11,100 | 8.990 → 9.056 | 11,166 → 11,100 |
| 映射 8 MiB `has(1)` | 11.576 → 8.830 | 19,360 → 11,164 | 12.647 → 9.420 | 19,330 → 11,164 |
| 映射 8 MiB `has(2)` | 8.526 → 8.763 | 11,162 → 11,194 | 9.107 → 9.075 | 11,164 → 11,194 |
| 映射 8 MiB `in` | 11.568 → 9.045 | 19,432 → 11,234 | 11.937 → 8.920 | 19,460 → 11,168 |
| 映射 64 MiB `has(0)` | 57.100 → 58.948 | 68,296 → 68,300 | 59.517 → 61.176 | 68,202 → 68,206 |
| 映射 64 MiB `has(1)` | 83.021 → 59.309 | 133,822 → 68,236 | 86.533 → 60.362 | 133,886 → 68,202 |
| 映射 64 MiB `has(2)` | 56.730 → 58.020 | 68,206 → 68,266 | 59.726 → 60.146 | 68,236 → 68,296 |
| 映射 64 MiB `in` | 82.511 → 57.739 | 133,850 → 68,208 | 84.523 → 60.007 | 133,854 → 68,208 |

每轮命中大值的 12 项检查（含 `in`）耗时和内存均下降。
命中小值或未命中的 12 项对照首轮均变慢，幅度为 0.7% 至 6.7%。
复测时其中 9 项变慢，最大增幅为 3.6%。这些对照中峰值 RSS 最多增加 72 KiB。
耗时包含进程启动。

**其他对照**

[首轮通用对照](../benchmarks/membership-76dead6-41dbbf2-general.jsonl) · [通用对照复测](../benchmarks/membership-76dead6-41dbbf2-general-repeat.jsonl) · [单独配对测量排序](../benchmarks/membership-76dead6-41dbbf2-sort.json)

| 对照 | 首轮 ms | 首轮 KiB | 复测 ms | 复测 KiB |
|---|---:|---:|---:|---:|
| `copy` | 277.977 → 279.398 | 2,528 → 2,588 | 280.064 → 282.212 | 2,524 → 2,528 |
| `dynamic` | 325.876 → 328.682 | 2,620 → 2,620 | 330.537 → 335.857 | 2,612 → 2,620 |
| `update` | 399.326 → 396.956 | 2,668 → 2,672 | 397.579 → 401.395 | 2,668 → 2,612 |
| `sort` | 208.082 → 264.573 | 85,300 → 85,300 | 200.975 → 215.236 | 85,304 → 85,424 |
| `input` | 161.139 → 161.200 | 2,744 → 2,808 | 163.067 → 160.085 | 2,744 → 2,744 |
| `int` | 20.597 → 20.603 | 2,728 → 2,708 | 20.711 → 20.557 | 2,728 → 2,764 |
| 单独排序 | 222.674 → 247.322 | 85,362 → 85,424 | 221.168 → 221.909 | 85,360 → 85,424 |

两轮通用排序对照的耗时中位数分别增加 27.15% 和 7.10%。单独交替运行 30 对后，
耗时中位数增加 11.07%。再运行 100 对后增加 0.34%，其中候选构建有 51 次更快。
变慢幅度波动很大，凭这些对照还无法判定原因。

**2026-12-28 工具调研**

[调研记录](../benchmarks/membership-76dead6-41dbbf2-survey.json)保留了各工具的确切发布产物、文档、取舍、命令、输出和排除依据。
已用发布记录和安装公式核对 rjaq 发布版二进制。每个工具都检查了上述 24 个输入与过滤器组合、
13 个有效边界用例和 3 个格式错误的输入。只有退出码为 0、标准输出为预期布尔值和换行、
标准错误为空才算匹配。只有退出码为正数、标准输出为空且有诊断才算拒绝。
以下兼容性检查未计时。

| 调用方式 | 工具 | 每个工具匹配的有效用例数 | 每个工具拒绝的错误输入数 | 限制 |
|---|---|---:|---:|---|
| 相同命令 | rjaq 发布版、jaq | 37 | 3 | 三种输入均匹配 |
| 相同命令 | jq、gojq、qj、sjq | 24 | 3 | 两个负下标命中用例不同，整数键映射失败 |
| 相同命令 | zq | 23 | 3 | 还无法处理最小有符号下标 |
| 相同命令 | qq | 24 | 0 | 解析错误写入标准输出 |
| 原生写法 | fx、jp、DuckDB、jello | 26 | 3 | 仅 JSON |
| 原生写法 | yq | 24 | 3 | 两个负下标命中用例不同，映射失败 |
| 原生写法 | dasel | 23 | 3 | 还无法处理最小有符号下标 |
| 原生写法 | Miller | 11 | 3 | 仅对象用例匹配 |
| 原生写法 | Polars | 12 | 3 | 对象用例和空数组匹配 |
| 不同操作 | jg、jql、qsv | — | 3 | 计数、列出键或检查非空值 |
| 不同操作 | jj | — | 0 | 格式错误时计数仍可能成功 |

[补充检查](../benchmarks/membership-76dead6-41dbbf2-peers.json)
复用了相同的 40 个用例，没有计时。DuckDB 的 1 线程配置复核原命令，
8 线程配置只调整了线程数。

| 调用方式 | 工具 | 每个工具匹配的有效用例数 | 每个工具拒绝的错误输入数 | 限制 |
|---|---|---:|---:|---|
| 相同命令 | tq | 18 | 3 | 默认单个词元上限还会拒绝 8 个 64 MiB 的 JSON 用例 |
| 相同命令 | fq | 24 | 2 | 接受了格式错误的对象，两个有效负下标均返回 `false` |
| 提高上限 | tq | 26 | 3 | `--max-token-bytes 134217728` 允许读取大型 JSON 输入 |
| 原生写法 | trdsql、DuckDB | 26 | 3 | DuckDB 两种配置匹配相同的 JSON 用例 |
| 原生写法 | sq | 17 | 3 | 检查单条记录的列结构，遇到空数组和 64 MiB 输入失败 |
| 原生写法 | logq | 11 | 3 | 仅对象用例匹配 |
| 不同操作 | jsift | — | 0 | 输出计数 |
| 不同操作 | dsq、jdx | — | 3 | 输出封装后的行或选中的值 |

两个源码构建均匹配全部 37 个有效用例，也都拒绝了 3 个错误输入。
非空检查会漏掉值为 `null` 的已有键。应当将成员检查与值的真假分开，
并单独测试带符号的下标和不同类型的键。

**复现方法**

分别在两个源码提交执行 `RJAQ_PREBUILT=1 ./scripts/setup.sh`，核对
`bazel-bin/rjaq` 和 `bazel-bin/rjaq.verdict` 逐字节相同。把对应的二进制以
`before` 和 `candidate` 放入 `PATH`。在 Linux x86-64 上使用 GNU time，设定
UTC 时区和 `LC_ALL=C.UTF-8`。两轮在共享的 AMD EPYC 7K83 主机上各绑定一个
逻辑 CPU。复现时按本机情况选择 CPU 编号。

以下命令从普通文件读取标准输入，按记录中的用例和构建顺序重放。仅在计算中位数时
舍弃第 0 轮。每个用例预热一对，再测 10 对，每个构建各先运行 5 次。
样本依次记录墙钟耗时（纳秒）、峰值 RSS（KiB）和 GNU time 的输入、输出块数。
这些成员检查的输入和输出块数均为零。通用对照预热后分别重复 7 次和 11 次，
两份报告均用 `--check-report` 验证。单独测量排序时，使用通用对照的同一排序用例，
输出写入普通文件，先预热一对，每对结束后交换两个构建的执行顺序。

```sh
for run in first repeat; do
  cpu=43 seed=617 count=7 suffix=
  if [ "$run" = repeat ]; then cpu=47 seed=701 count=11 suffix=-repeat; fi
  taskset -c "$cpu" python3 - "$suffix" <<'PY'
import hashlib, json, subprocess, sys, tempfile, time
from pathlib import Path

prefix = "docs/benchmarks/membership-76dead6-41dbbf2-pairs"
rows = [json.loads(s) for s in Path(prefix + sys.argv[1] + ".jsonl").read_text().splitlines()]
forms = {"object": b'{"z":"%s","a":1}', "array": b'[1,"%s"]', "map": b'{0:1,1:"%s"}'}
with tempfile.TemporaryDirectory() as d:
    stats = Path(d, "stats")
    for row in rows:
        path = Path(d, row["source"])
        if not path.exists():
            kind, size = path.name.split("-")
            data = forms[kind] % (b"x" * (int(size) << 20)) + b"\n"
            assert hashlib.sha256(data).hexdigest() == row["stdin_sha256"]
            path.write_bytes(data)
    for trial in range(11):
        for row in sorted(rows, key=lambda r: r["pairs"][trial]["position"]):
            order = ["before", "candidate"]
            if row["pairs"][trial]["first"] == "after":
                order.reverse()
            for program in order:
                cmd = ["time", "-q", "-o", stats, "-f", "%M %I %O", program, *row["argv"]]
                with Path(d, row["source"]).open("rb") as f:
                    start = time.perf_counter_ns()
                    p = subprocess.run(cmd, stdin=f, capture_output=True, timeout=60)
                    elapsed = time.perf_counter_ns() - start
                assert p.returncode == 0 and not p.stderr and p.stdout == row["stdout"].encode()
                print(trial, row["case"], program, elapsed, stats.read_text().strip())
PY
  taskset -c "$cpu" python3 scripts/bench-queries.py --suite general \
    --before before --rjaq candidate --seed "$seed" --repeat "$count"
done
```

## 内存与兼容性限制

`--max-groups N` 统计 `-s` 模式下第一个流式分组层级中不同键的数量。`--max-group-bytes N`
让活跃排序缓冲区、大小可变的累加器状态、归并缓冲区、支持的后续阶段和暂存的 JSON 输出共用一个上限。
当前记录、临时工作空间、诊断信息、固定控制结构和整个数组的求值都可能使 RSS 超过这项预算。
`--group-stats` 会报告是否物化了数组。适用范围和错误详见[指南](../guide.zh-CN.md#按字节限制分组缓冲区)。

简单归约保留当前选中的字段和累加器。大量不同的对象键、选中的大元素或持续增大的结果都可能占用大量内存。
包含动态下标、分支更新或额外输入读取的表达式使用通用求值器。出现类型错误时，程序可能保留出错的值以便生成诊断信息。
如果过滤器请求原始字符串，`--stream` 会在一个事件中返回整个字符串。收集完整事件也可能占用大量内存。

事件格式遵循 [jq 的流式处理约定](https://jqlang.org/manual/v1.8/#streaming)。
rjaq 保留 `1.2e3` 这样的十进制原始写法，jq 可能输出 `1.2E+3`。遇到 `.5` 或 `2.` 这样的非标准数值时，rjaq 会报错。
启用 `--stream-errors` 后，恢复处理会跳过损坏行的剩余部分。字符串中未经转义的换行符可能导致报错位置不同或产生额外诊断。
如需错误恢复，请确保每行恰好包含一条完整的 JSON 记录。
