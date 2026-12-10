# 消融实验报告：`round1_mvp`

- **运行时间**：2026-12-10 15:35:27 ~ 2026-12-10 15:47:34
- **评测模型**：`openai/gpt-6-luna`
- **Lean 内核版本**：`leanprover/lean4:v4.36.0`（零 `sorry` / 零 `axiom` 独立校验）
- **评测题数**：6 题（覆盖 Track 1 图论/增广结构、Track 2 编码理论、Track 3 RSI-Math 数论同族；含 3 证明题 + 3 反例证伪题）

## 1. 三组消融总览（G0 vs G1 vs G2）

| 实验组 | 配置说明 | 通过率 | 平均耗时/题 | 平均步数/题 | 总 Token | 平均 Token/题 | 总费用 (USD) |
|---|---|---:|---:|---:|---:|---:|---:|
| **G0** | Direct Agent（无库基线） | 6/6 (100%) | 47.2s | 11.7 | 676.3K | 112.7K | $0.0253 |
| **G1** | Agent + Mathlib2 定理库（无方法卡） | 6/6 (100%) | 37.9s | 10.8 | 620.4K | 103.4K | $0.0227 |
| **G2** | Agent + 定理库 + 方法库 + Python 快筛（完整闭环） | 6/6 (100%) | 34.7s | 10.0 | 561.2K | 93.5K | $0.0199 |

## 2. 逐题明细对照

| 题目 ID | 赛道 | 类型 | G0 (Direct) | G1 (TheoremLib) | G2 (Full Loop) |
|---|---|---|---|---|---|
| `T1_witness_obstruction` | `track1_graph` | `prove` | ✅ 18.4s / 9步 / 66.3K / $0.0022 | ✅ 18.2s / 9步 / 69.8K / $0.0023 | ✅ 44.3s / 9步 / 73.0K / $0.0023 |
| `T1_nonhereditary_even_sum_trap` | `track1_graph` | `disprove` | ✅ 93.9s / 20步 / 258.0K / $0.0089 | ✅ 69.1s / 14步 / 169.9K / $0.0064 | ✅ 58.0s / 14步 / 157.9K / $0.0059 |
| `T2_xor_weight_overlap_identity` | `track2_coding` | `prove` | ✅ 38.1s / 10步 / 82.8K / $0.0035 | ✅ 24.6s / 7步 / 56.8K / $0.0024 | ✅ 23.5s / 9步 / 78.1K / $0.0028 |
| `T2_ternary_even_weight_trap` | `track2_coding` | `disprove` | ✅ 45.4s / 9步 / 70.8K / $0.0028 | ✅ 31.1s / 12步 / 102.4K / $0.0032 | ✅ 25.6s / 9步 / 82.0K / $0.0027 |
| `T3_fib_even_index_sum` | `track3_mathlib2_nt` | `prove` | ✅ 53.9s / 12步 / 116.2K / $0.0050 | ✅ 45.7s / 12步 / 115.9K / $0.0044 | ✅ 28.8s / 9步 / 82.6K / $0.0032 |
| `T3_fib_prefix_mod_prime_trap` | `track3_mathlib2_nt` | `disprove` | ✅ 33.2s / 10步 / 82.3K / $0.0029 | ✅ 38.5s / 11步 / 105.7K / $0.0041 | ✅ 28.1s / 10步 / 87.6K / $0.0030 |

## 3. 闭环回流记录（仅记录经 Lean 4 内核独立校验通过的 G2 结果）

- 方法 `M-GRAPH-01` ← 新增已验证变体/实例 `T1_witness_obstruction`（Lean 文件：`experiments/round1_mvp/G2/T1_witness_obstruction/T1_witness_obstruction.lean`）
- 方法 `M-GRAPH-01` ← 新增已验证变体/实例 `T1_nonhereditary_even_sum_trap`（Lean 文件：`experiments/round1_mvp/G2/T1_nonhereditary_even_sum_trap/T1_nonhereditary_even_sum_trap.lean`）
- 方法 `M-CODE-01` ← 新增已验证变体/实例 `T2_xor_weight_overlap_identity`（Lean 文件：`experiments/round1_mvp/G2/T2_xor_weight_overlap_identity/T2_xor_weight_overlap_identity.lean`）
- 方法 `M-CODE-01` ← 新增已验证变体/实例 `T2_ternary_even_weight_trap`（Lean 文件：`experiments/round1_mvp/G2/T2_ternary_even_weight_trap/T2_ternary_even_weight_trap.lean`）
- 方法 `M-NT-01` ← 新增已验证变体/实例 `T3_fib_even_index_sum`（Lean 文件：`experiments/round1_mvp/G2/T3_fib_even_index_sum/T3_fib_even_index_sum.lean`）
- 方法 `M-NT-01` ← 新增已验证变体/实例 `T3_fib_prefix_mod_prime_trap`（Lean 文件：`experiments/round1_mvp/G2/T3_fib_prefix_mod_prime_trap/T3_fib_prefix_mod_prime_trap.lean`）
