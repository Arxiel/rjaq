# 复现历史对比

[English](reproduction.md) | 简体中文

[基准历史](../ai-benchmarks.zh-CN.md)

## 复现对比

下载 [rjaq 0.14.0](https://github.com/Constantine3/rjaq/releases/tag/v0.14.0)、
[jq 1.8.2](https://github.com/jqlang/jq/releases/tag/jq-1.8.2) 和
[jaq 3.2.0](https://github.com/01mf02/jaq/releases/tag/v3.2.0) 的 Linux x86-64 程序。
使用 `jq-linux-amd64` 和 `jaq-x86_64-unknown-linux-gnu`。将三个程序命名为 `rjaq`、`jq` 和 `jaq`，放进 `PATH`。
用 Python 3 和位于 `/usr/bin/time` 的 GNU time 运行[基准脚本](../../scripts/bench-ai.py)。
脚本在 `TMPDIR` 下写入约 303 MiB 的合成数据，运行结束后删除。

```sh
python3 scripts/bench-ai.py --repeat 9 > results.jsonl
```

进行前后对照时，还需下载 [rjaq 0.13.0](https://github.com/Constantine3/rjaq/releases/tag/v0.13.0)，用 `--before` 指定路径。
标准套件在 AMD EPYC 9K65 的逻辑 CPU 26 上运行。
同一主机上其他套件在不同的逻辑 CPU 上同时运行，负载和进程启动会影响短任务的耗时。
请按本机可用的逻辑 CPU 调整。

```sh
taskset -c 26 python3 scripts/bench-ai.py --rjaq /path/to/rjaq-0.14.0 \
  --before /path/to/rjaq-0.13.0 --jq /path/to/jq-1.8.2 \
  --jaq /path/to/jaq-3.2.0 --repeat 9 > results.jsonl
```

[0.11.0 报告](https://github.com/Constantine3/rjaq/blob/v0.11.0/docs/ai-benchmarks.md)
记录早期针对用量和 MCP 的改动。[0.12.0 对比](../ai-benchmarks.zh-CN.md#相较-rjaq-0110-的变化)
涵盖嵌套分组、重试和 OpenTelemetry 的 span 关联。

每次调用都通过标准输入读取同一个普通文件，并使用紧凑输出。
测试程序逐次核对退出码、标准错误是否为空以及标准输出的每个字节。
每个程序与负载组合先预热一次，每轮再用固定种子打乱顺序。
计时涵盖进程启动、解析、求值、写出和等待子进程。
峰值常驻内存取自 GNU time 的 `%M`，单位为 KiB。
每条成功的 JSONL 结果均包含两项指标的中位数和全部实测样本。
[测量记录](../benchmarks/v0.14.0.jsonl)包含命令参数、程序版本、可执行文件 SHA-256 摘要、
逻辑 CPU，以及每次运行的耗时和常驻内存。表格中原始样本的中位数四舍五入到小数点后两位。

## 公开数据

[测试数据加载器](../../scripts/public_data.py)固定两个数据集的修订，并在使用前核对 SHA-256。
只有指定 `--download` 才会下载缺少的文件。缓存后省略该选项即可离线运行。
请为输入和转换预留至少 1 GiB 磁盘空间，并在虚拟环境中使用 DuckDB。

```sh
python3 -m pip install duckdb==1.4.3
taskset -c 24 python3 scripts/bench-ai.py --rjaq /path/to/rjaq-0.14.0 \
  --before /path/to/rjaq-0.13.0 --jq /path/to/jq-1.8.2 \
  --jaq /path/to/jaq-3.2.0 --repeat 5 --public-dir "${TMPDIR:-/tmp}/rjaq-public" \
  --download > public.jsonl
```

- [SWE-smith 轨迹](https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories)记录了软件工程智能体执行生成任务的过程。
  [首个工具调用分片](https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories/tree/08e109b4a59eaeebf80e4675cd125d42e7ac99a4/data)
  含 3,013 条轨迹。将每行转换为 JSONL，保留 `instance_id`、`model`、`traj_id`、`resolved`
  以及解码为数组的全部 `messages`，省略单独的最终补丁。
  转换后共 351.94 MiB，含 182,865 条消息。第二条查询按模型统计尝试次数和解决的任务数。
- [Berkeley 函数调用排行榜](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard)
  提供多轮工具调用任务。未经改动的
  [BFCL v3 长上下文文件](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/blob/61fc0608cfd831fcfbbaa676ebdfef0ed963eeda/BFCL_v3_multi_turn_long_context.json)
  含 200 项任务、745 轮对话。这个 383.45 KiB 的文件存放任务定义，用作易受启动耗时影响的小文件对照。

按以下顺序用 `-cs` 运行过滤器。Python 测试程序独立计算预期结果。
下载、转换和计算参考答案均在计时之外完成。这里只测量本地 JSON 处理，
不评价智能体完成任务的表现。

```jq
map(.messages | length) | add
group_by(.model) | map({model:.[0].model,attempts:length,solved:(map(select(.resolved))|length)})
map(.question | length) | add
```
