# 重复键计数与溢写

[English](repeated-counts.md) | 简体中文

[历史基准测试](../ai-benchmarks.zh-CN.md)

## 受限分组预算下的重复键计数

2026-12-28，我们在 Linux x86-64 上用 AMD EPYC 9K65 的 8 个物理核，按状态对 30,000 行记录分组。
分组预算为 64 KiB 时，开发构建的临时写入量从 2,038,140 字节降到 0，耗时从 34.317 ms
降到 6.470 ms。嵌套分组对照的耗时增加了 1.76%。短任务耗时包含进程启动，会受主机负载影响。

直接执行 `map(length)` 时，首次分组可以在排序前累计重复键的计数，
借鉴了 [DuckDB 的局部聚合方法](https://duckdb.org/2024/03/29/external-aggregation)。
分组预算包含索引容量、保留的键和记录中的计数。索引满或键无法建立索引时，
rjaq 释放索引，沿用原有排序和合并流程，保留已累计的计数。其他归约和嵌套排序仍用原有计划。

**两份源码构建**

[构建标识和 SHA-256 摘要](../benchmarks/repeated-counts/final/builds.json) · [环境和限制](../benchmarks/repeated-counts/final/manifest.json) · [命令与摘要](../benchmarks/repeated-counts/final/plan.json) · [原始观测](../benchmarks/repeated-counts/final/samples.jsonl) · [汇总](../benchmarks/repeated-counts/final/summary.json)

原构建为 `0411cb08`，候选构建为 `966034a6`。构建记录列出两份完整的提交、目录树、
`src` 子树和程序摘要。这里的观测对应这两份修订。请在临时工作目录里轮流将这两份程序
作为 `rjaq` 运行以下示例。

```sh
python3 -EB - <<'PYTHON'
from pathlib import Path
rows = b'{"status":"ok"}\n{"status":"err"}\n{"status":"ok"}\n'
Path("status.jsonl").write_bytes(rows * 10000)
PYTHON
rjaq -cs --max-group-bytes 65536 --group-stats 'group_by(.status) | map(length)' < status.jsonl
```

两份构建均按键顺序返回 `[10000,20000]`。分别指定 `--no-spill` 和不存在的溢写目录后，
候选构建也都能成功，原构建分别报告 `spill_disabled` 和 `spill_io_error`。
末尾语法错误仍优先于延迟报告的预算错误。

箭头左边是改动前，右边是改动后。记账峰值和写入量以字节计。
关闭统计的行省略 `--group-stats`，命令参数仍指定预算。
横线表示没有测量，耗时或 RSS 变化为正表示退化。

| 用例（统计） | 预算（B） | 耗时（ms） | 峰值 RSS（MiB） | 记账峰值 | 写入量 | 合并轮次 |
| --- | --- | --- | --- | --- | --- | --- |
| ok-err-ok (开) | 65,536 | 34.317 → 6.470 (-81.15%) | 2.348 → 2.348 (+0.00%) | 65,488 → 2,197 | 2,038,140 → 0 | 3 → 0 |
| err-ok-ok (开) | 65,536 | 34.524 → 6.345 (-81.62%) | 2.348 → 2.348 (+0.00%) | 65,489 → 2,197 | 2,038,144 → 0 | 3 → 0 |
| high (开) | 65,536 | 38.317 → 24.354 (-36.44%) | 2.598 → 2.598 (+0.00%) | 65,536 → 65,536 | 2,734,502 → 865,202 | 3 → 3 |
| nested (开) | 65,536 | 70.457 → 71.699 (+1.76%) | 2.348 → 2.348 (+0.00%) | 65,507 → 65,507 | 5,792,959 → 5,792,959 | 3 → 3 |
| one-kib (开) | 1,024 | 2.291 → 2.271 (-0.88%) | 2.348 → 2.348 (+0.00%) | 1,012 → 1,012 | 3,344 → 2,736 | 2 → 2 |
| keys-128 (开) | 65,536 | 38.406 → 6.400 (-83.34%) | 2.598 → 2.348 (-9.62%) | 65,524 → 11,264 | 2,250,947 → 0 | 3 → 0 |
| keys-1024 (开) | 65,536 | 36.015 → 29.090 (-19.23%) | 2.598 → 2.598 (+0.00%) | 65,524 → 65,524 | 2,394,637 → 1,668,690 | 3 → 3 |
| keys-128 (开) | 16,777,216 | 18.834 → 5.917 (-68.58%) | 7.098 → 2.348 (-66.92%) | 4,719,104 → 41,984 | 0 → 0 | 0 → 0 |
| keys-128 (关) | 65,536 | 37.995 → 6.286 (-83.46%) | 2.598 → 2.348 (-9.62%) | — | — | — |
| keys-128 (关) | 16,777,216 | 18.243 → 5.688 (-68.82%) | 7.098 → 2.348 (-66.92%) | — | — | — |
| keys-1024 (关) | 65,536 | 35.883 → 29.154 (-18.75%) | 2.598 → 2.598 (+0.00%) | — | — | — |

两种整数负载均有 65,536 个值。将 128 个键重复 512 次后，候选构建在 64 KiB 预算内即可完成，
16 MiB 对照则两份构建均可在内存中完成。为让两份构建在 64 KiB 下都真正溢写，改用
1,024 个键重复 64 次。该组耗时不能直接跟历史的 128 键测量比较。
预算为 1 KiB 时，192 个整数（`1 2 1` 重复 64 次）使两份构建都溢写并合并 2 轮。
嵌套分组对照将 30,000 行先按状态再按 17 个分项编号分组。

**稳定工具处理 ASCII 字符串键**

[调研方法](../benchmarks/repeated-counts/survey/method.json) · [工具标识](../benchmarks/repeated-counts/survey/identities.json) · [命令模板](../benchmarks/repeated-counts/survey/templates.json) · [输入摘要](../benchmarks/repeated-counts/survey/inputs.json) · [探测结果](../benchmarks/repeated-counts/survey/probes.jsonl) · [取舍说明](../benchmarks/repeated-counts/survey/decisions.json)

同一份输入改用已发布的 `rjaq`，不设分组预算。首条命令从普通文件重定向标准输入，
第二条直接传文件名。每次测量均包括解析、分组、排序和序列化。

```sh
rjaq -cs 'group_by(.status) | map(length)' < status.jsonl
rjaq -cs 'group_by(.status) | map(length)' status.jsonl
```

各单元格列出 30,000 行的耗时 ms / 峰值 RSS MiB。`high` 包含 30,000 个按降序排列的不同键，
其余用例改变两个键的出现顺序。混合类型的键和对象内重名成员另做正确性检查
（✓ 表示一致，× 表示有差异，— 表示未单独探测）。计时结果只适用于字符串键。

**标准输入上的相同命令**

| 命令 | ok-err-ok | high | err-ok-ok | 混合键 | 重复键 |
| --- | --- | --- | --- | --- | --- |
| rjaq | 6.516 / 2.348 | 10.034 / 5.848 | 6.530 / 2.348 | ✓ | ✓ |
| jq | 54.120 / 19.102 | 52.539 / 25.828 | 51.845 / 19.102 | ✓ | ✓ |
| jaq | 25.432 / 34.781 | 29.039 / 36.770 | 23.281 / 34.766 | ✓ | ✓ |
| gojq | 44.777 / 27.531 | 54.199 / 31.281 | 45.418 / 27.281 | ✓ | ✓ |
| qj | 24.175 / 22.199 | 21.031 / 22.133 | 23.360 / 22.133 | ✓ | ✓ |
| tq | 37.784 / 43.047 | 45.012 / 43.336 | 37.447 / 43.055 | ✓ | ✓ |

**标准输入上的原生 SQL**

| 命令 | ok-err-ok | high | err-ok-ok | 混合键 | 重复键 |
| --- | --- | --- | --- | --- | --- |
| sq | 629.917 / 111.984 | 629.924 / 99.566 | 623.318 / 101.137 | × | ✓ |

**按文件名调用的原生查询**

| 命令 | ok-err-ok | high | err-ok-ok | 混合键 | 重复键 |
| --- | --- | --- | --- | --- | --- |
| rjaq-file | 6.590 / 2.348 | 10.304 / 5.848 | 6.640 / 2.348 | — | — |
| duckdb-single | 51.209 / 54.355 | 54.138 / 53.613 | 50.516 / 54.199 | × | × |
| duckdb | 51.267 / 54.414 | 55.159 / 58.434 | 51.180 / 54.695 | × | × |
| duckdb-eight | 51.344 / 53.242 | 55.881 / 61.695 | 50.305 / 53.672 | × | × |
| polars | 326.234 / 73.109 | 322.428 / 80.645 | 321.582 / 72.684 | × | × |
| yq | 231.237 / 201.395 | 415.845 / 238.645 | 221.963 / 184.395 | × | ✓ |
| fx | 66.865 / 60.707 | 99.173 / 59.758 | 67.362 / 60.008 | × | ✓ |
| fq-file | 13217.760 / 90.285 | 13086.608 / 96.023 | 13102.171 / 90.379 | ✓ | ✓ |
| jello | 91.291 / 22.289 | 94.372 / 24.902 | 87.718 / 22.289 | × | ✓ |
| trdsql | 26.908 / 17.715 | 31.718 / 17.965 | 26.671 / 17.637 | × | ✓ |
| sjq-lines | 60.404 / 24.070 | 56.541 / 30.258 | 64.113 / 24.074 | ✓ | ✓ |
| mlr-lines | 98.239 / 101.395 | 126.656 / 108.879 | 94.338 / 101.332 | × | ✓ |

**带 n 列的有序记录**

| 命令 | ok-err-ok | high | err-ok-ok | 混合键 | 重复键 |
| --- | --- | --- | --- | --- | --- |
| qsv | 21.892 / 59.695 | 25.188 / 66.770 | 21.902 / 60.086 | × | × |
| dsq | 80.801 / 64.602 | 118.225 / 65.469 | 78.683 / 68.098 | × | ✓ |
| logq | 5.363 / 6.086 | 12.102 / 8.816 | 5.252 / 6.086 | × | ✓ |

**同一程序的其他设置**

| 命令 | ok-err-ok | high | err-ok-ok | 混合键 | 重复键 |
| --- | --- | --- | --- | --- | --- |
| tq-file | 36.036 / 42.906 | 43.083 / 42.527 | 35.384 / 42.574 | ✓ | ✓ |
| tq-raised | 35.879 / 42.559 | 42.473 / 42.555 | 35.121 / 42.578 | ✓ | ✓ |

DuckDB 只读 `VARCHAR` 类型的 `status`，使用 1、2 或 8 个线程，2 GB 的设置读回为 1.8 GiB。
Polars 读取字符串并流式聚合，Miller 逐行显式解析，sq 从普通文件重定向标准输入。
qsv、dsq 和 logq 各自按输出格式逐字节核对有序的 `n` 列。额外的 tq 配置复用同一程序。
其他工具没有对应的溢写计数。数据库限额、RSS 和 rjaq 的分组记账衡量不同资源。

**排除原因**

[读取器对照](../benchmarks/repeated-counts/survey/controls.json) · [重复检查](../benchmarks/repeated-counts/survey/repeat.json) · [源码核查](../benchmarks/repeated-counts/survey/source-only.json)

| 命令或项目 | 原因 |
| --- | --- |
| sjq | 两类尾行错误均退出 2，却输出部分计数。另见 sjq-lines。 |
| zq | 30,000 个键触发信号 11。两类尾行错误均泄漏部分计数。重复字段的取值有差异。 |
| qq | 尾行错误时退出 1，诊断写入标准输出。 |
| fq | 读成单个值，小样输出 [1]。另见 fq-file。 |
| mlr | JSONL 读取器遇到损坏记录仍输出 [1,2] 并退出 1。另见 mlr-lines。 |
| dasel | 拒绝 JSONL 模式。外包数组会改变输入。 |
| jql | 能逐行提取状态，未找到分组计数操作。 |
| jg | 能提取状态或统计全部匹配次数。 |
| jj | 能提取值或给出匹配总数。 |
| jp | JSONL 投影得到 null。外包数组仍不支持 group_by。 |
| qq-file | 文件模式也将错误写入标准输出。 |
| jsift | 分组保留首次出现的顺序，ORDER BY 被当成文件名。两类尾行错误仍输出部分结果并退出 0。 |
| zq-lines | 追加检查中，high 的 6 次有 2 次、err/ok/ok 的 6 次有 4 次收到信号 11。 |
| jdx | 非交互通配查询在 3 份大输入上均返回原记录。分组计数查询报错。 |
| jqp | 交互式查询界面，已列参数未提供一次性命令。 |
| jless | 交互式查看器，未找到分组计数命令。 |
| gron | 展平后仍需其他工具分组。 |
| pyyaml | YAML 解析器，无对应的 JSONL 分组命令。 |

调研用 10 份输入测试 37 条命令，保留 23 种配置，计时时另加一项 rjaq 文件名调用对照。
字符串键配置须按键顺序返回正确计数，对两类损坏尾行报错且不泄漏部分结果。
`survey/output-text.json.gz` 中的压缩输出表省略了 2 份含本地路径的 Polars 错误栈。
探测记录保留其字节数和摘要。

运行脚本禁用网络，使用独立工作目录和普通输出文件，每次只运行一条命令。
每个计时任务预热 1 次、计时 5 轮，在同组同输入内按种子 617 打乱执行顺序。
耗时和峰值 RSS 分别取中位数。任一轮失败都会排除该项。
每次执行限 120 秒、4 GiB RSS 和 16 GiB 虚拟地址空间。

**离线核验已保存的结果**

从仓库根目录开始。原始报告是下方证据目录中的 `final/report.md` 和 `final/report.zh-CN.md`。
使用可信检出和启用断言的 Python。检查程序重建输入和预期输出，再读回 684 条观测
（120 次对照、94 次预热和 470 次计时），核对汇总和两份原始报告。
此步骤无需运行基准程序、联网或提供本地工具路径。

```sh
set -eu
cd docs/benchmarks/repeated-counts
sha256sum --strict --check SHA256SUMS
(cd survey && sha256sum --strict --check SHA256SUMS)
python3 -EB check.py final --formal
```

`plan.py` 和 `survey/inputs.py` 定义工作负载，`measure.py` 负责执行。
离线检查验证记录之间的一致性。要核验被测程序的身份，还须将本地文件和证明与记录的标识比对。

**准备新的测量**

请使用支持 AVX2 的 Linux x86-64 环境，并准备 Python、Git、GNU time、`prlimit`、`taskset` 和
`libseccomp`。请在上述证据目录的私有副本内测量，将以下 shell 变量设为绝对路径。

- `REPO` 指向引入本次工具清单的干净检出。请选择修改分组基准输入之前的修订。
  测量清单中的 `helpers`、`stable_inventory` 和 `formula_sha256` 记录了直接依赖。
  原始记录没有保存这份检出的提交号。为便于重建复测参考环境，`REPO.sha256`
  还固定了间接导入的模块、经审核的工具清单摘要和声明 CLI 版本的源码。
  在证据目录运行下方命令，核对全部 16 份文件。
- `SOURCE` 指向含有 `final/builds.json` 中两份修订的 Git 仓库。
  这两份修订标识被测源码构建，它们自带的工具清单早于本次调研。
- `PATHS` 指向 [paths.example.json](../benchmarks/repeated-counts/paths.example.json) 的私有副本。
  将示例值全部替换为本机文件路径。运行脚本按字面值读取每个字符串。
- `OUTPUT` 指定副本中与 `final` 同级、尚不存在的目录，如 `replay`。
  这样新报告中的相对链接仍然有效。运行脚本会创建该目录。

```sh
set -eu
git -C "$REPO" diff --quiet HEAD -- scripts tests docs/benchmarks/stable-tools.json Formula/rjaq.rb src/main.rt
inventory="$PWD/REPO.sha256"
(cd "$REPO" && sha256sum --strict --check "$inventory")
```

准备好[构建依赖](../development.zh-CN.md#构建)，为每份源码修订准备独立、干净的工作目录，在各自目录下运行以下命令。
切换构建前分别保存可执行文件和证明，并对照构建记录核对摘要、Git 树和 `src` 子树。

```sh
set -eu
RJAQ_PREBUILT=1 ./scripts/setup.sh
cmp bazel-bin/rjaq bazel-bin/rjaq.verdict
sha256sum bazel-bin/rjaq bazel-bin/rjaq.verdict
```

`before` 和 `after` 两项都需要 `program`，并各自提供 `verdict`（对应的证明产物）
或 `proofs`（含上述两行 `sha256sum` 输出的回执）。
单独的 `rjaq` 字段指向发布记录和配方共同标识的正式版可执行文件。

**核对工具**

根据 `survey/identities.json` 和 `REPO` 下的 `docs/benchmarks/stable-tools.json`
查找各工具的官方发布文件、归档内的成员或记录的构建方法。核对归档、程序和运行时文件的摘要。
每个工具都需要 `program` 和 `files` 所列的全部字段，排除在计时之外的工具也不例外。
填写后的路径表仅在本地保存。

- 对于 `qj`、`qsv` 和 `jdx`，将 `loader` 和各个库字段指向记录所对应的文件。
  加载器启动时解析出的文件集合必须完全一致。
- 对于 `polars`，请提供解释器和两份原始 wheel。解压后的软件包目录和运行时目录应有同一个父目录。
  `program` 字段指向运行时扩展。运行脚本会在全新目录中解压经核验的 wheel。

更换主机时，按官方构建说明准备工具并核对同一组摘要。
若产物不同，请重新调研工具，另行记录有独立证据的对比，保留原归档中的身份信息。

**测量与核验**

回到证据目录的私有副本，将 `CPUS` 设为分属不同物理核心的 8 个可用逻辑 CPU 的列表。
使用有充足可用空间的私有临时目录。准备好输入和工具后，运行脚本会禁用网络访问并在计时前检查探测结果。
每次只运行一条命令，每个计时任务预热 1 次、计时 5 轮。最后两条命令在 `OUTPUT` 中写入并核验报告。

```sh
set -eu
taskset -c "$CPUS" python3 -EB measure.py --root "$REPO" --git "$SOURCE" \
  --paths "$PATHS" --builds final/builds.json --output "$OUTPUT" --formal
python3 -EB check.py "$OUTPUT" --builds final/builds.json --formal --render
python3 -EB check.py "$OUTPUT" --builds final/builds.json --formal
```
