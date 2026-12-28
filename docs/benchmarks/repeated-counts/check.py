"""Verify the #270 trial archive offline and optionally generate paired Markdown."""
import argparse
from pathlib import Path
from plan import load, require, survey, verify


EXCLUDED = {
    "sjq": ("Both invalid tails leak counts despite exit 2. See sjq-lines.",
            "两类尾行错误均退出 2，却输出部分计数。另见 sjq-lines。"),
    "zq": ("Signal 11 with 30,000 keys. Both invalid tails leak counts. Duplicate fields differ.",
           "30,000 个键触发信号 11。两类尾行错误均泄漏部分计数。重复字段的取值有差异。"),
    "qq": ("Invalid tails send diagnostics to stdout with exit 1.", "尾行错误时退出 1，诊断写入标准输出。"),
    "fq": ("Reads one value. The tiny case gives [1]. See fq-file.", "读成单个值，小样输出 [1]。另见 fq-file。"),
    "mlr": ("The JSONL reader emits [1,2] and exits 1 on malformed input. See mlr-lines.",
            "JSONL 读取器遇到损坏记录仍输出 [1,2] 并退出 1。另见 mlr-lines。"),
    "dasel": ("Rejected JSONL mode. An array wrapper changes the input.", "拒绝 JSONL 模式。外包数组会改变输入。"),
    "jql": ("Projects status per line. No grouped count found.", "能逐行提取状态，未找到分组计数操作。"),
    "jg": ("Projects status or counts all matches.", "能提取状态或统计全部匹配次数。"),
    "jj": ("Projects values or counts all matches.", "能提取值或给出匹配总数。"),
    "jp": ("JSONL projection returns null. Array mode also rejects group_by.", "JSONL 投影得到 null。外包数组仍不支持 group_by。"),
    "qq-file": ("File mode also sends errors to stdout.", "文件模式也将错误写入标准输出。"),
    "jsift": ("First-seen order. ORDER BY becomes a filename. Both invalid tails exit 0 with partial groups.",
              "分组保留首次出现的顺序，ORDER BY 被当成文件名。两类尾行错误仍输出部分结果并退出 0。"),
    "zq-lines": ("Extra checks hit signal 11 in 2 of 6 high runs and 4 of 6 err/ok/ok runs.", "追加检查中，high 的 6 次有 2 次、err/ok/ok 的 6 次有 4 次收到信号 11。"),
    "jdx": ("The non-interactive wildcard returned rows on all 3 large inputs. It rejected the grouped count.",
            "非交互通配查询在 3 份大输入上均返回原记录。分组计数查询报错。"),
    "jqp": ("Interactive query UI. No one-shot command in the documented flags.", "交互式查询界面，已列参数未提供一次性命令。"),
    "jless": ("Interactive viewer. No grouped count command found.", "交互式查看器，未找到分组计数命令。"),
    "gron": ("Flattening requires another tool to group.", "展平后仍需其他工具分组。"),
    "pyyaml": ("YAML parser. No comparable JSONL grouping command.", "YAML 解析器，无对应的 JSONL 分组命令。"),
}
SECTIONS = {
    "same-cli": ("Identical command on standard input", "标准输入上的相同命令"),
    "native-stdin": ("Native SQL on standard input", "标准输入上的原生 SQL"),
    "native": ("Native queries on a file", "按文件名调用的原生查询"),
    "records": ("Ordered records with an n column", "带 n 列的有序记录"),
    "alternate": ("Other settings for the same executable", "同一程序的其他设置"),
}


def table(columns, rows):
    return "\n".join("| " + " | ".join(line) + " |" for line in (columns, ["---"] * len(columns), *rows))


def report(meta, plan, summary, decisions, zh):
    def t(en, cn):
        return cn if zh else en

    def dual(field, left, right):
        if field not in left.get("counters", {}):
            return "—"
        return f'{left["counters"][field]:,} → {right["counters"][field]:,}'

    def change(field, left, right):
        if left[field] is None:
            return "—"
        a, b = left[field], right[field]
        return f"{a:.3f} → {b:.3f} ({100*(b/a-1):+.2f}%)"

    def result(item):
        if item["failures"]:
            return t("Excluded", "排除") + " (" + ", ".join(sorted(set(item["failures"]))) + ")"
        return f'{item["wall_ms"]:.3f} / {item["rss_mib"]:.3f}' if formal else "✓"

    formal = meta["mode"] == "formal"
    jobs = plan["jobs"]
    cores = len(meta["host"]["cpus"])
    stamp = meta["date"]
    lines = ["# " + t("Counting repeated keys under a grouping budget", "受限分组预算下的重复键计数"),
             t("English | [简体中文](report.zh-CN.md)", "[English](report.md) | 简体中文")]
    if not formal:
        lines.append(t("**Untimed draft.** The candidate is a local trial tree. The tables contain functional checks only.",
                       "**未计时草稿。** 候选程序来自本地试验树。各表只展示功能验证结果。"))
    lines.append(t(f"{stamp} · Linux x86-64 · {cores} physical cores · {meta['host']['cpu']}",
                   f"{stamp} · Linux x86-64 · {cores} 个物理核 · {meta['host']['cpu']}"))
    lines.append(t("For a direct `map(length)` the first grouping can retain one count per key. "
                   "This follows the local aggregation idea in [DuckDB](https://duckdb.org/2024/03/29/external-aggregation). "
                   "rjaq keeps its own key comparison, ordering and spill format. "
                   "If the index fills or a key cannot be indexed, the existing sort and merge finish the count.",
                   "直接执行 `map(length)` 时，首次分组可以按键保留计数。"
                   "这借鉴了 [DuckDB](https://duckdb.org/2024/03/29/external-aggregation) 的局部聚合思路。"
                   "rjaq 保留自己的键比较、输出顺序和溢写格式。索引满或键无法建立索引时，沿用原有排序与合并来完成计数。"))
    lines.append("## " + t("Two source builds", "两份源码构建"))
    lines.append("```sh\nrjaq -cs --max-group-bytes 65536 --group-stats 'group_by(.status) | map(length)' < status.jsonl\n```")
    lines.append(t("Repeat ok/err/ok 10,000 times. Both builds return `[10000,20000]` in key order. "
                   "The candidate also succeeds with `--no-spill` and with a missing spill directory. "
                   "The original returns `spill_disabled` and `spill_io_error` respectively. "
                   "A late syntax error still takes precedence over a deferred budget error.",
                   "将 ok/err/ok 重复 10,000 次，两份构建均按键顺序返回 `[10000,20000]`。"
                   "候选程序分别在 `--no-spill` 和溢写目录不存在时也能成功。"
                   "原程序分别返回 `spill_disabled` 和 `spill_io_error`。"
                   "末尾语法错误仍优先于延迟报告的预算错误。"))
    lines.append(t("Before → after. Accounted peak and temporary writes are bytes. Off rows omit `--group-stats`. "
                   "A dash marks an unmeasured value. Positive changes in time or RSS indicate regressions in these samples.",
                   "改动前 → 改动后。记账峰值和临时写入的单位均为字节。关闭统计的行省略 `--group-stats`。"
                   "横线表示没有测量。耗时或 RSS 变化为正表示该组样本退化。"))
    rows = []
    for label, job in jobs.items():
        if job["tool"] != "before" or job["control"]:
            continue
        old, new = summary[label], summary[label.removesuffix("before") + "after"]
        limit = int(job["args"][2])
        state = t("on", "开") if job["budget"] else t("off", "关")
        rows.append([f'{job["case"]} ({state})', f"{limit:,}", change("wall_ms", old, new),
                     change("rss_mib", old, new), dual("peak_bytes", old, new), dual("spill_bytes", old, new),
                     dual("merge_passes", old, new)])
    lines.append(table(t(["Case (stats)", "Budget (B)", "Wall (ms)", "Peak RSS (MiB)", "Accounted peak", "Writes", "Passes"],
                         ["用例（统计）", "预算（B）", "耗时（ms）", "峰值 RSS（MiB）", "记账峰值", "写入量", "合并轮次"]), rows))
    lines.append(t("Keep the original 128 × 512 integers as a resident check at 64 KiB and a 16 MiB control. "
                   "The 1,024 × 64 integers force real spills on both builds at 64 KiB. "
                   "Each has 65,536 values. Avoid comparing the new spill timings to historical timings with 128 keys. "
                   "The 1 KiB case contains 192 values. The nested control groups 30,000 rows by status and then by 17 part IDs.",
                   "原有的 128 × 512 个整数用于检查 64 KiB 下的驻留行为，并作为 16 MiB 对照。"
                   "1,024 × 64 个整数使两版在 64 KiB 下都真实溢写。两种输入均为 65,536 个值。"
                   "新溢写样本不能直接与 128 个键的历史耗时比较。"
                   "1 KiB 用例包含 192 个值。嵌套对照将 30,000 行先按状态再按 17 个分项编号分组。"))
    lines.append("## " + t("Stable tools on ASCII string keys", "稳定工具处理 ASCII 字符串键"))
    lines.append("```sh\nrjaq -cs 'group_by(.status) | map(length)' < status.jsonl\nrjaq -cs 'group_by(.status) | map(length)' status.jsonl\n```")
    lines.append(t("The stable rjaq command runs without a grouping budget. The first command uses regular-file stdin. "
                   "File variants include parsing, grouping, sorting and serialization. "
                   "Mixed and duplicate columns give separate survey outcomes for mixed key types and repeated object member names. "
                   "The comparison covers string keys only. Dashes mean that the file variant had no separate survey record.",
                   "这里运行稳定版 rjaq，不限制分组预算。首条命令以普通文件重定向标准输入。"
                   "文件名调用包含解析、分组、排序和序列化。混合键和重复键两列分别记录混合键类型、对象内成员重名的调查结果，"
                   "对比结论仅适用于字符串键。横线表示文件名调用方式没有独立调查记录。"))
    if formal:
        lines.append(t("Cells show wall ms / peak RSS MiB. Each workload has 30,000 rows. "
                       "The high case has 30,000 distinct descending keys. The other cases vary input order for two keys.",
                       "单元格为耗时 ms / 峰值 RSS MiB。每种输入都有 30,000 行。"
                       "high 包含 30,000 个按降序排列的不同键，其余用例只改变两个键的输入顺序。"))
    else:
        lines.append(t("The command smoke test checks 10 rows and expects `[3,4,1,2]`. It also checks escapes and 2 invalid tails.",
                       "命令小样核对 10 行输入，期望 `[3,4,1,2]`。另检查转义和 2 类损坏尾行。"))
    for group, headings in SECTIONS.items():
        lines.append("### " + headings[zh])
        by_name = {}
        for label, job in jobs.items():
            if job["group"] == group:
                by_name.setdefault(job["name"], {})[job["case"]] = result(summary[label])
        rows = []
        for name, outcomes in by_name.items():
            entry = decisions["rjaq" if name == "rjaq-file" else name]["cases"]
            marks = ["✓" if entry[x] else "×" for x in ("mixed", "duplicate-fields")]
            rows.append([name, *outcomes.values(), *(["—", "—"] if name == "rjaq-file" else marks)])
        lines.append(table([t("Command", "命令"), *next(iter(by_name.values())), t("Mixed", "混合键"),
                            t("Duplicate", "重复键")], rows))
    lines.append(t("DuckDB reads only status as VARCHAR, with 1, 2 or 8 threads. The 2 GB setting reads back as 1.8 GiB. "
                   "Polars reads status as a string and uses streaming aggregation. Miller parses each record explicitly. "
                   "sq reads regular-file stdin, like rjaq in the identical-command group. "
                   "qsv, dsq and logq serialize ordered n-column records. Each format has its own byte oracle. "
                   "The extra tq settings reuse the same executable. Peer spill counters are unavailable. "
                   "Database limits, process RSS and rjaq grouping charges measure different resources.",
                   "DuckDB 仅读取 VARCHAR 类型的 status，使用 1、2 或 8 个线程，2 GB 的内存设置读回为 1.8 GiB。"
                   "Polars 按字符串读取 status 并流式聚合。Miller 逐行显式解析。"
                   "sq 与相同命令组的 rjaq 都用普通文件重定向标准输入。"
                   "qsv、dsq 和 logq 输出含 n 列的有序记录，逐一按各自格式核对字节。"
                   "额外的 tq 配置复用同一程序。其他工具缺少对应的溢写计数。"
                   "数据库内存限额、进程 RSS 和 rjaq 分组记账衡量不同资源。"))
    lines.append("## " + t("Exclusions", "排除原因"))
    require(set(EXCLUDED) == set(plan["excluded"]) | set(plan["source_only"]), "review exclusions")
    lines.append(table([t("Command or project", "命令或项目"), t("Reason", "原因")],
                       [[name, reason[zh]] for name, reason in EXCLUDED.items()]))
    lines.append("## " + t("Evidence and reproduction", "证据和复现"))
    lines.append(t("One process at a time with a private work directory, regular output files and no network. "
                   "Formal timings include startup. Each case uses 1 warm-up and 5 interleaved rounds with seed 617. "
                   "Time and peak RSS use separate medians. Any failed round removes that result from comparison. "
                   "Limits per invocation are 120 seconds, 4 GiB RSS and 16 GiB virtual address space.",
                   "每次仅运行一个命令，使用独立目录和普通输出文件，并禁用网络。正式计时包含启动开销。"
                   "每种用例预热 1 次，再按种子 617 交错执行 5 轮。耗时和峰值 RSS 分别取中位数。"
                   "任一轮失败都会排除该项。每次执行限 120 秒、4 GiB RSS 和 16 GiB 虚拟地址空间。"))
    for links in (
        [("Builds", "构建", "builds.json"), ("Environment", "环境", "manifest.json"),
         ("Commands and digests", "命令与摘要", "plan.json"), ("Raw records", "原始记录", "samples.jsonl"),
         ("Summary", "汇总", "summary.json")],
        [("Tool identities", "工具身份", "../survey/identities.json"), ("Survey probes", "调查探针", "../survey/probes.jsonl"),
         ("Reader controls", "读取器对照", "../survey/controls.json"), ("Repeated probes", "重复检查", "../survey/repeat.json"), ("Methods", "调查方法", "../survey/method.json"),
         ("Decisions", "取舍", "../survey/decisions.json"), ("Source checks", "源码核查", "../survey/source-only.json"),
         ("Input generator", "输入生成器", "../survey/inputs.py"), ("Workloads", "工作负载", "../plan.py")],
    ):
        lines.append(" · ".join(f"[{t(en, cn)}]({url})" for en, cn, url in links))
    lines.append(t("From this report directory, verify saved evidence or replay in a fresh directory. "
                   "Use a trusted checkout for REPO, a private path map for PATHS and distinct physical cores for CPUS. "
                   "SOURCE contains the Git objects. Before formal timing, refresh the survey and confirm both revisions and their proof receipts.",
                   "在本报告目录内核验证据，或在新目录重放。REPO 指向可信检出，PATHS 使用本地私有路径表，CPUS 选择独立物理核。"
                   "SOURCE 包含 Git 对象。正式计时前刷新调查并核对两份修订与证明回执。"))
    flag = " --formal" if formal else ""
    lines.append(f'''```sh
python3 -B ../check.py .{flag}
taskset -c "$CPUS" python3 -B ../measure.py --root "$REPO" --git "$SOURCE" --paths "$PATHS" --builds builds.json --output ../replay{flag}
python3 -B ../check.py ../replay --builds builds.json{flag} --render
```''')
    return "\n\n".join(lines) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--builds", type=Path, help="independently reviewed expected identities")
    p.add_argument("--formal", action="store_true", help="reject an untimed run")
    p.add_argument("--render", action="store_true", help="create both reports in the results directory")
    args = p.parse_args()
    data = survey()
    directory = args.directory
    builds = load(args.builds or directory / "builds.json")
    meta, plan, results = verify(directory, data, args.formal, builds)
    pair = [directory / x for x in ("report.md", "report.zh-CN.md")]
    require((not any(p.exists() for p in pair) if args.render else all(p.is_file() for p in pair)),
            "expected a fresh output pair for --render or an existing English/Chinese pair for verification")
    for zh in (False, True):
        text = report(meta, plan, results, data[1], zh)
        path = directory / ("report.zh-CN.md" if zh else "report.md")
        if args.render:
            with path.open("x", encoding="utf-8") as f:
                f.write(text)
        require(path.read_text() == text, f"changed {path.name}")
    print(meta["mode"], len(results), "verified jobs,", sum(bool(s["failures"]) for s in results.values()), "failed")


if __name__ == "__main__":
    main()
