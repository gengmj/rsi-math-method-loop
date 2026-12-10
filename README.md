# rsi-math-method-loop

> 将 [dabuliudi/RSI-Math](https://github.com/dabuliudi/RSI-Math) 的论文审计，从一次性的“判对错”，升级为**「Lean 定理库 (Mathlib2) + 结构化证明方法库（含失败反例边界）+ 消融评测与回流」**的可验证闭环原型。

## 为什么做这个库（科研 SOP 设计原则）

结合 `RSI-Math` 的 `ROADMAP.md` 与 `project-lessons` 真实运行记录，本项目遵循四条硬性设计原则：

1. **严格守住原则 1（基线对照）**：默认提供 `G0 (Direct Agent)`、`G1 (仅定理库)`、`G2 (定理库 + 方法库 + Python 小参数快筛)` 三组同模型、同预算、同 Lean 内核校验的消融评测；只有 `G2` 在通过率或 `token / 题` 上跑赢 `G0` 与 `G1`，方法库才有存在价值。
2. **结构化方法卡防毒库污染（原则 6）**：方法库 `methods/library.json` 受 `methods/schema.json` 强约束，每条方法必须锚定真实 Lean 定理声明与至少一条失败边界/反例，禁止无根据的泛泛总结。
3. **主链路与自然语言展示解耦**：Lean 4 内核独立校验（严禁 `sorry` / `admit` / `axiom` / `unsafe`，且校验原命题声明未被篡改）是唯一入库门槛；自然语言说明放在旁路报告层，不阻塞回流。
4. **反例快筛前置**：在 `N → I` 拆解前先经 `method_loop/prefilter.py`（`python -I` 隔离小参数验算）筛出假命题反例，避免白烧千万级 token 硬证假引理。

## 闭环架构

```mermaid
flowchart TD
    A["论文命题 / 旧证明"] --> B["Lean 4 形式化与内核验证"]
    B --> D["Lean 定理库 (MethodLoop / Mathlib2)"]
    B --> E["结构化方法库 (methods/library.json)<br/>卡点 · 转化 · 前提 · 失败反例"]
    F["盲测新题"] --> P["Python 小参数反例快筛"]
    P --> G["入口一：查定理库 → 反查方法"]
    P --> H["入口二：按卡点查方法(带阈值) → 查支撑引理"]
    D --> G
    E --> H
    G --> I["OpenCode 生成 Lean 4 证明/证伪"]
    H --> I
    I --> J{"Lean 4 内核独立校验"}
    J -->|通过| W["已验证变体回流方法库 + 生成消融报告"]
    W --> E
    J -->|失败| U["记录失败原因与 Token 账本，不污染库"]
```

## 三赛道微基准覆盖

| 赛道 | Lean 模块 | 方法卡 | 盲测新题（1 证明 + 1 失败边界证伪） |
|---|---|---|---|
| **Track 1：图论 / 增广结构** | `lean/MethodLoop/Track1Graph.lean` | `M-GRAPH-01`（删边单调性 → 最小超限归约） | `T1_witness_obstruction`（有界见证变体生长）、`T1_nonhereditary_even_sum_trap` |
| **Track 2：编码理论 / 汉明重量** | `lean/MethodLoop/Track2Coding.lean` | `M-CODE-01`（二元码逐位同步归纳与异或分解） | `T2_xor_weight_overlap_identity`、`T2_ternary_even_weight_trap`（三元域失效边界） |
| **Track 3：RSI-Math Mathlib2 同族数论** | `lean/MethodLoop/Track3Mathlib2Bridge.lean` | `M-NT-01`（递推求和闭式消去 + 有限模快筛，呼应 `p3_thm1`） | `T3_fib_even_index_sum`、`T3_fib_prefix_mod_prime_trap` |

## 移植到 `dabuliudi/RSI-Math`（或其他 Lean 项目）指南

本仓库采用 **MIT License + 零硬编码路径 + 模块化目录**，可直接移植：

- **方法库与检索器**：直接将 `methods/` 与 `method_loop/registry.py`、`method_loop/prefilter.py` 拷入 `RSI-Math/forge/`，将 `LEAN_LIB_DIR` 指向 `RSI-Math/lean/Mathlib2/Shard/` 即可对接全量 Mathlib2 分片。
- **Lean 校验器与消融评测**：`method_loop/lean_verifier.py` 与 `method_loop/eval_ablation.py` 仅依赖标准库与 `lake env lean`，兼容 Lean `v4.33.1`（RSI-Math）与 `v4.36.0`（研究台）。
- **Token 账本**：`method_loop/token_ledger.py` 自动从 OpenCode SQLite 按 session 精确归因每题 Token 与费用，可直接并入 `RSI-Math` 的成本对比表。

## 快速运行

```bash
# 1. 构建 Lean 4 基础定理库
cd lean && lake build && cd ..

# 2. 运行 G0 / G1 / G2 三组消融评测并自动回流 G2 已验证变体
python -m method_loop.eval_ablation --run-id round1_mvp --groups G0,G1,G2 --writeback
```

## 首轮实测结果（`round1_mvp`，Lean 4.36.0 内核独立验证）

完整数据与逐题 Lean 证明文件见 [`experiments/round1_mvp/REPORT.md`](experiments/round1_mvp/REPORT.md) 与 [`experiments/round1_mvp/results.json`](experiments/round1_mvp/results.json)：

| 实验组 | 配置说明 | 通过率 | 平均耗时/题 | 平均步数/题 | 总 Token | 平均 Token/题 | 总费用 (USD) |
|---|---|---:|---:|---:|---:|---:|---:|
| **G0** | Direct Agent（无库基线） | 6/6 (100%) | 47.2s | 11.7 | 676.3K | 112.7K | $0.0253 |
| **G1** | Agent + Mathlib2 定理库（无方法卡） | 6/6 (100%) | 37.9s (-19.7%) | 10.8 | 620.4K (-8.3%) | 103.4K | $0.0227 (-10.3%) |
| **G2** | Agent + 定理库 + 方法库 + Python 快筛（完整闭环） | 6/6 (100%) | **34.7s (-26.5%)** | **10.0 (-14.5%)** | **561.2K (-17.0%)** | **93.5K** | **$0.0199 (-21.3%)** |

**首轮科研 SOP 观察（如实记录正负样本）**：
- **整体呈单调改善**（`G0 → G1 → G2`）：在耗时（-26.5%）、LLM 步数（-14.5%）、总 Token（-17.0%）和估算费用（-21.3%）上均稳定下降，且全部 6 条 `G2` 经 Lean 4 内核独立校验通过的结果已自动回流至 `methods/library.json`。
- **高难度/陷阱题收益显著**：在 `T1_nonhereditary_even_sum_trap` 上，`G2` 将 Token 从 `258.0K` 降到 `157.9K`（**-38.8%**），耗时从 `93.9s` 降到 `58.0s`；在 `T3_fib_even_index_sum` 上，Token 下降 **-28.9%**、耗时下降 **-46.6%**。
- **简单题印证原则 1**：在 1 行即可闭合的 `T1_witness_obstruction` 上，`G2` 的额外上下文反而略微增加 Token（`66.3K → 73.0K`），印证 `RSI-Math` 原则 1——简单题应直出，难题/多步归约题再触发双库与方法卡。
- **下一步（Round 2）**：在更难、G0 不能 100% 通过的真实论文命题（10 篇建库 + 5–10 篇盲测 × 3 seed）上检验通过率增益。
