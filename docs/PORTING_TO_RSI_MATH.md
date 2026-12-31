# 在 forge 中先接检索，再接证明

目标是让 [RSI-Math](https://github.com/dabuliudi/RSI-Math) 的证明任务能从方法找到引理，也能从引理回到方法。先在本仓库验证最短路径，再在目标工作树适配；不要覆盖上游的任务队列、Lean 工具链或定理库。

### 1 · 建立可比较的起点

记录目标仓库的版本与 `lean/lean-toolchain`。在本仓库运行 `python -m unittest discover -s tests -v`；在目标仓库的 `lean/` 运行上游构建命令 `lake build Forge Mathlib2`。本仓库验证的是 4.36.0，跨版本迁移必须按目标工具链重新编译。

### 2 · 连接只读索引

在 `forge/` 的适配层调用 `method_loop.registry.retrieve_dual_entry`。使本仓库的 `method_loop` 包在 Python 导入路径上，显式传入两个目录参数，避免模块默认路径仍指回原型。以下从目标仓库根目录运行；`cards` 指向经过映射的目标方法库：

```python
from pathlib import Path
from method_loop.registry import retrieve_dual_entry

shards = Path("lean/Mathlib2/Shard")
cards = Path("forge/methods/library.json")
hits = retrieve_dual_entry("Fibonacci mod prime", lean_dir=shards, methods_file=cards)
print([t["full_name"] for t in hits["theorems"]])
print([m["id"] for m in hits["methods"]])
```

索引器只看指定目录一层的 `.lean`，按声明行与首个 namespace 识别 theorem/def。先挑一个已知分片核对全名；嵌套命名空间、多模块或非标准声明需接目标库现有索引，不能把空检索解释成“无此定理”。把 `lean_theorems` 与 `lean_counterexamples` 映射到真实声明并用 `#check` 验名。原卡上的 `MethodLoop.*` 不会因更换目录自动变成 `Mathlib2.*`；没有对应声明的卡先留在原型库。

独立认证池与分片索引分开迁移。当前 `methods/library.json` 有 615 张双语证明方法卡，`methods/certified_mathlib_lemmas.json` 有 2,365 条认证引理。第 6–40 批的 550 张卡各通过 `proven_variants[].lean_theorem` 关联 4 条引理，按 `name` 查找即可。不要因 `lean_theorems` 为空而丢弃这些卡。

在本仓库运行 `python -m method_loop.compact_context --query "Kraft prefix-free binary code" --json`，检查 `selected_ids` 中是否同时出现 `M-COMM-09` 和 `kraft_inequality_prefix_free_binary_code`。迁移时保留该卡与极化码卡 `M-COMM-12` 的 `track2_coding` 分类；第 6–8 批的其余 36 张卡属于 `track3_mathlib2_bridge`。

第 9–10 批共 32 张卡、128 条引理。保留 `source_arxiv` 中的公开版本号；`M-COMM-15`、`M-COMM-16`、`M-COMM-19`、`M-COMM-20` 归入 `track2_coding`，另 28 张归入 `track3_mathlib2_bridge`。用 `network coding shared cut transcript` 验证能同时找回 `M-COMM-20` 和 `net_coding_vs_routing_shared_cut_transcript`。独立重放时在 `code` 前加 `import Mathlib`。

第 11–20 批新增 160 篇论文，每篇一张卡、四条引理，共 640 条。按批次依次使用 MIXPREC、HW、AUDIT、COMM、ISAC、CODE、DSP、HWCTRL、RL、DATA 前缀。第 16 批的 16 张卡归入 `track2_coding`，另 144 张归入 `track3_mathlib2_bridge`。迁移时逐卡核对四条证据中的版本号与 `source_arxiv` 一致。检索 `StepZip signed index recovery BF16` 应同时取回 `M-DATA-17` 和 `w20p06_stepzip_index_recovery`。

第 21–40 批每批新增 16 张卡、64 条引理。第 29–30 批的 `M-CODE-19` 至 `M-CODE-50` 归入 `track2_coding`，其余 288 张归入 `track3_mathlib2_bridge`。按卡片 ID 和引理名连接，避免把重复使用的领域前缀当成批次。检索 `Product Jaccard Steinhaus transform triangle inequality` 应同时取回 `M-DATA-28` 和 `w40p01_steinhaus_triangle`。

迁移[等价审计摘要](../audits/semantic_drift_audit_summary.json)时，独立保留盲审、严格通过、等价送检三个计数。第 1–6、9–10、11–15、16–20 批的严格通过数分别为 185/192、128/128、314/320、316/320。第 21–25、26–30、31–35、36–40 批各有 320/320 严格通过，均通过内核与 Meta 检查。累计严格通过 2,223/2,240。第 11–20 批 640/640 均通过 Lean 内核与 Meta `checkNonVacuousEquiv`，包括 6 + 4 条显式注明边界取值的 `as_printed` 项。目录用 `as_printed_passed` 单列这 10 条；累计送检、内核通过、Meta 通过均为 2,233。前六批另有 7 条未送检。

### 3 · 将候选变成可重放的分片

从通过项中挑一个有标签、验证范围和原文可核对的命题；记录版本、假设和依赖。在目标工程中新建分片、按上游模块约定导入，对命题类型进行独立核对。用目标工程的 `lake env lean <分片文件>` 检查，再构建包含该模块的 Mathlib2 目标。Python 脚本只用于独立数值对照，在隔离环境内运行；不要将其输出当作 Lean 证明。

### 4 · 验收并启用回流

同一题先跑 G0，再测仅定理检索与双入口检索。正向验收：查询目标定理，返回对应方法 ID；反向验收：只给方法关键词，结果应补齐已映射的支撑声明。检查未命中时仍能直出。每次用独立会话登记 Token，未解也入账。目标声明经内核重放后才调用 `record_verified_variant(..., methods_file=cards)`；该函数是写入器，本身不验证证明。先用方法库副本跑通，复查差异后再让上游维护者决定是否接入正式库。

论文验算卡与 Lean 证明卡遵循不同 Schema。前者给出验算步骤，不应直接传给证明卡检索器；受限原始记录、提交正文和私有运行日志也不随迁移复制。
