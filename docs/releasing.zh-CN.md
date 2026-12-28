# Linux 发布演练

[English](releasing.md) | 简体中文

在 Linux x86-64 上执行[本地验证的准备工作](development.zh-CN.md#本地验证与基准测试)，
然后从仓库根目录运行下列命令。
[发布 CI](release-ci.zh-CN.md) 会验证冻结分支，主分支可以继续开发。
发布 CI 无权发布。维护者必须先完成本地验证，再手动发布。

## 准备候选版本

准备包含上一版标签的完整仓库、可用的指定版本编译器和已装好依赖的 Linux Homebrew
专用目录。在 `TMPDIR` 下为一次干净的 Bazel 构建和 Homebrew 目录副本预留空间。
更新程序版本和发布说明。核对中英文[用户指南](guide.zh-CN.md#直接下载)和
[开发指南](development.zh-CN.md#构建)中的下载与构建示例。
写明用户能感知的改进，并附上回归测试、测量
或安装检查的链接。[发布脚本](../scripts/release.py)可根据通过证明检查的程序更新配方。

```sh
./scripts/setup.sh
tag=v$(./bazel-bin/rjaq --version | cut -d' ' -f2)
python3 scripts/release.py formula "$tag"
```

## 验证干净的候选提交

确认 `tag` 的格式为 `vX.Y.Z`。核对改动，完成方言与文档检查后提交。
在该提交的干净工作区运行以下命令。如果已有同一提交通过本地验证的报告压缩包，
可跳过第一条命令，在 `dry-run` 后加上 `--verification DIR` 指定解压后的报告目录。
直接传入 ZIP 文件会失败。本地和解压后的报告目录都要保留 `verified.sha256`。
解压后的目录还要保留原有的 `licenses/` 目录。

```sh
python3 scripts/release.py verify "$tag"
python3 scripts/release.py dry-run "$tag" --brew-template /path/to/linuxbrew
```

## 核对升级证据

封存压缩包之前，`verify` 会运行与上一版标签的[升级比较](../tests/upgrade.py)。
执行上一版程序前会用对应标签的配方核对校验值。把 `BEFORE` 设为本地副本可跳过这次下载。
性能对比仍使用 0.10.0。

使用上一版本地副本时，用下面第一条命令替代上面的 `verify`。
后两条命令检查默认输出目录中的报告。最后一次验证通过后再运行 `dry-run`。

```sh
python3 scripts/release.py verify "$tag" --previous-binary "$BEFORE"
python3 -m json.tool out/ci/upgrade.json
unzip -p out/ci/verification.zip upgrade.json | cmp - out/ci/upgrade.json
```

查看 `upgrade.json` 中的提交、源码树、两端版本、可执行文件摘要和有序结果。
截至 0.17.0 的报告沿用格式版本 2 和 22 个用例，在相应升级中单独标明已记录的
0.14.0 到 0.15.0 文件行为变化及首次支持 `--explain` 时的功能新增。
后续候选版要求使用格式版本 3，最后一项为 `discovery`。脚本按标签分别确定两端的预期，
从 0.17.0 升级或新增选项时应为 `addition`，清单不变时应为 `pass`。
扩展源码清单时保留已发布的选项集。例如，从 43 个名称增加到 44 个时，旧版仍只要求
43 个。移除选项会导致失败。
对每个支持查询的程序，核对选项数量和排序后用 LF 连接、末尾不加 LF 的名称列表的 SHA-256。
不允许出现错误或超时。校验清单包含该报告。重新打包时会再次核对相同的构建信息和用例结果。
旧压缩包中缺少此报告时，需要重新验证。重新运行 `verify` 会清除该标签原有的
`release.json` 演练记录。

## 复现构建并测试安装

演练不会对外发布。脚本会拒绝不一致的元数据，运行[反例测试](../tests/release_checks.py)，
用已验证的二进制文件核对配方，再从同一提交分别导出两份源码，使用独立的 Bazel 输出目录
构建，逐字节比较两次构建结果并核对已验证程序的摘要。若 `build-1` 与 `build-2` 有差异，先调查原因再判断能否复现。

脚本验证直接安装、Homebrew 全新安装和升级。它分别复制指定的 Homebrew 目录，使用独立
的缓存和配置，并按配方中的原始 URL 将待发布文件放入缓存。可用 `--previous-binary FILE`
提供与上一版标签配方匹配的本地文件。为避免再次下载，请在 `dry-run` 和 `verify` 中
都传入 `--previous-binary "$BEFORE"`。两条 Homebrew 路径都会运行配方测试并核对安装的程序。
构建记录 `out/$tag/release.json` 包含受测源码树、Rattle 提交和校验值。

## 重跑安装检查

若只想重跑安装检查，使用同一份干净的源码、暂存的二进制文件和 `SHA256SUMS`。
把 `BEFORE` 设为上一版发布文件。请使用较短的 `TMPDIR` 路径，以免超出 Homebrew
使用的 Unix 套接字路径长度限制。如果 Homebrew 对独立副本报错
`Inherited sandbox permits writes to`，请把 `TMPDIR` 设为 `/tmp` 之外路径较短、
可写的临时目录，保持 Homebrew 沙箱开启并重试。

```sh
python3 scripts/release.py installed "$tag" --brew-template /path/to/linuxbrew --previous-binary "$BEFORE"
```

此命令无需编译器。它会输出 `direct`、`fresh`、`upgrade-before` 和 `upgrade-after`
各阶段的标签、摘要和用例。每个阶段都核对独立目录中的程序、含 NUL 的原始字节、
结构化编译错误、序列恢复和失败时目标文件是否保留。自 0.17.0 起还要求 `--check` 静默成功。
每个阶段都在该安装目录内的程序上运行 `--capabilities`。截至 0.17.0 的发行版必须返回已知的
“未知选项”错误。后续发行版在每条安装路径上都必须列出与预期完全一致的长选项。
升级时分别按上一版和候选版标签检查，候选版新增的选项仅在升级后才要求提供。

失败时会指出阶段、用例和不一致的结果。只有成功的 `dry-run` 才会将 `installed` 摘要
写入 `release.json`。每个阶段都记录清单中的选项数量和摘要，已核实的旧版响应记为 `null`。
单独重跑安装检查成功时保留演练记录，失败时清除。安装检查不会修改 `verification.zip`。

## 发布并核验下载文件

本地验证与演练均通过后才能继续。
在本地为相同源码树打标签后，在该提交运行 `python3 scripts/release.py check "$tag"`。
检查通过后，从暂存目录发布 `rjaq-linux-x86_64`、校验文件 `SHA256SUMS` 和 `verification.zip`。
将 `out/$tag/release.json` 中 `verification_sha256` 字段记录的压缩包 SHA-256
校验值写入发布说明。按[直接下载步骤](guide.zh-CN.md#直接下载)验证线上程序，
并用该校验值核对已发布的压缩包。
