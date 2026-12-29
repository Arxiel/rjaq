# 在内存预算内对智能体轨迹分组

[English](grouping.md) | 简体中文

[使用指南](guide.zh-CN.md#乱序轨迹和分组上限)

## 乱序轨迹和分组上限

在仓库根目录运行以下合成 JSONL 示例。示例使用带有稳定标识符和数字序号的记录。
处理供应商导出数据时，请先按示例整理字段。

```sh
rjaq -cs --max-groups 10000 -f examples/ai/trace-latest.jq examples/ai/trace.jsonl
rjaq -cs -f examples/ai/usage.jq examples/ai/usage.jsonl
rjaq -cs -f examples/ai/otel.jq examples/ai/otel.jsonl
rjaq -cs -f examples/ai/mcp.jq examples/ai/mcp.jsonl
```

- [最新轨迹](../examples/ai/trace-latest.jq)按运行、事件、区段、调用和尝试分组。
  取 `seq` 最大的快照，最大值相同时保留最后出现的一条。失败后重试成功会增加
  `failed_attempts`，`failed_calls` 保持不变。没有最终结果的调用计为待完成。
  同一组的快照须使用稳定的标识符。
- [Token 用量](../examples/ai/usage.jq)读取简化的 Claude、OpenAI 和 Codex 记录。
  每轮对话保留一条累计用量快照，按来源、模型、会话和智能体汇总已有的输入和输出
  计数。缺少计数的轮次会计入 `incomplete`。若原始记录是增量，请先转换为累计快照。
- [OpenTelemetry](../examples/ai/otel.jq)读取展平的追踪区段，输出父子关系，
  统计缺失的父区段和状态码为 2 的错误区段。
- [MCP](../examples/ai/mcp.jq)读取已关联请求和响应、带有尝试编号的 `tools/call` 记录。
  缺少 `elapsed_ms` 的尝试计为待完成。错误率按已完成的尝试计算，包含 RPC 错误和工具失败。

### 每个键保留一个快照

解释器能识别 `group_by` 后接 `map(max_by(.seq) | .status)` 的查询，
也支持类似的 `min_by` 和固定对象投影。每个键保留一个候选结果。使用 `-s` 时，
后续过滤器可继续处理结果数组。分组键有序时无需查找索引，首次乱序时才构建索引。
[分组索引](../src/aggregate/group_index.rt)记录不同键的位置。整数 ID 采用紧凑存储。
文本、数组、对象和混合数字类型沿用求值器的相等判断规则。

在支持的 `-s` 分组查询中，若 `map(...)` 后接 `add`、`sum` 或 `length` 并结束，
rjaq 会按组键顺序直接汇总映射结果，省去中间数组。序号相同的情况下，
`max_by` 保留最后到达的记录，`min_by` 保留最先到达的记录。

把以下累计快照保存为 `calls.jsonl`。调用 `a` 的较新快照排在前面。

```jsonl
{"call_id":"a","seq":2,"tokens":7}
{"call_id":"a","seq":1,"tokens":3}
{"call_id":"b","seq":1,"tokens":5}
```

两次调用的最新 token 数分别是 7 和 5，合计为 12。

```sh
rjaq -cs 'group_by(.call_id) | map(max_by(.seq) | .tokens) | add' calls.jsonl
```

`--max-groups N` 是 rjaq 的可选参数，用于 `-s` 读取 JSONL 时限制每个文件首个
流式分组表或去重计数表的键数。达到上限后仍可更新已有键。遇到新键时以状态码 5 退出，
不输出该文件的部分摘要。不支持的查询以状态码 2 退出。上限只约束键数，
大字段、嵌套表和后续过滤器仍可能占用更多内存。默认不限制。

在 [OpenTelemetry 示例](../examples/ai/otel.jq)中，相邻快照可以复用上一个复合键。
第二次分组时，rjaq 为每条轨迹的字符串
ID 建立一次排序索引，供多个父节点查询复用。混合类型、数组子序列匹配及被重新定义的
内置函数仍走通用求值器。

## 按字节限制分组缓冲区

对支持的 `-s` JSON 分组或去重计数查询，`--max-group-bytes N` 为每个文件设置
以字节为单位的正整数预算。默认使用内存索引。以下示例中各缓冲区共用 4 MiB，
临时文件写入当前目录。第二条命令还会报告内存和磁盘用量。

```sh
rjaq -cs --max-group-bytes 4194304 --spill-dir . \
  'group_by(.call_id) | map(max_by(.seq) | .tokens) | add' calls.jsonl
rjaq -cs --max-group-bytes 4194304 --spill-dir . --group-stats \
  'group_by(.call_id) | map(max_by(.seq) | .tokens) | group_by(.) | map(length)' calls.jsonl
```

- 排序、嵌套分组、保留的键和累加器值、归并缓冲区、后续分组和暂存的 JSON 输出
  共享同一预算。预留容量计入用量，共享子值按引用次数计费。空间不足时，可以先将
  占用较大的同级排序缓冲区或待输出内容写入磁盘。
- 每次归并最多比较 8 路键，只从选中的一路读取负载。较宽的键可以从磁盘重读。
  排名相同时的取舍和浮点加法保持输入顺序。`--max-groups` 只约束首张表。
- 支持的后续分组、去重计数、归约和简单 `map` 投影直接消费已完成的组。
  末尾的 `reverse` 可以从磁盘逆向读取。直接输出数组或以 `.[]` 结尾时，
  所有组成功后才写出结果。单组最终只输出一项字符串或数组 `add` 结果时，
  可在内存紧张时分段暂存已经拼接好的部分。
- 启用此选项后，rjaq 0.11.0 可以流式处理[用量](../examples/ai/usage.jq)和
  [MCP](../examples/ai/mcp.jq) 汇总，逐轮选取服务商的 token 数，
  并根据已完成的调用统计各工具的错误率和耗时。后续的 `group_by(.) | map(length)`
  可先对重复键计数再排序。索引计入共享预算，切换到磁盘排序时保留已有计数。
  如果 `if` 分支或 `//` 右侧需要单独归约，rjaq 可以回到通用求值器，跳过未选中的计算。
  参见[不同输入规模的实测结果](ai-benchmarks.zh-CN.md#流式汇总与重复分组)。
- 在 0.12.0 中，[重试](../examples/ai/trace-latest.jq)和
  [追踪区段](../examples/ai/otel.jq)查询会将选出的快照按运行或轨迹排序，
  逐组执行最后的映射。通用求值器仍需保留当前组、组内局部数组和结果对象。
  单条轨迹很大时，RSS 仍会增长。如果当前组发生溢写，rjaq 会在求值前将该组
  读回为数组。有副作用或包含不支持表达式的分组映射仍走普通求值路径。
  参见[两种规模测试](ai-benchmarks.zh-CN.md#轨迹数量和大小)。
- 用 `--spill-dir DIR` 指定留有归并空间的本地磁盘目录。默认使用 `TMPDIR` 或 `/tmp`。
  临时文件以 `0600` 权限独占创建，使用前移除目录项，关闭时回收，数据未加密。
  用 `--no-spill` 替换 `--spill-dir DIR` 后，需要溢写时以状态码 5 退出。
  无法拆分且放不下的单条投影记录或累加器也会以状态码 5 退出。
  不支持的首层分组查询及磁盘错误以状态码 2 退出。

### 解读分组统计

启用 `--group-stats` 后，每个成功处理的文件按输入顺序向标准错误写入一行 JSON。
该选项需要 `--max-group-bytes`，标准输出和 `-e` 行为保持不变。

- `file` 是传入的文件名，使用标准输入时为 `<stdin>`。`plan` 表示所选策略，
  设置字节预算的分组查询使用 `aggregate`。失败的文件不产生统计，之前成功文件的报告仍然保留。
- `input_rows` 统计过滤前的输入值数量。`group_count` 统计首阶段的不同分组键数量，
  后续重新分组不会改变它。溢写和归并都不会重复计数。`output_rows` 统计顶层输出值，
  不受换行或 `-j` 影响。例如，`group_by(.) | map(length)` 处理 `1 2 1` 时读入 3 个值，
  得到 2 个分组，输出 1 个数组。空输入产生 0 个分组，输出 1 个空数组。
  末尾接上 `.[]` 时，前一种情况输出 2 个值，后一种情况输出 0 个值。
  这些计数描述实际处理的数据量。字节预算约束分组缓冲区，进程 RSS 仍可能超过预算。
- `limit_bytes` 和 `peak_bytes` 分别表示预算和同时占用的最高字节数。
  `peak_merge_bytes` 包括归并文件的读写缓冲及缓存的键。
  `peak_accumulator_bytes` 统计保留的分组键和大小可变的归约状态。
  `peak_pipeline_bytes` 统计后续排序、归约和回读缓冲区。
  `peak_output_bytes` 包括暂存输出和输出文件缓冲区。各项峰值可能出现在不同时间。
  直接输出标量时暂存开销可以为零，`output_bytes` 仍统计实际写出的字节，包括行尾符。
- `spill_bytes` 统计临时文件的累计写入字节，包括归并重写、回读数据和暂存输出。
  `merge_passes` 是文件内最长归并路径的轮数，包含最后一次多路归并。
  仅读取单路文件不增加轮数。`materialized` 表示是否为通用求值器重建过完整的
  中间数组，包括溢写后读回的单组数据或交给 `sort` 的全部输入。
- 0.12.0 还会报告 `merge_write_bytes`（计入 `spill_bytes` 的中间归并写入量）、
  `encoded_rows`（以 XJON 编码的记录负载数）、`payload_buffers`（各轮读取
  XJON 记录负载时创建的临时缓冲区总数）和 `peak_group_rows`（交给含变量绑定的
  局部映射的最大分组行数）。组内数据能放入预算时，行数可以大于零且
  `materialized=false`。局部映射在求值期间建立的临时数组不计入分组预算。

### 预算之外的内存

**进程峰值常驻内存可能超过预算。** 固定控制结构、当前输入、比较操作数、单项解析和
格式化临时空间、诊断文本以及通用求值器都需要额外内存。依赖完整数组的过滤器、
部分嵌套结果、重复输出字段和其他输出格式仍可能物化数组。
参见[实测开销](ai-benchmarks.zh-CN.md#溢写到磁盘)。

虚拟地址空间限制（`RLIMIT_AS`）也会计算没有常驻物理内存的映射。在本次 Linux
测试机上，0.10.0 和 0.11.0 等待输入时各映射约 268 MiB。把地址空间上限设为
32 MiB 后，两版即使只运行 `--version` 也会因 `SIGSEGV` 退出。
[回复拼接测试](../tests/group_response.py)在 320 MiB 地址空间上限下，用 1 MiB
分组预算核对 384 MiB 的输出。
